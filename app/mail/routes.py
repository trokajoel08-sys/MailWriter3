"""Pagina Scrivi email e relative API (anteprima, invio, suggerimenti)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import log_event
from app.core.config import get_settings
from app.core.db import get_db
from app.core.permissions import first_allowed_url
from app.core.web import csrf_protect, current_user, redirect, render, require
from app.integrations import IntegrationError, mailer, nextcloud
from app.integrations.opiquad import OpiquadClient
from app.mail.compose import (
    ATTACHMENTS_END,
    ATTACHMENTS_START,
    PREVIEW_ATTACHMENTS,
    Item,
    attachment_notice,
    commerciale_by_default,
    compose,
    final_cc,
    form_fields,
    split_addresses,
    validate_items,
)
from app.mail.engine import compiled, render_default, system_values
from app.mail.schema import ACTIONS, EMAIL_RE, FIELD_TYPES, NOTE_FIELD
from app.models import Recipient, Service, User

router = APIRouter(dependencies=[Depends(csrf_protect)])
use_mail = require("mailwriter.use")


class MailRequest(BaseModel):
    action: str = "attivazione"
    services: dict[str, dict[str, Any]] = Field(default_factory=dict)
    sender: str = ""
    to: str = ""
    cc: str = ""
    include_commerciale: bool | None = None
    cliente: str = ""
    dominio: str = ""
    attachments: int = 0
    subject: str = ""
    html: str = ""


class MailError(Exception):
    def __init__(self, message: str, errors: dict | None = None, status: int = 422):
        self.message = message
        self.errors = errors or {}
        self.status = status


def _error(exc: MailError) -> JSONResponse:
    return JSONResponse({"ok": False, "message": exc.message, "errors": exc.errors}, status_code=exc.status)


async def active_services(db: AsyncSession) -> list[Service]:
    stmt = select(Service).where(Service.disabled.is_(False)).order_by(Service.sort_order, Service.id)
    return list((await db.scalars(stmt)).all())


def service_card(service: Service, system: dict[str, str]) -> dict[str, Any]:
    """Dati di un servizio per il modulo di Scrivi email."""
    defn = compiled(service).definition
    fields = []
    for spec in defn.fields:
        data = spec.model_dump()
        data["default"] = render_default(spec.default, system)
        fields.append(data)
    return {
        "id": service.id,
        "name": service.name,
        "short": service.short_name,
        "kind": service.kind,
        "commerciale_cc": defn.commerciale_cc,
        "fields": fields,
    }


@router.get("/")
async def compose_page(request: Request, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if not user.has_permission("mailwriter.use"):
        return redirect(first_allowed_url(user))
    settings = get_settings()
    system = system_values()
    catalog = [service_card(s, system) for s in await active_services(db)]
    config = {
        "services": catalog,
        "note_field": NOTE_FIELD.model_dump(),
        "actions": [{"key": k, "label": v} for k, v in ACTIONS.items()],
        "sender": settings.mail_default_sender,
        "commerciale": settings.mail_default_cc,
        "customers_enabled": settings.sso_service_configured,
        "smtp_ready": settings.smtp_configured,
        "max_mb": settings.attachment_max_mb,
        "field_types": FIELD_TYPES,
    }
    return render(request, "mail/compose.html", {"config": config})


# --------------------------------------------------------------------------------------
# Validazione condivisa da anteprima e invio
# --------------------------------------------------------------------------------------


def check_addresses(data: MailRequest, *, require_to: bool = True) -> None:
    """L'anteprima non chiede il destinatario; se c'è, deve essere valido."""
    errors: dict[str, str] = {}
    if not EMAIL_RE.match(data.sender.strip()):
        errors["sender"] = "Mittente non valido."
    if (require_to or data.to.strip()) and not EMAIL_RE.match(data.to.strip()):
        errors["to"] = "Indica un destinatario valido."
    bad = [a for a in split_addresses(data.cc) if not EMAIL_RE.match(a)]
    if bad:
        errors["cc"] = f"Indirizzi CC non validi: {', '.join(bad)}"
    if errors:
        raise MailError("Controlla mittente e destinatari.", {"_mail": errors})


async def check_services(db: AsyncSession, data: MailRequest) -> list[Item]:
    if data.action not in ACTIONS:
        raise MailError("Tipo di operazione non valido.")
    if not data.services:
        raise MailError("Scegli almeno un servizio o una comunicazione.")
    found = {s.id: s for s in (await db.scalars(select(Service).where(Service.id.in_(data.services)))).all()}
    if len(found) != len(data.services) or any(s.disabled for s in found.values()):
        raise MailError("Uno dei servizi scelti non è più disponibile: ricarica la pagina.")
    if any(s.is_exclusive for s in found.values()) and len(found) > 1:
        raise MailError("Una comunicazione dedicata non si combina con altri servizi.")
    system = system_values(action=data.action, cliente=data.cliente, dominio=data.dominio)
    items, errors = validate_items(data.services, found, data.action, system)
    if errors:
        raise MailError("Alcuni campi vanno corretti.", errors)
    return items


def accepts_files(items: list[Item], action: str) -> bool:
    return any(spec.type == "file" for item in items for spec in form_fields(item.service, action))


@router.post("/api/mail/anteprima")
async def preview(request: Request, user: User = Depends(use_mail), db: AsyncSession = Depends(get_db)):
    try:
        data = MailRequest.model_validate(await request.json())
        check_addresses(data, require_to=False)
        items = await check_services(db, data)
    except ValidationError:
        return _error(MailError("Dati del modulo non leggibili: ricarica la pagina."))
    except MailError as exc:
        return _error(exc)
    with_files = data.attachments > 0 and accepts_files(items, data.action)
    mail = compose(
        items,
        action=data.action,
        cliente=data.cliente,
        dominio=data.dominio,
        attachments_box=PREVIEW_ATTACHMENTS if with_files else "",
    )
    services = [item.service for item in items]
    settings = get_settings()
    cc = final_cc(data.cc, services, commerciale=settings.mail_default_cc, include=data.include_commerciale)
    await log_event(
        db, "stats", "Anteprima email generata.", user=user, action=data.action, services=[s.name for s in services]
    )
    return {
        "ok": True,
        "subject": mail.subject,
        "html": mail.html,
        "cc": cc,
        "commerciale_default": commerciale_by_default(services),
    }


@router.post("/api/mail/invio")
async def send(request: Request, user: User = Depends(use_mail), db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    form = await request.form()
    try:
        data = MailRequest.model_validate(json.loads(str(form.get("payload") or "{}")))
        check_addresses(data)
        items = await check_services(db, data)
    except (ValidationError, json.JSONDecodeError):
        return _error(MailError("Dati del modulo non leggibili: ricarica la pagina."))
    except MailError as exc:
        return _error(exc)
    subject = " ".join(data.subject.split())
    html = data.html
    if not subject or not html.strip():
        return _error(MailError("Oggetto o testo dell'email mancanti."))

    files = [f for f in form.getlist("allegati") if getattr(f, "filename", "")]
    if files and not accepts_files(items, data.action):
        files = []
    start, end = html.find(ATTACHMENTS_START), html.find(ATTACHMENTS_END)
    has_box = start != -1 and end > start
    if files:
        if not has_box:
            return _error(MailError("Il riquadro degli allegati è stato tolto dal testo: genera di nuovo l'anteprima."))
        max_bytes = settings.attachment_max_mb * 1024 * 1024
        uploads = []
        for upload in files:
            content = await upload.read()
            if len(content) > max_bytes:
                return _error(MailError(f'"{upload.filename}" supera {settings.attachment_max_mb} MB.'))
            uploads.append(nextcloud.UploadFile(upload.filename or "allegato", content))
        try:
            link = await nextcloud.upload_and_share(uploads)
        except IntegrationError as exc:
            await log_event(db, "nextcloud", str(exc), user=user, level="ERROR")
            return _error(MailError(str(exc), status=502))
        await log_event(db, "nextcloud", "Allegati caricati e condivisi.", user=user, link=link, files=len(uploads))
        box = attachment_notice(link)
    else:
        box = ""
    if has_box:
        html = html[:start] + box + html[end + len(ATTACHMENTS_END) :]

    services = [item.service for item in items]
    cc = final_cc(data.cc, services, commerciale=settings.mail_default_cc, include=data.include_commerciale)
    mail = mailer.OutgoingMail(
        sender=data.sender.strip(),
        to=data.to.strip(),
        subject=subject,
        html_body=html,
        cc=cc,
        bcc=split_addresses(settings.mail_bcc),
    )
    context = {"sender": mail.sender, "recipient": mail.to, "subject": subject, "services": [s.name for s in services]}
    try:
        await mailer.send_mail(mail)
    except IntegrationError as exc:
        await log_event(db, "mail", str(exc), user=user, level="ERROR", status="FAILED", **context)
        return _error(MailError(str(exc), status=502))

    await log_event(db, "mail", "Email inviata.", user=user, status="SUCCESS", commit=False, **context)
    excluded = settings.mail_default_cc.lower()
    for address in {mail.to.lower(), *(a.lower() for a in cc)} - {excluded}:
        row = await db.get(Recipient, address)
        if row:
            row.send_count += 1
        else:
            db.add(Recipient(email=address, send_count=1))
    await db.commit()
    return {"ok": True, "message": f"Email inviata a {mail.to}."}


# --------------------------------------------------------------------------------------
# Suggerimenti: clienti del gestionale e destinatari usati in passato
# --------------------------------------------------------------------------------------


@router.get("/api/clienti")
async def search_customers(q: str = "", user: User = Depends(use_mail), db: AsyncSession = Depends(get_db)):
    if len(q.strip()) < 3:
        return {"results": []}
    try:
        found = await OpiquadClient(db).search_customers(q.strip())
    except IntegrationError as exc:
        return JSONResponse({"ok": False, "message": str(exc)}, status_code=502)
    return {
        "results": [
            {
                "id": str(c["id"]),
                "name": c.get("ragione_sociale") or "",
                "code": c.get("codice_cliente") or "",
                "vat": c.get("partita_iva") or "",
                "address": c.get("full_address") or "",
            }
            for c in found
        ]
    }


@router.get("/api/clienti/{customer_id}/email")
async def customer_emails(customer_id: str, user: User = Depends(use_mail), db: AsyncSession = Depends(get_db)):
    try:
        return {"emails": await OpiquadClient(db).customer_emails(customer_id)}
    except IntegrationError as exc:
        return JSONResponse({"ok": False, "message": str(exc)}, status_code=502)


@router.get("/api/destinatari")
async def suggest_recipients(q: str = "", user: User = Depends(use_mail), db: AsyncSession = Depends(get_db)):
    term = q.strip().lower()
    if len(term) < 2:
        return {"results": []}
    rows = await db.scalars(
        select(Recipient.email)
        .where(func.lower(Recipient.email).contains(term, autoescape=True))
        .order_by(Recipient.send_count.desc())
        .limit(8)
    )
    return {"results": list(rows)}
