"""Configurazione → Servizi email: elenco, builder e relative API."""

from __future__ import annotations

import json
import re
import zlib
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import log_event
from app.core.config import get_settings
from app.core.db import get_db
from app.core.web import csrf_protect, render, require
from app.mail.compose import PREVIEW_ATTACHMENTS, Item, compose
from app.mail.engine import check_advanced, compiled, render_default, system_values
from app.mail.schema import (
    ACTIONS,
    FIELD_TYPES,
    OPERATORS,
    SYSTEM_VARS,
    VISIBILITY,
    WIDTHS,
    Definition,
    check_definition,
)
from app.mail.seed import SERVICES, builtin_definition
from app.models import Service, User

router = APIRouter(dependencies=[Depends(csrf_protect)])
manage = require("mailwriter2.manage_services")
can_add = require("mailwriter2.add_service")


def _json_error(message: str, errors: list[str] | None = None, status: int = 422) -> JSONResponse:
    return JSONResponse({"ok": False, "message": message, "errors": errors or []}, status_code=status)


def readable(exc: ValidationError) -> list[str]:
    out = []
    for err in exc.errors():
        msg = err.get("msg", "")
        out.append(msg.removeprefix("Value error, "))
    return out


# --------------------------------------------------------------------------------------
# Pagine
# --------------------------------------------------------------------------------------


