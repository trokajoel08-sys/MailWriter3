"""Accesso locale, accesso SSO Opiquad con 2FA, uscita e profilo."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import log_event
from app.core.config import get_settings
from app.core.db import get_db
from app.core.permissions import first_allowed_url
from app.core.security import hash_password, safe_next_url, verify_password
from app.core.web import csrf_protect, current_user, flash, redirect, render
from app.integrations import IntegrationError
from app.integrations.sso import SsoClient
from app.models import User

router = APIRouter(dependencies=[Depends(csrf_protect)])


async def _start_session(request: Request, db: AsyncSession, user: User, how: str) -> str:
    next_url = request.session.get("next")
    request.session.clear()
    request.session["user_id"] = user.id
    user.last_login_at = datetime.now()
    await db.commit()
    await log_event(db, "activity", f"Accesso eseguito ({how}).", user=user)
    return safe_next_url(next_url, first_allowed_url(user))


def _login_page(request: Request, status: int = 200, **ctx):
    return render(request, "auth/login.html", {"sso_enabled": get_settings().sso_login_enabled, **ctx}, status)


@router.get("/login")
async def login_form(request: Request, next: str | None = None):
    if request.session.get("user_id"):
        return redirect("/home")
    if next:
        request.session["next"] = safe_next_url(next)
    return _login_page(request)


@router.post("/login")
async def login(
    request: Request, username: str = Form(...), password: str = Form(...), db: AsyncSession = Depends(get_db)
):
    username = username.strip()
    user = await db.scalar(select(User).where(User.username == username, User.sso_user.is_(False)))
    if user is None or not user.is_active or not await verify_password(password, user.password_hash):
        await log_event(db, "activity", "Tentativo di accesso fallito.", level="WARNING", username=username)
        return _login_page(request, 401, error="Utente o password non corretti.", username=username)
    if user.password_hash and user.password_hash.startswith("$2y$"):
        user.password_hash = await hash_password(password)  # aggiorna gli hash PHP al primo accesso
    return redirect(await _start_session(request, db, user, "locale"))


@router.get("/login/sso")
async def sso_form(request: Request):
    if not get_settings().sso_login_enabled:
        return redirect("/login")
    return render(request, "auth/sso.html", {"step": "credentials"})


@router.post("/login/sso")
async def sso_login(
    request: Request, email: str = Form(...), password: str = Form(...), db: AsyncSession = Depends(get_db)
):
    email = email.strip()
    if not get_settings().sso_login_enabled:
        return redirect("/login")
    try:
        step = await SsoClient().login(email, password)
    except IntegrationError as exc:
        await log_event(db, "sso", "Login SSO rifiutato.", level="WARNING", email=email)
        return render(request, "auth/sso.html", {"step": "credentials", "error": str(exc), "email": email}, 401)
    if step.access_token:
        return redirect(await _finish_sso(request, db, email))
    request.session["sso_token"] = step.two_factor_token
    request.session["sso_email"] = email
    return render(request, "auth/sso.html", {"step": "code", "email": email})


@router.post("/login/sso/codice")
async def sso_code(request: Request, code: str = Form(...), db: AsyncSession = Depends(get_db)):
    token, email = request.session.get("sso_token"), request.session.get("sso_email")
    if not token or not email:
        flash(request, "La verifica è scaduta: inserisci di nuovo le credenziali.", "warning")
        return redirect("/login/sso")
    try:
        await SsoClient().verify_two_factor(token, code)
    except IntegrationError as exc:
        return render(request, "auth/sso.html", {"step": "code", "error": str(exc), "email": email}, 401)
    return redirect(await _finish_sso(request, db, email))


async def _finish_sso(request: Request, db: AsyncSession, email: str) -> str:
    user = await db.scalar(select(User).where(User.username == email))
    if user is None:
        template = await db.scalar(select(User).where(User.username == get_settings().sso_template_user))
        user = User(
            username=email,
            sso_user=True,
            role="user",
            permissions=list(template.permissions or []) if template else ["mailwriter.use"],
            is_active=True,
        )
        db.add(user)
        await db.commit()
        await log_event(db, "sso", "Creato nuovo utente da SSO.", username=email)
    if not user.is_active:
        request.session.clear()
        flash(request, "Il tuo utente è disattivato. Contatta un amministratore.", "danger")
        return "/login"
    return await _start_session(request, db, user, "SSO")


@router.get("/home")
async def home(user: User = Depends(current_user)):
    return redirect(first_allowed_url(user))


@router.post("/logout")
async def logout(request: Request, db: AsyncSession = Depends(get_db)):
    user_id = request.session.get("user_id")
    user = await db.get(User, user_id) if user_id else None
    if user:
        await log_event(db, "activity", "Uscita.", user=user)
    request.session.clear()
    return redirect("/login")


@router.get("/profilo")
async def profile(request: Request, user: User = Depends(current_user)):
    return render(request, "auth/profile.html")


@router.post("/profilo/password")
async def change_password(
    request: Request,
    current: str = Form(""),
    new: str = Form(...),
    confirm: str = Form(...),
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.sso_user:
        flash(request, "Gli utenti SSO cambiano la password dal portale SSO.", "warning")
    elif not await verify_password(current, user.password_hash):
        flash(request, "La password attuale non è corretta.", "danger")
    elif len(new) < 10:
        flash(request, "La nuova password deve avere almeno 10 caratteri.", "danger")
    elif new != confirm:
        flash(request, "Le due password non coincidono.", "danger")
    else:
        user.password_hash = await hash_password(new)
        await db.commit()
        await log_event(db, "activity", "Password modificata.", user=user)
        flash(request, "Password aggiornata.")
    return redirect("/profilo")
