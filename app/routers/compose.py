"""Compositore email (pagina principale) e relative API."""

from __future__ import annotations

import json
import re

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit import app_log
from app.config import get_settings
from app.db import get_db
from app.integrations import IntegrationError
from app.integrations.mailer import OutgoingMail, send_mail
from app.integrations.nextcloud import NextcloudClient
from app.integrations.nextcloud import UploadFile as NcFile
from app.integrations.opiquad import OpiquadClient
from app.mail.fields import EMAIL_RE, NOTE_FIELD, fields_for_action, parse_fields, validate_values
from app.mail.renderer import (
    ACTIONS,
    ATTACHMENT_PLACEHOLDER,
    ServiceInput,
    attachment_notice,
    compose,
    final_cc,
    render_default,
    split_addresses,
)
from app.models import MailService, Recipient, User
from app.permissions import first_allowed_url
from app.web import csrf_protect, get_current_user, redirect, render, require

router = APIRouter(dependencies=[Depends(csrf_protect)])
use_mailwriter = require("mailwriter.use")

PREVIEW_MARK = re.compile(r"<!--MW-ALLEGATI-->.*?<!--/MW-ALLEGATI-->", re.S)
PREVIEW_BOX = (
    '<!--MW-ALLEGATI--><div style="margin-top:10px;padding:10px;border:1px dashed #9aa5b1;border-radius:5px;'
    'font-family:Arial,sans-serif;color:#52606d;">Il link agli allegati verrà creato su Nextcloud al momento '
    "dell'invio e inserito qui.</div><!--/MW-ALLEGATI-->"
)


def _services(db: Session) -> list[MailService]:
    return list(
        db.scalars(
            select(MailService).where(MailService.disabled.is_(False)).order_by(MailService.sort_order, MailService.id)
        )
    )


def _service_schema(svc: MailService) -> dict:
    fields = []
    for spec in parse_fields(svc.fields):
        item = spec.model_dump()
        item["default"] = render_default(spec.default)
        fields.append(item)
    return {
        "id": svc.id,
        "name": svc.name,
        "kind": svc.kind,
        "fields": fields,
        "remove_commerciale_cc": svc.remove_commerciale_cc,
    }


