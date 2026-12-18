"""Assemblaggio dell'email completa: layout Opiquad, saluto, servizi, chiusura e CC."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from markupsafe import escape

from app.mail.engine import HEADING_STYLE, CompiledService, compiled, system_values
from app.mail.schema import NOTE_FIELD, FieldSpec, validate_values
from app.models import Service

LAYOUT_DIR = Path(__file__).parent / "layout"
CLOSE_PANEL = "</table></td></tr></table></td></tr></table><br>"
ATTACHMENTS_START = "<!--MW-ALLEGATI-->"
ATTACHMENTS_END = "<!--/MW-ALLEGATI-->"

SUBJECTS = {
    "attivazione": "Conferma attivazione servizi richiesti OPIQUAD",
    "modifica": "Conferma modifica servizi OPIQUAD",
    "disdetta": "Disdetta servizi OPIQUAD",
}
GREETINGS = {
    "attivazione": "Gentile Cliente,<br>Ti ringraziamo per averci scelto.<br>A seguito della Tua richiesta abbiamo "
    "il piacere di confermarTi l'attivazione dei seguenti servizi/o.<br>",
    "modifica": "Gentile Cliente,<br>Ti ringraziamo per averci scelto.<br>A seguito della Tua richiesta abbiamo "
    "il piacere di confermarTi la modifica dei seguenti servizi/o.<br>",
    "disdetta": "Gentile Cliente,<br>Ti comunichiamo che in data odierna sono stati disdetti i seguenti prodotti, "
    "che non sono quindi più utilizzabili.<br>",
}
CLOSINGS = {
    "attivazione": "Per assisterti al meglio nella fruizione dei servizi attivati, di seguito trovi i nostri "
    "canali di supporto:<br>",
    "modifica": "Per assisterti al meglio nella fruizione dei servizi attivati, di seguito trovi i nostri "
    "canali di supporto:<br>",
    "disdetta": "In base al Regolamento (UE) 2016/679, i dati presenti nei prodotti disdetti sono stati cancellati "
    "dalle piattaforme digitali di Opiquad.<br>",
}
DEFAULT_CLOSING = "Nel caso avessi bisogno di ricontattarci, di seguito trovi i nostri canali di supporto:<br>"


@lru_cache
def layout() -> dict[str, str]:
    return {name: (LAYOUT_DIR / f"{name}.html").read_text(encoding="utf-8") for name in ("header", "mid", "footer")}


def form_fields(service: Service, action: str) -> list[FieldSpec]:
    """Campi da compilare per l'operazione. In modifica e disdetta c'è sempre anche la nota libera."""
    fields = compiled(service).definition.fields
    if service.kind != "standard":
        return fields
    chosen = [f for f in fields if action in f.actions]
    return chosen if action == "attivazione" else [*chosen, NOTE_FIELD]


def split_addresses(raw: str) -> list[str]:
    return [a.strip() for a in raw.replace(";", ",").split(",") if a.strip()]


def commerciale_by_default(services: list[Service]) -> bool:
    """Il commerciale va in copia solo se tutti i servizi scelti lo prevedono."""
    return all(compiled(s).definition.commerciale_cc for s in services)


def final_cc(cc: str, services: list[Service], *, commerciale: str, include: bool | None) -> list[str]:
    """CC definitivo: indirizzi scritti a mano più, se previsto, il commerciale (primo, senza duplicati).

    include=None applica la regola dei servizi; True o False è la scelta dell'operatore.
    """
    if include is None:
        include = commerciale_by_default(services)
    commerciale = commerciale.strip()
    addresses = [a for a in split_addresses(cc) if a.lower() != commerciale.lower()]
    if include and commerciale:
        addresses.insert(0, commerciale)
    unique: dict[str, str] = {}
    for address in addresses:
        unique.setdefault(address.lower(), address)
    return list(unique.values())


@dataclass
class Item:
    service: Service
    values: dict[str, str]


@dataclass
class Composed:
    subject: str
    html: str
    errors: dict[str, dict[str, str]] = field(default_factory=dict)


def validate_items(
    raw: dict[str, dict], services: dict[str, Service], action: str, system: dict[str, str]
) -> tuple[list[Item], dict[str, dict[str, str]]]:
    items: list[Item] = []
    errors: dict[str, dict[str, str]] = {}
    for service_id, values in raw.items():
        service = services[service_id]
        clean, field_errors = validate_values(form_fields(service, action), values or {}, system)
        if field_errors:
            errors[service_id] = field_errors
        items.append(Item(service, clean))
    items.sort(key=lambda i: (i.service.sort_order, i.service.id))
    return items, errors


def _note_block(svc: CompiledService, values: dict[str, str], system: dict[str, str], action: str) -> str:
    """Modifica o disdetta: titolo, righe dei campi previsti per l'operazione e nota libera."""
    heading = svc.heading()
    title = f'<h2 style="{HEADING_STYLE}">{escape(heading)}</h2>\n' if heading else ""
    ids = {f.id for f in svc.definition.fields if action in f.actions}
    rows = "".join(f"{row}\n" for row in svc.render_rows(values, system, ids)) if ids else ""
    note = values.get("note", "")
    body = f"<p>{'<br>'.join(escape(note).splitlines())}</p>" if note.strip() else ""
    return f"<div>\n{title}{rows}{body}\n</div>\n"


