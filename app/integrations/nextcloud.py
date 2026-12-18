"""Caricamento allegati su Nextcloud (WebDAV) e creazione link pubblico in sola lettura."""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import quote
from xml.etree import ElementTree

import httpx

from app.config import Settings, get_settings
from app.integrations import IntegrationError

logger = logging.getLogger("mailwriter.nextcloud")

SHARE_API = "/ocs/v2.php/apps/files_sharing/api/v1/shares"


@dataclass
class UploadFile:
    filename: str
    content: bytes


def safe_filename(name: str) -> str:
    base = name.replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "allegato"


class NextcloudClient:
    def __init__(self, settings: Settings | None = None, transport: httpx.BaseTransport | None = None):
        self.settings = settings or get_settings()
        if not self.settings.nextcloud_configured:
            raise IntegrationError("Nextcloud non è configurato: impossibile inviare allegati.")
        self.base = self.settings.nextcloud_base_url.rstrip("/")
        self.dav_root = f"{self.base}/remote.php/dav/files/{quote(self.settings.nextcloud_username)}"
        self._client = httpx.Client(
            auth=(self.settings.nextcloud_username, self.settings.nextcloud_password),
            timeout=120,
            verify=self.settings.nextcloud_verify_tls,
            transport=transport,
        )

    def __enter__(self) -> NextcloudClient:
        return self

    def __exit__(self, *exc) -> None:
        self._client.close()

    def _mkcol(self, path: str) -> None:
        current = ""
        for part in path.strip("/").split("/"):
            current += "/" + quote(part)
            response = self._client.request("MKCOL", self.dav_root + current)
            if response.status_code not in (201, 405):  # 405 = cartella già esistente
                raise IntegrationError(f"Nextcloud: impossibile creare la cartella ({response.status_code}).")

    def upload_and_share(self, files: list[UploadFile]) -> str:
        """Carica i file in una cartella dedicata e restituisce il link pubblico (scade dopo un anno)."""
        folder = f"/{date.today():%Y/%m/%d}/upload_{uuid.uuid4().hex[:12]}"
        try:
            self._mkcol(folder)
            for item in files:
                target = f"{self.dav_root}{quote(folder)}/{quote(safe_filename(item.filename))}"
                response = self._client.put(target, content=item.content)
                if not response.is_success:
                    raise IntegrationError(
                        f'Nextcloud: caricamento di "{item.filename}" non riuscito ({response.status_code}).'
                    )
            response = self._client.post(
                self.base + SHARE_API,
                headers={"OCS-APIRequest": "true"},
                data={
                    "path": folder,
                    "shareType": 3,
                    "permissions": 1,
                    "expireDate": (date.today() + timedelta(days=365)).isoformat(),
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("Nextcloud non raggiungibile: %s", exc)
            raise IntegrationError("Nextcloud non raggiungibile: allegati non caricati.") from exc
        if not response.is_success:
            raise IntegrationError(f"Nextcloud: link di condivisione non creato ({response.status_code}).")
        try:
            url = ElementTree.fromstring(response.text).findtext("./data/url")
        except ElementTree.ParseError:
            url = None
        if not url:
            raise IntegrationError("Nextcloud: risposta inattesa alla creazione del link.")
        return url
