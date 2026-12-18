"""Avvio di MailWriter3 dentro Pyodide (Python nel browser) per la demo.

Gira l'app FastAPI vera su un database SQLite in memoria con dati di esempio.
Le integrazioni esterne (gestionale, Acronis, Proxmox, Nextcloud) rispondono con
dati finti e l'invio delle email è disattivato: nessuna richiesta esce dal browser.

La pagina chiama `handle(...)` per ogni richiesta HTTP, al posto di un server.
"""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
from datetime import datetime

DB_PATH = "/tmp/mailwriter-demo.db"

os.environ.update(
    {
        "DATABASE_URL": f"sqlite:///{DB_PATH}",
        "SECRET_KEY": "demo-mailwriter3-solo-nel-browser",
        "ADMIN_PASSWORD": "password-admin",
        "SMTP_HOST": "demo.invalid",
        "SSO_LOGIN_ENABLED": "false",
        "SSO_USER_EMAIL": "servizio@demo.invalid",
        "SSO_USER_PASSWORD": "demo",
        "SSO_TOTP_SECRET": "JBSWY3DPEHPK3PXP",
        "ACRONIS_CLIENT_ID": "demo",
        "ACRONIS_CLIENT_SECRET": "demo",
        "ACRONIS_DATACENTER_URL": "https://acronis.demo.invalid",
        "ACRONIS_ROOT_TENANT_ID": "demo",
        "PROXMOX_API_URL_SIZIANO": "https://pve-milano.demo.invalid",
        "PROXMOX_API_TOKEN_ID_SIZIANO": "demo",
        "PROXMOX_API_TOKEN_SECRET_SIZIANO": "demo",
        "PROXMOX_API_URL_MERATE": "https://pve-merate.demo.invalid",
        "PROXMOX_API_TOKEN_ID_MERATE": "demo",
        "PROXMOX_API_TOKEN_SECRET_MERATE": "demo",
        "NEXTCLOUD_BASE_URL": "https://cloud.demo.invalid",
        "NEXTCLOUD_USERNAME": "demo",
        "NEXTCLOUD_PASSWORD": "demo",
    }
)

# --- Export Excel non disponibile nella demo: openpyxl non viene caricato ---
import sys  # noqa: E402
import types  # noqa: E402


def _no_excel(*args, **kwargs):
    raise RuntimeError("Export Excel non disponibile nella demo")


for _name in ("openpyxl", "openpyxl.styles", "openpyxl.utils"):
    sys.modules[_name] = types.ModuleType(_name)
sys.modules["openpyxl"].Workbook = _no_excel
sys.modules["openpyxl.styles"].Font = _no_excel
sys.modules["openpyxl.utils"].get_column_letter = _no_excel

# --- Niente thread nel browser: le funzioni sincrone girano direttamente nel loop ---
import anyio.to_thread  # noqa: E402


async def _run_sync(func, *args, abandon_on_cancel=False, cancellable=None, limiter=None):
    return func(*args)


anyio.to_thread.run_sync = _run_sync


