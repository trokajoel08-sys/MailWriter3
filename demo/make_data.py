"""Rigenera demo/demo.sql: schema attuale, servizi predefiniti e dati di esempio plausibili.

Uso:  python demo/make_data.py
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "demo" / "demo.sql"

SERVICES = ["Microsoft 365", "Hosting", "Zimbra Mail 3D", "Dominio", "Attivazione SSL", "Email Security", "OpiBox"]
OPERATORS = ["giulia.verdi@opiquad.it", "marco.colombo@opiquad.it", "admin"]
USER_SQL = (
    "INSERT INTO users (username, password_hash, role, permissions, sso_user, is_active) "
    "VALUES (?, ?, 'user', ?, {sso}, 1)"
)
RECIPIENTS = {
    "amministrazione@rossi-impianti.it": 9,
    "it@rossi-impianti.it": 6,
    "segreteria@studiobianchi.it": 5,
    "sistemi@logimarket.it": 4,
    "info@ortofrutta.it": 2,
}


def main() -> None:
    folder = Path(tempfile.mkdtemp())
    db_path = folder / "demo.db"
    os.environ.update(
        DATABASE_URL=f"sqlite:///{db_path}",
        SECRET_KEY="demo",
        ADMIN_PASSWORD="password-admin",
        SSO_LOGIN_ENABLED="false",
    )
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    from app import bootstrap

    asyncio.run(bootstrap.main())

    rnd = random.Random(7)
    now = datetime.now().replace(microsecond=0)
    iso = lambda moment: moment.strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731
    con = sqlite3.connect(db_path)
    password = con.execute("SELECT password_hash FROM users WHERE username = 'admin'").fetchone()[0]
    con.execute(
        USER_SQL.format(sso=1),
        (
            "giulia.verdi@opiquad.it",
            None,
            json.dumps(["mailwriter.use", "dashboard.view", "acronis.use", "proxmox.use"]),
        ),
    )
    con.execute(
        USER_SQL.format(sso=0),
        ("operatore", password, json.dumps(["mailwriter.use"])),
    )
    for email, count in RECIPIENTS.items():
        con.execute("INSERT INTO recipients (email, send_count) VALUES (?, ?)", (email, count))
    for day in range(0, 58):
        for _ in range(rnd.choice([0, 1, 1, 2, 3, 4])):
            stamp = now - timedelta(days=day, hours=rnd.randint(0, 8), minutes=rnd.randint(0, 59))
            services = rnd.sample(SERVICES, rnd.choice([1, 1, 2]))
            user = rnd.choice(OPERATORS)
            action = rnd.choice(["attivazione", "attivazione", "attivazione", "modifica", "disdetta"])
            context = {"username": user, "action": action, "services": services}
            con.execute(
                "INSERT INTO app_logs (timestamp, channel, level, message, context) VALUES (?, 'stats', 'INFO', ?, ?)",
                (iso(stamp - timedelta(minutes=3)), "Anteprima email generata.", json.dumps(context)),
            )
            failed = rnd.random() < 0.04
            recipient = rnd.choice(list(RECIPIENTS))
            mail = {
                "username": user,
                "recipient": recipient,
                "services": services,
                "status": "FAILED" if failed else "SUCCESS",
            }
            message = "Server SMTP non raggiungibile." if failed else "Email inviata."
            con.execute(
                "INSERT INTO app_logs (timestamp, channel, level, message, context) VALUES (?, 'mail', ?, ?, ?)",
                (iso(stamp), "ERROR" if failed else "INFO", message, json.dumps(mail)),
            )
    con.execute(
        "INSERT INTO app_logs (timestamp, channel, level, message, context) VALUES (?, 'activity', 'INFO', ?, ?)",
        (
            iso(now - timedelta(days=1)),
            'Servizio "Hosting" modificato.',
            json.dumps({"username": "admin", "service": "s-5"}),
        ),
    )
    con.execute(
        "INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)",
        ("acronis_default_clients", json.dumps(["Rossi Impianti", "Studio Bianchi", "Logimarket"])),
    )
    con.execute(
        "INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)",
        ("proxmox_default_vms", json.dumps(["rossi-dc01", "logimarket-erp"])),
    )
    con.commit()
    lines = [line for line in con.iterdump() if not line.startswith('INSERT INTO "alembic_version"')]
    con.close()
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Scritto {OUT} ({len(lines)} righe)")


if __name__ == "__main__":
    main()
