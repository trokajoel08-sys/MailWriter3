"""Regole del magazzino: prodotti, categorie, clienti, assegnazioni, garanzie."""

from __future__ import annotations

import calendar
import math
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import Select, and_, func, select
from sqlalchemy.orm import Session, aliased, selectinload

from app.audit import magazzino_log
from app.domain import DomainError
from app.models import (
    ASSIGNMENT_TYPES,
    AVAILABLE_STATUSES,
    BILLING_CYCLES,
    PRODUCT_STATUSES,
    Assignment,
    Attribute,
    Customer,
    MagazzinoLog,
    Product,
    ProductAttributeValue,
    ProductType,
    ProductWarranty,
    WarrantyType,
)

# --------------------------------------------------------------------------------------
# Utilità
# --------------------------------------------------------------------------------------


@dataclass
class Page:
    items: list[Any]
    total: int
    page: int
    size: int

    @property
    def pages(self) -> int:
        return max(1, math.ceil(self.total / self.size))


def paginate(db: Session, stmt: Select, page: int, size: int) -> Page:
    page = max(page, 1)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = list(db.scalars(stmt.limit(size).offset((page - 1) * size)).unique())
    return Page(items, total, page, size)


def parse_serials(raw: str) -> list[str]:
    """Seriali separati da a capo, spazi, virgole o punti e virgola (es. una colonna incollata da Excel)."""
    serials = list(dict.fromkeys(s for s in re.split(r"[\s,;]+", raw or "") if s))
    if not serials:
        raise DomainError("Inserisci almeno un numero seriale.")
    return serials


def parse_price(raw: Any) -> Decimal:
    try:
        price = Decimal(str(raw).replace(",", ".")).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError) as exc:
        raise DomainError("Prezzo non valido.") from exc
    if price < 0:
        raise DomainError("Il prezzo non può essere negativo.")
    return price


def parse_date(raw: Any, label: str, required: bool = True) -> date | None:
    if raw in (None, ""):
        if required:
            raise DomainError(f"{label}: data obbligatoria.")
        return None
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(str(raw))
    except ValueError as exc:
        raise DomainError(f"{label}: data non valida.") from exc


def add_months(start: date, months: int) -> date:
    month = start.month - 1 + months
    year = start.year + month // 12
    month = month % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def _sort(stmt: Select, columns: dict[str, Any], sort: str, default: str, desc: bool) -> Select:
    column = columns.get(sort, columns[default])
    return stmt.order_by(column.desc() if desc else column.asc())


# --------------------------------------------------------------------------------------
# Categorie e attributi
# --------------------------------------------------------------------------------------


def list_types(db: Session) -> list[ProductType]:
    return list(
        db.scalars(select(ProductType).options(selectinload(ProductType.attributes)).order_by(ProductType.name))
    )


def create_type(db: Session, name: str, user) -> ProductType:
    name = name.strip()
    if not name:
        raise DomainError("Il nome della categoria è obbligatorio.")
    if db.scalar(select(ProductType).where(ProductType.name == name)):
        raise DomainError("Esiste già una categoria con questo nome.", 409)
    ptype = ProductType(name=name)
    db.add(ptype)
    db.flush()
    magazzino_log(db, "product_type_create", "ProductType", ptype.id, {"name": name}, user=user)
    db.commit()
    return ptype


def rename_type(db: Session, type_id: int, name: str, user) -> None:
    ptype = db.get(ProductType, type_id) or _missing("Categoria")
    name = name.strip()
    if not name:
        raise DomainError("Il nome della categoria è obbligatorio.")
    clash = db.scalar(select(ProductType).where(ProductType.name == name, ProductType.id != type_id))
    if clash:
        raise DomainError("Esiste già una categoria con questo nome.", 409)
    magazzino_log(db, "product_type_update", "ProductType", type_id, {"old": ptype.name, "new": name}, user=user)
    ptype.name = name
    db.commit()


def delete_type(db: Session, type_id: int, user) -> None:
    ptype = db.get(ProductType, type_id) or _missing("Categoria")
    if db.scalar(select(func.count(Product.id)).where(Product.product_type_id == type_id)):
        raise DomainError("La categoria è usata da uno o più prodotti: non si può eliminare.", 409)
    magazzino_log(db, "product_type_delete", "ProductType", type_id, {"name": ptype.name}, user=user)
    db.delete(ptype)
    db.commit()


