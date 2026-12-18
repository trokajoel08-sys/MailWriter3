"""Impostazioni: servizi email, destinatari, utenti, default strumenti, log."""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.app_settings import get_setting, parse_lines, set_setting
from app.audit import app_log
from app.db import get_db
from app.mail.fields import FIELD_TYPES, parse_fields
from app.mail.renderer import ServiceInput, check_template, compose
from app.models import AppLog, MailService, Recipient, User
from app.permissions import ALL_PERMISSIONS, LOG_CHANNELS, PERMISSIONS
from app.security import hash_password
from app.web import csrf_protect, flash, get_current_user, redirect, render, require

router = APIRouter(prefix="/admin", dependencies=[Depends(csrf_protect)])
PAGE_SIZE = 50


# --------------------------------------------------------------------------------------
# Servizi email
# --------------------------------------------------------------------------------------


@router.get("/servizi")
def services_list(
    request: Request, user=Depends(require("mailwriter2.manage_services")), db: Session = Depends(get_db)
):
    services = list(db.scalars(select(MailService).order_by(MailService.kind.desc(), MailService.sort_order)))
    return render(request, "admin/services.html", {"services": services})


@router.post("/servizi/{service_id}/stato")
def service_toggle(
    request: Request,
    service_id: str,
    user=Depends(require("mailwriter2.manage_services")),
    db: Session = Depends(get_db),
):
    svc = db.get(MailService, service_id) or _not_found()
    svc.disabled = not svc.disabled
    db.commit()
    state = "disattivato" if svc.disabled else "attivato"
    app_log(db, "activity", f'Servizio "{svc.name}" {state}.', user=user)
    flash(request, f'"{svc.name}" {state}.')
    return redirect("/admin/servizi")


@router.post("/servizi/ordine")
async def services_reorder(
    request: Request, user=Depends(require("mailwriter2.manage_services")), db: Session = Depends(get_db)
):
    order = (await request.json()).get("order", [])
    for position, service_id in enumerate(order):
        svc = db.get(MailService, str(service_id))
        if svc:
            svc.sort_order = position
    db.commit()
    return {"ok": True}


def _not_found():
    raise HTTPException(404, "Servizio non trovato.")


def _next_id(db: Session, kind: str) -> str:
    prefix = "s-" if kind == "standard" else "e-"
    numbers = [s.number for s in db.scalars(select(MailService).where(MailService.id.startswith(prefix)))]
    return f"{prefix}{max(numbers, default=0) + 1}"


def _editor_context(svc: MailService | None, **extra) -> dict:
    return {
        "service": svc,
        "field_types": FIELD_TYPES,
        "fields_json": json.dumps((svc.fields if svc else []) or []),
        **extra,
    }


@router.get("/servizi/nuovo")
def service_new(request: Request, user=Depends(require("mailwriter2.add_service"))):
    return render(request, "admin/service_edit.html", _editor_context(None))


@router.get("/servizi/{service_id}")
def service_edit(
    request: Request,
    service_id: str,
    user=Depends(require("mailwriter2.manage_services")),
    db: Session = Depends(get_db),
):
    svc = db.get(MailService, service_id) or _not_found()
    return render(request, "admin/service_edit.html", _editor_context(svc))


def _validate_service_form(form: dict) -> tuple[dict, list[str]]:
    errors: list[str] = []
    data = {
        "name": form.get("name", "").strip(),
        "kind": form.get("kind", "standard"),
        "heading": form.get("heading", "").strip() or None,
        "body_template": form.get("body_template", ""),
        "subject_template": form.get("subject_template", "").strip() or None,
        "intro": form.get("intro", "").strip() or None,
        "intro_footer": form.get("intro_footer", "").strip() or None,
        "remove_commerciale_cc": form.get("remove_commerciale_cc") == "on",
    }
    if not data["name"]:
        errors.append("Il nome del servizio è obbligatorio.")
    if data["kind"] not in ("standard", "exclusive"):
        errors.append("Tipo di servizio non valido.")
    try:
        fields = parse_fields(json.loads(form.get("fields_json") or "[]"))
        data["fields"] = [
            f.model_dump(exclude_defaults=True) | {"name": f.name, "label": f.label, "type": f.type} for f in fields
        ]
    except (ValueError, ValidationError, json.JSONDecodeError) as exc:
        message = exc.errors()[0]["msg"] if isinstance(exc, ValidationError) else str(exc)
        errors.append(message.removeprefix("Value error, "))
        data["fields"] = []
    if not data["body_template"].strip():
        errors.append("Il testo dell'email è obbligatorio.")
    for label, source, html in (
        ("Testo dell'email", data["body_template"], True),
        ("Oggetto", data["subject_template"] or "", False),
    ):
        problem = check_template(source, html=html)
        if problem:
            errors.append(f"{label}: {problem}")
    return data, errors


