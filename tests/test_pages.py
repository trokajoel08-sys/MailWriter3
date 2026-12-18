"""Pagine e API: accesso, scrittura email, builder dei servizi, configurazione."""

import json

import pytest
from sqlalchemy import select

from app.integrations import mailer
from app.models import AppLog, Recipient, Service, User
from tests.conftest import login

pytestmark = pytest.mark.anyio

PAGES = [
    "/",
    "/dashboard",
    "/admin/servizi",
    "/admin/servizi/s-5",
    "/admin/servizi/nuovo",
    "/admin/servizi/nuovo?tipo=exclusive",
    "/admin/destinatari",
    "/admin/utenti",
    "/admin/utenti/nuovo",
    "/admin/strumenti",
    "/admin/log",
    "/strumenti/acronis",
    "/strumenti/proxmox",
    "/profilo",
]


async def test_login_required(client):
    response = await client.get("/")
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login")


async def test_wrong_password(client, admin):
    response = await login(client, "admin", "sbagliata")
    assert response.status_code == 401


async def test_all_pages_render(logged):
    for url in PAGES:
        response = await logged.get(url)
        assert response.status_code == 200, url
    assert (await logged.get("/healthz")).status_code == 200


async def test_compose_page_lists_services_in_order(logged):
    html = (await logged.get("/")).text
    assert html.index("Zimbra Mail 3D") < html.index("Microsoft 365") < html.index("XDR")
    assert "magazzino" not in html.lower()


async def test_operator_without_permission(client, db):
    from app.core.security import hash_password

    db.add(
        User(
            username="op",
            password_hash=await hash_password("password-op"),
            role="user",
            permissions=["mailwriter.use"],
        )
    )
    await db.commit()
    await login(client, "op", "password-op")
    assert (await client.get("/")).status_code == 200
    assert (await client.get("/admin/utenti")).status_code == 403


MAIL = {
    "action": "attivazione",
    "sender": "noreply@opiquad.it",
    "to": "cliente@rossi.it",
    "cc": "",
    "cliente": "Rossi Srl",
    "dominio": "rossi.it",
    "services": {"s-2": {"dominio": "rossi.it", "licenze": "3"}},
}


async def test_preview_and_send(logged, db, monkeypatch):
    preview = await logged.post("/api/mail/anteprima", json=MAIL)
    data = preview.json()
    assert data["ok"], data
    assert data["cc"] == ["commerciale@opiquad.it"]

    sent = []

    async def fake_send(mail):
        sent.append(mail)

    monkeypatch.setattr(mailer, "send_mail", fake_send)
    payload = {**MAIL, "subject": data["subject"], "html": data["html"]}
    response = await logged.post("/api/mail/invio", data={"payload": json.dumps(payload)})
    assert response.json()["ok"], response.text
    assert sent[0].to == "cliente@rossi.it" and sent[0].cc == ["commerciale@opiquad.it"]
    emails = (await db.scalars(select(Recipient.email))).all()
    assert emails == ["cliente@rossi.it"]


async def test_preview_validation(logged):
    response = await logged.post(
        "/api/mail/anteprima", json={**MAIL, "to": "non-valido", "services": {"s-2": {}, "e-1": {}}}
    )
    assert response.status_code == 422
    assert response.json()["ok"] is False


async def test_preview_without_recipient(logged):
    response = await logged.post("/api/mail/anteprima", json={**MAIL, "to": ""})
    assert response.json()["ok"], response.text


async def test_csrf_is_required(logged):
    del logged.headers["X-CSRF-Token"]
    response = await logged.post("/api/mail/anteprima", json=MAIL)
    assert response.status_code == 403


NEW_SERVICE = {
    "name": "Firewall gestito",
    "kind": "standard",
    "definition": {
        "intro": "Protezione per {{sys.cliente}}",
        "fields": [{"id": "f_modello", "label": "Modello", "type": "text", "required": True}],
        "blocks": [{"id": "b1", "type": "row", "field": "f_modello"}],
    },
}