def add_attribute(db: Session, type_id: int, name: str, user) -> Attribute:
    db.get(ProductType, type_id) or _missing("Categoria")
    name = name.strip()
    if not name:
        raise DomainError("Il nome dell'attributo è obbligatorio.")
    exists = db.scalar(select(Attribute).where(Attribute.product_type_id == type_id, Attribute.attribute_name == name))
    if exists:
        raise DomainError("Questa categoria ha già un attributo con questo nome.", 409)
    attr = Attribute(product_type_id=type_id, attribute_name=name)
    db.add(attr)
    db.flush()
    magazzino_log(db, "attribute_create", "Attribute", attr.id, {"name": name, "product_type_id": type_id}, user=user)
    db.commit()
    return attr


def delete_attribute(db: Session, attribute_id: int, user) -> None:
    attr = db.get(Attribute, attribute_id) or _missing("Attributo")
    used = db.scalar(
        select(func.count(ProductAttributeValue.id)).where(ProductAttributeValue.attribute_id == attribute_id)
    )
    if used:
        raise DomainError(f"L'attributo è valorizzato su {used} prodotti: non si può eliminare.", 409)
    magazzino_log(
        db,
        "attribute_delete",
        "Attribute",
        attribute_id,
        {"name": attr.attribute_name, "product_type_id": attr.product_type_id},
        user=user,
    )
    db.delete(attr)
    db.commit()


def attribute_values(db: Session, attribute_id: int) -> list[str]:
    rows = db.scalars(
        select(ProductAttributeValue.value)
        .where(ProductAttributeValue.attribute_id == attribute_id, ProductAttributeValue.value != "")
        .distinct()
        .order_by(ProductAttributeValue.value)
    )
    return list(rows)


def _missing(what: str):
    raise DomainError(f"{what} non trovato.", 404)


# --------------------------------------------------------------------------------------
# Prodotti
# --------------------------------------------------------------------------------------

PRODUCT_SORT = {
    "id": Product.id,
    "serial_number": Product.serial_number,
    "type": ProductType.name,
    "status": Product.status,
    "updated_at": Product.updated_at,
}


def search_products(
    db: Session,
    *,
    serial: str = "",
    status: str = "",
    type_id: int | None = None,
    notes: str = "",
    hide_sold: bool = False,
    only_available: bool = False,
    attributes: dict[int, str] | None = None,
    sort: str = "updated_at",
    desc: bool = True,
    page: int = 1,
    size: int = 25,
) -> Page:
    stmt = (
        select(Product)
        .join(ProductType)
        .options(
            selectinload(Product.product_type),
            selectinload(Product.attribute_values).selectinload(ProductAttributeValue.attribute),
        )
    )
    if serial.strip():
        stmt = stmt.where(Product.serial_number.contains(serial.strip(), autoescape=True))
    if status:
        stmt = stmt.where(Product.status == status)
    elif hide_sold:
        stmt = stmt.where(Product.status != "venduto")
    if only_available:
        stmt = stmt.where(Product.status.in_(AVAILABLE_STATUSES))
    if type_id:
        stmt = stmt.where(Product.product_type_id == type_id)
    if notes.strip():
        stmt = stmt.where(Product.notes.contains(notes.strip(), autoescape=True))
    for attr_id, value in (attributes or {}).items():
        if value.strip():
            pav = aliased(ProductAttributeValue)
            stmt = stmt.join(pav, and_(pav.product_id == Product.id, pav.attribute_id == attr_id)).where(
                pav.value.contains(value.strip(), autoescape=True)
            )
    return paginate(db, _sort(stmt, PRODUCT_SORT, sort, "updated_at", desc), page, size)


def _set_attributes(db: Session, product: Product, values: dict[int, str]) -> None:
    valid = {a.id for a in db.scalars(select(Attribute).where(Attribute.product_type_id == product.product_type_id))}
    current = {v.attribute_id: v for v in product.attribute_values}
    for attr_id, raw in values.items():
        if attr_id not in valid:
            continue
        value = raw.strip()
        if attr_id in current:
            if value:
                current[attr_id].value = value
            else:
                product.attribute_values.remove(current[attr_id])
        elif value:
            product.attribute_values.append(ProductAttributeValue(attribute_id=attr_id, value=value))