@router.post("/servizi/salva")
async def service_save(request: Request, user=Depends(get_current_user), db: Session = Depends(get_db)):
    form = {k: str(v) for k, v in (await request.form()).items()}
    service_id = form.get("id") or None
    needed = "mailwriter2.manage_services" if service_id else "mailwriter2.add_service"
    if not user.has_permission(needed):
        raise HTTPException(403, "Non hai il permesso per salvare servizi.")
    data, errors = _validate_service_form(form)
    svc = db.get(MailService, service_id) if service_id else None
    if service_id and svc is None:
        _not_found()
    if svc and svc.kind != data["kind"]:
        errors.append("Il tipo di un servizio esistente non può cambiare: creane uno nuovo.")
    if errors:
        draft = svc or MailService(id="", name=data["name"], kind=data["kind"])
        for key, value in data.items():
            setattr(draft, key, value)  # non salvato: la sessione si chiude senza commit
        return render(request, "admin/service_edit.html", _editor_context(draft, errors=errors), 422)
    if svc is None:
        sort_max = db.scalar(select(func.max(MailService.sort_order))) or 0
        svc = MailService(id=_next_id(db, data["kind"]), sort_order=sort_max + 1, disabled=False)
        db.add(svc)
    for key, value in data.items():
        setattr(svc, key, value)
    db.commit()
    app_log(db, "activity", f'Servizio "{svc.name}" ({svc.id}) salvato.', user=user)
    flash(request, f'Servizio "{svc.name}" salvato.')
    return redirect(f"/admin/servizi/{svc.id}")


@router.post("/servizi/anteprima")
async def service_preview(request: Request, user=Depends(require("mailwriter2.manage_services"))):
    """Anteprima del template con valori di esempio (nome del campo tra parentesi quadre)."""
    form = {k: str(v) for k, v in (await request.form()).items()}
    data, errors = _validate_service_form(form)
    if errors:
        return {"ok": False, "errors": errors}
    svc = MailService(id="preview", **data)
    sample = {}
    for spec in parse_fields(data["fields"]):
        if spec.type == "select" and spec.options:
            sample[spec.name] = spec.default or spec.options[0].value
        elif spec.type != "file":
            sample[spec.name] = spec.default or f"[{spec.label}]"
    try:
        mail = compose([ServiceInput(svc, sample)], action="attivazione", cc="", commerciale_address="")
    except Exception as exc:  # errori a runtime del template (es. variabile usata male)
        return {"ok": False, "errors": [f"Errore nel template: {exc}"]}
    return {"ok": True, "subject": mail.subject, "html": mail.html}


@router.post("/servizi/{service_id}/elimina")
def service_delete(
    request: Request,
    service_id: str,
    user=Depends(require("mailwriter2.manage_services")),
    db: Session = Depends(get_db),
):
    svc = db.get(MailService, service_id) or _not_found()
    if svc.builtin:
        flash(request, "I servizi predefiniti si possono solo disattivare.", "warning")
        return redirect(f"/admin/servizi/{service_id}")
    db.delete(svc)
    db.commit()
    app_log(db, "activity", f'Servizio "{svc.name}" ({svc.id}) eliminato.', user=user)
    flash(request, f'Servizio "{svc.name}" eliminato.')
    return redirect("/admin/servizi")


# --------------------------------------------------------------------------------------
# Destinatari
# --------------------------------------------------------------------------------------


