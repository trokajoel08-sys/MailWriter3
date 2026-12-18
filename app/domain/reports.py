"""Statistiche per la dashboard ed export Excel del magazzino."""

from __future__ import annotations

import io
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.app_settings import get_setting
from app.domain.magazzino import add_months
from app.models import (
    AVAILABLE_STATUSES,
    PRODUCT_STATUSES,
    AppLog,
    Assignment,
    Product,
    ProductAttributeValue,
    ProductType,
    ProductWarranty,
    Recipient,
)

MONTHS_SHORT = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]


def month_label(key: str) -> str:
    year, month = key.split("-")
    return f"{MONTHS_SHORT[int(month) - 1]} {year[2:]}"


def stock_level(count: int, thresholds: dict) -> str:
    if count <= thresholds.get("low", 1):
        return "red"
    if count <= thresholds.get("medium", 2):
        return "orange"
    return "green"


def mail_stats(db: Session, today: date | None = None) -> dict:
    today = today or date.today()
    since = datetime.combine(today - timedelta(days=89), datetime.min.time())
    rows = list(db.scalars(select(AppLog).where(AppLog.channel == "stats", AppLog.timestamp >= since)))
    by_service: Counter[str] = Counter()
    by_action: Counter[str] = Counter()
    per_day: Counter[date] = Counter()
    for row in rows:
        ctx = row.context or {}
        by_action[ctx.get("action", "—")] += 1
        for name in ctx.get("services", []) or []:
            by_service[name] += 1
        per_day[row.timestamp.date()] += 1
    days = [today - timedelta(days=i) for i in range(29, -1, -1)]
    sent = list(db.scalars(select(AppLog).where(AppLog.channel == "mail", AppLog.timestamp >= since)))
    failures = sum(1 for r in sent if r.level == "ERROR")
    return {
        "generated_90d": len(rows),
        "sent_90d": len(sent) - failures,
        "failed_90d": failures,
        "top_services": by_service.most_common(8),
        "by_action": dict(by_action),
        "daily": [(d, per_day.get(d, 0)) for d in days],
        "recipients": db.scalar(select(func.count()).select_from(Recipient)) or 0,
        "top_recipients": list(
            db.execute(select(Recipient.email, Recipient.send_count).order_by(Recipient.send_count.desc()).limit(8))
        ),
    }


def magazzino_stats(db: Session, today: date | None = None) -> dict:
    today = today or date.today()
    in_30 = today + timedelta(days=30)
    thresholds = get_setting(db, "stock_thresholds")

    status_counts = dict(db.execute(select(Product.status, func.count(Product.id)).group_by(Product.status)).all())
    stock_by_type = [
        {"name": name, "count": count, "level": stock_level(count, thresholds)}
        for name, count in db.execute(
            select(ProductType.name, func.count(Product.id))
            .join(Product)
            .where(Product.status.in_(AVAILABLE_STATUSES))
            .group_by(ProductType.name)
            .order_by(func.count(Product.id).desc())
        )
    ]

    # Giacenza per modello: stessa categoria e stessi valori degli attributi
    available = db.scalars(
        select(Product)
        .where(Product.status.in_(AVAILABLE_STATUSES))
        .options(
            selectinload(Product.product_type),
            selectinload(Product.attribute_values).selectinload(ProductAttributeValue.attribute),
        )
    )
    models: Counter[tuple[str, str]] = Counter()
    for product in available:
        signature = ", ".join(
            f"{v.attribute.attribute_name}: {v.value}"
            for v in sorted(product.attribute_values, key=lambda v: v.attribute.attribute_name)
        )
        models[(product.product_type.name, signature or "senza attributi")] += 1
    stock_by_model = [
        {"type": t, "signature": s, "count": c, "level": stock_level(c, thresholds)}
        for (t, s), c in sorted(models.items(), key=lambda kv: (kv[0][0], -kv[1]))
    ]

    expiring_rentals = list(
        db.scalars(
            select(Assignment)
            .where(
                Assignment.assignment_type == "noleggio",
                Assignment.status == "active",
                Assignment.end_date.is_not(None),
                Assignment.end_date.between(today, in_30),
            )
            .options(selectinload(Assignment.product), selectinload(Assignment.customer))
            .order_by(Assignment.end_date)
        )
    )
    expiring_warranties = list(
        db.scalars(
            select(ProductWarranty)
            .where(ProductWarranty.end_date.between(today, in_30))
            .options(selectinload(ProductWarranty.product), selectinload(ProductWarranty.warranty_type))
            .order_by(ProductWarranty.end_date)
        )
    )
    recent = list(
        db.scalars(
            select(Assignment)
            .options(
                selectinload(Assignment.product).selectinload(Product.product_type), selectinload(Assignment.customer)
            )
            .order_by(Assignment.start_date.desc(), Assignment.id.desc())
            .limit(6)
        )
    )

    # Ricavi degli ultimi 12 mesi: noleggi (nuovi e in corso) e vendite
    first_month = add_months(today.replace(day=1), -11)
    months = [add_months(first_month, i).strftime("%Y-%m") for i in range(12)]
    income: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"new": Decimal(0), "ongoing": Decimal(0), "sales": Decimal(0)}
    )
    for a in db.scalars(select(Assignment).where(Assignment.status != "cancelled")):
        if a.assignment_type == "vendita":
            key = a.start_date.strftime("%Y-%m")
            if key in months:
                income[key]["sales"] += a.price
            continue
        for key in months:
            month_start = date.fromisoformat(key + "-01")
            month_end = add_months(month_start, 1) - timedelta(days=1)
            if a.start_date <= month_end and (a.end_date is None or a.end_date >= month_start):
                bucket = "new" if a.start_date.strftime("%Y-%m") == key else "ongoing"
                income[key][bucket] += a.price
    monthly = [{"key": k, "label": month_label(k), **income[k]} for k in months]
    peak = max((m["new"] + m["ongoing"] + m["sales"] for m in monthly), default=Decimal(0))

    return {
        "status_counts": [(s, status_counts.get(s, 0)) for s in PRODUCT_STATUSES],
        "total_products": sum(status_counts.values()),
        "stock_by_type": stock_by_type,
        "stock_by_model": stock_by_model,
        "expiring_rentals": expiring_rentals,
        "expiring_warranties": expiring_warranties,
        "recent": recent,
        "monthly": monthly,
        "monthly_peak": peak,
        "thresholds": thresholds,
    }


