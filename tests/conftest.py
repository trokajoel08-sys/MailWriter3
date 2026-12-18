"""Fixture comuni: database SQLite in memoria, client HTTP autenticato, utente admin."""

from __future__ import annotations

import os
import re

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("SSO_LOGIN_ENABLED", "false")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from app import db as database
from app.mail.catalog import sync_builtin_services
from app.models import User
from app.security import hash_password


@pytest.fixture()
def engine():
    from sqlalchemy import create_engine

    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    database.engine = eng
    database.SessionLocal.configure(bind=eng)
    database.Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def db(engine):
    session = database.SessionLocal()
    sync_builtin_services(session)
    yield session
    session.close()


@pytest.fixture()
def admin(db):
    user = User(username="admin", password_hash=hash_password("password-admin"), role="admin", permissions=[])
    db.add(user)
    db.commit()
    return user


@pytest.fixture()
def client(db):
    from app.main import app

    with TestClient(app) as c:
        yield c


def csrf_from(html: str) -> str:
    match = re.search(r'name="csrf-token" content="([^"]+)"', html)
    assert match, "token CSRF non trovato nella pagina"
    return match.group(1)


@pytest.fixture()
def logged(client, admin):
    page = client.get("/login")
    token = csrf_from(page.text)
    response = client.post(
        "/login", data={"username": "admin", "password": "password-admin", "csrf_token": token}, follow_redirects=False
    )
    assert response.status_code == 303
    client.csrf = csrf_from(client.get("/profilo").text)
    return client
