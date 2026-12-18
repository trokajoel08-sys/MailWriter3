"""Strato web condiviso: template Jinja, flash, CSRF, utente corrente e permessi."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.permissions import ADMIN_MENU, MENU
from app.core.security import new_token, tokens_match
from app.models import User

APP_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))

LEVEL_BADGES = {"ERROR": "red", "WARNING": "orange", "INFO": "secondary"}


def _fmt_date(value: Any) -> str:
    if value in (None, ""):
        return "—"
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    try:
        return date.fromisoformat(str(value)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return str(value)


def _level_badge(level: str) -> Markup:
    return Markup(f'<span class="badge bg-{LEVEL_BADGES.get(level, "secondary")}-lt">{escape(level)}</span>')


def _query(request: Request, **overrides: Any) -> str:
    """Querystring corrente con alcuni parametri sostituiti (paginazione, filtri)."""
    params = [(k, v) for k, v in request.query_params.multi_items() if k not in overrides]
    params += [(k, v) for k, v in overrides.items() if v not in (None, "")]
    return "?" + urlencode(params)


templates.env.filters.update(date=_fmt_date, level_badge=_level_badge)
templates.env.globals.update(MENU=MENU, ADMIN_MENU=ADMIN_MENU, query=_query, settings=get_settings())


# --------------------------------------------------------------------------------------
# Sessione, flash, CSRF
# --------------------------------------------------------------------------------------


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = new_token()
        request.session["csrf"] = token
    return token


def flash(request: Request, message: str, category: str = "success") -> None:
    request.session.setdefault("flash", []).append({"message": message, "category": category})


async def csrf_protect(request: Request) -> None:
    """Rifiuta le richieste che modificano dati senza token CSRF (campo form o header X-CSRF-Token)."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    provided = request.headers.get("x-csrf-token")
    if not provided and request.headers.get("content-type", "").startswith(
        ("application/x-www-form-urlencoded", "multipart/form-data")
    ):
        provided = (await request.form()).get("csrf_token")  # type: ignore[assignment]
    if not tokens_match(request.session.get("csrf"), provided):
        raise HTTPException(403, "Sessione scaduta o token di sicurezza non valido. Ricarica la pagina.")


# --------------------------------------------------------------------------------------
# Autenticazione e autorizzazione
# --------------------------------------------------------------------------------------


class LoginRequired(Exception):
    def __init__(self, next_url: str):
        self.next_url = next_url


async def current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    user = await db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        request.session.pop("user_id", None)
        query = f"?{request.url.query}" if request.url.query else ""
        raise LoginRequired(request.url.path + query)
    request.state.user = user
    return user


def require(*permissions: str):
    """Dipendenza: utente autenticato con almeno uno dei permessi indicati."""

    async def checker(user: User = Depends(current_user)) -> User:
        if not any(user.has_permission(p) for p in permissions):
            raise HTTPException(403, "Non hai il permesso per accedere a questa sezione.")
        return user

    return checker


def render(request: Request, template: str, context: dict[str, Any] | None = None, status_code: int = 200):
    ctx = {
        "user": getattr(request.state, "user", None),
        "csrf_token": csrf_token(request),
        "flashes": request.session.pop("flash", []),
        "path": request.url.path,
        **(context or {}),
    }
    return templates.TemplateResponse(request, template, ctx, status_code=status_code)


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)
