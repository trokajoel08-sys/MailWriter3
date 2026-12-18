"""Operazioni idempotenti di avvio, eseguite dopo le migrazioni.

- crea l'amministratore se il database non ha utenti (ADMIN_USERNAME / ADMIN_PASSWORD);
- carica i 18 servizi e le 6 comunicazioni predefiniti che mancano.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import db as database
from app.core.config import get_settings
from app.core.security import hash_password
from app.mail.seed import seed_services
from app.models import User

logger = logging.getLogger("mailwriter.bootstrap")


async def ensure_admin(db: AsyncSession) -> bool:
    settings = get_settings()
    if await db.scalar(select(func.count()).select_from(User)):
        return False
    if not settings.admin_password:
        logger.warning("Nessun utente nel database e ADMIN_PASSWORD non impostata: impossibile creare l'admin.")
        return False
    db.add(
        User(
            username=settings.admin_username,
            password_hash=await hash_password(settings.admin_password),
            role="admin",
            permissions=[],
            sso_user=False,
            is_active=True,
        )
    )
    await db.commit()
    logger.info("Creato l'utente amministratore '%s'.", settings.admin_username)
    return True


async def run() -> None:
    async with database.SessionLocal() as db:
        await ensure_admin(db)
        changed = await seed_services(db)
        if changed:
            logger.info("Servizi predefiniti caricati o completati: %s", changed)


async def main() -> None:
    """Uso da riga di comando: esegue l'avvio e chiude le connessioni (il driver SQLite usa un thread)."""
    try:
        await run()
    finally:
        await database.engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=get_settings().log_level, format="%(levelname)s %(name)s: %(message)s")
    asyncio.run(main())
