"""Modelli ORM.

I nomi di tabelle e colonne restano compatibili con il database di MailWriter2:
puntando MailWriter3 al vecchio database, le migrazioni Alembic aggiungono solo
le colonne/tabelle nuove senza perdere dati.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

# --------------------------------------------------------------------------------------
# Costanti di dominio
# --------------------------------------------------------------------------------------

PRODUCT_STATUSES = ["disponibile", "usato", "assegnato", "venduto", "in manutenzione", "dismesso"]
AVAILABLE_STATUSES = ("disponibile", "usato")
ASSIGNMENT_TYPES = ["noleggio", "vendita"]
BILLING_CYCLES = {"monthly": "Mensile", "one_time": "Una tantum"}
ASSIGNMENT_STATUSES = {
    "active": "Attiva",
    "completed": "Conclusa",
    "redeemed": "Riscattata",
    "cancelled": "Annullata",
}


# --------------------------------------------------------------------------------------
# Utenti, impostazioni, log
# --------------------------------------------------------------------------------------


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
        """Nome leggibile: «giulia.verdi@opiquad.it» diventa «Giulia Verdi»."""
        local = self.username.split("@", 1)[0]
        parts = [p for p in local.replace("_", ".").split(".") if p]
        return " ".join(p.capitalize() for p in parts) or self.username

    def has_permission(self, key: str) -> bool:
        return self.is_admin or key in (self.permissions or [])


class AppSetting(Base):
    """Impostazioni modificabili da pannello (sostituiscono i file JSON in storage/config)."""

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


class MagazzinoLog(Base):
    __tablename__ = "magazzino_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    username: Mapped[str | None] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    target_type: Mapped[str | None] = mapped_column(String(100))
    target_id: Mapped[int | None] = mapped_column(Integer)
    details: Mapped[dict | None] = mapped_column(JSON)


class Recipient(Base):
    __tablename__ = "recipients"

    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    send_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


# --------------------------------------------------------------------------------------
# MailWriter: servizi
# --------------------------------------------------------------------------------------


class MailService(Base):
    """Un servizio selezionabile nel compositore.

    kind = "standard": toggle multipli (attivazione/modifica/disdetta).
    kind = "exclusive": comunicazione singola (esclude i servizi standard).
    I campi del modulo e il template email vivono nel database, non più in file PHP.
    """

    __tablename__ = "services"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    disabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="standard", server_default="standard")
    heading: Mapped[str | None] = mapped_column(String(255))
    fields: Mapped[list[dict] | None] = mapped_column(JSON, default=list)
    body_template: Mapped[str | None] = mapped_column(Text)
    subject_template: Mapped[str | None] = mapped_column(String(500))
    intro: Mapped[str | None] = mapped_column(Text)
    intro_footer: Mapped[str | None] = mapped_column(Text)
    remove_commerciale_cc: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    builtin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    @property
    def is_exclusive(self) -> bool:
        return self.kind == "exclusive"

    @property
    def number(self) -> int:
        try:
            return int(self.id.split("-", 1)[1])
        except (IndexError, ValueError):
            return 0


# --------------------------------------------------------------------------------------
# Magazzino
# --------------------------------------------------------------------------------------


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opiquad_customer_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_info: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ProductType(Base):
    __tablename__ = "product_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    attributes: Mapped[list[Attribute]] = relationship(
        back_populates="product_type", order_by="Attribute.attribute_name", cascade="all, delete-orphan"
    )


class Attribute(Base):
    __tablename__ = "attributes"
    __table_args__ = (UniqueConstraint("product_type_id", "attribute_name", name="idx_type_attribute"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_type_id: Mapped[int] = mapped_column(ForeignKey("product_types.id", ondelete="CASCADE"), nullable=False)
    attribute_name: Mapped[str] = mapped_column(String(100), nullable=False)

    product_type: Mapped[ProductType] = relationship(back_populates="attributes")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    serial_number: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    product_type_id: Mapped[int] = mapped_column(ForeignKey("product_types.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="disponibile", index=True)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    product_type: Mapped[ProductType] = relationship()
    attribute_values: Mapped[list[ProductAttributeValue]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    assignments: Mapped[list[Assignment]] = relationship(
        back_populates="product", order_by="Assignment.start_date.desc()", cascade="all, delete-orphan"
    )
    warranties: Mapped[list[ProductWarranty]] = relationship(
        back_populates="product", order_by="ProductWarranty.end_date.desc()", cascade="all, delete-orphan"
    )

    @property
    def is_available(self) -> bool:
        return self.status in AVAILABLE_STATUSES


class ProductAttributeValue(Base):
    __tablename__ = "product_attribute_values"
    __table_args__ = (UniqueConstraint("product_id", "attribute_id", name="idx_product_attribute"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    attribute_id: Mapped[int] = mapped_column(ForeignKey("attributes.id", ondelete="CASCADE"), nullable=False)
    value: Mapped[str] = mapped_column(String(255), nullable=False)

    product: Mapped[Product] = relationship(back_populates="attribute_values")
    attribute: Mapped[Attribute] = relationship()


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False)
    assignment_type: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    product: Mapped[Product] = relationship(back_populates="assignments")
    customer: Mapped[Customer] = relationship()


class WarrantyType(Base):
    __tablename__ = "warranty_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    duration_months: Mapped[int] = mapped_column(Integer, default=0)
    provider: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ProductWarranty(Base):
    __tablename__ = "product_warranties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    warranty_type_id: Mapped[int] = mapped_column(ForeignKey("warranty_types.id", ondelete="RESTRICT"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    product: Mapped[Product] = relationship(back_populates="warranties")
    warranty_type: Mapped[WarrantyType] = relationship()

    def status_on(self, today: date) -> str:
        if today > self.end_date:
            return "expired"
        if today < self.start_date:
            return "pending"
        if (self.end_date - today).days <= 30:
            return "expiring"
        return "active"
