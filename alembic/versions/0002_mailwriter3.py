"""Novità di MailWriter3.

- servizi email descritti nel database (campi, testi, ordine) e comunicazioni dedicate
  unite nella tabella `services` (kind = 'exclusive');
- utenti disattivabili e data dell'ultimo accesso;
- tabella `app_settings` al posto dei file JSON in storage/config;
- permessi nuovi dati agli utenti esistenti, così nessuno perde l'accesso che aveva:
  la pagina email era pubblica e gli strumenti erano aperti a chiunque avesse fatto login.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-18
"""

import json

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SERVICE_COLUMNS = [
    sa.Column("kind", sa.String(20), nullable=False, server_default="standard"),
    sa.Column("heading", sa.String(255)),
    sa.Column("fields", sa.JSON),
    sa.Column("body_template", sa.Text),
    sa.Column("subject_template", sa.String(500)),
    sa.Column("intro", sa.Text),
    sa.Column("intro_footer", sa.Text),
    sa.Column("remove_commerciale_cc", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),
    sa.Column("builtin", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("updated_at", sa.DateTime),
]
USER_COLUMNS = [
    sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
    sa.Column("last_login_at", sa.DateTime),
]


def _add_missing(table: str, columns: list[sa.Column]) -> None:
    present = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
    missing = [c for c in columns if c.name not in present]
    if missing:
        with op.batch_alter_table(table) as batch:
            for column in missing:
                batch.add_column(column)


def upgrade() -> None:
    bind = op.get_bind()
    _add_missing("services", SERVICE_COLUMNS)
    _add_missing("users", USER_COLUMNS)

    tables = set(sa.inspect(bind).get_table_names())
    if "app_settings" not in tables:
        op.create_table(
            "app_settings",
            sa.Column("key", sa.String(100), primary_key=True),
            sa.Column("value", sa.JSON),
            sa.Column("updated_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            mysql_engine="InnoDB",
            mysql_charset="utf8mb4",
        )

    # Le comunicazioni dedicate di MailWriter2 diventano servizi con kind = 'exclusive'
    if "exclusive_services" in tables:
        bind.execute(
            sa.text(
                "INSERT INTO services "
                "(id, name, disabled, kind, sort_order, builtin, remove_commerciale_cc, created_at) "
                "SELECT e.id, e.name, e.disabled, 'exclusive', 100, 0, 0, e.created_at FROM exclusive_services e "
                "WHERE e.id NOT IN (SELECT id FROM services)"
            )
        )

    # Ordine iniziale: quello numerico degli id (s-1, s-2, ... poi e-1, e-2, ...)
    rows = bind.execute(sa.text("SELECT id, kind FROM services")).fetchall()

    def number(service_id: str) -> int:
        tail = service_id.split("-")[-1]
        return int(tail) if tail.isdigit() else 999

    for service_id, kind in rows:
        bind.execute(
            sa.text("UPDATE services SET sort_order = :o WHERE id = :i"),
            {"o": number(service_id) + (100 if kind == "exclusive" else 0), "i": service_id},
        )

    _grant_new_permissions(bind)


# Permessi nati con MailWriter3: chi usava già quelle funzioni li riceve in automatico
ALWAYS_GRANTED = ["mailwriter.use", "acronis.use", "proxmox.use"]
GRANTED_WITH = {"magazzino.export": "magazzino.manage_products"}


def _grant_new_permissions(bind) -> None:
    for user_id, raw in bind.execute(sa.text("SELECT id, permissions FROM users")).fetchall():
        try:
            current = raw if isinstance(raw, list) else json.loads(raw or "[]")
        except (TypeError, ValueError):
            current = []
        updated = list(dict.fromkeys([*current, *ALWAYS_GRANTED]))
        updated += [new for new, old in GRANTED_WITH.items() if old in updated and new not in updated]
        if updated != current:
            bind.execute(
                sa.text("UPDATE users SET permissions = :p WHERE id = :i"), {"p": json.dumps(updated), "i": user_id}
            )


def downgrade() -> None:
    op.drop_table("app_settings")
    with op.batch_alter_table("users") as batch:
        for column in USER_COLUMNS:
            batch.drop_column(column.name)
    with op.batch_alter_table("services") as batch:
        for column in SERVICE_COLUMNS:
            batch.drop_column(column.name)
