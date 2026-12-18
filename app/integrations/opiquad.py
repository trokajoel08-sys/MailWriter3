"""Client per l'API GraphQL del gestionale Opiquad (anagrafica clienti)."""

from __future__ import annotations

import logging
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.integrations import IntegrationError
from app.integrations.sso import ServiceTokenProvider

logger = logging.getLogger("mailwriter.opiquad")

CUSTOMERS_QUERY = """query CustomersQuery($page: Int, $ragione_sociale: String, $isOpiquad: Boolean!) {
  customers(page: $page, ragione_sociale: $ragione_sociale) {
    data { id ragione_sociale full_address codice_fiscale partita_iva codice_cliente @include(if: $isOpiquad) }
    meta { current_page total per_page }
  }
}"""

CUSTOMER_QUERY = """query CustomerQuery($id: ID!, $isOpiquad: Boolean!) {
  customer(id: $id) {
    id ragione_sociale codice_cliente @include(if: $isOpiquad) partita_iva codice_fiscale
    full_address email all_emails all_phones
  }
}"""


class OpiquadClient:
    def __init__(self, db: Session, transport: httpx.BaseTransport | None = None):
        self.tokens = ServiceTokenProvider(db)
        self.url = self.tokens.settings.opiquad_api_url
        self._transport = transport

    def _query(self, operation: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        token = self.tokens.get_token()
        payload = [{"operationName": operation, "variables": variables, "query": query}]
        try:
            with httpx.Client(timeout=20, transport=self._transport) as client:
                response = client.post(self.url, json=payload, headers={"Authorization": f"Bearer {token}"})
                response.raise_for_status()
                body = response.json()
        except httpx.HTTPError as exc:
            logger.warning("Gestionale Opiquad %s fallito: %s", operation, exc)
            raise IntegrationError("Il gestionale Opiquad non risponde.") from exc
        result = body[0] if isinstance(body, list) and body else body
        if result.get("errors"):
            logger.warning("Errori GraphQL %s: %s", operation, result["errors"])
            raise IntegrationError("Il gestionale ha restituito un errore sulla ricerca.")
        return result.get("data") or {}

    def search_customers(self, term: str, page: int = 1) -> list[dict[str, Any]]:
        data = self._query(
            "CustomersQuery", CUSTOMERS_QUERY, {"page": page, "ragione_sociale": term, "isOpiquad": True}
        )
        return ((data.get("customers") or {}).get("data")) or []

    def get_customer(self, customer_id: str) -> dict[str, Any] | None:
        data = self._query("CustomerQuery", CUSTOMER_QUERY, {"id": customer_id, "isOpiquad": True})
        return data.get("customer")

    def customer_emails(self, customer_id: str) -> list[str]:
        customer = self.get_customer(customer_id) or {}
        emails = [e.strip() for e in (customer.get("all_emails") or []) if e and e.strip()]
        return list(dict.fromkeys(emails))
