"""Login locale, login SSO Opiquad con 2FA, logout, profilo."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import app_log
from app.config import get_settings
from app.db import get_db
from app.integrations import IntegrationError
from app.integrations.sso import SsoClient
from app.models import User
from app.permissions import first_allowed_url
from app.security import hash_password, safe_next_url, verify_password
from app.web import csrf_protect, flash, get_current_user, redirect, render

router = APIRouter(dependencies=[Depends(csrf_protect)])


def _start_session(request: Request, db: Session, user: User, how: str) -> str:
    next_url = request.session.get("next")
    request.session.clear()
    request.session["user_id"] = user.id
    user.last_login_at = datetime.now()
    db.commit()
    app_log(db, "activity", f"Accesso eseguito ({how}).", user=user)
    return safe_next_url(next_url, first_allowed_url(user))


@router.get("/login")
def login_form(request: Request, next: str | None = None):
    if request.session.get("user_id"):
        return redirect("/home")
    if next:
        request.session["next"] = safe_next_url(next)
    return render(request, "auth/login.html", {"sso_enabled": get_settings().sso_login_enabled})


@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == username.strip(), User.sso_user.is_(False)))
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        app_log(db, "activity", "Tentativo di accesso fallito.", level="WARNING", username=username.strip())
        return render(
            request,
            "auth/login.html",
            {
                "error": "Utente o password non corretti.",
                "username": username,
                "sso_enabled": get_settings().sso_login_enabled,
            },
            status_code=401,
        )
    if user.password_hash and user.password_hash.startswith("$2y$"):
        user.password_hash = hash_password(password)  # aggiorna gli hash PHP al primo accesso
    return redirect(_start_session(request, db, user, "locale"))


@router.get("/login/sso")
def sso_form(request: Request):
    return render(request, "auth/sso.html", {"step": "credentials"})


@router.post("/login/sso")
def sso_login(request: Request, email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    try:
        step = SsoClient().login(email.strip(), password)
    except IntegrationError as exc:
        app_log(db, "sso", "Login SSO rifiutato.", level="WARNING", email=email.strip())
        return render(request, "auth/sso.html", {"step": "credentials", "error": str(exc), "email": email}, 401)
    if step.access_token:
        return redirect(_finish_sso(request, db, email.strip()))
    request.session["sso_token"] = step.two_factor_token
    request.session["sso_email"] = email.strip()
    return render(request, "auth/sso.html", {"step": "code", "email": email})


@router.post("/login/sso/code")
def sso_code(request: Request, code: str = Form(...), db: Session = Depends(get_db)):
    token, email = request.session.get("sso_token"), request.session.get("sso_email")
    if not token or not email:
        flash(request, "La verifica è scaduta: inserisci di nuovo le credenziali.", "warning")
        return redirect("/login/sso")
    try:
        SsoClient().verify_two_factor(token, code)
    except IntegrationError as exc:
        return render(request, "auth/sso.html", {"step": "code", "error": str(exc), "email": email}, 401)
    return redirect(_finish_sso(request, db, email))


def _finish_sso(request: Request, db: Session, email: str) -> str:
    user = db.scalar(select(User).where(User.username == email))
    if user is None:
        template = db.scalar(select(User).where(User.username == get_settings().sso_template_user))
        user = User(
            username=email,
            sso_user=True,
            role="user",
            permissions=list(template.permissions or []) if template else ["mailwriter.use"],
        )
        db.add(user)
        db.commit()
        app_log(db, "sso", "Creato nuovo utente da SSO.", username=email)
    if not user.is_active:
        flash(request, "Il tuo utente è disattivato. Contatta un amministratore.", "danger")
        return "/login"
    return _start_session(request, db, user, "SSO")


@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if user:
        app_log(db, "activity", "Uscita.", user=user)
    request.session.clear()
    return redirect("/login")


@router.get("/profilo")
def profile(request: Request, user: User = Depends(get_current_user)):
    return render(request, "auth/profile.html")


@router.post("/profilo/password")
def change_password(
    request: Request,
    current: str = Form(""),
    new: str = Form(...),
    confirm: str = Form(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.sso_user:
        flash(request, "Gli utenti SSO cambiano la password dal portale SSO.", "warning")
    elif not verify_password(current, user.password_hash):
        flash(request, "La password attuale non è corretta.", "danger")
    elif len(new) < 10:
        flash(request, "La nuova password deve avere almeno 10 caratteri.", "danger")
    elif new != confirm:
        flash(request, "Le due password non coincidono.", "danger")
    else:
        user.password_hash = hash_password(new)
        db.commit()
        app_log(db, "activity", "Password modificata.", user=user)
        flash(request, "Password aggiornata.")
    return redirect("/profilo")
