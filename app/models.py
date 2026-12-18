"""Modelli ORM.

Tabelle e colonne restano compatibili con il database di MailWriter2: puntando MailWriter3
al vecchio database, le migrazioni aggiungono solo ciò che manca senza perdere dati.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="user")
    permissions: Mapped[list[str] | None] = mapped_column(JSON, default=list)
    sso_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def display_name(self) -> str:
        """«giulia.verdi@opiquad.it» diventa «Giulia Verdi»."""
        local = self.username.split("@", 1)[0]
        parts = [p for p in local.replace("_", ".").split(".") if p]
        return " ".join(p.capitalize() for p in parts) or self.username

    @property
    def initials(self) -> str:
        words = self.display_name.split()
        return "".join(w[0] for w in words[:2]).upper() or "?"

    def has_permission(self, key: str) -> bool:
        return self.is_admin or key in (self.permissions or [])


class AppSetting(Base):
    """Impostazioni modificabili dal pannello Configurazione."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class AppLog(Base):
    __tablename__ = "app_logs"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    channel: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(50), nullable=False, default="INFO", index=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[dict | None] = mapped_column(JSON)


class Recipient(Base):
    """Storico dei destinatari, per i suggerimenti nel campo Destinatario."""

    __tablename__ = "recipients"

    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    send_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class Service(Base):
    """Un servizio (kind=standard) o una comunicazione dedicata (kind=exclusive).

    `definition` contiene campi e blocchi dell'email (vedi app.mail.schema); `version`
    cresce a ogni salvataggio e fa da chiave per la cache dei template compilati.
    """

    __tablename__ = "services"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="standard", server_default="standard")
    definition: Mapped[dict | None] = mapped_column(JSON)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    builtin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    @property
    def is_exclusive(self) -> bool:
        return self.kind == "exclusive"

    @property
    def short_name(self) -> str:
        """«XDR – Extended Detection & Response» diventa «XDR»."""
        return self.name.split(" – ", 1)[0].strip() or self.name
