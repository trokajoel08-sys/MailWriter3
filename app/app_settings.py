"""Impostazioni modificabili da pannello, salvate nella tabella app_settings."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import AppSetting

DEFAULTS: dict[str, Any] = {
    "acronis_default_clients": [],
    "proxmox_default_vms": [],
    "stock_thresholds": {"low": 1, "medium": 2},
}


def get_setting(db: Session, key: str) -> Any:
    row = db.get(AppSetting, key)
    if row is None or row.value is None:
        default = DEFAULTS.get(key)
        return default.copy() if isinstance(default, list | dict) else default
    return row.value


def set_setting(db: Session, key: str, value: Any) -> None:
    row = db.get(AppSetting, key)
    if row is None:
        db.add(AppSetting(key=key, value=value))
    else:
        row.value = value
    db.commit()


def parse_lines(raw: str) -> list[str]:
    """Una voce per riga (accetta anche virgole), senza duplicati e senza righe vuote."""
    seen: dict[str, None] = {}
    for chunk in raw.replace(",", "\n").splitlines():
        item = chunk.strip()
        if item:
            seen.setdefault(item, None)
    return list(seen)
