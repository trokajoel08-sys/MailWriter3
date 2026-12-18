"""Autenticazione verso l'SSO Opiquad (GraphQL con secondo fattore TOTP)."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import httpx
import pyotp
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.integrations import IntegrationError

logger = logging.getLogger("mailwriter.sso")

LOGIN_MUTATION = (
    "mutation Login($email: String!, $password: String!, $client: String!) { "
    "login(email: $email, password: $password, client: $client) { "
    "... on TwoFactorsAuth { token __typename } "
    "... on LoginSuccess { tokens { access_token expires_in __typename } __typename } } }"
)
TWO_FACTOR_MUTATION = (
    "mutation LoginTwoFactors($token: String!, $code: String!, $client: String!) { "
    "loginTwoFactors(code: $code, token: $token, client: $client) { "
    "tokens { token_type access_token expires_in __typename } redirect __typename } }"
)

TOKEN_SETTING_KEY = "sso_service_token"


@dataclass
class LoginStep:
    """Esito del primo passo: o serve il codice 2FA (two_factor_token) o il login è già completo."""

    two_factor_token: str | None = None
    access_token: str | None = None
    expires_in: int = 0


class SsoClient:
    def __init__(self, settings: Settings | None = None, transport: httpx.BaseTransport | None = None):
        self.settings = settings or get_settings()
        self._transport = transport

    def _post(self, operation: str, query: str, variables: dict) -> dict:
        try:
            with httpx.Client(timeout=15, transport=self._transport) as client:
                response = client.post(
                    self.settings.sso_api_url,
                    json={"operationName": operation, "variables": variables, "query": query},
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as exc:
            logger.warning("Richiesta SSO %s fallita: %s", operation, exc)
            raise IntegrationError("Il servizio SSO non risponde. Riprova tra qualche minuto.") from exc

    def login(self, email: str, password: str) -> LoginStep:
        body = self._post(
            "Login", LOGIN_MUTATION, {"email": email, "password": password, "client": self.settings.sso_client}
        )
        data = (body.get("data") or {}).get("login") or {}
        if data.get("token"):
            return LoginStep(two_factor_token=data["token"])
        tokens = data.get("tokens") or {}
        if tokens.get("access_token"):
            return LoginStep(access_token=tokens["access_token"], expires_in=int(tokens.get("expires_in") or 0))
        raise IntegrationError("Email o password SSO non corrette.")

    def verify_two_factor(self, token: str, code: str) -> LoginStep:
        body = self._post(
            "LoginTwoFactors",
            TWO_FACTOR_MUTATION,
            {"token": token, "code": code.strip(), "client": self.settings.sso_client},
        )
        tokens = (((body.get("data") or {}).get("loginTwoFactors")) or {}).get("tokens") or {}
        if not tokens.get("access_token"):
            raise IntegrationError("Codice di verifica non valido o scaduto.")
        return LoginStep(access_token=tokens["access_token"], expires_in=int(tokens.get("expires_in") or 0))


class ServiceTokenProvider:
    """Token dell'utenza di servizio usata per interrogare il gestionale.

    Il token viene salvato in app_settings così tutti i worker lo condividono
    (un codice TOTP non può essere riusato da più processi in parallelo).
    """

    def __init__(self, db: Session, client: SsoClient | None = None):
        self.db = db
        self.client = client or SsoClient()
        self.settings = self.client.settings

    def get_token(self) -> str:
        from app.app_settings import get_setting, set_setting

        cached = get_setting(self.db, TOKEN_SETTING_KEY) or {}
        if cached.get("access_token") and cached.get("expires_at", 0) > time.time() + 60:
            return cached["access_token"]
        if not self.settings.sso_service_configured:
            raise IntegrationError(
                "Credenziali SSO di servizio non configurate (SSO_USER_EMAIL, SSO_USER_PASSWORD, SSO_TOTP_SECRET)."
            )
        step = self.client.login(self.settings.sso_user_email, self.settings.sso_user_password)
        if step.two_factor_token:
            code = pyotp.TOTP(self.settings.sso_totp_secret).now()
            step = self.client.verify_two_factor(step.two_factor_token, code)
        if not step.access_token:
            raise IntegrationError("Login SSO di servizio non riuscito.")
        set_setting(
            self.db,
            TOKEN_SETTING_KEY,
            {"access_token": step.access_token, "expires_at": time.time() + max(step.expires_in, 300)},
        )
        return step.access_token