def create_products(
    db: Session,
    *,
    serials_raw: str,
    type_id: int,
    status: str,
    notes: str,
    attributes: dict[int, str],
    user,
) -> list[Product]:
    if not db.get(ProductType, type_id):
        raise DomainError("Scegli una categoria valida.")
    if status not in PRODUCT_STATUSES or status in ("assegnato", "venduto"):
        raise DomainError("Un nuovo prodotto può essere disponibile, usato, in manutenzione o dismesso.")
    serials = parse_serials(serials_raw)
    existing = list(db.scalars(select(Product.serial_number).where(Product.serial_number.in_(serials))))
    if existing:
        raise DomainError(f"Seriali già presenti in magazzino: {', '.join(existing)}.", 409)
    created = []
    for serial in serials:
        product = Product(serial_number=serial, product_type_id=type_id, status=status, notes=notes.strip() or None)
        db.add(product)
        db.flush()
        _set_attributes(db, product, attributes)
        created.append(product)
    if len(created) == 1:
        magazzino_log(db, "product_create", "Product", created[0].id, {"serial_number": serials[0]}, user=user)
    else:
        magazzino_log(
            db,
            "product_create_bulk",
            "Product",
            None,
            {"created_count": len(created), "serial_numbers": serials},
            user=user,
        )
    db.commit()
    return created


def get_product(db: Session, product_id: int) -> Product:
    product = db.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.product_type).selectinload(ProductType.attributes),
            selectinload(Product.attribute_values),
            selectinload(Product.assignments).selectinload(Assignment.customer),
            selectinload(Product.warranties).selectinload(ProductWarranty.warranty_type),
        )
    )
    return product or _missing("Prodotto")


def update_product(db: Session, product_id: int, *, status: str, notes: str, attributes: dict[int, str], user) -> None:
    product = get_product(db, product_id)
    if status not in PRODUCT_STATUSES:
        raise DomainError("Stato non valido.")
    active = _active_assignment(product)
    if status != product.status and (active or status in ("assegnato", "venduto")):
        raise DomainError("Lo stato di assegnato/venduto si gestisce dalle assegnazioni.", 409)
    old = {"status": product.status, "notes": product.notes}
    product.status = status
    product.notes = notes.strip() or None
    _set_attributes(db, product, attributes)
    magazzino_log(
        db,
        "product_update",
        "Product",
        product.id,
        {"old": old, "new": {"status": status, "notes": product.notes}},
        user=user,
    )
    db.commit()


def bulk_set_status(db: Session, product_ids: list[int], status: str, user) -> int:
    if status not in ("disponibile", "usato", "in manutenzione", "dismesso"):
        raise DomainError("Con la modifica multipla puoi impostare disponibile, usato, in manutenzione o dismesso.")
    products = list(db.scalars(select(Product).where(Product.id.in_(product_ids))))
    blocked = [p.serial_number for p in products if p.status in ("assegnato", "venduto")]
    if blocked:
        raise DomainError(f"Prodotti assegnati o venduti, gestiscili dalle assegnazioni: {', '.join(blocked)}.", 409)
    for product in products:
        product.status = status
    magazzino_log(
        db,
        "product_bulk_status",
        "Product",
        None,
        {"status": status, "serial_numbers": [p.serial_number for p in products]},
        user=user,
    )
    db.commit()
    return len(products)


def delete_product(db: Session, product_id: int, user) -> None:
    product = get_product(db, product_id)
    if product.status != "dismesso":
        raise DomainError("Si possono eliminare solo i prodotti dismessi.", 409)
    magazzino_log(
        db,
        "product_delete",
        "Product",
        product.id,
        {"serial_number": product.serial_number, "type": product.product_type.name},
        user=user,
    )
    db.delete(product)
    db.commit()


def search_available(db: Session, term: str, limit: int = 15) -> list[Product]:
    stmt = (
        select(Product)
        .options(selectinload(Product.product_type))
        .where(Product.status.in_(AVAILABLE_STATUSES), Product.serial_number.contains(term.strip(), autoescape=True))
        .order_by(Product.serial_number)
        .limit(limit)
    )
    return list(db.scalars(stmt))


def _active_assignment(product: Product) -> Assignment | None:
    return next((a for a in product.assignments if a.status == "active"), None)


# --------------------------------------------------------------------------------------
# Clienti
# --------------------------------------------------------------------------------------


def list_customers(db: Session, q: str = "") -> list[Customer]:
    stmt = select(Customer).order_by(Customer.name)
    if q.strip():
        stmt = stmt.where(Customer.name.contains(q.strip(), autoescape=True))
    return list(db.scalars(stmt))


