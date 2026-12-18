"""Le migrazioni portano un database MailWriter2 allo schema attuale senza perdere dati."""

import json

import sqlalchemy as sa

from alembic import command
from alembic.config import Config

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
    "'[\"mailwriter.use\"]')",
]


def test_upgrade_legacy_database(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    engine = sa.create_engine(url)
    with engine.begin() as conn:
        for statement in LEGACY:
            conn.execute(sa.text(statement))

    from app.config import get_settings

    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    try:
        command.upgrade(Config("alembic.ini"), "head")
    finally:
        get_settings.cache_clear()

    with engine.connect() as conn:
        services = {r.id: r for r in conn.execute(sa.text("SELECT id, name, disabled, kind FROM services"))}
        users = conn.execute(sa.text("SELECT username, is_active, password_hash FROM users")).fetchall()
        permissions = conn.execute(sa.text("SELECT permissions FROM users")).scalar()
        tables = set(sa.inspect(conn).get_table_names())
    assert services["s-1"].name == "Zimbra (nome storico)" and services["s-1"].disabled
    assert services["e-1"].kind == "exclusive"
    assert users == [("mario", 1, "$2y$10$abc")]
    assert {"mailwriter.use", "acronis.use", "proxmox.use"} <= set(json.loads(permissions))
    assert {"app_settings", "products", "assignments", "app_logs"} <= tables
