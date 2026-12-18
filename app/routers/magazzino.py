"""Pagine del magazzino (HTML con form, nessun framework JS)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import app_log
from app.db import get_db
from app.domain import DomainError
from app.domain import magazzino as m
from app.domain.reports import export_workbook
from app.integrations import IntegrationError
from app.integrations.opiquad import OpiquadClient
from app.models import ASSIGNMENT_TYPES, PRODUCT_STATUSES, Customer, ProductType, WarrantyType
from app.web import csrf_protect, flash, redirect, render, require

router = APIRouter(prefix="/magazzino", dependencies=[Depends(csrf_protect)])

P_PRODUCTS = require("magazzino.manage_products")
P_ASSIGN = require("magazzino.manage_assignments")
P_CUSTOMERS = require("magazzino.manage_customers")
P_CATEGORIES = require("magazzino.manage_categories")
P_WARRANTIES = require("magazzino.manage_warranties")
P_WTYPES = require("magazzino.manage_warranty_types")
P_LOGS = require("magazzino.view_logs")


def _attempt(request: Request, action: Callable[[], Any], success: str | Callable[[Any], str]) -> bool:
    try:
        result = action()
    except DomainError as exc:
        flash(request, exc.message, "danger")
        return False
    flash(request, success(result) if callable(success) else success)
    return True


def _assigned_message(count: int, assignment_type: str) -> str:
    verb = "vendut" if assignment_type == "vendita" else "assegnat"
    return f"1 prodotto {verb}o." if count == 1 else f"{count} prodotti {verb}i."


def _int(value: str | None) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except ValueError:
        return None


def _date(value: str | None) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


async def _attribute_form(request: Request) -> dict[int, str]:
    form = await request.form()
    return {int(k[5:-1]): str(v) for k, v in form.multi_items() if k.startswith("attr[") and k[5:-1].isdigit()}


def _lookups(db: Session) -> dict[str, Any]:
    return {
        "types": m.list_types(db),
        "customers": list(db.scalars(select(Customer).order_by(Customer.name))),
        "warranty_types": list(db.scalars(select(WarrantyType).order_by(WarrantyType.name))),
        "statuses": PRODUCT_STATUSES,
        "assignment_types": ASSIGNMENT_TYPES,
    }


@router.get("")
def home():
    return redirect("/magazzino/prodotti")


# --------------------------------------------------------------------------------------
# Prodotti
# --------------------------------------------------------------------------------------


@router.get("/prodotti")
def products(request: Request, user=Depends(P_PRODUCTS), db: Session = Depends(get_db)):
    q = request.query_params
    type_id = _int(q.get("type_id"))
    attr_filters = {int(k[5:-1]): v for k, v in q.items() if k.startswith("attr[") and k[5:-1].isdigit() and v}
    result = m.search_products(
        db,
        serial=q.get("serial", ""),
        status=q.get("status", ""),
        type_id=type_id,
        notes=q.get("notes", ""),
        hide_sold=q.get("hide_sold", "1" if not q else "") == "1",
        only_available=q.get("available") == "1",
        attributes=attr_filters if type_id else {},
        sort=q.get("sort", "updated_at"),
        desc=q.get("dir", "desc") == "desc",
        page=_int(q.get("page")) or 1,
        size=min(_int(q.get("size")) or 25, 200),
    )
    lookups = _lookups(db)
    selected_type = next((t for t in lookups["types"] if t.id == type_id), None)
    return render(
        request,
        "magazzino/products.html",
        {
            "result": result,
            "q": q,
            "selected_type": selected_type,
            "attr_filters": attr_filters,
            "hide_sold": q.get("hide_sold", "1" if not q else "") == "1",
            **lookups,
        },
    )


@router.get("/prodotti/nuovo")
def product_new(request: Request, type_id: int | None = None, user=Depends(P_PRODUCTS), db: Session = Depends(get_db)):
    lookups = _lookups(db)
    selected = next((t for t in lookups["types"] if t.id == type_id), None)
    suggestions = {a.id: m.attribute_values(db, a.id) for a in (selected.attributes if selected else [])}
    return render(
        request, "magazzino/product_new.html", {"selected_type": selected, "suggestions": suggestions, **lookups}
    )


@router.post("/prodotti/nuovo")
async def product_create(
    request: Request,
    product_type_id: int = Form(...),
    serials: str = Form(...),
    status: str = Form("disponibile"),
    notes: str = Form(""),
    user=Depends(P_PRODUCTS),
    db: Session = Depends(get_db),
):
    attrs = await _attribute_form(request)
    ok = _attempt(
        request,
        lambda: m.create_products(
            db, serials_raw=serials, type_id=product_type_id, status=status, notes=notes, attributes=attrs, user=user
        ),
        lambda created: f"{len(created)} prodott{'o aggiunto' if len(created) == 1 else 'i aggiunti'} al magazzino.",
    )
    if ok:
        return redirect(f"/magazzino/prodotti?type_id={product_type_id}&hide_sold=1")
    return redirect(f"/magazzino/prodotti/nuovo?type_id={product_type_id}")


@router.get("/prodotti/{product_id}")
def product_detail(request: Request, product_id: int, user=Depends(P_PRODUCTS), db: Session = Depends(get_db)):
    try:
        product = m.get_product(db, product_id)
    except DomainError as exc:
        raise HTTPException(exc.status_code, exc.message) from exc
    values = {v.attribute_id: v.value for v in product.attribute_values}
    suggestions = {a.id: m.attribute_values(db, a.id) for a in product.product_type.attributes}
    return render(
        request,
        "magazzino/product_detail.html",
        {
            "product": product,
            "values": values,
            "suggestions": suggestions,
            "today": date.today(),
            **_lookups(db),
        },
    )


@router.post("/prodotti/{product_id}")
async def product_update(
    request: Request,
    product_id: int,
    status: str = Form(...),
    notes: str = Form(""),
    user=Depends(P_PRODUCTS),
    db: Session = Depends(get_db),
):
    attrs = await _attribute_form(request)
    _attempt(
        request,
        lambda: m.update_product(db, product_id, status=status, notes=notes, attributes=attrs, user=user),
        "Prodotto aggiornato.",
    )
    return redirect(f"/magazzino/prodotti/{product_id}")


@router.post("/prodotti/{product_id}/elimina")
def product_delete(request: Request, product_id: int, user=Depends(P_PRODUCTS), db: Session = Depends(get_db)):
    if _attempt(request, lambda: m.delete_product(db, product_id, user), "Prodotto eliminato definitivamente."):
        return redirect("/magazzino/prodotti")
    return redirect(f"/magazzino/prodotti/{product_id}")


@router.post("/prodotti-stato")
async def products_bulk_status(request: Request, user=Depends(P_PRODUCTS), db: Session = Depends(get_db)):
    form = await request.form()
    ids = [int(v) for v in form.getlist("ids") if str(v).isdigit()]
    status = str(form.get("status", ""))
    if not ids:
        flash(request, "Seleziona almeno un prodotto.", "warning")
    else:
        _attempt(
            request,
            lambda: m.bulk_set_status(db, ids, status, user),
            lambda n: f'Stato "{status}" impostato su {n} prodotti.',
        )
    return redirect(str(form.get("back") or "/magazzino/prodotti"))


# --------------------------------------------------------------------------------------
# Categorie e attributi
# --------------------------------------------------------------------------------------


@router.get("/categorie")
def categories(request: Request, user=Depends(P_CATEGORIES), db: Session = Depends(get_db)):
    return render(request, "magazzino/categories.html", {"types": m.list_types(db)})


@router.post("/categorie")
def category_create(request: Request, name: str = Form(...), user=Depends(P_CATEGORIES), db: Session = Depends(get_db)):
    _attempt(request, lambda: m.create_type(db, name, user), f'Categoria "{name.strip()}" creata.')
    return redirect("/magazzino/categorie")


@router.post("/categorie/{type_id}/rinomina")
def category_rename(
    request: Request, type_id: int, name: str = Form(...), user=Depends(P_CATEGORIES), db: Session = Depends(get_db)
):
    _attempt(request, lambda: m.rename_type(db, type_id, name, user), "Categoria rinominata.")
    return redirect(f"/magazzino/categorie#tipo-{type_id}")


@router.post("/categorie/{type_id}/elimina")
def category_delete(request: Request, type_id: int, user=Depends(P_CATEGORIES), db: Session = Depends(get_db)):
    _attempt(request, lambda: m.delete_type(db, type_id, user), "Categoria eliminata.")
    return redirect("/magazzino/categorie")


@router.post("/categorie/{type_id}/attributi")
def attribute_create(
    request: Request, type_id: int, name: str = Form(...), user=Depends(P_CATEGORIES), db: Session = Depends(get_db)
):
    _attempt(request, lambda: m.add_attribute(db, type_id, name, user), f'Attributo "{name.strip()}" aggiunto.')
    return redirect(f"/magazzino/categorie#tipo-{type_id}")


@router.post("/attributi/{attribute_id}/elimina")
def attribute_delete(
    request: Request,
    attribute_id: int,
    type_id: int = Form(0),
    user=Depends(P_CATEGORIES),
    db: Session = Depends(get_db),
):
    _attempt(request, lambda: m.delete_attribute(db, attribute_id, user), "Attributo eliminato.")
    return redirect(f"/magazzino/categorie#tipo-{type_id}")


# --------------------------------------------------------------------------------------
# Clienti
# --------------------------------------------------------------------------------------


@router.get("/clienti")
def customers(request: Request, q: str = "", user=Depends(P_CUSTOMERS), db: Session = Depends(get_db)):
    from app.config import get_settings

    return render(
        request,
        "magazzino/customers.html",
        {
            "customers": m.list_customers(db, q),
            "q": q,
            "opiquad_enabled": get_settings().sso_service_configured,
        },
    )


@router.post("/clienti")
def customer_save(
    request: Request,
    id: str = Form(""),
    name: str = Form(...),
    contact_info: str = Form(""),
    user=Depends(P_CUSTOMERS),
    db: Session = Depends(get_db),
):
    _attempt(request, lambda: m.save_customer(db, _int(id), name, contact_info, user), "Cliente salvato.")
    return redirect("/magazzino/clienti")


@router.post("/clienti/importa")
async def customer_import(
    request: Request, opiquad_id: str = Form(...), user=Depends(P_CUSTOMERS), db: Session = Depends(get_db)
):
    try:
        details = await run_in_threadpool(lambda: OpiquadClient(db).get_customer(opiquad_id))
    except IntegrationError as exc:
        flash(request, str(exc), "danger")
        return redirect("/magazzino/clienti")
    if not details:
        flash(request, "Cliente non trovato nel gestionale.", "danger")
        return redirect("/magazzino/clienti")
    _attempt(
        request, lambda: m.import_customer(db, details, user), lambda c: f'Cliente "{c.name}" importato dal gestionale.'
    )
    return redirect("/magazzino/clienti")


@router.post("/clienti/{customer_id}/elimina")
def customer_delete(request: Request, customer_id: int, user=Depends(P_CUSTOMERS), db: Session = Depends(get_db)):
    _attempt(request, lambda: m.delete_customer(db, customer_id, user), "Cliente eliminato.")
    return redirect("/magazzino/clienti")


@router.get("/api/gestionale")
def customer_search_remote(q: str = "", user=Depends(P_CUSTOMERS), db: Session = Depends(get_db)):
    if len(q.strip()) < 3:
        return {"results": []}
    try:
        results = OpiquadClient(db).search_customers(q.strip())
    except IntegrationError as exc:
        raise HTTPException(502, str(exc)) from exc
    imported = set(db.scalars(select(Customer.opiquad_customer_id).where(Customer.opiquad_customer_id.is_not(None))))
    return {
        "results": [
            {
                "id": c["id"],
                "name": c.get("ragione_sociale"),
                "code": c.get("codice_cliente"),
                "vat": c.get("partita_iva"),
                "imported": str(c["id"]) in imported,
            }
            for c in results
        ]
    }


# --------------------------------------------------------------------------------------
# Assegnazioni
# --------------------------------------------------------------------------------------


@router.get("/assegnazioni")
def assignments(request: Request, user=Depends(P_ASSIGN), db: Session = Depends(get_db)):
    q = request.query_params
    result = m.search_assignments(
        db,
        customer_id=_int(q.get("customer_id")),
        serial=q.get("serial", ""),
        type_id=_int(q.get("type_id")),
        assignment_type=q.get("assignment_type", ""),
        status=q.get("status", ""),
        date_field=q.get("date_field", "start_date"),
        date_from=_date(q.get("date_from")),
        date_to=_date(q.get("date_to")),
        sort=q.get("sort", "start_date"),
        desc=q.get("dir", "desc") == "desc",
        page=_int(q.get("page")) or 1,
    )
    return render(request, "magazzino/assignments.html", {"result": result, "q": q, **_lookups(db)})


@router.get("/assegnazioni/nuova")
def assignment_new(request: Request, serials: str = "", user=Depends(P_ASSIGN), db: Session = Depends(get_db)):
    draft = request.session.pop("assignment_draft", None) or {}
    draft.setdefault("serials", serials)
    draft.setdefault("start_date", date.today().isoformat())
    return render(request, "magazzino/assignment_new.html", {"draft": draft, **_lookups(db)})


@router.post("/assegnazioni/nuova")
def assignment_create(
    request: Request,
    serials: str = Form(...),
    customer_id: int = Form(...),
    assignment_type: str = Form(...),
    price: str = Form(...),
    billing_cycle: str = Form(...),
    start_date: str = Form(...),
    end_date: str = Form(""),
    warranty_type_id: str = Form(""),
    notes: str = Form(""),
    user=Depends(P_ASSIGN),
    db: Session = Depends(get_db),
):
    ok = _attempt(
        request,
        lambda: m.create_assignments(
            db,
            serials_raw=serials,
            customer_id=customer_id,
            assignment_type=assignment_type,
            price=price,
            billing_cycle=billing_cycle,
            start=start_date,
            end=end_date,
            notes=notes,
            warranty_type_id=_int(warranty_type_id),
            user=user,
        ),
        lambda created: _assigned_message(len(created), assignment_type),
    )
    if ok:
        return redirect(f"/magazzino/assegnazioni?customer_id={customer_id}")
    request.session["assignment_draft"] = {
        "serials": serials,
        "customer_id": customer_id,
        "assignment_type": assignment_type,
        "price": price,
        "billing_cycle": billing_cycle,
        "start_date": start_date,
        "end_date": end_date,
        "warranty_type_id": warranty_type_id,
        "notes": notes,
    }
    return redirect("/magazzino/assegnazioni/nuova")


@router.post("/assegnazioni/{assignment_id}/{azione}")
def assignment_action(
    request: Request,
    assignment_id: int,
    azione: str,
    price: str = Form(""),
    back: str = Form("/magazzino/assegnazioni"),
    user=Depends(P_ASSIGN),
    db: Session = Depends(get_db),
):
    actions = {
        "concludi": (
            lambda: m.complete_rental(db, assignment_id, user),
            "Noleggio concluso: prodotto rientrato come usato.",
        ),
        "riscatta": (lambda: m.redeem_rental(db, assignment_id, price, user), "Riscatto registrato come vendita."),
        "annulla": (lambda: m.cancel_assignment(db, assignment_id, user), "Assegnazione annullata."),
    }
    if azione not in actions:
        raise HTTPException(404, "Azione non disponibile.")
    action, message = actions[azione]
    _attempt(request, action, message)
    return redirect(back if back.startswith("/magazzino/") else "/magazzino/assegnazioni")


@router.get("/api/disponibili")
def available_products(q: str = "", user=Depends(P_ASSIGN), db: Session = Depends(get_db)):
    if len(q.strip()) < 2:
        return {"results": []}
    return {
        "results": [
            {"serial": p.serial_number, "type": p.product_type.name, "status": p.status}
            for p in m.search_available(db, q)
        ]
    }


# --------------------------------------------------------------------------------------
# Garanzie e tipi di garanzia
# --------------------------------------------------------------------------------------


@router.get("/garanzie")
def warranties(request: Request, user=Depends(P_WARRANTIES), db: Session = Depends(get_db)):
    q = request.query_params
    result = m.search_warranties(
        db,
        serial=q.get("serial", ""),
        customer_id=_int(q.get("customer_id")),
        warranty_type_id=_int(q.get("warranty_type_id")),
        status=q.get("status", ""),
        date_field=q.get("date_field", "end_date"),
        date_from=_date(q.get("date_from")),
        date_to=_date(q.get("date_to")),
        sort=q.get("sort", "end_date"),
        desc=q.get("dir", "asc") == "desc",
        page=_int(q.get("page")) or 1,
    )
    return render(
        request, "magazzino/warranties.html", {"result": result, "q": q, "today": date.today(), **_lookups(db)}
    )


@router.post("/garanzie")
def warranty_save(
    request: Request,
    id: str = Form(""),
    serial: str = Form(...),
    warranty_type_id: int = Form(...),
    start_date: str = Form(...),
    end_date: str = Form(""),
    notes: str = Form(""),
    back: str = Form("/magazzino/garanzie"),
    user=Depends(P_WARRANTIES),
    db: Session = Depends(get_db),
):
    _attempt(
        request,
        lambda: m.save_warranty(
            db,
            _int(id),
            serial=serial,
            warranty_type_id=warranty_type_id,
            start=start_date,
            end=end_date,
            notes=notes,
            user=user,
        ),
        "Garanzia salvata.",
    )
    return redirect(back if back.startswith("/magazzino/") else "/magazzino/garanzie")


@router.post("/garanzie/{warranty_id}/elimina")
def warranty_delete(
    request: Request,
    warranty_id: int,
    back: str = Form("/magazzino/garanzie"),
    user=Depends(P_WARRANTIES),
    db: Session = Depends(get_db),
):
    _attempt(request, lambda: m.delete_warranty(db, warranty_id, user), "Garanzia eliminata.")
    return redirect(back if back.startswith("/magazzino/") else "/magazzino/garanzie")


@router.get("/tipi-garanzia")
def warranty_types(request: Request, user=Depends(P_WTYPES), db: Session = Depends(get_db)):
    return render(
        request,
        "magazzino/warranty_types.html",
        {"items": list(db.scalars(select(WarrantyType).order_by(WarrantyType.name)))},
    )


@router.post("/tipi-garanzia")
def warranty_type_save(
    request: Request,
    id: str = Form(""),
    name: str = Form(...),
    provider: str = Form(""),
    duration_months: int = Form(0),
    description: str = Form(""),
    user=Depends(P_WTYPES),
    db: Session = Depends(get_db),
):
    _attempt(
        request,
        lambda: m.save_warranty_type(
            db, _int(id), name=name, provider=provider, months=duration_months, description=description, user=user
        ),
        "Tipo di garanzia salvato.",
    )
    return redirect("/magazzino/tipi-garanzia")


@router.post("/tipi-garanzia/{type_id}/elimina")
def warranty_type_delete(request: Request, type_id: int, user=Depends(P_WTYPES), db: Session = Depends(get_db)):
    _attempt(request, lambda: m.delete_warranty_type(db, type_id, user), "Tipo di garanzia eliminato.")
    return redirect("/magazzino/tipi-garanzia")


# --------------------------------------------------------------------------------------
# Registro ed export
# --------------------------------------------------------------------------------------


@router.get("/registro")
def logs(request: Request, user=Depends(P_LOGS), db: Session = Depends(get_db)):
    q = request.query_params
    result = m.search_logs(
        db,
        username=q.get("username", ""),
        action=q.get("action", ""),
        target_type=q.get("target_type", ""),
        target_id=_int(q.get("target_id")),
        date_from=_date(q.get("date_from")),
        date_to=_date(q.get("date_to")),
        page=_int(q.get("page")) or 1,
    )
    return render(request, "magazzino/logs.html", {"result": result, "q": q})


@router.get("/export.xlsx")
def export(request: Request, user=Depends(require("magazzino.export")), db: Session = Depends(get_db)):
    content = export_workbook(db)
    app_log(db, "activity", "Export Excel del magazzino.", user=user)
    filename = f"magazzino_{date.today():%Y%m%d}.xlsx"
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/categorie/{type_id}")
def type_attributes(type_id: int, user=Depends(P_PRODUCTS), db: Session = Depends(get_db)):
    ptype = db.get(ProductType, type_id)
    if not ptype:
        raise HTTPException(404, "Categoria non trovata.")
    return {
        "attributes": [
            {"id": a.id, "name": a.attribute_name, "values": m.attribute_values(db, a.id)} for a in ptype.attributes
        ]
    }
