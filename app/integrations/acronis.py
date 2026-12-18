"""Acronis Cyber Cloud: utilizzo dei workload protetti per tenant."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.integrations import IntegrationError

logger = logging.getLogger("mailwriter.acronis")

WORKLOAD_TYPES = {
    "vms": "Macchine virtuali",
    "servers": "Server",
    "workstations": "Workstation",
    "mobiles": "Dispositivi mobili",
}


class AcronisClient:
    def __init__(self, settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None):
        self.settings = settings or get_settings()
        if not self.settings.acronis_configured:
            raise IntegrationError("Acronis non è configurato (ACRONIS_CLIENT_ID, ACRONIS_CLIENT_SECRET, URL).")
        self.api = self.settings.acronis_datacenter_url.rstrip("/") + "/api/2"
        self._client = httpx.AsyncClient(timeout=30, transport=transport)

    async def __aenter__(self) -> AcronisClient:
        await self.authenticate()
        return self

    async def __aexit__(self, *exc) -> None:
        await self._client.aclose()

    async def authenticate(self) -> None:
        try:
            response = await self._client.post(
                f"{self.api}/idp/token",
                data={"grant_type": "client_credentials"},
                auth=(self.settings.acronis_client_id, self.settings.acronis_client_secret),
            )
        except httpx.HTTPError as exc:
            raise IntegrationError("Acronis non raggiungibile.") from exc
        token = response.json().get("access_token") if response.is_success else None
        if not token:
            raise IntegrationError("Autenticazione Acronis non riuscita: controlla le credenziali API.")
        self._client.headers["Authorization"] = f"Bearer {token}"

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            response = await self._client.get(f"{self.api}{path}", params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            logger.warning("Acronis GET %s fallita: %s", path, exc)
            raise IntegrationError("Errore nella risposta di Acronis.") from exc

    async def find_tenant(self, name: str) -> dict[str, Any] | None:
        data = await self._get("/search", {"tenant": self.settings.acronis_root_tenant_id, "text": name})
        return next((item for item in data.get("items", []) if item.get("obj_type") == "tenant"), None)

    async def _usage(self, tenant_id: str, **params: str) -> dict[str, Any] | None:
        data = await self._get("/tenants/usages", {"tenants": tenant_id, **params})
        items = data.get("items") or []
        usages = items[0].get("usages") if items else None
        return usages[0] if usages else None

    async def report(self, name: str) -> dict[str, Any] | None:
        tenant = await self.find_tenant(name)
        if not tenant:
            return None
        total, *usages = await asyncio.gather(
            self._usage(tenant["id"], usage_names="total_protected_workloads"),
            *(self._usage(tenant["id"], editions="pck_per_workload", usage_names=key) for key in WORKLOAD_TYPES),
        )
        rows = []
        for (key, label), usage in zip(WORKLOAD_TYPES.items(), usages, strict=True):
            offering = (usage or {}).get("offering_item") or {}
            active = bool(usage) and offering.get("status") == 1
            rows.append(
                {
                    "key": key,
                    "label": label,
                    "used": (usage.get("absolute_value") or 0) if active else 0,
                    "quota": (offering.get("quota") or {}).get("value") if active else 0,
                }
            )
        return {
            "tenant": tenant.get("name", name),
            "total": (total or {}).get("absolute_value") or 0,
            "workloads": rows,
        }
