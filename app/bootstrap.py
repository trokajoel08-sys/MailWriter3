"""Operazioni idempotenti di primo avvio, eseguite dall'entrypoint dopo le migrazioni.

- crea l'utente amministratore se il database non ha utenti (ADMIN_USERNAME / ADMIN_PASSWORD);
- aggiunge al catalogo i servizi email predefiniti mancanti, senza toccare quelli esistenti.
"""

from __future__ import annotations

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.mail.catalog import sync_builtin_services
from app.models import User
from app.security import hash_password

logger = logging.getLogger("mailwriter.bootstrap")


def ensure_admin(db: Session) -> bool:
    settings = get_settings()
    if db.scalar(select(func.count()).select_from(User)):
        return False
    if not settings.admin_password:
        logger.warning("Nessun utente nel database e ADMIN_PASSWORD non impostata: impossibile creare l'admin.")
        return False
    db.add(
        User(
            username=settings.admin_username,
            password_hash=hash_password(settings.admin_password),
            role="admin",
            permissions=[],
            sso_user=False,
            is_active=True,
        )
    )
    db.commit()
    logger.info("Creato l'utente amministratore '%s'.", settings.admin_username)
    return True


def run() -> None:
    with SessionLocal() as db:
        ensure_admin(db)
        added = sync_builtin_services(db)
        if added:
            logger.info("Servizi email predefiniti aggiunti o completati: %s", added)


if __name__ == "__main__":
    logging.basicConfig(level=get_settings().log_level, format="%(levelname)s %(name)s: %(message)s")
    run()