@router.get("/admin/servizi")
async def services_page(request: Request, user: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    rows = (await db.scalars(select(Service).order_by(Service.sort_order, Service.id))).all()
    items = [
        {
            "id": s.id,
            "name": s.name,
            "kind": s.kind,
            "disabled": s.disabled,
            "builtin": s.builtin,
            "fields": len((s.definition or {}).get("fields") or []),
            "commerciale_cc": (s.definition or {}).get("commerciale_cc", True),
            "updated": s.updated_at.strftime("%d/%m/%Y") if s.updated_at else "",
        }
        for s in rows
    ]
    return render(
        request,
        "admin/services.html",
        {"services": items, "can_add": user.has_permission("mailwriter2.add_service")},
    )


def choices(mapping: dict[str, str]) -> list[dict[str, str]]:
    """Le scelte come lista: ``tojson`` ordina le chiavi dei dizionari e perderebbe l'ordine."""
    return [{"key": key, "label": label} for key, label in mapping.items()]


def builder_config(service: Service | None, kind: str) -> dict[str, Any]:
    settings = get_settings()
    if service is None:
        definition = Definition(commerciale_cc=kind == "standard").model_dump()
        data = {"id": None, "name": "", "kind": kind, "disabled": False, "builtin": False}
    else:
        definition = compiled(service).definition.model_dump()
        data = {
            "id": service.id,
            "name": service.name,
            "kind": service.kind,
            "disabled": service.disabled,
            "builtin": service.builtin,
        }
    return {
        "service": {**data, "definition": definition},
        "can_reset": bool(service and any(s["id"] == service.id for s in SERVICES)),
        "commerciale": settings.mail_default_cc,
        "field_types": choices(FIELD_TYPES),
        "widths": choices(WIDTHS),
        "visibility": choices(VISIBILITY),
        "operators": choices(OPERATORS),
        "system_vars": choices(SYSTEM_VARS),
        "actions": choices(ACTIONS),
        "sample_system": system_values(cliente="Rossi Impianti Srl", dominio="rossi-impianti.it"),
    }


@router.get("/admin/servizi/nuovo")
async def service_new(request: Request, tipo: str = "standard", user: User = Depends(can_add)):
    kind = "exclusive" if tipo == "exclusive" else "standard"
    return render(request, "admin/service_builder.html", {"config": builder_config(None, kind)})


@router.get("/admin/servizi/{service_id}")
async def service_edit(
    request: Request, service_id: str, user: User = Depends(manage), db: AsyncSession = Depends(get_db)
):
    service = await db.get(Service, service_id)
    if service is None:
        raise HTTPException(404, "Servizio non trovato.")
    return render(request, "admin/service_builder.html", {"config": builder_config(service, service.kind)})


# --------------------------------------------------------------------------------------
# API del builder
# --------------------------------------------------------------------------------------


class ServicePayload(BaseModel):
    name: str
    kind: Literal["standard", "exclusive"] = "standard"
    definition: Definition


def validate_payload(raw: Any) -> tuple[ServicePayload | None, list[str]]:
    try:
        payload = ServicePayload.model_validate(raw)
    except ValidationError as exc:
        return None, readable(exc)
    payload.name = " ".join(payload.name.split())
    errors = [] if payload.name else ["Il servizio deve avere un nome."]
    errors += check_definition(payload.definition)
    adv = payload.definition.advanced
    if adv.enabled:
        errors += check_advanced(adv.body, adv.subject)
    return payload, errors


async def next_id(db: AsyncSession, kind: str) -> str:
    prefix = "e-" if kind == "exclusive" else "s-"
    ids = (await db.scalars(select(Service.id).where(Service.id.like(f"{prefix}%")))).all()
    numbers = [int(m.group(1)) for i in ids if (m := re.fullmatch(rf"{prefix}(\d+)", i))]
    return f"{prefix}{max(numbers, default=0) + 1}"


@router.post("/api/admin/servizi")
async def create_service(request: Request, user: User = Depends(can_add), db: AsyncSession = Depends(get_db)):
    payload, errors = validate_payload(await request.json())
    if errors or payload is None:
        return _json_error("Il servizio non è stato salvato.", errors)
    last = await db.scalar(select(func.max(Service.sort_order)).where(Service.kind == payload.kind))
    service = Service(
        id=await next_id(db, payload.kind),
        name=payload.name,
        kind=payload.kind,
        definition=payload.definition.model_dump(),
        version=1,
        sort_order=(last or (100 if payload.kind == "exclusive" else 0)) + 1,
        builtin=False,
        disabled=False,
    )
    db.add(service)
    await db.commit()
    await log_event(db, "activity", f'Servizio "{service.name}" creato.', user=user, service=service.id)
    return {"ok": True, "id": service.id, "message": "Servizio creato"}


@router.put("/api/admin/servizi/{service_id}")
async def update_service(
    service_id: str, request: Request, user: User = Depends(manage), db: AsyncSession = Depends(get_db)
):
    service = await db.get(Service, service_id)
    if service is None:
        return _json_error("Servizio non trovato.", status=404)
    payload, errors = validate_payload(await request.json())
    if errors or payload is None:
        return _json_error("Il servizio non è stato salvato.", errors)
    if payload.kind != service.kind:
        return _json_error("Il tipo di un servizio esistente non si può cambiare.")
    service.name = payload.name
    service.definition = payload.definition.model_dump()
    service.version += 1
    await db.commit()
    await log_event(db, "activity", f'Servizio "{service.name}" modificato.', user=user, service=service.id)
    return {"ok": True, "id": service.id, "message": "Modifiche salvate"}


class PreviewPayload(BaseModel):
    service: dict[str, Any]
    values: dict[str, str] = Field(default_factory=dict)
    action: str = "attivazione"
    cliente: str = ""
    dominio: str = ""


@router.post("/api/admin/servizi/anteprima")
async def preview_service(request: Request, user: User = Depends(manage)):
    try:
        data = PreviewPayload.model_validate(await request.json())
    except ValidationError as exc:
        return _json_error("Anteprima non disponibile.", readable(exc))
    payload, errors = validate_payload(data.service)
    if payload is None:
        return _json_error("Anteprima non disponibile.", errors)
    if payload.definition.advanced.enabled:
        adv_errors = check_advanced(payload.definition.advanced.body, payload.definition.advanced.subject)
        if adv_errors:
            return _json_error("Il template avanzato contiene errori.", adv_errors)
    raw = json.dumps(payload.definition.model_dump(), sort_keys=True)
    service = Service(
        id="__anteprima__",
        name=payload.name or "Nuovo servizio",
        kind=payload.kind,
        definition=payload.definition.model_dump(),
        version=zlib.crc32(raw.encode()),
        sort_order=0,
    )
    system = system_values(action=data.action, cliente=data.cliente, dominio=data.dominio)
    values = {
        spec.id: data.values.get(spec.id, render_default(spec.default, system)) for spec in payload.definition.fields
    }
    if payload.kind == "standard" and data.action != "attivazione":
        values = {
            **{f.id: v for f in payload.definition.fields if data.action in f.actions and (v := values.get(f.id))},
            "note": data.values.get("note", ""),
        }
    file_field = payload.definition.file_field
    has_file = file_field is not None and (payload.kind != "standard" or data.action in file_field.actions)
    mail = compose(
        [Item(service, values)],
        action=data.action,
        cliente=data.cliente,
        dominio=data.dominio,
        attachments_box=PREVIEW_ATTACHMENTS if has_file else "",
    )
    return {"ok": True, "subject": mail.subject, "html": mail.html, "warnings": errors}


class OrderPayload(BaseModel):
    ids: list[str]


@router.post("/api/admin/servizi/ordine")
async def reorder(data: OrderPayload, user: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    services = {s.id: s for s in (await db.scalars(select(Service).where(Service.id.in_(data.ids)))).all()}
    for position, service_id in enumerate(data.ids):
        service = services.get(service_id)
        if service is not None:
            service.sort_order = position + (100 if service.kind == "exclusive" else 0)
    await db.commit()
    return {"ok": True}


class StatePayload(BaseModel):
    disabled: bool


@router.post("/api/admin/servizi/{service_id}/stato")
async def set_state(
    service_id: str, data: StatePayload, user: User = Depends(manage), db: AsyncSession = Depends(get_db)
):
    service = await db.get(Service, service_id)
    if service is None:
        return _json_error("Servizio non trovato.", status=404)
    service.disabled = data.disabled
    await db.commit()
    state = "disattivato" if data.disabled else "attivato"
    await log_event(db, "activity", f'Servizio "{service.name}" {state}.', user=user, service=service.id)
    return {"ok": True, "disabled": service.disabled}


@router.post("/api/admin/servizi/{service_id}/ripristina")
async def reset_builtin(service_id: str, user: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    """Riporta un servizio predefinito ai testi e ai campi originali."""
    spec = next((s for s in SERVICES if s["id"] == service_id), None)
    service = await db.get(Service, service_id)
    if spec is None or service is None:
        return _json_error("Questo servizio non ha una versione predefinita.", status=404)
    service.name = spec["name"]
    service.definition = builtin_definition(spec)
    service.version += 1
    await db.commit()
    await log_event(db, "activity", f'Servizio "{service.name}" ripristinato.', user=user, service=service.id)
    return {
        "ok": True,
        "message": "Servizio riportato alla versione predefinita",
        "name": service.name,
        "definition": service.definition,
    }


@router.delete("/api/admin/servizi/{service_id}")
async def delete_service(service_id: str, user: User = Depends(manage), db: AsyncSession = Depends(get_db)):
    service = await db.get(Service, service_id)
    if service is None:
        return _json_error("Servizio non trovato.", status=404)
    if service.builtin:
        return _json_error("I servizi predefiniti si possono solo disattivare.")
    await db.delete(service)
    await db.commit()
    await log_event(db, "activity", f'Servizio "{service.name}" eliminato.', user=user, service=service_id)
    return {"ok": True}