@router.get("/destinatari")
def recipients(
    request: Request,
    q: str = "",
    page: int = 1,
    user=Depends(require("mailwriter2.manage_recipients")),
    db: Session = Depends(get_db),
):
    stmt = select(Recipient)
    if q.strip():
        stmt = stmt.where(Recipient.email.contains(q.strip(), autoescape=True))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = max(page, 1)
    rows = db.scalars(stmt.order_by(Recipient.send_count.desc()).limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE))
    return render(
        request,
        "admin/recipients.html",
        {"rows": list(rows), "q": q, "page": page, "pages": max(1, math.ceil(total / PAGE_SIZE)), "total": total},
    )


@router.post("/destinatari/elimina")
def recipient_delete(
    request: Request,
    email: str = Form(...),
    user=Depends(require("mailwriter2.manage_recipients")),
    db: Session = Depends(get_db),
):
    db.execute(delete(Recipient).where(Recipient.email == email))
    db.commit()
    app_log(db, "activity", f"Destinatario {email} rimosso dai suggerimenti.", user=user)
    flash(request, f"{email} non verrà più suggerito.")
    return redirect("/admin/destinatari")


# --------------------------------------------------------------------------------------
# Utenti
# --------------------------------------------------------------------------------------


@router.get("/utenti")
def users_list(request: Request, user=Depends(require("users.manage")), db: Session = Depends(get_db)):
    users = list(db.scalars(select(User).order_by(User.username)))
    return render(request, "admin/users.html", {"users": users})


@router.get("/utenti/nuovo")
def user_new(request: Request, user=Depends(require("users.manage"))):
    return render(request, "admin/user_edit.html", {"edit": None, "groups": PERMISSIONS})


@router.get("/utenti/{user_id}")
def user_edit(request: Request, user_id: int, user=Depends(require("users.manage")), db: Session = Depends(get_db)):
    edit = db.get(User, user_id)
    if edit is None:
        raise HTTPException(404, "Utente non trovato.")
    return render(request, "admin/user_edit.html", {"edit": edit, "groups": PERMISSIONS})


@router.post("/utenti/salva")
async def user_save(request: Request, user=Depends(require("users.manage")), db: Session = Depends(get_db)):
    form = await request.form()
    user_id = form.get("id")
    edit = db.get(User, int(user_id)) if user_id else None
    username = str(form.get("username", "")).strip()
    password = str(form.get("password", ""))
    role = "admin" if form.get("role") == "admin" else "user"
    permissions = sorted(p for p in form.getlist("permissions") if p in ALL_PERMISSIONS)
    is_active = form.get("is_active") == "on"

    errors = []
    if not username:
        errors.append("Lo username è obbligatorio.")
    clash = db.scalar(select(User).where(User.username == username))
    if clash and (edit is None or clash.id != edit.id):
        errors.append("Esiste già un utente con questo username.")
    if edit is None and not password and not form.get("sso_user"):
        errors.append("Imposta una password per il nuovo utente.")
    if password and len(password) < 10:
        errors.append("La password deve avere almeno 10 caratteri.")
    if edit is not None and edit.id == user.id and (role != "admin" and user.is_admin or not is_active):
        errors.append("Non puoi togliere a te stesso il ruolo di amministratore o disattivarti.")
    if errors:
        draft = {
            "id": user_id,
            "username": username,
            "role": role,
            "permissions": permissions,
            "is_active": is_active,
            "sso_user": bool(edit and edit.sso_user),
        }
        return render(
            request,
            "admin/user_edit.html",
            {"edit": edit, "draft": draft, "groups": PERMISSIONS, "errors": errors},
            422,
        )
    if edit is None:
        edit = User(username=username, sso_user=form.get("sso_user") == "on")
        db.add(edit)
    edit.username = username
    edit.role = role
    edit.permissions = permissions
    edit.is_active = is_active
    if password and not edit.sso_user:
        edit.password_hash = hash_password(password)
    db.commit()
    app_log(db, "activity", f"Utente {username} salvato.", user=user, role=role, permissions=permissions)
    flash(request, f"Utente {username} salvato.")
    return redirect("/admin/utenti")


