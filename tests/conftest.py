"""Fixture comuni: database SQLite in memoria, servizi predefiniti, client HTTP autenticato."""

from __future__ import annotations

import os
import re

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789")
os.environ.setdefault("SSO_LOGIN_ENABLED", "false")
os.environ.setdefault("SMTP_HOST", "smtp.example.invalid")
os.environ.setdefault("MAIL_DEFAULT_CC", "commerciale@opiquad.it")

import httpx
import pytest

from app.core import db as database
from app.core.security import hash_password
from app.mail.seed import seed_services
from app.models import User


@pytest.fixture()
def anyio_backend():
    return "asyncio"


@pytest.fixture()
async def db():
    engine = database.configure("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(database.Base.metadata.create_all)
    async with database.SessionLocal() as session:
        await seed_services(session)
        yield session
    await engine.dispose()


@pytest.fixture()
async def admin(db):
    user = User(username="admin", password_hash=await hash_password("password-admin"), role="admin", permissions=[])
    db.add(user)
    await db.commit()
    return user


@pytest.fixture()
async def client(db):
    from app.main import create_app

    app = create_app(seed_on_startup=False)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def csrf_from(html: str) -> str:
    match = re.search(r'name="csrf[-_]token" (?:content|value)="([^"]+)"', html)
    assert match, "token CSRF non trovato nella pagina"
    return match.group(1)


async def login(client: httpx.AsyncClient, username: str, password: str) -> httpx.Response:
    token = csrf_from((await client.get("/login")).text)
    return await client.post("/login", data={"username": username, "password": password, "csrf_token": token})


@pytest.fixture()
async def logged(client, admin):
    response = await login(client, "admin", "password-admin")
    assert response.status_code == 303
    token = csrf_from((await client.get("/profilo")).text)
    client.headers["X-CSRF-Token"] = token
    client.csrf = token
    return client
