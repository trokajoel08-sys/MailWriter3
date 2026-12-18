"""Tabelle di base condivise con MailWriter2.

Su un database MailWriter2 esistente le tabelle ci sono già e restano com'erano;
su un database vuoto vengono create. La stessa catena vale per entrambi i casi.

Revision ID: 0001
Revises:
Create Date: 2026-12-18
"""

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

NOW = sa.text("CURRENT_TIMESTAMP")


def _create(existing: set[str], name: str, *columns) -> None:
    if name not in existing:
        op.create_table(name, *columns, mysql_engine="InnoDB", mysql_charset="utf8mb4")


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    _create(
        existing,
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255)),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("permissions", sa.JSON),
        sa.Column("sso_user", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "recipients",
        sa.Column("email", sa.String(255), primary_key=True),
        sa.Column("send_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
        sa.Column("updated_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "services",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("disabled", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "app_logs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), primary_key=True),
        sa.Column("timestamp", sa.DateTime, server_default=NOW),
        sa.Column("channel", sa.String(255), nullable=False),
        sa.Column("level", sa.String(50), nullable=False, server_default="INFO"),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("context", sa.JSON),
        sa.Index("idx_channel", "channel"),
        sa.Index("idx_level", "level"),
        sa.Index("idx_timestamp", "timestamp"),
    )


def downgrade() -> None:
    # Un downgrade non cancella dati di produzione.
    pass
