"""Proxmox VE: ricerca VM per nome o tag su più cluster."""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from app.config import ProxmoxCluster
from app.integrations import IntegrationError

logger = logging.getLogger("mailwriter.proxmox")

DISK_KEY = re.compile(r"^(ide|sata|scsi|virtio)\d+$")
DISK_SIZE = re.compile(r"(?:^|,)size=([\d.]+[KMGTP]?)")


def split_tags(raw: str | None) -> list[str]:
    return [t for t in re.split(r"[;, ]+", raw or "") if t]


class ProxmoxClient:
    def __init__(self, cluster: ProxmoxCluster, verify_tls: bool = False, transport: httpx.BaseTransport | None = None):
        if not cluster.configured:
            raise IntegrationError(f"Cluster {cluster.label} non configurato.")
        self.cluster = cluster
        self._client = httpx.Client(
            base_url=cluster.url.rstrip("/"),
            headers={"Authorization": f"PVEAPIToken={cluster.token_id}={cluster.token_secret}"},
            verify=verify_tls,
            timeout=20,
            transport=transport,
        )

    def __enter__(self) -> ProxmoxClient:
        return self

    def __exit__(self, *exc) -> None:
        self._client.close()

    def _get(self, path: str) -> Any:
        try:
            response = self._client.get(path)
            response.raise_for_status()
            return response.json().get("data")
        except httpx.HTTPError as exc:
            logger.warning("Proxmox %s GET %s: %s", self.cluster.key, path, exc)
            raise IntegrationError(f"Cluster {self.cluster.label} non raggiungibile.") from exc

    def nodes(self) -> list[str]:
        return [n["node"] for n in self._get("/nodes") or []]

    def _vms(self) -> list[tuple[str, dict[str, Any]]]:
        return [(node, vm) for node in self.nodes() for vm in self._get(f"/nodes/{node}/qemu") or []]

    def all_tags(self) -> set[str]:
        return {tag for _, vm in self._vms() for tag in split_tags(vm.get("tags"))}

    def search(
        self, *, name: str | None = None, tags: list[str] | None = None, only_running: bool = True
    ) -> list[dict]:
        wanted_tags = {t.lower() for t in tags or []}
        results = []
        for node, vm in self._vms():
            if name is not None:
                match = name.lower() in (vm.get("name") or "").lower()
            else:
                match = bool(wanted_tags & {t.lower() for t in split_tags(vm.get("tags"))})
            status = vm.get("status", "unknown")
            if not match or (only_running and status != "running"):
                continue
            config = self._get(f"/nodes/{node}/qemu/{vm['vmid']}/config") or {}
            disks = sorted(
                (
                    {"name": key, "size": (DISK_SIZE.search(str(value)) or [None, "—"])[1]}
                    for key, value in config.items()
                    if DISK_KEY.match(key) and "media=cdrom" not in str(value)
                ),
                key=lambda d: d["name"],
            )
            memory = config.get("memory")
            results.append(
                {
                    "cluster": self.cluster.label,
                    "node": node,
                    "vmid": vm["vmid"],
                    "name": vm.get("name", f"VM {vm['vmid']}"),
                    "status": status,
                    "cores": config.get("cores", "—"),
                    "memory": f"{int(memory) / 1024:.1f} GB" if memory else "—",
                    "disks": disks,
                    "tags": split_tags(config.get("tags") or vm.get("tags")),
                    "description": config.get("description", ""),
                }
            )
        return results