def save_customer(db: Session, customer_id: int | None, name: str, contact_info: str, user) -> Customer:
    name = name.strip()
    if not name:
        raise DomainError("Il nome del cliente è obbligatorio.")
    clash = db.scalar(select(Customer).where(Customer.name == name, Customer.id != (customer_id or 0)))
    if clash:
        raise DomainError("Esiste già un cliente con questo nome.", 409)
    if customer_id:
        customer = db.get(Customer, customer_id) or _missing("Cliente")
        old = {"name": customer.name, "contact_info": customer.contact_info}
        customer.name, customer.contact_info = name, contact_info.strip() or None
        magazzino_log(
            db,
            "customer_update",
            "Customer",
            customer.id,
            {"old": old, "new": {"name": name, "contact_info": customer.contact_info}},
            user=user,
        )
    else:
        customer = Customer(name=name, contact_info=contact_info.strip() or None)
        db.add(customer)
        db.flush()
        magazzino_log(db, "customer_create", "Customer", customer.id, {"name": name}, user=user)
    db.commit()
    return customer


def import_customer(db: Session, details: dict[str, Any], user) -> Customer:
    opiquad_id = str(details.get("id") or "")
    if not opiquad_id:
        raise DomainError("Cliente del gestionale non valido.")
    if db.scalar(select(Customer).where(Customer.opiquad_customer_id == opiquad_id)):
        raise DomainError("Questo cliente del gestionale è già stato importato.", 409)
    name = (details.get("ragione_sociale") or "").strip()
    if db.scalar(select(Customer).where(Customer.name == name)):
        raise DomainError(f'Esiste già un cliente chiamato "{name}": rinominalo o collegalo prima.', 409)
    parts = []
    if details.get("codice_cliente"):
        parts.append(f"Cod. Cliente: {details['codice_cliente']}")
    if details.get("all_emails"):
        parts.append("Email: " + ", ".join(e for e in details["all_emails"] if e))
    if details.get("all_phones"):
        parts.append("Tel: " + ", ".join(p for p in details["all_phones"] if p))
    customer = Customer(name=name, contact_info="\n".join(parts) or None, opiquad_customer_id=opiquad_id)
    db.add(customer)
    db.flush()
    magazzino_log(db, "customer_import", "Customer", customer.id, {"opiquad_id": opiquad_id, "name": name}, user=user)
    db.commit()
    return customer


def delete_customer(db: Session, customer_id: int, user) -> None:
    customer = db.get(Customer, customer_id) or _missing("Cliente")
    if db.scalar(select(func.count(Assignment.id)).where(Assignment.customer_id == customer_id)):
        raise DomainError("Il cliente ha assegnazioni registrate: non si può eliminare.", 409)
    magazzino_log(db, "customer_delete", "Customer", customer_id, {"name": customer.name}, user=user)
    db.delete(customer)
    db.commit()


# --------------------------------------------------------------------------------------
# Assegnazioni
# --------------------------------------------------------------------------------------

ASSIGNMENT_SORT = {
    "id": Assignment.id,
    "serial_number": Product.serial_number,
    "customer": Customer.name,
    "type": Assignment.assignment_type,
    "price": Assignment.price,
    "status": Assignment.status,
    "start_date": Assignment.start_date,
    "end_date": Assignment.end_date,
}


def search_assignments(
    db: Session,
    *,
    customer_id: int | None = None,
    serial: str = "",
    type_id: int | None = None,
    assignment_type: str = "",
    status: str = "",
    date_field: str = "start_date",
    date_from: date | None = None,
    date_to: date | None = None,
    sort: str = "start_date",
    desc: bool = True,
    page: int = 1,
    size: int = 25,
) -> Page:
    stmt = (
        select(Assignment)
        .join(Product)
        .join(Customer)
        .options(selectinload(Assignment.product).selectinload(Product.product_type), selectinload(Assignment.customer))
    )
    if customer_id:
        stmt = stmt.where(Assignment.customer_id == customer_id)
    if serial.strip():
        stmt = stmt.where(Product.serial_number.contains(serial.strip(), autoescape=True))
    if type_id:
        stmt = stmt.where(Product.product_type_id == type_id)
    if assignment_type:
        stmt = stmt.where(Assignment.assignment_type == assignment_type)
    if status:
        stmt = stmt.where(Assignment.status == status)
    column = Assignment.end_date if date_field == "end_date" else Assignment.start_date
    if date_from:
        stmt = stmt.where(column >= date_from)
    if date_to:
        stmt = stmt.where(column <= date_to)
    return paginate(db, _sort(stmt, ASSIGNMENT_SORT, sort, "start_date", desc), page, size)


