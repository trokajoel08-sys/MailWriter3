"""Impostazioni modificabili dal pannello, nella tabella app_settings."""

from __future__ import annotations

import copy
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppSetting

DEFAULTS: dict[str, Any] = {
    "acronis_default_clients": [],
    "proxmox_default_vms": [],
}


async def get_setting(db: AsyncSession, key: str) -> Any:
    row = await db.get(AppSetting, key)
    if row is None or row.value is None:
        return copy.deepcopy(DEFAULTS.get(key))
    return row.value


async def set_setting(db: AsyncSession, key: str, value: Any) -> None:
    row = await db.get(AppSetting, key)
    if row is None:
        db.add(AppSetting(key=key, value=value))
    else:
        row.value = value
    await db.commit()


def parse_lines(raw: str) -> list[str]:
    """Una voce per riga (accetta anche virgole), senza duplicati e senza righe vuote."""
    seen: dict[str, None] = {}
    for chunk in raw.replace(",", "\n").splitlines():
        item = chunk.strip()
        if item:
            seen.setdefault(item, None)
    return list(seen)
