"""Motore dei template a blocchi; il magazzino esce dall'applicazione.

- servizi: colonne `definition` (campi e blocchi dell'email) e `version` (cache dei template);
- i servizi personalizzati scritti con i vecchi template Jinja passano alla modalità
  avanzata del builder, con gli stessi campi; i predefiniti vengono ricaricati dal seed
  all'avvio con la nuova definizione a blocchi;
- le colonne dei vecchi template vengono tolte;
- i permessi del magazzino vengono tolti agli utenti. Le tabelle del magazzino restano nel
  database (nessun dato viene cancellato) ma l'applicazione non le usa più.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-18
"""

import json
import re

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

LEGACY = ["heading", "fields", "body_template", "subject_template", "intro", "intro_footer", "remove_commerciale_cc"]
BUILTIN_IDS = {f"s-{i}" for i in range(1, 19)} | {f"e-{i}" for i in range(1, 7)}
SYSTEM = ("mese_precedente", "anno_mese_precedente", "oggi")
WIDTH = {2: "quarter", 3: "quarter", 4: "third", 5: "half", 6: "half"}


def loads(raw, default):
    if raw is None:
        return default
    if isinstance(raw, list | dict):
        return raw
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return default


def plain(html: str | None) -> str:
    text = re.sub(r"(?i)<br\s*/?>", "\n", html or "")
    return re.sub(r"<[^>]+>", "", text).strip()


def field_id(name: str) -> str:
    value = re.sub(r"[^a-z0-9_]", "_", name.lower().replace("-", "_"))
    return value if re.match(r"^[a-z]", value) else f"f_{value}"


def convert_field(old: dict) -> dict:
    default = str(old.get("default") or "")
    for name in SYSTEM:
        default = re.sub(r"\{\{\s*" + name + r"\s*\}\}", "{{sys." + name + "}}", default)
    spec = {
        "id": field_id(str(old.get("name") or "campo")),
        "label": str(old.get("label") or old.get("name") or "Campo"),
        "type": old.get("type")
        if old.get("type") in {"text", "number", "email", "select", "textarea", "date", "file"}
        else "text",
        "width": "full" if int(old.get("col") or 6) >= 7 else WIDTH.get(int(old.get("col") or 6), "half"),
        "required": bool(old.get("required")),
        "placeholder": str(old.get("placeholder") or ""),
        "default": default,
        "help": str(old.get("help") or ""),
        "min": old.get("min"),
        "options": [
            {"value": str(o.get("value", "")), "label": str(o.get("label", ""))} for o in old.get("options") or []
        ],
    }
    show_if = old.get("show_if")
    if isinstance(show_if, dict) and show_if.get("field"):
        spec["show_if"] = {"field": field_id(show_if["field"]), "op": "equals", "value": str(show_if.get("equals", ""))}
    return spec


def upgrade() -> None:
    bind = op.get_bind()
    columns = {c["name"] for c in sa.inspect(bind).get_columns("services")}
    with op.batch_alter_table("services") as batch:
        if "definition" not in columns:
            batch.add_column(sa.Column("definition", sa.JSON))
        if "version" not in columns:
            batch.add_column(sa.Column("version", sa.Integer, nullable=False, server_default="1"))

    if "body_template" in columns:
        rows = bind.execute(
            sa.text(
                "SELECT id, heading, fields, body_template, subject_template, intro, intro_footer, "
                "remove_commerciale_cc FROM services"
            )
        ).fetchall()
        for sid, heading, fields, body, subject, intro, footer, remove_cc in rows:
            if sid in BUILTIN_IDS or not (body or "").strip():
                continue  # i predefiniti li ricarica il seed con la definizione a blocchi
            definition = {
                "heading": heading or "",
                "fields": [convert_field(f) for f in loads(fields, []) if isinstance(f, dict)],
                "blocks": [],
                "greeting": plain(intro),
                "closing": plain(footer),
                "commerciale_cc": not bool(remove_cc),
                "advanced": {"enabled": True, "body": body, "subject": subject or ""},
            }
            bind.execute(
                sa.text("UPDATE services SET definition = :d, version = version + 1 WHERE id = :i"),
                {"d": json.dumps(definition), "i": sid},
            )
        with op.batch_alter_table("services") as batch:
            for name in LEGACY:
                if name in columns:
                    batch.drop_column(name)

    for user_id, raw in bind.execute(sa.text("SELECT id, permissions FROM users")).fetchall():
        current = loads(raw, [])
        kept = [p for p in current if not str(p).startswith("magazzino.")]
        if kept != current:
            bind.execute(
                sa.text("UPDATE users SET permissions = :p WHERE id = :i"), {"p": json.dumps(kept), "i": user_id}
            )
    settings = sa.table("app_settings", sa.column("key"))
    bind.execute(settings.delete().where(settings.c.key == "stock_thresholds"))


def downgrade() -> None:
    with op.batch_alter_table("services") as batch:
        batch.drop_column("definition")
        batch.drop_column("version")
