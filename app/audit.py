"""Log applicativi su database (app_logs) e registro magazzino (magazzino_logs)."""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.models import AppLog, MagazzinoLog

logger = logging.getLogger("mailwriter")


def _jsonable(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


def app_log(
    db: Session,
    channel: str,
    message: str,
    *,
    user=None,
    level: str = "INFO",
    commit: bool = True,
    **context: Any,
) -> None:
    """Scrive su app_logs. Non deve mai far fallire la richiesta che lo chiama."""
    if user is not None:
        context.setdefault("user_id", user.id)
        context.setdefault("username", user.username)
    try:
        db.add(AppLog(channel=channel, level=level, message=message, context=_jsonable(context) or None))
        if commit:
            db.commit()
    except Exception:  # pragma: no cover - il logging non blocca il flusso
        db.rollback()
        logger.exception("Impossibile scrivere il log [%s] %s", channel, message)


def magazzino_log(
    db: Session,
    action: str,
    target_type: str | None,
    target_id: int | None,
    details: dict[str, Any] | None = None,
    *,
    user=None,
) -> None:
    """Aggiunge una voce al registro magazzino nella transazione corrente (commit a carico del chiamante)."""
    db.add(
        MagazzinoLog(
            user_id=getattr(user, "id", None),
            username=getattr(user, "username", None) or "SYSTEM",
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=_jsonable(details or {}),
        )
    )
