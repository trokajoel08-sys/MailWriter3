"""Strato web condiviso: template Jinja, flash, utente corrente, permessi, CSRF."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import ASSIGNMENT_STATUSES, BILLING_CYCLES, User
from app.permissions import ADMIN_MENU, MENU
from app.security import csrf_matches, new_csrf_token

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

STATUS_BADGES = {
    "disponibile": "green",
    "usato": "teal",
    "assegnato": "blue",
    "venduto": "purple",
    "in manutenzione": "orange",
    "dismesso": "secondary",
    "active": "blue",
    "completed": "green",
    "redeemed": "purple",
    "cancelled": "secondary",
    "expiring": "orange",
    "expired": "red",
    "pending": "secondary",
    "ERROR": "red",
    "WARNING": "orange",
    "INFO": "secondary",
}

WARRANTY_STATUSES = {"active": "Attiva", "expiring": "In scadenza", "expired": "Scaduta", "pending": "Non iniziata"}


def _fmt_date(value: Any) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return value
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    return str(value)


def _fmt_money(value: Any) -> str:
    if value is None:
        return "—"
    amount = Decimal(str(value)).quantize(Decimal("0.01"))
    whole, _, cents = f"{amount:,.2f}".partition(".")
    return f"€ {whole.replace(',', '.')},{cents}"


def _nl2br(value: Any) -> Markup:
    return Markup("<br>".join(escape(str(value or "")).splitlines()))


def _status_badge(value: str, label: str | None = None) -> Markup:
    color = STATUS_BADGES.get(value, "secondary")
    text = label or {**ASSIGNMENT_STATUSES, **WARRANTY_STATUSES}.get(value, value)
    # pillola con pallino colorato, come i badge di stato dello screenshot di riferimento
    return Markup(
        f'<span class="badge badge-outline text-body mw-status"><span class="status-dot bg-{color}"></span>'
        f"{escape(text)}</span>"
    )


def _query(request: Request, **overrides: Any) -> str:
    """Ricostruisce la querystring corrente sostituendo alcuni parametri (paginazione/ordinamento)."""
    params = [(k, v) for k, v in request.query_params.multi_items() if k not in overrides]
    params += [(k, v) for k, v in overrides.items() if v not in (None, "")]
    return "?" + urlencode(params)


def section_label(path: str) -> str:
    """Pretitolo della pagina: la sezione del menu in cui si trova."""
    if path == "/" or path.startswith("/compose"):
        return "Email"
    if path.startswith("/dashboard"):
        return "Panoramica"
    if path.startswith("/profilo") or path.startswith("/profile"):
        return "Account"
    for item in [*MENU, ADMIN_MENU]:
        if item.children and item.is_active(path):
            return item.label
    return ""


def _short_name(name: str) -> str:
    """Nome breve per i riquadri: "XDR – Extended Detection & Response" diventa "XDR"."""
    return name.split(" – ", 1)[0].strip() or name


templates.env.filters.update(
    short_name=_short_name, date=_fmt_date, money=_fmt_money, nl2br=_nl2br, status_badge=_status_badge
)
templates.env.globals.update(
    MENU=MENU,
    ADMIN_MENU=ADMIN_MENU,
    section_label=section_label,
    STATUS_BADGES=STATUS_BADGES,
    BILLING_CYCLES=BILLING_CYCLES,
    ASSIGNMENT_STATUSES=ASSIGNMENT_STATUSES,
    WARRANTY_STATUSES=WARRANTY_STATUSES,
    query=_query,
    zip=zip,
    settings=get_settings(),
)


# --------------------------------------------------------------------------------------
# Sessione, flash, CSRF
# --------------------------------------------------------------------------------------


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = new_csrf_token()
        request.session["csrf"] = token
    return token


def flash(request: Request, message: str, category: str = "success") -> None:
    request.session.setdefault("flash", []).append({"message": message, "category": category})


def pop_flashes(request: Request) -> list[dict[str, str]]:
    return request.session.pop("flash", [])


async def csrf_protect(request: Request) -> None:
    """Rifiuta POST/PUT/PATCH/DELETE senza token CSRF valido (campo form o header X-CSRF-Token)."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    provided = request.headers.get("x-csrf-token")
    if not provided:
        content_type = request.headers.get("content-type", "")
        if content_type.startswith(("application/x-www-form-urlencoded", "multipart/form-data")):
            form = await request.form()
            provided = form.get("csrf_token")  # type: ignore[assignment]
    if not csrf_matches(request.session.get("csrf"), provided):
        raise HTTPException(
            status_code=403, detail="Sessione scaduta o token di sicurezza non valido. Ricarica la pagina."
        )


# --------------------------------------------------------------------------------------
# Autenticazione e autorizzazione
# --------------------------------------------------------------------------------------


class LoginRequired(Exception):
    def __init__(self, next_url: str):
        self.next_url = next_url


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        request.session.pop("user_id", None)
        if request.url.path.startswith("/api/"):
            raise HTTPException(status_code=401, detail="Autenticazione richiesta.")
        raise LoginRequired(request.url.path + (f"?{request.url.query}" if request.url.query else ""))
    request.state.user = user
    return user


def require(permission: str):
    """Dipendenza FastAPI: utente autenticato con il permesso indicato."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if not user.has_permission(permission):
            raise HTTPException(status_code=403, detail="Non hai il permesso per accedere a questa sezione.")
        return user

    return checker


def render(request: Request, template: str, context: dict[str, Any] | None = None, status_code: int = 200):
    ctx = {
        "request": request,
        "user": getattr(request.state, "user", None),
        "csrf_token": csrf_token(request),
        "flashes": pop_flashes(request),
        "path": request.url.path,
    }
    ctx.update(context or {})
    return templates.TemplateResponse(request, template, ctx, status_code=status_code)


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)
