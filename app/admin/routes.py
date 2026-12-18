"""Configurazione: destinatari, utenti e permessi, default strumenti, log attività."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import log_event
from app.core.db import get_db
from app.core.permissions import ALL_PERMISSIONS, LOG_CHANNELS, PERMISSIONS
from app.core.security import hash_password
from app.core.store import get_setting, parse_lines, set_setting
from app.core.web import csrf_protect, current_user, flash, redirect, render, require
from app.models import AppLog, Recipient, User

router = APIRouter(prefix="/admin", dependencies=[Depends(csrf_protect)])
PAGE_SIZE = 50


# --------------------------------------------------------------------------------------
# Destinatari
# --------------------------------------------------------------------------------------


@router.get("/destinatari")
async def recipients(
    request: Request,
    q: str = "",
    page: int = 1,
    user: User = Depends(require("mailwriter2.manage_recipients")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Recipient)
    if q.strip():
        stmt = stmt.where(Recipient.email.contains(q.strip().lower(), autoescape=True))
    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = max(page, 1)
    rows = (
        await db.scalars(
            stmt.order_by(Recipient.send_count.desc(), Recipient.email).limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)
        )
    ).all()
    pages = max(1, math.ceil(total / PAGE_SIZE))
    return render(
        request,
        "admin/recipients.html",
        {"rows": rows, "q": q, "page": page, "pages": pages, "total": total},
    )


@router.post("/destinatari/elimina")
async def recipient_delete(
    request: Request,
    email: str = Form(...),
    user: User = Depends(require("mailwriter2.manage_recipients")),
    db: AsyncSession = Depends(get_db),
):
    row = await db.get(Recipient, email)
    if row:
        await db.delete(row)
        await db.commit()
        await log_event(db, "activity", "Destinatario rimosso dallo storico.", user=user, email=email)
        flash(request, f"{email} rimosso dallo storico.")
    return redirect("/admin/destinatari")


# --------------------------------------------------------------------------------------
# Utenti e permessi
# --------------------------------------------------------------------------------------


@router.get("/utenti")
async def users_list(
    request: Request, user: User = Depends(require("users.manage")), db: AsyncSession = Depends(get_db)
):
    rows = (await db.scalars(select(User).order_by(User.username))).all()
    return render(request, "admin/users.html", {"rows": rows})


def _user_form(request: Request, target: User | None, error: str | None = None, status: int = 200, **values):
    return render(
        request,
        "admin/user_edit.html",
        {"target": target, "groups": PERMISSIONS, "error": error, "values": values},
        status,
    )


@router.get("/utenti/nuovo")
async def user_new(request: Request, user: User = Depends(require("users.manage"))):
    return _user_form(request, None)


@router.get("/utenti/{user_id}")
async def user_edit(
    request: Request, user_id: int, user: User = Depends(require("users.manage")), db: AsyncSession = Depends(get_db)
):
    target = await db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "Utente non trovato.")
    return _user_form(request, target)


@router.post("/utenti/salva")
async def user_save(
    request: Request, user: User = Depends(require("users.manage")), db: AsyncSession = Depends(get_db)
):
    form = await request.form()
    user_id = str(form.get("id") or "")
    target = await db.get(User, int(user_id)) if user_id.isdigit() else None
    username = str(form.get("username") or "").strip()
    password = str(form.get("password") or "")
    role = "admin" if form.get("role") == "admin" else "user"
    permissions = sorted(p for p in form.getlist("permissions") if p in ALL_PERMISSIONS)
    is_active = form.get("is_active") == "1"
    values = {"username": username, "role": role, "permissions": permissions, "is_active": is_active}

    if target is None:
        if not username:
            return _user_form(request, None, "Indica il nome utente.", 422, **values)
        if await db.scalar(select(User).where(User.username == username)):
            return _user_form(request, None, "Esiste già un utente con questo nome.", 422, **values)
        if len(password) < 10:
            return _user_form(request, None, "La password deve avere almeno 10 caratteri.", 422, **values)
        target = User(username=username, sso_user=False)
        db.add(target)
    elif target.id == user.id and (role != "admin" or not is_active) and user.is_admin:
        return _user_form(request, target, "Non puoi togliere a te stesso il ruolo admin o disattivarti.", 422)
    if password:
        if target.sso_user:
            return _user_form(request, target, "Gli utenti SSO non hanno una password locale.", 422)
        if len(password) < 10:
            return _user_form(request, target, "La password deve avere almeno 10 caratteri.", 422)
        target.password_hash = await hash_password(password)
    target.role = role
    target.permissions = permissions
    target.is_active = is_active
    await db.commit()
    await log_event(db, "activity", f'Utente "{target.username}" salvato.', user=user, target=target.username)
    flash(request, f"Utente {target.username} salvato.")
    return redirect("/admin/utenti")


@router.post("/utenti/{user_id}/elimina")
async def user_delete(
    request: Request, user_id: int, user: User = Depends(require("users.manage")), db: AsyncSession = Depends(get_db)
):
    target = await db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "Utente non trovato.")
    if target.id == user.id:
        flash(request, "Non puoi eliminare il tuo utente.", "danger")
        return redirect("/admin/utenti")
    await db.delete(target)
    await db.commit()
    await log_event(db, "activity", f'Utente "{target.username}" eliminato.', user=user)
    flash(request, f"Utente {target.username} eliminato.")
    return redirect("/admin/utenti")


# --------------------------------------------------------------------------------------
# Default degli strumenti
# --------------------------------------------------------------------------------------

TOOL_SETTINGS = {
    "acronis": ("acronis_default_clients", "acronis.manage"),
    "proxmox": ("proxmox_default_vms", "proxmox.manage_defaults"),
}


@router.get("/strumenti")
async def tools_settings(
    request: Request,
    user: User = Depends(require("acronis.manage", "proxmox.manage_defaults")),
    db: AsyncSession = Depends(get_db),
):
    return render(
        request,
        "admin/tools_settings.html",
        {
            "acronis": "\n".join(await get_setting(db, "acronis_default_clients")),
            "proxmox": "\n".join(await get_setting(db, "proxmox_default_vms")),
        },
    )


@router.post("/strumenti")
async def tools_settings_save(
    request: Request,
    section: str = Form(...),
    values: str = Form(""),
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    key, permission = TOOL_SETTINGS.get(section, ("", ""))
    if not key or not user.has_permission(permission):
        raise HTTPException(403, "Non hai il permesso per modificare questa impostazione.")
    items = parse_lines(values)
    await set_setting(db, key, items)
    await log_event(db, "activity", f"Default {section} aggiornati.", user=user, count=len(items))
    flash(request, "Impostazioni salvate.")
    return redirect("/admin/strumenti")


# --------------------------------------------------------------------------------------
# Log
# --------------------------------------------------------------------------------------


@router.get("/log")
async def logs(
    request: Request,
    channel: str = "activity",
    level: str = "",
    q: str = "",
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    allowed = {key: label for key, (label, perm) in LOG_CHANNELS.items() if user.has_permission(perm)}
    if not allowed:
        raise HTTPException(403, "Non hai il permesso per vedere i log.")
    if channel not in allowed:
        channel = next(iter(allowed))
    stmt = select(AppLog).where(AppLog.channel == channel)
    if level in ("INFO", "WARNING", "ERROR"):
        stmt = stmt.where(AppLog.level == level)
    if q.strip():
        stmt = stmt.where(AppLog.message.contains(q.strip(), autoescape=True))
    try:
        if date_from:
            stmt = stmt.where(AppLog.timestamp >= datetime.combine(date.fromisoformat(date_from), datetime.min.time()))
        if date_to:
            end = datetime.combine(date.fromisoformat(date_to), datetime.min.time()) + timedelta(days=1)
            stmt = stmt.where(AppLog.timestamp < end)
    except ValueError:
        flash(request, "Formato data non valido.", "warning")
    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = max(page, 1)
    rows = (await db.scalars(stmt.order_by(AppLog.id.desc()).limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE))).all()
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