def load_database(sql: str) -> None:
    """Crea il database dai dati di esempio e sposta le date dei log a oggi."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    con.executescript(sql)
    last = con.execute("SELECT max(timestamp) FROM app_logs").fetchone()[0]
    if last:
        shift = (datetime.now() - datetime.fromisoformat(str(last)[:19])).days
        if shift > 0:
            con.execute("UPDATE app_logs SET timestamp = datetime(timestamp, ?)", (f"+{shift} days",))
            con.execute("UPDATE magazzino_logs SET timestamp = datetime(timestamp, ?)", (f"+{shift} days",))
    con.commit()
    con.close()


# --------------------------------------------------------------------------------------
# Integrazioni con dati di esempio
# --------------------------------------------------------------------------------------

DEMO_CUSTOMERS = [
    {
        "id": "101",
        "ragione_sociale": "Rossi Impianti Srl",
        "codice_cliente": "C00101",
        "partita_iva": "02345670987",
        "codice_fiscale": "02345670987",
        "full_address": "Via Roma 12, 20121 Milano (MI)",
        "email": "amministrazione@rossi-impianti.it",
        "all_emails": ["amministrazione@rossi-impianti.it", "it@rossi-impianti.it"],
        "all_phones": ["02 1234567"],
    },
    {
        "id": "102",
        "ragione_sociale": "Studio Bianchi Associati",
        "codice_cliente": "C00102",
        "partita_iva": "03456780123",
        "codice_fiscale": "03456780123",
        "full_address": "Corso Venezia 8, 20121 Milano (MI)",
        "email": "amministrazione@studiobianchi.it",
        "all_emails": ["amministrazione@studiobianchi.it", "segreteria@studiobianchi.it"],
        "all_phones": ["02 7654321"],
    },
    {
        "id": "103",
        "ragione_sociale": "Logimarket Spa",
        "codice_cliente": "C00103",
        "partita_iva": "04567890234",
        "codice_fiscale": "04567890234",
        "full_address": "Via dell'Industria 40, 23807 Merate (LC)",
        "email": "sistemi@logimarket.it",
        "all_emails": ["sistemi@logimarket.it"],
        "all_phones": ["039 998877"],
    },
    {
        "id": "104",
        "ragione_sociale": "Ortofrutta Brianza Soc. Coop.",
        "codice_cliente": "C00104",
        "partita_iva": "05678901345",
        "codice_fiscale": "05678901345",
        "full_address": "Via Valassina 3, 20811 Cesano Maderno (MB)",
        "email": "info@ortofrutta.it",
        "all_emails": ["info@ortofrutta.it", "fatture@ortofrutta.it"],
        "all_phones": [],
    },
]

DEMO_VMS = {
    "milano": {
        "pve-mi-01": [
            {
                "vmid": 101,
                "name": "rossi-dc01",
                "status": "running",
                "tags": "rossi;windows",
                "cores": 4,
                "memory": 8192,
                "disks": {"scsi0": "local-lvm:vm-101-disk-0,size=120G"},
                "description": "Domain controller Rossi Impianti",
            },
            {
                "vmid": 102,
                "name": "rossi-fs01",
                "status": "running",
                "tags": "rossi;backup",
                "cores": 2,
                "memory": 4096,
                "disks": {"scsi0": "local-lvm:vm-102-disk-0,size=80G", "scsi1": "local-lvm:vm-102-disk-1,size=1T"},
                "description": "File server",
            },
        ],
        "pve-mi-02": [
            {
                "vmid": 210,
                "name": "bianchi-gestionale",
                "status": "running",
                "tags": "bianchi;linux",
                "cores": 8,
                "memory": 16384,
                "disks": {"virtio0": "ceph:vm-210-disk-0,size=200G"},
                "description": "Gestionale studio",
            },
            {
                "vmid": 211,
                "name": "bianchi-test",
                "status": "stopped",
                "tags": "bianchi;test",
                "cores": 2,
                "memory": 2048,
                "disks": {"virtio0": "ceph:vm-211-disk-0,size=40G"},
                "description": "",
            },
        ],
    },
    "merate": {
        "pve-lc-01": [
            {
                "vmid": 301,
                "name": "logimarket-erp",
                "status": "running",
                "tags": "logimarket;linux;backup",
                "cores": 12,
                "memory": 32768,
                "disks": {"scsi0": "local-zfs:vm-301-disk-0,size=500G"},
                "description": "ERP magazzino",
            },
            {
                "vmid": 302,
                "name": "logimarket-web",
                "status": "running",
                "tags": "logimarket;web",
                "cores": 2,
                "memory": 4096,
                "disks": {"scsi0": "local-zfs:vm-302-disk-0,size=60G"},
                "description": "Sito e portale",
            },
        ],
    },
}


def install_demo_integrations() -> None:
    from app.integrations import IntegrationError, acronis, mailer, nextcloud, opiquad, proxmox, sso
    from app.routers import compose

    sso.ServiceTokenProvider.get_token = lambda self: "demo-token"

    def search_customers(self, term, page=1):
        term = (term or "").lower()
        return [c for c in DEMO_CUSTOMERS if term in c["ragione_sociale"].lower()]

    def get_customer(self, customer_id):
        return next((c for c in DEMO_CUSTOMERS if c["id"] == str(customer_id)), None)

    opiquad.OpiquadClient.search_customers = search_customers
    opiquad.OpiquadClient.get_customer = get_customer

    acronis.AcronisClient._authenticate = lambda self: None

    def acronis_report(self, name):
        customer = next((c for c in DEMO_CUSTOMERS if name.lower() in c["ragione_sociale"].lower()), None)
        if not customer:
            return None
        seed = int(customer["id"])
        rows = [
            {"key": "vms", "label": "Macchine virtuali", "used": seed % 5 + 2, "quota": 10},
            {"key": "servers", "label": "Server", "used": seed % 3 + 1, "quota": 5},
            {"key": "workstations", "label": "Workstation", "used": seed % 7 + 12, "quota": 25},
            {"key": "mobiles", "label": "Dispositivi mobili", "used": 0, "quota": None},
        ]
        return {"tenant": customer["ragione_sociale"], "total": sum(r["used"] for r in rows), "workloads": rows}

    acronis.AcronisClient.report = acronis_report

    def proxmox_get(self, path):
        nodes = DEMO_VMS.get(self.cluster.key, {})
        parts = path.strip("/").split("/")
        if parts == ["nodes"]:
            return [{"node": n} for n in nodes]
        if len(parts) == 3 and parts[2] == "qemu":
            return [
                {"vmid": v["vmid"], "name": v["name"], "status": v["status"], "tags": v["tags"]}
                for v in nodes.get(parts[1], [])
            ]
        if len(parts) == 5 and parts[4] == "config":
            vm = next((v for v in nodes.get(parts[1], []) if str(v["vmid"]) == parts[3]), None)
            if vm:
                return {
                    "cores": vm["cores"],
                    "memory": vm["memory"],
                    "tags": vm["tags"],
                    "description": vm["description"],
                    **vm["disks"],
                }
        return None

    proxmox.ProxmoxClient._get = proxmox_get
    nextcloud.NextcloudClient.upload_and_share = lambda self, files: "https://cloud.demo.invalid/s/esempio"

    def no_send(mail, settings=None):
        raise IntegrationError(
            "Questa è una demo: l'email è pronta ma non viene inviata. "
            "Nell'app installata partirebbe da qui verso il destinatario."
        )

    mailer.send_mail = no_send
    compose.send_mail = no_send


# --------------------------------------------------------------------------------------
# Server finto: una richiesta HTTP dalla pagina diventa una chiamata ASGI
# --------------------------------------------------------------------------------------

app = None


def start(sql: str) -> None:
    global app
    load_database(sql)
    from app.main import create_app

    install_demo_integrations()
    app = create_app()


def reset(sql: str) -> None:
    """Riporta il database ai dati di esempio iniziali."""
    from app import db

    db.engine.dispose()
    load_database(sql)


async def handle(method: str, path: str, query: str, headers_json: str, body) -> list:
    headers = json.loads(headers_json)
    if body is None or type(body).__name__ == "JsNull":
        payload = b""
    elif hasattr(body, "to_bytes"):  # Uint8Array arrivato da JavaScript
        payload = body.to_bytes()
    else:
        payload = bytes(body)
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "root_path": "",
        "query_string": query.encode(),
        "headers": [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in headers],
        "client": ("127.0.0.1", 50000),
        "server": ("mailwriter.demo", 443),
    }
    delivered = False
    never = asyncio.get_event_loop().create_future()

    async def receive():
        nonlocal delivered
        if not delivered:
            delivered = True
            return {"type": "http.request", "body": payload, "more_body": False}
        await never
        return {"type": "http.disconnect"}

    status = 500
    out_headers: list[list[str]] = []
    chunks: list[bytes] = []

    async def send(message):
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
            out_headers.extend([k.decode("latin-1"), v.decode("latin-1")] for k, v in message.get("headers", []))
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    return [status, json.dumps(out_headers), b"".join(chunks)]
