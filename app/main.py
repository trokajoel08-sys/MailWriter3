"""Applicazione FastAPI: middleware, router, gestione errori."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app import db as database
from app.config import get_settings
from app.domain import DomainError
from app.routers import admin, auth, compose, dashboard, magazzino, tools
from app.web import BASE_DIR, LoginRequired, redirect, render

logger = logging.getLogger("mailwriter")


def _wants_json(request: Request) -> bool:
    return (
        request.url.path.startswith("/api/")
        or "/api/" in request.url.path
        or "application/json" in request.headers.get("accept", "")
        or request.headers.get("x-requested-with") == "fetch"
    )


def _error(request: Request, status: int, message: str):
    if _wants_json(request):
        return JSONResponse({"ok": False, "message": message}, status_code=status)
    return render(request, "error.html", {"status": status, "message": message}, status_code=status)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if settings.secret_key == "change-me":
        logger.warning("SECRET_KEY non impostata: le sessioni usano una chiave di sviluppo.")

    app = FastAPI(title=settings.app_name, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        session_cookie="mw3_session",
        max_age=settings.session_max_age,
        same_site="lax",
        https_only=settings.session_https_only,
    )
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    for module in (auth, compose, dashboard, magazzino, tools, admin):
        app.include_router(module.router)

    @app.exception_handler(LoginRequired)
    async def login_required(request: Request, exc: LoginRequired):
        if _wants_json(request):
            return JSONResponse({"ok": False, "message": "Sessione scaduta: accedi di nuovo."}, status_code=401)
        request.session["next"] = exc.next_url
        return redirect("/login")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        messages = {404: "La pagina che cerchi non esiste o è stata spostata.", 405: "Operazione non consentita."}
        detail = (
            exc.detail
            if isinstance(exc.detail, str) and exc.detail not in ("Not Found", "Method Not Allowed")
            else messages.get(exc.status_code, "Si è verificato un errore.")
        )
        return _error(request, exc.status_code, detail)

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError):
        return _error(request, exc.status_code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        fields = sorted({str(e["loc"][-1]) for e in exc.errors() if e.get("loc")})
        message = "Dati mancanti o non validi" + (f": {', '.join(fields)}." if fields else ".")
        return _error(request, 422, message)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logger.exception("Errore non gestito su %s %s", request.method, request.url.path)
        return _error(request, 500, "Errore interno. Il problema è stato registrato nei log.")

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        try:
            with database.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            return PlainTextResponse("database non raggiungibile", status_code=503)
        return PlainTextResponse("ok")

    return app


app = create_app()