def create_assignments(
    db: Session,
    *,
    serials_raw: str,
    customer_id: int,
    assignment_type: str,
    price: Any,
    billing_cycle: str,
    start: Any,
    end: Any,
    notes: str,
    warranty_type_id: int | None,
    user,
) -> list[Assignment]:
    """Assegna (noleggio) o vende uno o più prodotti, con garanzia opzionale."""
    if not db.get(Customer, customer_id):
        raise DomainError("Scegli un cliente.")
    if assignment_type not in ASSIGNMENT_TYPES:
        raise DomainError("Tipo di assegnazione non valido.")
    if billing_cycle not in BILLING_CYCLES:
        raise DomainError("Ciclo di fatturazione non valido.")
    amount = parse_price(price)
    start_date = parse_date(start, "Data inizio")
    end_date = parse_date(end, "Data fine", required=False)
    if end_date and end_date < start_date:
        raise DomainError("La data di fine non può precedere la data di inizio.")
    warranty = db.get(WarrantyType, warranty_type_id) if warranty_type_id else None
    if warranty_type_id and not warranty:
        raise DomainError("Tipo di garanzia non trovato.")

    serials = parse_serials(serials_raw)
    products = {p.serial_number: p for p in db.scalars(select(Product).where(Product.serial_number.in_(serials)))}
    missing = [s for s in serials if s not in products]
    if missing:
        raise DomainError(f"Seriali non trovati: {', '.join(missing)}.", 404)
    busy = [f"{p.serial_number} ({p.status})" for p in products.values() if not p.is_available]
    if busy:
        raise DomainError(f"Prodotti non disponibili: {', '.join(busy)}.", 409)

    is_sale = assignment_type == "vendita"
    created = []
    for serial in serials:
        product = products[serial]
        assignment = Assignment(
            product_id=product.id,
            customer_id=customer_id,
            assignment_type=assignment_type,
            price=amount,
            billing_cycle=billing_cycle,
            start_date=start_date,
            end_date=end_date,
            status="completed" if is_sale else "active",
            notes=notes.strip() or None,
        )
        db.add(assignment)
        product.status = "venduto" if is_sale else "assegnato"
        db.flush()
        created.append(assignment)
        magazzino_log(
            db,
            "assignment_create",
            "Assignment",
            assignment.id,
            {
                "serial_number": serial,
                "customer_id": customer_id,
                "assignment_type": assignment_type,
                "price": amount,
                "billing_cycle": billing_cycle,
                "start_date": start_date,
                "end_date": end_date,
            },
            user=user,
        )
        if warranty and warranty.duration_months:
            pw = ProductWarranty(
                product_id=product.id,
                warranty_type_id=warranty.id,
                start_date=start_date,
                end_date=add_months(start_date, warranty.duration_months),
                notes=f"Creata con l'assegnazione #{assignment.id}",
            )
            db.add(pw)
            db.flush()
            magazzino_log(
                db,
                "warranty_create",
                "ProductWarranty",
                pw.id,
                {"serial_number": serial, "warranty_type": warranty.name, "end_date": pw.end_date},
                user=user,
            )
    db.commit()
    return created


def _assignment(db: Session, assignment_id: int) -> Assignment:
    return db.get(Assignment, assignment_id) or _missing("Assegnazione")


def complete_rental(db: Session, assignment_id: int, user, end: date | None = None) -> None:
    a = _assignment(db, assignment_id)
    if a.status != "active" or a.assignment_type != "noleggio":
        raise DomainError("Si possono concludere solo noleggi attivi.", 409)
    a.status = "completed"
    a.end_date = end or date.today()
    a.product.status = "usato"
    magazzino_log(
        db,
        "assignment_complete_rental",
        "Assignment",
        a.id,
        {"serial_number": a.product.serial_number, "new_product_status": "usato"},
        user=user,
    )
    db.commit()


