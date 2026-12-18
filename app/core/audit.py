"""Registro attività su database (tabella app_logs)."""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppLog

logger = logging.getLogger("mailwriter")


def _jsonable(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


async def log_event(
    db: AsyncSession,
    channel: str,
    message: str,
    *,
    user=None,
    level: str = "INFO",
    commit: bool = True,
    **context: Any,
) -> None:
    """Scrive una voce di log. Un errore qui non deve mai far fallire la richiesta."""
    if user is not None:
        context.setdefault("user_id", user.id)
        context.setdefault("username", user.username)
    try:
        db.add(AppLog(channel=channel, level=level, message=message, context=_jsonable(context) or None))
        if commit:
            await db.commit()
    except Exception:
        await db.rollback()
        logger.exception("Impossibile scrivere il log [%s] %s", channel, message)
