"""Schema di partenza identico a MailWriter2.

Su un database MailWriter2 esistente le tabelle ci sono già e vengono lasciate com'erano;
su un database vuoto vengono create. Così la stessa catena di migrazioni vale per entrambi.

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


def _create(existing: set[str], name: str, *columns, **kw) -> None:
    if name not in existing:
        op.create_table(name, *columns, mysql_engine="InnoDB", mysql_charset="utf8mb4", **kw)


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())

    _create(
        existing,
        "customers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("opiquad_customer_id", sa.String(255), unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("contact_info", sa.Text),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "product_types",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "products",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("serial_number", sa.String(255), nullable=False, unique=True),
        sa.Column("product_type_id", sa.Integer, sa.ForeignKey("product_types.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="disponibile"),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
        sa.Column("updated_at", sa.DateTime, server_default=NOW),
        sa.Index("idx_status", "status"),
    )
    _create(
        existing,
        "assignments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_id", sa.Integer, sa.ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assignment_type", sa.String(20), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("billing_cycle", sa.String(20), nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
        sa.Column("updated_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "attributes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("product_type_id", sa.Integer, sa.ForeignKey("product_types.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attribute_name", sa.String(100), nullable=False),
        sa.UniqueConstraint("product_type_id", "attribute_name", name="unique_attribute_per_type"),
    )
    _create(
        existing,
        "product_attribute_values",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attribute_id", sa.Integer, sa.ForeignKey("attributes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("value", sa.String(255), nullable=False),
        sa.UniqueConstraint("product_id", "attribute_id", name="unique_product_attribute"),
    )
    _create(
        existing,
        "warranty_types",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("description", sa.Text),
        sa.Column("duration_months", sa.Integer, server_default="0"),
        sa.Column("provider", sa.String(255)),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "product_warranties",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("product_id", sa.Integer, sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "warranty_type_id", sa.Integer, sa.ForeignKey("warranty_types.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime, server_default=NOW),
        sa.Column("updated_at", sa.DateTime, server_default=NOW),
    )
    _create(
        existing,
        "magazzino_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("timestamp", sa.DateTime, server_default=NOW),
        sa.Column("user_id", sa.Integer),
        sa.Column("username", sa.String(255)),
        sa.Column("action", sa.String(255), nullable=False),
        sa.Column("target_type", sa.String(100)),
        sa.Column("target_id", sa.Integer),
        sa.Column("details", sa.JSON),
        sa.Index("idx_action", "action"),
        sa.Index("idx_target", "target_type", "target_id"),
        sa.Index("idx_user", "user_id"),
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
    # Non si cancellano dati di produzione con un downgrade.
    pass
