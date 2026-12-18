"""Applicazione FastAPI: middleware, router, gestione errori, avvio."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app import bootstrap
from app.admin import routes as admin
from app.auth import routes as auth
from app.core import db as database
from app.core.config import get_settings
from app.core.web import APP_DIR, LoginRequired, redirect, render
from app.dashboard import routes as dashboard
from app.mail import admin_routes as mail_admin
from app.mail import routes as mail
from app.tools import routes as tools

logger = logging.getLogger("mailwriter")


def _wants_json(request: Request) -> bool:
    return request.url.path.startswith("/api/") or "application/json" in request.headers.get("accept", "")


def _error(request: Request, status: int, message: str):
    if _wants_json(request):
        return JSONResponse({"ok": False, "message": message}, status_code=status)
    return render(request, "error.html", {"status": status, "message": message}, status_code=status)


def create_app(*, seed_on_startup: bool = True) -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if settings.secret_key == "change-me":
        logger.warning("SECRET_KEY non impostata: le sessioni usano una chiave di sviluppo.")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if seed_on_startup:
            await bootstrap.run()
        yield
        await database.engine.dispose()

    app = FastAPI(title=settings.app_name, docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        session_cookie="mw3_session",
        max_age=settings.session_max_age,
        same_site="lax",
        https_only=settings.session_https_only,
    )
    app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")
    for module in (auth, mail, mail_admin, dashboard, tools, admin):
        app.include_router(module.router)

    @app.exception_handler(LoginRequired)
    async def login_required(request: Request, exc: LoginRequired):
        if _wants_json(request):
            return JSONResponse({"ok": False, "message": "Sessione scaduta: accedi di nuovo."}, status_code=401)
        request.session["next"] = exc.next_url
        return redirect("/login")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        defaults = {404: "La pagina che cerchi non esiste o è stata spostata.", 405: "Operazione non consentita."}
        generic = not isinstance(exc.detail, str) or exc.detail in ("Not Found", "Method Not Allowed")
        detail = None if generic else exc.detail
        return _error(request, exc.status_code, detail or defaults.get(exc.status_code, "Si è verificato un errore."))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        fields = sorted({str(e["loc"][-1]) for e in exc.errors() if e.get("loc")})
        return _error(request, 422, "Dati mancanti o non validi" + (f": {', '.join(fields)}." if fields else "."))

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logger.exception("Errore non gestito su %s %s", request.method, request.url.path)
        return _error(request, 500, "Errore interno. Il problema è stato registrato nei log.")

    @app.get("/healthz", include_in_schema=False)
    async def healthz():
        try:
            async with database.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except Exception:
            return PlainTextResponse("database non raggiungibile", status_code=503)
        return PlainTextResponse("ok")

    return app


app = create_app()
