"""Configurazione applicativa letta dalle variabili d'ambiente (stack Portainer o file .env)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ProxmoxCluster(BaseSettings):
    """Un cluster Proxmox interrogabile da ProxmoxFastCheck."""

    key: str
    label: str
    url: str = ""
    token_id: str = ""
    token_secret: str = ""

    @property
    def configured(self) -> bool:
        return bool(self.url and self.token_id and self.token_secret)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Applicazione ---
    app_name: str = "MailWriter3"
    secret_key: str = Field(default="change-me", description="Chiave per firmare i cookie di sessione")
    session_max_age: int = 60 * 60 * 12
    session_https_only: bool = False
    tz: str = "Europe/Rome"
    log_level: str = "INFO"

    # --- Database ---
    database_url: str | None = None
    db_host: str = "db"
    db_port: int = 3306
    db_name: str = "mailwriter"
    db_user: str = "mailwriter"
    db_password: str = ""

    # --- Primo avvio ---
    admin_username: str = "admin"
    admin_password: str = ""

    # --- Email ---
    smtp_host: str = ""
    smtp_port: int = 25
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_security: str = Field(default="none", description="none | starttls | ssl")
    smtp_timeout: int = 30
    mail_default_sender: str = "noreply@opiquad.it"
    mail_sender_name: str = "Opiquad SPA"
    mail_default_cc: str = "commerciale@opiquad.it"
    mail_bcc: str = "datic@promo.it"

    # --- Nextcloud (allegati condivisi via link) ---
    nextcloud_base_url: str = ""
    nextcloud_username: str = ""
    nextcloud_password: str = ""
    nextcloud_verify_tls: bool = True
    attachment_max_mb: int = 20

    # --- SSO / gestionale Opiquad ---
    sso_api_url: str = "https://sso.opiquad.it/api/graphql"
    sso_client: str = "leap"
    sso_user_email: str = ""
    sso_user_password: str = ""
    sso_totp_secret: str = ""
    sso_login_enabled: bool = True
    sso_template_user: str = "test"
    opiquad_api_url: str = "https://leap.opiquad.it/api/graphql"

    # --- Acronis ---
    acronis_client_id: str = ""
    acronis_client_secret: str = ""
    acronis_datacenter_url: str = ""
    acronis_root_tenant_id: str = ""

    # --- Proxmox ---
    proxmox_api_url_siziano: str = ""
    proxmox_api_token_id_siziano: str = ""
    proxmox_api_token_secret_siziano: str = ""
    proxmox_api_url_merate: str = ""
    proxmox_api_token_id_merate: str = ""
    proxmox_api_token_secret_merate: str = ""
    proxmox_verify_tls: bool = False

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_url(self) -> str:
        if self.database_url:
            return self.database_url
        from urllib.parse import quote_plus

        return (
            f"mysql+pymysql://{quote_plus(self.db_user)}:{quote_plus(self.db_password)}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )

    @property
    def proxmox_clusters(self) -> list[ProxmoxCluster]:
        return [
            ProxmoxCluster(
                key="milano",
                label="Milano (Siziano)",
                url=self.proxmox_api_url_siziano,
                token_id=self.proxmox_api_token_id_siziano,
                token_secret=self.proxmox_api_token_secret_siziano,
            ),
            ProxmoxCluster(
                key="merate",
                label="Merate",
                url=self.proxmox_api_url_merate,
                token_id=self.proxmox_api_token_id_merate,
                token_secret=self.proxmox_api_token_secret_merate,
            ),
        ]

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host)

    @property
    def nextcloud_configured(self) -> bool:
        return bool(self.nextcloud_base_url and self.nextcloud_username and self.nextcloud_password)

    @property
    def acronis_configured(self) -> bool:
        return bool(self.acronis_client_id and self.acronis_client_secret and self.acronis_datacenter_url)

    @property
    def sso_service_configured(self) -> bool:
        return bool(self.sso_user_email and self.sso_user_password and self.sso_totp_secret)


@lru_cache
def get_settings() -> Settings:
    return Settings()