def _autosize(ws) -> None:
    for idx, column in enumerate(ws.columns, start=1):
        width = max((len(str(c.value)) for c in column if c.value is not None), default=8)
        ws.column_dimensions[get_column_letter(idx)].width = min(max(width + 2, 10), 60)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "A2"


def _latest_customer(product: Product) -> str:
    return product.assignments[0].customer.name if product.assignments else ""


def export_workbook(db: Session) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    used_titles: set[str] = set()
    types = db.scalars(select(ProductType).options(selectinload(ProductType.attributes)).order_by(ProductType.name))
    for ptype in types:
        products = list(
            db.scalars(
                select(Product)
                .where(Product.product_type_id == ptype.id)
                .options(
                    selectinload(Product.attribute_values),
                    selectinload(Product.assignments).selectinload(Assignment.customer),
                )
                .order_by(Product.serial_number)
            )
        )
        if not products:
            continue
        title = "".join(ch for ch in ptype.name if ch not in "[]:*?/\\")[:31] or "Categoria"
        base, n = title, 1
        while title in used_titles:
            title = f"{base[:28]}_{n}"
            n += 1
        used_titles.add(title)
        ws = wb.create_sheet(title)
        attrs = ptype.attributes
        ws.append(
            [
                "ID",
                "Seriale",
                "Stato",
                "Note",
                "Creato il",
                "Ultima modifica",
                "Ultimo cliente",
                *[a.attribute_name for a in attrs],
            ]
        )
        for p in products:
            values = {v.attribute_id: v.value for v in p.attribute_values}
            ws.append(
                [
                    p.id,
                    p.serial_number,
                    p.status,
                    p.notes or "",
                    p.created_at,
                    p.updated_at,
                    _latest_customer(p),
                    *[values.get(a.id, "") for a in attrs],
                ]
            )
        _autosize(ws)

    ws = wb.create_sheet("Assegnazioni")
    ws.append(["ID", "Seriale", "Categoria", "Cliente", "Tipo", "Prezzo", "Ciclo", "Inizio", "Fine", "Stato", "Note"])
    for a in db.scalars(
        select(Assignment)
        .options(selectinload(Assignment.product).selectinload(Product.product_type), selectinload(Assignment.customer))
        .order_by(Assignment.start_date.desc())
    ):
        ws.append(
            [
                a.id,
                a.product.serial_number,
                a.product.product_type.name,
                a.customer.name,
                a.assignment_type,
                float(a.price),
                a.billing_cycle,
                a.start_date,
                a.end_date,
                a.status,
                a.notes or "",
            ]
        )
    _autosize(ws)

    ws = wb.create_sheet("Garanzie")
    ws.append(["ID", "Seriale", "Categoria", "Tipo garanzia", "Inizio", "Fine", "Note"])
    for w in db.scalars(
        select(ProductWarranty)
        .options(
            selectinload(ProductWarranty.product).selectinload(Product.product_type),
            selectinload(ProductWarranty.warranty_type),
        )
        .order_by(ProductWarranty.id)
    ):
        ws.append(
            [
                w.id,
                w.product.serial_number,
                w.product.product_type.name,
                w.warranty_type.name,
                w.start_date,
                w.end_date,
                w.notes or "",
            ]
        )
    _autosize(ws)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