@router.get("/")
def compose_page(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.has_permission("mailwriter.use"):
        return redirect(first_allowed_url(user))
    settings = get_settings()
    services = _services(db)
    schema = [_service_schema(s) for s in services]
    return render(
        request,
        "mail/compose.html",
        {
            "services_json": json.dumps(schema),
            "note_field_json": json.dumps(NOTE_FIELD.model_dump()),
            "standard": [s for s in services if s.kind == "standard"],
            "exclusive": [s for s in services if s.kind == "exclusive"],
            "actions": ACTIONS,
            "default_sender": settings.mail_default_sender,
            "default_cc": settings.mail_default_cc,
            "opiquad_enabled": settings.sso_service_configured,
            "smtp_ready": settings.smtp_configured,
        },
    )


class ComposeError(Exception):
    def __init__(self, message: str, field_errors: dict | None = None):
        self.message = message
        self.field_errors = field_errors or {}


def _parse_request(form, db: Session) -> tuple[list[ServiceInput], str, list]:
    """Valida mittente/destinatari/servizi; restituisce servizi compilati, azione e file allegati."""
    action = str(form.get("action", "attivazione"))
    if action not in ACTIONS:
        raise ComposeError("Tipo di operazione non valido.")
    try:
        payload = json.loads(str(form.get("services") or "{}"))
    except json.JSONDecodeError as exc:
        raise ComposeError("Dati del modulo non leggibili.") from exc
    if not isinstance(payload, dict) or not payload:
        raise ComposeError("Seleziona almeno un servizio o una comunicazione.")

    errors: dict[str, dict[str, str]] = {}
    items: list[ServiceInput] = []
    exclusive_count = 0
    for service_id, raw_values in payload.items():
        svc = db.get(MailService, service_id)
        if svc is None or svc.disabled:
            raise ComposeError("Uno dei servizi selezionati non esiste più: ricarica la pagina.")
        exclusive_count += svc.is_exclusive
        specs = fields_for_action(parse_fields(svc.fields), kind=svc.kind, action=action)
        values, field_errors = validate_values(specs, raw_values if isinstance(raw_values, dict) else {})
        if field_errors:
            errors[service_id] = field_errors
        items.append(ServiceInput(svc, values))
    if exclusive_count and len(items) > 1:
        raise ComposeError("Una comunicazione dedicata non può essere combinata con altri servizi.")
    if errors:
        raise ComposeError("Alcuni campi vanno corretti prima di continuare.", errors)

    files = [f for f in form.getlist("allegati") if getattr(f, "filename", "")]
    if files:
        has_file_field = any(spec.type == "file" for item in items for spec in parse_fields(item.service.fields))
        if not has_file_field:
            files = []
    items.sort(key=lambda i: (i.service.sort_order, i.service.id))
    return items, action, files


def _addresses(form) -> tuple[str, str, str]:
    sender = str(form.get("sender") or "").strip()
    recipient = str(form.get("recipient") or "").strip()
    cc = str(form.get("cc") or "")
    errors = {}
    if not EMAIL_RE.match(sender):
        errors["sender"] = "Mittente non valido."
    if not EMAIL_RE.match(recipient):
        errors["recipient"] = "Indica un destinatario valido."
    bad_cc = [a for a in split_addresses(cc) if not EMAIL_RE.match(a)]
    if bad_cc:
        errors["cc"] = f"Indirizzi CC non validi: {', '.join(bad_cc)}"
    if errors:
        raise ComposeError("Controlla mittente e destinatari.", {"_mail": errors})
    return sender, recipient, cc


def _include_commerciale(form) -> bool | None:
    """Scelta dell'interruttore "commerciale in copia"; None se assente (vale la regola dei servizi)."""
    raw = form.get("include_commerciale")
    if raw is None:
        return None
    return str(raw).lower() in {"1", "true", "on"}


def _error(exc: ComposeError, status: int = 422) -> JSONResponse:
    return JSONResponse({"ok": False, "message": exc.message, "errors": exc.field_errors}, status_code=status)


@router.post("/compose/preview")
async def preview(request: Request, user: User = Depends(use_mailwriter), db: Session = Depends(get_db)):
    form = await request.form()
    try:
        _, _, cc = _addresses(form)
        items, action, files = _parse_request(form, db)
        mail = compose(
            items,
            action=action,
            cc=cc,
            commerciale_address=get_settings().mail_default_cc,
            include_commerciale=_include_commerciale(form),
            with_attachments=bool(files),
        )
    except ComposeError as exc:
        return _error(exc)
    html = mail.html.replace(ATTACHMENT_PLACEHOLDER, PREVIEW_BOX)
    app_log(
        db, "stats", "Anteprima email generata.", user=user, action=action, services=[i.service.name for i in items]
    )
    return {"ok": True, "subject": mail.subject, "html": html, "cc": ", ".join(mail.cc), "attachments": len(files)}


@router.post("/compose/send")
async def send(request: Request, user: User = Depends(use_mailwriter), db: Session = Depends(get_db)):
    settings = get_settings()
    form = await request.form()
    try:
        sender, recipient, cc = _addresses(form)
        items, action, files = _parse_request(form, db)
    except ComposeError as exc:
        return _error(exc)
    subject = " ".join(str(form.get("subject") or "").split())
    html = str(form.get("html") or "")
    if not subject or not html.strip():
        return _error(ComposeError("Oggetto o testo dell'email mancanti: genera di nuovo l'anteprima."))

    if files:
        if not PREVIEW_MARK.search(html):
            return _error(ComposeError("Il riquadro degli allegati è stato rimosso dall'anteprima: rigenerala."))
        max_bytes = settings.attachment_max_mb * 1024 * 1024
        uploads: list[NcFile] = []
        for upload in files:
            content = await upload.read()
            if len(content) > max_bytes:
                return _error(ComposeError(f'"{upload.filename}" supera {settings.attachment_max_mb} MB.'))
            uploads.append(NcFile(upload.filename or "allegato", content))
        try:
            link = await run_in_threadpool(_upload, uploads)
        except IntegrationError as exc:
            app_log(db, "nextcloud", str(exc), user=user, level="ERROR")
            return _error(ComposeError(str(exc)), 502)
        app_log(db, "nextcloud", "Allegati caricati e condivisi.", user=user, link=link, files=len(uploads))
        html = PREVIEW_MARK.sub(lambda _: attachment_notice(link), html)
    else:
        html = PREVIEW_MARK.sub("", html)

    mail = OutgoingMail(
        sender=sender,
        to=recipient,
        subject=subject,
        html_body=html,
        cc=final_cc(
            cc,
            items,
            commerciale_address=settings.mail_default_cc,
            include_commerciale=_include_commerciale(form),
        ),
        bcc=split_addresses(settings.mail_bcc),
    )
    log_ctx = {
        "sender": sender,
        "recipient": recipient,
        "subject": subject,
        "services": [i.service.name for i in items],
    }
    try:
        await run_in_threadpool(send_mail, mail)
    except IntegrationError as exc:
        app_log(db, "mail", str(exc), user=user, level="ERROR", status="FAILED", **log_ctx)
        return _error(ComposeError(str(exc)), 502)

    app_log(db, "mail", "Email inviata.", user=user, status="SUCCESS", commit=False, **log_ctx)
    excluded = settings.mail_default_cc.lower()
    for address in {recipient.lower(), *(a.lower() for a in mail.cc)} - {excluded}:
        row = db.get(Recipient, address)
        if row:
            row.send_count += 1
        else:
            db.add(Recipient(email=address, send_count=1))
    db.commit()
    return {"ok": True, "message": f"Email inviata a {recipient}."}


def _upload(files: list[NcFile]) -> str:
    with NextcloudClient() as client:
        return client.upload_and_share(files)


# --------------------------------------------------------------------------------------
# Suggerimenti: clienti del gestionale e destinatari usati in passato
# --------------------------------------------------------------------------------------


@router.get("/api/clienti-gestionale")
def search_customers(q: str = "", user: User = Depends(use_mailwriter), db: Session = Depends(get_db)):
    if len(q.strip()) < 3:
        return {"results": []}
    try:
        results = OpiquadClient(db).search_customers(q.strip())
    except IntegrationError as exc:
        raise HTTPException(502, str(exc)) from exc
    return {
        "results": [
            {
                "id": c["id"],
                "name": c.get("ragione_sociale"),
                "code": c.get("codice_cliente"),
                "vat": c.get("partita_iva"),
                "address": c.get("full_address"),
            }
            for c in results
        ]
    }


@router.get("/api/clienti-gestionale/{customer_id}/email")
def customer_emails(customer_id: str, user: User = Depends(use_mailwriter), db: Session = Depends(get_db)):
    try:
        return {"emails": OpiquadClient(db).customer_emails(customer_id)}
    except IntegrationError as exc:
        raise HTTPException(502, str(exc)) from exc


@router.get("/api/destinatari")
def suggest_recipients(q: str = "", user: User = Depends(use_mailwriter), db: Session = Depends(get_db)):
    term = q.strip().lower()
    if len(term) < 2:
        return {"results": []}
    rows = db.scalars(
        select(Recipient.email)
        .where(func.lower(Recipient.email).contains(term, autoescape=True))
        .order_by(Recipient.send_count.desc())
        .limit(10)
    )
    return {"results": list(rows)}