@router.post("/utenti/{user_id}/elimina")
def user_delete(request: Request, user_id: int, user=Depends(require("users.manage")), db: Session = Depends(get_db)):
    edit = db.get(User, user_id)
    if edit is None:
        raise HTTPException(404, "Utente non trovato.")
    if edit.id == user.id:
        flash(request, "Non puoi eliminare il tuo utente.", "danger")
        return redirect("/admin/utenti")
    db.delete(edit)
    db.commit()
    app_log(db, "activity", f"Utente {edit.username} eliminato.", user=user)
    flash(request, f"Utente {edit.username} eliminato.")
    return redirect("/admin/utenti")


# --------------------------------------------------------------------------------------
# Default degli strumenti e soglie magazzino
# --------------------------------------------------------------------------------------


@router.get("/strumenti")
def tools_settings(request: Request, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if not (user.has_permission("acronis.manage") or user.has_permission("proxmox.manage_defaults")):
        raise HTTPException(403, "Non hai il permesso per accedere a questa sezione.")
    return render(
        request,
        "admin/tools_settings.html",
        {
            "acronis": "\n".join(get_setting(db, "acronis_default_clients")),
            "proxmox": "\n".join(get_setting(db, "proxmox_default_vms")),
            "thresholds": get_setting(db, "stock_thresholds"),
        },
    )


@router.post("/strumenti")
def tools_settings_save(
    request: Request,
    section: str = Form(...),
    values: str = Form(""),
    low: int = Form(1),
    medium: int = Form(2),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if section == "acronis" and user.has_permission("acronis.manage"):
        set_setting(db, "acronis_default_clients", parse_lines(values))
    elif section == "proxmox" and user.has_permission("proxmox.manage_defaults"):
        set_setting(db, "proxmox_default_vms", parse_lines(values))
    elif section == "soglie" and user.has_permission("dashboard.view"):
        if low < 0 or medium <= low:
            flash(request, "La soglia gialla deve essere maggiore di quella rossa.", "danger")
            return redirect("/admin/strumenti")
        set_setting(db, "stock_thresholds", {"low": low, "medium": medium})
    else:
        raise HTTPException(403, "Non hai il permesso per modificare questa impostazione.")
    app_log(db, "activity", f'Impostazioni "{section}" aggiornate.', user=user)
    flash(request, "Impostazioni salvate.")
    return redirect("/admin/strumenti")


# --------------------------------------------------------------------------------------
# Log applicativi
# --------------------------------------------------------------------------------------


@router.get("/log")
def logs(
    request: Request,
    channel: str = "activity",
    level: str = "",
    q: str = "",
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    allowed = {key: label for key, (label, perm) in LOG_CHANNELS.items() if user.has_permission(perm)}
    if not allowed:
        raise HTTPException(403, "Non hai il permesso per vedere i log.")
    if channel not in allowed:
        channel = next(iter(allowed))
    stmt = select(AppLog).where(AppLog.channel == channel)
    if level:
        stmt = stmt.where(AppLog.level == level)
    if q.strip():
        stmt = stmt.where(AppLog.message.contains(q.strip(), autoescape=True))
    try:
        if date_from:
            stmt = stmt.where(AppLog.timestamp >= datetime.combine(date.fromisoformat(date_from), datetime.min.time()))
        if date_to:
            stmt = stmt.where(
                AppLog.timestamp
                < datetime.combine(date.fromisoformat(date_to), datetime.min.time()) + timedelta(days=1)
            )
    except ValueError:
        flash(request, "Formato data non valido.", "warning")
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = max(page, 1)
    rows = list(db.scalars(stmt.order_by(AppLog.id.desc()).limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)))
    return render(
        request,
        "admin/logs.html",
        {
            "rows": rows,
            "channels": allowed,
            "channel": channel,
            "level": level,
            "q": q,
            "date_from": date_from,
            "date_to": date_to,
            "page": page,
            "pages": max(1, math.ceil(total / PAGE_SIZE)),
            "total": total,
        },
    )
