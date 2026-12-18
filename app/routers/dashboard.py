"""Dashboard: attività email e stato del magazzino in una pagina."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.domain.reports import magazzino_stats, mail_stats
from app.permissions import first_allowed_url
from app.web import get_current_user, redirect, render, require

router = APIRouter()


@router.get("/dashboard")
def dashboard(request: Request, user=Depends(require("dashboard.view")), db: Session = Depends(get_db)):
    show_magazzino = any(user.has_permission(p) for p in ("magazzino.manage_products", "magazzino.manage_assignments"))
    return render(
        request,
        "dashboard.html",
        {
            "mail": mail_stats(db),
            "magazzino": magazzino_stats(db) if show_magazzino else None,
        },
    )


@router.get("/home")
def home(user=Depends(get_current_user)):
    """Primo indirizzo utile per l'utente: usato dopo il login."""
    return redirect(first_allowed_url(user))
