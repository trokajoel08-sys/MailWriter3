"""Motore email: catalogo predefinito, validazione campi, anteprima via HTTP."""

import json

from sqlalchemy import select

from app.mail.fields import fields_for_action, parse_fields, validate_values
from app.mail.renderer import ServiceInput, compose
from app.models import MailService
from tests.conftest import csrf_from


def _sample(service: MailService) -> dict[str, str]:
    values = {}
    for spec in parse_fields(service.fields):
        if spec.type == "select":
            values[spec.name] = spec.options[0].value
        elif spec.type == "email":
            values[spec.name] = "test@example.com"
        elif spec.type == "number":
            values[spec.name] = "2"
        elif spec.type == "date":
            values[spec.name] = "2026-12-01"
        elif spec.type != "file":
            values[spec.name] = f"valore {spec.name}"
    return values


def test_every_builtin_service_renders(db):
    services = list(db.scalars(select(MailService)))
    assert len(services) == 24
    for svc in services:
        mail = compose([ServiceInput(svc, _sample(svc))], action="attivazione", cc="", commerciale_address="c@x.it")
        assert mail.subject, svc.id
        assert "<html" in mail.html.lower(), svc.id


def test_user_values_are_escaped(db):
    svc = db.get(MailService, "s-14")
    values = _sample(svc)
    first = next(iter(values))
    values[first] = "<script>alert(1)</script>"
    mail = compose([ServiceInput(svc, values)], action="attivazione", cc="", commerciale_address="")
    assert "<script>alert(1)</script>" not in mail.html


def test_standard_service_asks_only_note_when_modifying(db):
    svc = db.get(MailService, "s-1")
    specs = fields_for_action(parse_fields(svc.fields), kind="standard", action="disdetta")
    assert [s.name for s in specs] == ["note"]
    clean, errors = validate_values(specs, {})
    assert "note" in errors


def test_required_fields_are_reported(db):
    svc = db.get(MailService, "s-1")
    specs = parse_fields(svc.fields)
    _, errors = validate_values(specs, {})
    assert errors, "almeno un campo obbligatorio deve mancare"


def test_preview_endpoint(logged):
    response = logged.post(
        "/compose/preview",
        data={
            "sender": "noreply@opiquad.it",
            "recipient": "cliente@example.com",
            "cc": "",
            "action": "disdetta",
            "services": json.dumps({"s-14": {"note": "Disdetta dal 31/12"}}),
            "csrf_token": logged.csrf,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is True
    assert "Disdetta dal 31/12" in body["html"]


def test_preview_rejects_invalid_recipient(logged):
    response = logged.post(
        "/compose/preview",
        data={
            "sender": "a@b.it",
            "recipient": "nope",
            "action": "attivazione",
            "services": "{}",
            "csrf_token": logged.csrf,
        },
    )
    assert response.status_code == 422
    assert response.json()["errors"]["_mail"]["recipient"]


def test_exclusive_cannot_be_combined(logged):
    response = logged.post(
        "/compose/preview",
        data={
            "sender": "a@b.it",
            "recipient": "c@d.it",
            "action": "attivazione",
            "services": json.dumps({"e-1": {}, "s-14": {}}),
            "csrf_token": logged.csrf,
        },
    )
    assert response.status_code == 422
    assert "dedicata" in response.json()["message"]


def test_post_without_csrf_is_rejected(logged):
    response = logged.post("/compose/preview", data={"services": "{}"})
    assert response.status_code == 403


def test_service_editor_saves_new_service(logged, db):
    fields = [{"name": "dominio", "label": "Dominio", "type": "text", "required": True}]
    response = logged.post(
        "/admin/servizi/salva",
        data={
            "name": "Servizio prova",
            "kind": "standard",
            "body_template": "<p>{{ dominio }}</p>",
            "fields_json": json.dumps(fields),
            "csrf_token": logged.csrf,
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    svc = db.scalar(select(MailService).where(MailService.name == "Servizio prova"))
    assert svc and svc.id == "s-19"


def test_service_editor_reports_template_errors(logged):
    response = logged.post(
        "/admin/servizi/salva",
        data={
            "name": "Rotto",
            "kind": "standard",
            "body_template": "{% if %}",
            "fields_json": "[]",
            "csrf_token": logged.csrf,
        },
    )
    assert response.status_code == 422
    assert "non è stato salvato" in response.text


def test_login_page_has_csrf(client):
    assert csrf_from(client.get("/login").text)


def test_final_cc_follows_rule_and_user_choice():
    from app.mail.renderer import final_cc

    class Svc:
        def __init__(self, remove):
            self.remove_commerciale_cc = remove

    normal = [ServiceInput(Svc(False), {})]
    dedicated = [ServiceInput(Svc(True), {})]
    com = "commerciale@opiquad.it"

    assert final_cc("", normal, commerciale_address=com, include_commerciale=None) == [com]
    assert final_cc("a@x.it", dedicated, commerciale_address=com, include_commerciale=None) == ["a@x.it"]
    assert final_cc("a@x.it", dedicated, commerciale_address=com, include_commerciale=True) == [com, "a@x.it"]
    assert final_cc("Commerciale@opiquad.it, a@x.it", normal, commerciale_address=com, include_commerciale=False) == [
        "a@x.it"
    ]
    assert final_cc("a@x.it; A@x.it", normal, commerciale_address="", include_commerciale=True) == ["a@x.it"]
