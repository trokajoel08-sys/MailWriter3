"""Anagrafica clienti del gestionale Opiquad (GraphQL), con cache breve in memoria."""

from __future__ import annotations

import logging
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import TTLCache
from app.core.config import get_settings
from app.integrations import IntegrationError
from app.integrations.sso import service_token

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

_cache = TTLCache(ttl=get_settings().customers_cache_seconds)


class OpiquadClient:
    def __init__(self, db: AsyncSession, transport: httpx.AsyncBaseTransport | None = None):
        self.db = db
        self.url = get_settings().opiquad_api_url
        self._transport = transport

    async def _query(self, operation: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        token = await service_token(self.db)
        payload = [{"operationName": operation, "variables": variables, "query": query}]
        try:
            async with httpx.AsyncClient(timeout=20, transport=self._transport) as client:
                response = await client.post(self.url, json=payload, headers={"Authorization": f"Bearer {token}"})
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

    async def search_customers(self, term: str) -> list[dict[str, Any]]:
        key = ("search", term.lower())
        found = _cache.get(key)
        if found is None:
            data = await self._query(
                "CustomersQuery", CUSTOMERS_QUERY, {"page": 1, "ragione_sociale": term, "isOpiquad": True}
            )
            found = ((data.get("customers") or {}).get("data")) or []
            _cache.set(key, found)
        return found

    async def get_customer(self, customer_id: str) -> dict[str, Any] | None:
        key = ("customer", customer_id)
        found = _cache.get(key)
        if found is None:
            data = await self._query("CustomerQuery", CUSTOMER_QUERY, {"id": customer_id, "isOpiquad": True})
            found = data.get("customer") or {}
            _cache.set(key, found)
        return found or None

    async def customer_emails(self, customer_id: str) -> list[str]:
        customer = await self.get_customer(customer_id) or {}
        emails = [e.strip() for e in (customer.get("all_emails") or []) if e and e.strip()]
        return list(dict.fromkeys(emails))
