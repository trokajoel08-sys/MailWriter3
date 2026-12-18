"""Allegati su Nextcloud (WebDAV) con link pubblico in sola lettura valido un anno."""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import quote
from xml.etree import ElementTree

import httpx

from app.core.config import Settings, get_settings
from app.integrations import IntegrationError

logger = logging.getLogger("mailwriter.nextcloud")

SHARE_API = "/ocs/v2.php/apps/files_sharing/api/v1/shares"


@dataclass
class UploadFile:
    filename: str
    content: bytes


def safe_filename(name: str) -> str:
    base = name.replace("\\", "/").rsplit("/", 1)[-1]
    return re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._") or "allegato"


async def upload_and_share(
    files: list[UploadFile], settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None
) -> str:
    """Carica i file in una cartella nuova e restituisce il link pubblico."""
    settings = settings or get_settings()
    if not settings.nextcloud_configured:
        raise IntegrationError("Nextcloud non è configurato: impossibile inviare allegati.")
    base = settings.nextcloud_base_url.rstrip("/")
    dav_root = f"{base}/remote.php/dav/files/{quote(settings.nextcloud_username)}"
    folder = f"/{date.today():%Y/%m/%d}/upload_{uuid.uuid4().hex[:12]}"
    try:
        async with httpx.AsyncClient(
            auth=(settings.nextcloud_username, settings.nextcloud_password),
            timeout=120,
            verify=settings.nextcloud_verify_tls,
            transport=transport,
        ) as client:
            current = ""
            for part in folder.strip("/").split("/"):
                current += "/" + quote(part)
                response = await client.request("MKCOL", dav_root + current)
                if response.status_code not in (201, 405):  # 405: la cartella esiste già
                    raise IntegrationError(f"Nextcloud: impossibile creare la cartella ({response.status_code}).")
            for item in files:
                target = f"{dav_root}{quote(folder)}/{quote(safe_filename(item.filename))}"
                response = await client.put(target, content=item.content)
                if not response.is_success:
                    raise IntegrationError(
                        f'Nextcloud: caricamento di "{item.filename}" non riuscito ({response.status_code}).'
                    )
            response = await client.post(
                base + SHARE_API,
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