def redeem_rental(db: Session, assignment_id: int, price: Any, user) -> Assignment:
    a = _assignment(db, assignment_id)
    if a.status != "active" or a.assignment_type != "noleggio":
        raise DomainError("Si possono riscattare solo noleggi attivi.", 409)
    amount = parse_price(price)
    today = date.today()
    a.status = "redeemed"
    a.end_date = today
    a.notes = "\n".join(filter(None, [a.notes, f"Noleggio terminato per riscatto in data {today:%d/%m/%Y}"]))
    sale = Assignment(
        product_id=a.product_id,
        customer_id=a.customer_id,
        assignment_type="vendita",
        price=amount,
        billing_cycle="one_time",
        start_date=today,
        status="completed",
        notes=f"Acquisto per riscatto del noleggio #{a.id}",
    )
    db.add(sale)
    a.product.status = "venduto"
    db.flush()
    magazzino_log(
        db,
        "assignment_redeem_rental",
        "Assignment",
        a.id,
        {"serial_number": a.product.serial_number, "redemption_price": amount, "new_assignment_id": sale.id},
        user=user,
    )
    db.commit()
    return sale


def cancel_assignment(db: Session, assignment_id: int, user) -> None:
    a = _assignment(db, assignment_id)
    if a.status == "cancelled":
        raise DomainError("L'assegnazione è già annullata.", 409)
    product = a.product
    a.status = "cancelled"
    db.flush()
    still_active = db.scalar(
        select(func.count(Assignment.id)).where(Assignment.product_id == product.id, Assignment.status == "active")
    )
    if not still_active:
        history = db.scalar(
            select(func.count(Assignment.id)).where(
                Assignment.product_id == product.id, Assignment.status.in_(("completed", "redeemed"))
            )
        )
        product.status = "usato" if history else "disponibile"
    magazzino_log(
        db,
        "assignment_cancel",
        "Assignment",
        a.id,
        {"serial_number": product.serial_number, "new_product_status": product.status},
        user=user,
    )
    db.commit()


# --------------------------------------------------------------------------------------
# Tipi di garanzia e garanzie
# --------------------------------------------------------------------------------------


def save_warranty_type(
    db: Session, type_id: int | None, *, name: str, provider: str, months: int, description: str, user
) -> WarrantyType:
    name = name.strip()
    if not name:
        raise DomainError("Il nome è obbligatorio.")
    if months < 0:
        raise DomainError("La durata non può essere negativa.")
    clash = db.scalar(select(WarrantyType).where(WarrantyType.name == name, WarrantyType.id != (type_id or 0)))
    if clash:
        raise DomainError("Esiste già un tipo di garanzia con questo nome.", 409)
    wt = (db.get(WarrantyType, type_id) or _missing("Tipo di garanzia")) if type_id else WarrantyType()
    wt.name, wt.provider, wt.duration_months, wt.description = (
        name,
        provider.strip() or None,
        months,
        description.strip() or None,
    )
    if not type_id:
        db.add(wt)
    db.flush()
    magazzino_log(
        db,
        "warranty_type_update" if type_id else "warranty_type_create",
        "WarrantyType",
        wt.id,
        {"name": name, "duration_months": months},
        user=user,
    )
    db.commit()
    return wt


def delete_warranty_type(db: Session, type_id: int, user) -> None:
    wt = db.get(WarrantyType, type_id) or _missing("Tipo di garanzia")
    if db.scalar(select(func.count(ProductWarranty.id)).where(ProductWarranty.warranty_type_id == type_id)):
        raise DomainError("Il tipo è usato da garanzie esistenti: non si può eliminare.", 409)
    magazzino_log(db, "warranty_type_delete", "WarrantyType", type_id, {"name": wt.name}, user=user)
    db.delete(wt)
    db.commit()


WARRANTY_SORT = {
    "id": ProductWarranty.id,
    "serial_number": Product.serial_number,
    "type": WarrantyType.name,
    "start_date": ProductWarranty.start_date,
    "end_date": ProductWarranty.end_date,
}


def warranty_status_clause(status: str, today: date):
    soon = date.fromordinal(today.toordinal() + 30)
    return {
        "expired": ProductWarranty.end_date < today,
        "pending": ProductWarranty.start_date > today,
        "expiring": and_(
            ProductWarranty.start_date <= today, ProductWarranty.end_date >= today, ProductWarranty.end_date <= soon
        ),
        "active": and_(ProductWarranty.start_date <= today, ProductWarranty.end_date > soon),
    }.get(status)


