"""Motore dei template: definizioni predefinite, token, visibilità, formattazione, modalità avanzata."""

from datetime import date

from app.mail.engine import CompiledService, check_advanced, system_values
from app.mail.schema import Definition, check_definition, validate_values
from app.mail.seed import SERVICES, builtin_definition

SYSTEM = system_values(cliente="Rossi Srl", dominio="rossi.it", today=date(2026, 3, 15))


def service(sid: str) -> CompiledService:
    spec = next(s for s in SERVICES if s["id"] == sid)
    return CompiledService(
        spec["name"],
        "exclusive" if sid.startswith("e-") else "standard",
        Definition.model_validate(builtin_definition(spec)),
    )


def test_seed_has_18_services_and_6_communications():
    assert sum(1 for s in SERVICES if s["id"].startswith("s-")) == 18
    assert sum(1 for s in SERVICES if s["id"].startswith("e-")) == 6
    names = [s["name"] for s in SERVICES]
    assert "XDR – Extended Detection & Response" in names
    assert "OpiBox" in names


def test_every_builtin_definition_is_valid():
    for spec in SERVICES:
        defn = Definition.model_validate(builtin_definition(spec))
        assert check_definition(defn) == [], spec["id"]


def test_system_values_previous_month():
    assert SYSTEM["mese_precedente"] == "Febbraio"
    assert SYSTEM["anno_mese_precedente"] == "2026"
    assert SYSTEM["oggi"] == "15/03/2026"


def test_numbers_with_units_and_select_suffix():
    out = service("s-9").render(
        {"u_rack": "2", "potenza": "1500", "banda": "100", "banda_unit": "Mb/s", "ip": "", "assistenza": ""}, SYSTEM
    )
    assert "1.500 W" in out.html
    assert "100 Mb/s" in out.html


def test_option_attributes_and_autolink():
    out = service("s-5").render(
        {
            "hosting": "WebHosting L",
            "dominio": "rossi.it",
            "username": "rossi",
            "password": "x<y",
            "server": "php7p02.promo.it",
        },
        SYSTEM,
    )
    assert "212.78.2.71" in out.html
    assert "x&lt;y" in out.html
    assert '<a href="https://php7p02.promo.it:8443/">' in out.html


def test_subject_rules_and_conditions():
    svc = service("e-2")
    start = svc.render({"fase": "avvio", "dominio": "rossi.it"}, SYSTEM)
    assert start.subject == "Conferma avvio trasferimento - rossi.it"
    assert "Entro 2 giorni" in start.html and "Entro 7 giorni" not in start.html
    com = svc.render({"fase": "avvio", "dominio": "rossi.com"}, SYSTEM)
    assert "Entro 7 giorni" in com.html
    end = svc.render({"fase": "conclusione", "dominio": "rossi.it"}, SYSTEM)
    assert end.subject == "Conferma conclusione trasferimento - rossi.it"


def definition(**extra) -> Definition:
    base = {
        "fields": [
            {"id": "f_spazio", "label": "Spazio", "type": "number", "unit": "GB"},
            {"id": "f_note", "label": "Note", "type": "textarea"},
            {"id": "f_data", "label": "Data", "type": "date"},
        ],
        "blocks": [
            {"id": "b1", "type": "row", "field": "f_spazio", "visibility": "hide_empty_zero"},
            {"id": "b2", "type": "row", "field": "f_note", "layout": "multiline", "label": "Annotazioni"},
            {"id": "b3", "type": "row", "field": "f_data", "visibility": "always"},
            {"id": "b4", "type": "text", "text": "Cliente **{{sys.cliente}}**\n\nfino al {{f_data}}"},
        ],
    }
    base.update(extra)
    return Definition.model_validate(base)


def test_visibility_and_formatting():
    svc = CompiledService("Prova", "standard", definition())
    out = svc.render({"f_spazio": "0", "f_note": "riga 1\nriga 2", "f_data": "2026-04-01"}, SYSTEM)
    assert "Spazio" not in out.html
    assert "<strong>Annotazioni:</strong><br>riga 1<br>riga 2" in out.html
    assert "<strong>Data:</strong> 01/04/2026" in out.html
    assert "<p>Cliente <strong>Rossi Srl</strong></p>" in out.html
    assert "<p>fino al 01/04/2026</p>" in out.html
    empty = svc.render({"f_spazio": "", "f_note": "", "f_data": ""}, SYSTEM)
    assert "Annotazioni" not in empty.html
    assert "<strong>Data:</strong>" in empty.html


def test_renaming_a_label_keeps_the_email_working():
    defn = definition()
    defn.fields[0].label = "Spazio disco"
    assert check_definition(defn) == []
    out = CompiledService("Prova", "standard", defn).render({"f_spazio": "20"}, SYSTEM)
    assert "<strong>Spazio disco:</strong> 20 GB" in out.html


def test_check_definition_reports_broken_references():
    defn = definition(intro="Valore {{f_assente}}", blocks=[{"id": "b1", "type": "row", "field": "f_assente"}])
    errors = check_definition(defn)
    assert any("non esiste più" in e for e in errors)
    dup = definition()
    dup.fields[1].label = "spazio"
    assert any("Etichette ripetute" in e for e in check_definition(dup))


def test_advanced_mode():
    defn = definition(
        advanced={
            "enabled": True,
            "body": "<p>{{ f_spazio|numero }} GB per {{ sys.cliente }}</p>",
            "subject": "Spazio {{ f_spazio }}",
        }
    )
    out = CompiledService("Prova", "standard", defn).render({"f_spazio": "1500"}, SYSTEM)
    assert "<p>1.500 GB per Rossi Srl</p>" in out.html
    assert out.subject == "Spazio 1500"
    assert check_advanced("{% if %}", "") != []


def test_validate_values():
    fields = definition().fields
    clean, errors = validate_values(fields, {"f_spazio": "abc", "f_data": "2026-13-01"}, SYSTEM)
    assert errors == {"f_spazio": "Inserisci un numero.", "f_data": "Data non valida."}
    assert clean["f_note"] == ""
