"""Proxmox VE: ricerca di VM per nome o tag su più cluster."""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

import httpx

from app.core.config import ProxmoxCluster
from app.integrations import IntegrationError

logger = logging.getLogger("mailwriter.proxmox")

DISK_KEY = re.compile(r"^(ide|sata|scsi|virtio)\d+$")
DISK_SIZE = re.compile(r"(?:^|,)size=([\d.]+[KMGTP]?)")


def split_tags(raw: str | None) -> list[str]:
    return [t for t in re.split(r"[;, ]+", raw or "") if t]


class ProxmoxClient:
    def __init__(
        self, cluster: ProxmoxCluster, verify_tls: bool = False, transport: httpx.AsyncBaseTransport | None = None
    ):
        if not cluster.configured:
            raise IntegrationError(f"Cluster {cluster.label} non configurato.")
        self.cluster = cluster
        self._client = httpx.AsyncClient(
            base_url=cluster.url.rstrip("/"),
            headers={"Authorization": f"PVEAPIToken={cluster.token_id}={cluster.token_secret}"},
            verify=verify_tls,
            timeout=20,
            transport=transport,
        )

    async def __aenter__(self) -> ProxmoxClient:
        return self

    async def __aexit__(self, *exc) -> None:
        await self._client.aclose()

    async def _get(self, path: str) -> Any:
        try:
            response = await self._client.get(path)
            response.raise_for_status()
            return response.json().get("data")
        except httpx.HTTPError as exc:
            logger.warning("Proxmox %s GET %s: %s", self.cluster.key, path, exc)
            raise IntegrationError(f"Cluster {self.cluster.label} non raggiungibile.") from exc

    async def vms(self) -> list[tuple[str, dict[str, Any]]]:
        nodes = [n["node"] for n in await self._get("/nodes") or []]
        lists = await asyncio.gather(*(self._get(f"/nodes/{node}/qemu") for node in nodes))
        return [(node, vm) for node, found in zip(nodes, lists, strict=True) for vm in found or []]

    async def all_tags(self) -> set[str]:
        return {tag for _, vm in await self.vms() for tag in split_tags(vm.get("tags"))}

    async def _details(self, node: str, vm: dict[str, Any]) -> dict[str, Any]:
        config = await self._get(f"/nodes/{node}/qemu/{vm['vmid']}/config") or {}
        disks = sorted(
            (
                {"name": key, "size": (DISK_SIZE.search(str(value)) or [None, "—"])[1]}
                for key, value in config.items()
                if DISK_KEY.match(key) and "media=cdrom" not in str(value)
            ),
            key=lambda d: d["name"],
        )
        memory = config.get("memory")
        return {
            "cluster": self.cluster.label,
            "node": node,
            "vmid": vm["vmid"],
            "name": vm.get("name", f"VM {vm['vmid']}"),
            "status": vm.get("status", "unknown"),
            "cores": config.get("cores", "—"),
            "memory": f"{int(memory) / 1024:.1f} GB" if memory else "—",
            "disks": disks,
            "tags": split_tags(config.get("tags") or vm.get("tags")),
            "description": config.get("description", ""),
        }

    async def search(
        self, *, names: list[str] | None = None, tags: list[str] | None = None, only_running: bool = True
    ) -> list[dict[str, Any]]:
        """VM il cui nome contiene uno dei nomi cercati, oppure con almeno uno dei tag."""
        wanted_names = [n.lower() for n in names or []]
        wanted_tags = {t.lower() for t in tags or []}
        matches = []
        for node, vm in await self.vms():
            if only_running and vm.get("status") != "running":
                continue
            name = (vm.get("name") or "").lower()
            vm_tags = {t.lower() for t in split_tags(vm.get("tags"))}
            if (wanted_names and any(n in name for n in wanted_names)) or (wanted_tags & vm_tags):
                matches.append((node, vm))
        return list(await asyncio.gather(*(self._details(node, vm) for node, vm in matches)))