def search_warranties(
    db: Session,
    *,
    serial: str = "",
    customer_id: int | None = None,
    warranty_type_id: int | None = None,
    status: str = "",
    date_field: str = "end_date",
    date_from: date | None = None,
    date_to: date | None = None,
    sort: str = "end_date",
    desc: bool = False,
    page: int = 1,
    size: int = 25,
    today: date | None = None,
) -> Page:
    today = today or date.today()
    stmt = (
        select(ProductWarranty)
        .join(Product)
        .join(WarrantyType)
        .options(
            selectinload(ProductWarranty.warranty_type),
            selectinload(ProductWarranty.product).selectinload(Product.assignments).selectinload(Assignment.customer),
        )
    )
    if serial.strip():
        stmt = stmt.where(Product.serial_number.contains(serial.strip(), autoescape=True))
    if customer_id:
        active = select(Assignment.product_id).where(
            Assignment.customer_id == customer_id, Assignment.status == "active"
        )
        stmt = stmt.where(ProductWarranty.product_id.in_(active))
    if warranty_type_id:
        stmt = stmt.where(ProductWarranty.warranty_type_id == warranty_type_id)
    clause = warranty_status_clause(status, today)
    if clause is not None:
        stmt = stmt.where(clause)
    column = ProductWarranty.start_date if date_field == "start_date" else ProductWarranty.end_date
    if date_from:
        stmt = stmt.where(column >= date_from)
    if date_to:
        stmt = stmt.where(column <= date_to)
    return paginate(db, _sort(stmt, WARRANTY_SORT, sort, "end_date", desc), page, size)


def save_warranty(
    db: Session, warranty_id: int | None, *, serial: str, warranty_type_id: int, start: Any, end: Any, notes: str, user
) -> ProductWarranty:
    product = db.scalar(select(Product).where(Product.serial_number == serial.strip()))
    if not product:
        raise DomainError("Seriale non trovato in magazzino.", 404)
    wt = db.get(WarrantyType, warranty_type_id) or _missing("Tipo di garanzia")
    start_date = parse_date(start, "Data inizio")
    end_date = parse_date(end, "Data fine", required=False) or add_months(start_date, wt.duration_months or 0)
    if end_date < start_date:
        raise DomainError("La data di fine non può precedere la data di inizio.")
    pw = (db.get(ProductWarranty, warranty_id) or _missing("Garanzia")) if warranty_id else ProductWarranty()
    pw.product_id, pw.warranty_type_id, pw.start_date, pw.end_date = product.id, wt.id, start_date, end_date
    pw.notes = notes.strip() or None
    if not warranty_id:
        db.add(pw)
    db.flush()
    magazzino_log(
        db,
        "warranty_update" if warranty_id else "warranty_create",
        "ProductWarranty",
        pw.id,
        {
            "serial_number": product.serial_number,
            "warranty_type": wt.name,
            "start_date": start_date,
            "end_date": end_date,
        },
        user=user,
    )
    db.commit()
    return pw


def delete_warranty(db: Session, warranty_id: int, user) -> None:
    pw = db.get(ProductWarranty, warranty_id) or _missing("Garanzia")
    magazzino_log(
        db,
        "warranty_delete",
        "ProductWarranty",
        pw.id,
        {"serial_number": pw.product.serial_number, "warranty_type": pw.warranty_type.name},
        user=user,
    )
    db.delete(pw)
    db.commit()


# --------------------------------------------------------------------------------------
# Registro
# --------------------------------------------------------------------------------------


def search_logs(
    db: Session,
    *,
    username: str = "",
    action: str = "",
    target_type: str = "",
    target_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = 1,
    size: int = 50,
) -> Page:
    stmt = select(MagazzinoLog)
    if username.strip():
        stmt = stmt.where(MagazzinoLog.username.contains(username.strip(), autoescape=True))
    if action.strip():
        stmt = stmt.where(MagazzinoLog.action.contains(action.strip(), autoescape=True))
    if target_type:
        stmt = stmt.where(MagazzinoLog.target_type == target_type)
    if target_id:
        stmt = stmt.where(MagazzinoLog.target_id == target_id)
    if date_from:
        stmt = stmt.where(func.date(MagazzinoLog.timestamp) >= date_from)
    if date_to:
        stmt = stmt.where(func.date(MagazzinoLog.timestamp) <= date_to)
    return paginate(db, stmt.order_by(MagazzinoLog.id.desc()), page, size)


def current_customer_name(product: Product) -> str | None:
    active = _active_assignment(product)
    if active:
        return active.customer.name
    return None
