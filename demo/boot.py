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

import sys  # noqa: E402
import types  # noqa: E402

# --- Niente thread nel browser: le funzioni sincrone girano direttamente nel loop ---
import anyio.to_thread  # noqa: E402


async def _run_sync(func, *args, abandon_on_cancel=False, cancellable=None, limiter=None):
    return func(*args)


anyio.to_thread.run_sync = _run_sync


# --- SQLAlchemy async senza greenlet -------------------------------------------------
# Pyodide non ha greenlet. Il driver SQLite finto qui sotto completa ogni operazione senza
# mai sospendersi, quindi SQLAlchemy può "attendere" le coroutine eseguendole fino in fondo.


def _await_only(awaitable):
    step = awaitable.__await__()
    try:
        step.send(None)
    except StopIteration as done:
        return done.value
    raise RuntimeError("Operazione asincrona sospesa: non supportata nella demo")


async def _greenlet_spawn(fn, *args, _require_await=False, **kwargs):
    return fn(*args, **kwargs)


class _NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _install_sqlalchemy_shim() -> None:
    from sqlalchemy import util
    from sqlalchemy.util import concurrency

    shims = {
        "await_only": _await_only,
        "await_fallback": _await_only,
        "greenlet_spawn": _greenlet_spawn,
        "in_greenlet": lambda: True,
        "AsyncAdaptedLock": lambda *a, **kw: _NoLock(),
        "is_exit_exception": lambda e: not isinstance(e, Exception),
    }
    originals = {name: getattr(concurrency, name) for name in shims}
    # Alcuni moduli di SQLAlchemy hanno già copiato le funzioni originali: si sostituiscono ovunque
    for module_name, module in list(sys.modules.items()):
        if module is None or not (module_name == "sqlalchemy" or module_name.startswith("sqlalchemy.")):
            continue
        for name, original in originals.items():
            if getattr(module, name, None) is original:
                setattr(module, name, shims[name])
    concurrency.have_greenlet = True


def _install_fake_aiosqlite() -> None:
    """Modulo «aiosqlite» sopra sqlite3: stesse coroutine, ma eseguite subito, senza thread."""
    module = types.ModuleType("aiosqlite")
    for name in (
        "DatabaseError",
        "Error",
        "IntegrityError",
        "NotSupportedError",
        "OperationalError",
        "ProgrammingError",
        "sqlite_version",
        "sqlite_version_info",
    ):
        setattr(module, name, getattr(sqlite3, name))

    class Cursor:
        def __init__(self, cursor):
            self._cursor = cursor

        description = property(lambda self: self._cursor.description)
        lastrowid = property(lambda self: self._cursor.lastrowid)
        rowcount = property(lambda self: self._cursor.rowcount)

        async def execute(self, sql, parameters=()):
            self._cursor.execute(sql, parameters)
            return self

        async def executemany(self, sql, seq):
            self._cursor.executemany(sql, seq)
            return self

        async def fetchone(self):
            return self._cursor.fetchone()

        async def fetchmany(self, size=None):
            return self._cursor.fetchmany(size) if size else self._cursor.fetchmany()

        async def fetchall(self):
            return self._cursor.fetchall()

        async def close(self):
            self._cursor.close()

    class _Queue:
        """Le richieste che aiosqlite metterebbe in coda al suo thread vengono eseguite subito."""

        def put_nowait(self, item):
            future, function = item
            try:
                future.set_result(function())
            except Exception as exc:  # noqa: BLE001 - l'errore torna a chi attende il future
                future.set_exception(exc)

    class Connection:
        def __init__(self, database, **kwargs):
            kwargs.pop("loop", None)
            self._conn = sqlite3.connect(database, **kwargs)
            self._tx = _Queue()
            self._thread = types.SimpleNamespace(daemon=True)

        def __await__(self):
            return self
            yield  # pragma: no cover - rende __await__ un generatore che termina subito

        isolation_level = property(lambda self: self._conn.isolation_level)

        async def cursor(self):
            return Cursor(self._conn.cursor())

        async def execute(self, sql, parameters=()):
            return Cursor(self._conn.execute(sql, parameters))

        async def commit(self):
            self._conn.commit()

        async def rollback(self):
            self._conn.rollback()

        async def close(self):
            self._conn.close()

        async def create_function(self, *args, **kwargs):
            self._conn.create_function(*args, **kwargs)

    module.Cursor = Cursor
    module.Connection = Connection
    module.connect = lambda database, **kwargs: Connection(database, **kwargs)
    sys.modules["aiosqlite"] = module


def _install_fake_smtp() -> None:
    """aiosmtplib non serve: nella demo l'invio è sostituito da install_demo_integrations()."""
    module = types.ModuleType("aiosmtplib")

    class SMTPException(Exception):
        pass

    async def send(*args, **kwargs):
        raise SMTPException("Invio disattivato nella demo")

    module.SMTPException = SMTPException
    module.send = send
    sys.modules["aiosmtplib"] = module


_install_sqlalchemy_shim()
_install_fake_aiosqlite()
_install_fake_smtp()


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

    async def service_token(db, client=None):
        return "demo-token"

    sso.service_token = service_token

    async def search_customers(self, term):
        term = (term or "").lower()
        return [c for c in DEMO_CUSTOMERS if term in c["ragione_sociale"].lower()]

    async def get_customer(self, customer_id):
        return next((c for c in DEMO_CUSTOMERS if c["id"] == str(customer_id)), None)

    opiquad.OpiquadClient.search_customers = search_customers
    opiquad.OpiquadClient.get_customer = get_customer

    async def acronis_authenticate(self):
        return None

    async def acronis_report(self, name):
        customer = next((c for c in DEMO_CUSTOMERS if name.lower() in c["ragione_sociale"].lower()), None)
        if not customer:
            return None
        seed = int(customer["id"])
        rows = [
            {"key": "vms", "label": "Macchine virtuali", "used": seed % 5 + 2, "quota": 10},
            {"key": "servers", "label": "Server", "used": seed % 3 + 1, "quota": 5},
            {"key": "workstations", "label": "Workstation", "used": seed % 7 + 12, "quota": 25},
            {"key": "mobiles", "label": "Dispositivi mobili", "used": 0, "quota": 0},
        ]
        return {"tenant": customer["ragione_sociale"], "total": sum(r["used"] for r in rows), "workloads": rows}

    acronis.AcronisClient.authenticate = acronis_authenticate
    acronis.AcronisClient.report = acronis_report

    async def proxmox_get(self, path):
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

    async def upload_and_share(files, *args, **kwargs):
        return "https://cloud.demo.invalid/s/esempio"

    nextcloud.upload_and_share = upload_and_share

    async def no_send(mail, *args, **kwargs):
        raise IntegrationError(
            "Questa è una demo: l'email è pronta ma non viene inviata. "
            "Nell'app installata partirebbe da qui verso il destinatario."
        )

    mailer.send_mail = no_send


# --------------------------------------------------------------------------------------
# Server finto: una richiesta HTTP dalla pagina diventa una chiamata ASGI
# --------------------------------------------------------------------------------------

app = None


def start(sql: str) -> None:
    global app
    load_database(sql)
    from app.main import create_app

    install_demo_integrations()
    app = create_app(seed_on_startup=False)


def reset(sql: str) -> None:
    """Riporta il database ai dati di esempio iniziali."""
    from app.core import db

    db.engine.sync_engine.dispose()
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
