"""Le migrazioni portano un database MailWriter2 allo schema attuale senza perdere dati."""

import json

import pytest
import sqlalchemy as sa

from alembic import command
from alembic.config import Config
from app.core.config import get_settings

LEGACY = [
    "CREATE TABLE services (id VARCHAR(50) PRIMARY KEY, name VARCHAR(255) NOT NULL, "
    "disabled BOOLEAN NOT NULL DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)",
    "CREATE TABLE exclusive_services (id VARCHAR(50) PRIMARY KEY, name VARCHAR(255) NOT NULL, "
    "disabled BOOLEAN NOT NULL DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)",
    "CREATE TABLE users (id INTEGER PRIMARY KEY, username VARCHAR(255) NOT NULL UNIQUE, password_hash VARCHAR(255), "
    "role VARCHAR(50) NOT NULL, permissions JSON, sso_user BOOLEAN NOT NULL DEFAULT 0, "
    "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)",
    "INSERT INTO services (id, name, disabled) VALUES ('s-1', 'Zimbra (nome storico)', 1), ('s-2', 'Microsoft 365', 0)",
    "INSERT INTO exclusive_services (id, name, disabled) VALUES ('e-1', 'Comunicazione libera', 0)",
    "INSERT INTO users (username, password_hash, role, permissions) VALUES ('mario', '$2y$10$abc', 'user', "
    "'[\"mailwriter.use\", \"magazzino.view\"]')",
]


@pytest.fixture()
def legacy_db(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    engine = sa.create_engine(url)
    with engine.begin() as conn:
        for statement in LEGACY:
            conn.execute(sa.text(statement))
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    yield engine
    get_settings.cache_clear()
    engine.dispose()


def test_upgrade_mailwriter2_database(legacy_db):
    command.upgrade(Config("alembic.ini"), "head")
    with legacy_db.connect() as conn:
        services = {r.id: r for r in conn.execute(sa.text("SELECT id, name, disabled, kind, version FROM services"))}
        user = conn.execute(sa.text("SELECT username, is_active, password_hash, permissions FROM users")).one()
        columns = {c["name"] for c in sa.inspect(conn).get_columns("services")}
    assert services["s-1"].name == "Zimbra (nome storico)" and services["s-1"].disabled
    assert services["e-1"].kind == "exclusive"
    assert {"definition", "version"} <= columns and "body_template" not in columns
    assert (user.username, user.is_active, user.password_hash) == ("mario", 1, "$2y$10$abc")
    permissions = set(json.loads(user.permissions))
    assert {"mailwriter.use", "acronis.use", "proxmox.use"} <= permissions
    assert not any(p.startswith("magazzino.") for p in permissions)


def test_fresh_database(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'new.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    try:
        command.upgrade(Config("alembic.ini"), "head")
        engine = sa.create_engine(url)
        with engine.connect() as conn:
            tables = set(sa.inspect(conn).get_table_names())
        engine.dispose()
    finally:
        get_settings.cache_clear()
    assert {"users", "services", "recipients", "app_logs", "app_settings", "alembic_version"} <= tables


@pytest.mark.anyio
async def test_import_legacy_settings(db, tmp_path):
    from app.core.store import get_setting
    from app.import_legacy import run

    (tmp_path / "default_clients.json").write_text('["Rossi Srl", " ", "Verdi Spa"]', encoding="utf-8")
    assert await run(str(tmp_path)) == 0
    assert await get_setting(db, "acronis_default_clients") == ["Rossi Srl", "Verdi Spa"]