async def test_builder_create_update_preview_delete(logged, db):
    created = (await logged.post("/api/admin/servizi", json=NEW_SERVICE)).json()
    assert created["ok"] and created["id"] == "s-19"

    preview = await logged.post(
        "/api/admin/servizi/anteprima",
        json={"service": NEW_SERVICE, "values": {"f_modello": "FG-60F"}, "cliente": "Rossi Srl"},
    )
    body = preview.json()
    assert "Protezione per Rossi Srl" in body["html"] and "FG-60F" in body["html"]

    renamed = json.loads(json.dumps(NEW_SERVICE))
    renamed["definition"]["fields"][0]["label"] = "Modello firewall"
    assert (await logged.put("/api/admin/servizi/s-19", json=renamed)).json()["ok"]
    service = await db.get(Service, "s-19")
    await db.refresh(service)
    assert service.version == 2 and service.definition["fields"][0]["label"] == "Modello firewall"

    broken = json.loads(json.dumps(NEW_SERVICE))
    broken["definition"]["blocks"][0]["field"] = "f_altro"
    response = await logged.put("/api/admin/servizi/s-19", json=broken)
    assert response.status_code == 422 and response.json()["errors"]

    assert (await logged.post("/api/admin/servizi/s-19/stato", json={"disabled": True})).json()["disabled"] is True
    assert (await logged.delete("/api/admin/servizi/s-19")).json()["ok"]
    assert (await logged.delete("/api/admin/servizi/s-1")).status_code == 422


async def test_builder_reset_and_order(logged, db):
    payload = {"name": "Zimbra", "kind": "standard", "definition": {"intro": "Testo cambiato"}}
    assert (await logged.put("/api/admin/servizi/s-1", json=payload)).json()["ok"]
    reset = (await logged.post("/api/admin/servizi/s-1/ripristina")).json()
    assert reset["name"] == "Zimbra Mail 3D" and reset["definition"]["fields"]

    assert (await logged.post("/api/admin/servizi/ordine", json={"ids": ["s-2", "s-1"]})).json()["ok"]
    rows = (await db.scalars(select(Service).where(Service.id.in_(["s-1", "s-2"])))).all()
    for row in rows:
        await db.refresh(row)
    order = {s.id: s.sort_order for s in rows}
    assert order["s-2"] < order["s-1"]


async def test_user_management(logged, db):
    response = await logged.post(
        "/admin/utenti/salva",
        data={
            "csrf_token": logged.csrf,
            "username": "giulia",
            "password": "password-lunga",
            "role": "user",
            "permissions": ["mailwriter.use", "inventato"],
            "is_active": "1",
        },
    )
    assert response.status_code == 303
    user = await db.scalar(select(User).where(User.username == "giulia"))
    assert user.permissions == ["mailwriter.use"]
    short = await logged.post(
        "/admin/utenti/salva", data={"csrf_token": logged.csrf, "username": "x", "password": "corta"}
    )
    assert short.status_code == 422


async def test_logs_page_filters(logged, db):
    db.add(AppLog(channel="activity", level="ERROR", message="Errore di prova", context={"username": "admin"}))
    await db.commit()
    html = (await logged.get("/admin/log?channel=activity&level=ERROR")).text
    assert "Errore di prova" in html


async def test_field_actions_in_modifica(logged):
    definition = {
        "fields": [
            {"id": "utente", "label": "Utente", "actions": ["attivazione", "modifica"]},
            {"id": "piano", "label": "Piano"},
        ],
        "blocks": [
            {"id": "b1", "type": "row", "field": "utente"},
            {"id": "b2", "type": "row", "field": "piano"},
        ],
    }
    response = await logged.post(
        "/api/admin/servizi/anteprima",
        json={
            "service": {"name": "Prova operazioni", "kind": "standard", "definition": definition},
            "values": {"utente": "mario", "piano": "Gold", "note": "Cambio password"},
            "action": "modifica",
        },
    )
    html = response.json()["html"]
    assert "mario" in html and "Cambio password" in html and "Gold" not in html