def compose(
    items: list[Item],
    *,
    action: str,
    cliente: str = "",
    dominio: str = "",
    attachments_box: str = "",
) -> Composed:
    """Email completa. `attachments_box` (se presente) viene racchiuso tra marcatori, da sostituire all'invio."""
    system = system_values(action=action, cliente=cliente, dominio=dominio)
    subject = SUBJECTS.get(action, "Comunicazione OPIQUAD")
    greeting = GREETINGS.get(action, GREETINGS["attivazione"])
    closing = CLOSINGS.get(action, DEFAULT_CLOSING)
    blocks: list[str] = []
    for item in items:
        svc = compiled(item.service)
        if item.service.kind == "standard" and action != "attivazione":
            blocks.append(_note_block(svc, item.values, system, action))
            continue
        rendered = svc.render(item.values, system)
        blocks.append(rendered.html)
        subject = rendered.subject or subject
        greeting = f"{rendered.greeting}<br>" if rendered.greeting else greeting
        closing = f"{rendered.closing}<br>" if rendered.closing else closing
        if item.service.kind == "exclusive" and not rendered.closing:
            closing = DEFAULT_CLOSING
    parts = layout()
    html = parts["header"] + greeting + parts["mid"] + "".join(blocks)
    if attachments_box:
        html += ATTACHMENTS_START + attachments_box + ATTACHMENTS_END
    html += CLOSE_PANEL + closing + parts["footer"]
    return Composed(subject=subject, html=html)


def attachment_notice(link: str) -> str:
    safe = escape(link)
    return (
        '<div style="font-family: Arial, sans-serif; color: #333; margin-top: 10px; padding: 10px; '
        'border: 1px solid #e0e0e0; border-radius: 5px; background-color: #f9f9f9;">'
        '<p style="margin: 0 0 5px 0;">Puoi consultare il documento al seguente link, valido per un anno dalla data '
        f'di invio: <a href="{safe}" style="color: #007bff; text-decoration: none; word-break: break-all;">'
        f"{safe}</a></p>"
        '<p style="margin-bottom: 0; font-size: 10px;">Perché non inviamo più allegati via email?<br>'
        "Opiquad è certificata ISO 14001 e si impegna a ridurre l’impatto ambientale.<br>"
        "L’invio di allegati comporta una moltiplicazione dei dati: ogni file viene duplicato per ogni destinatario e "
        "salvato nei backup, aumentando in modo significativo il consumo energetico. Per questo motivo abbiamo scelto "
        "di sostituirli con un link sicuro e facilmente accessibile, valido per un anno dalla data di invio.</p></div>"
    )


PREVIEW_ATTACHMENTS = (
    '<div style="margin-top:10px;padding:10px;border:1px dashed #9aa5b1;border-radius:5px;'
    'font-family:Arial,sans-serif;color:#52606d;">Il link agli allegati verrà creato su Nextcloud al momento '
    "dell'invio e inserito qui.</div>"
)
