"""Composizione dell'email HTML a partire dai servizi selezionati.

I template dei servizi sono Jinja2 eseguiti in sandbox con autoescape: i valori inseriti
dall'operatore vengono sempre escapati, il template può contenere HTML.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from jinja2 import StrictUndefined, TemplateError, Undefined
from jinja2.sandbox import SandboxedEnvironment
from markupsafe import Markup, escape

from app.models import MailService

LAYOUT_DIR = Path(__file__).parent / "email_layout"
ACTIONS = {"attivazione": "Attivazione", "modifica": "Modifica", "disdetta": "Disdetta"}

MESI = [
    "Gennaio",
    "Febbraio",
    "Marzo",
    "Aprile",
    "Maggio",
    "Giugno",
    "Luglio",
    "Agosto",
    "Settembre",
    "Ottobre",
    "Novembre",
    "Dicembre",
]

SUBJECTS = {
    "attivazione": "Conferma attivazione servizi richiesti OPIQUAD",
    "modifica": "Conferma modifica servizi OPIQUAD",
    "disdetta": "Disdetta servizi OPIQUAD",
}
INTROS = {
    "attivazione": "Gentile Cliente,<br>Ti ringraziamo per averci scelto.<br>A seguito della Tua richiesta abbiamo "
    "il piacere di confermarTi l'attivazione dei seguenti servizi/o.<br>",
    "modifica": "Gentile Cliente,<br>Ti ringraziamo per averci scelto.<br>A seguito della Tua richiesta abbiamo "
    "il piacere di confermarTi la modifica dei seguenti servizi/o.<br>",
    "disdetta": "Gentile Cliente,<br>Ti comunichiamo che in data odierna sono stati disdetti i seguenti prodotti, "
    "che non sono quindi più utilizzabili.<br>",
}
FOOTER_INTROS = {
    "attivazione": "Per assisterti al meglio nella fruizione dei servizi attivati, di seguito trovi i nostri "
    "canali di supporto:<br>",
    "modifica": "Per assisterti al meglio nella fruizione dei servizi attivati, di seguito trovi i nostri "
    "canali di supporto:<br>",
    "disdetta": "In base al Regolamento (UE) 2016/679, i dati presenti nei prodotti disdetti sono stati cancellati "
    "dalle piattaforme digitali di Opiquad.<br>",
}
DEFAULT_FOOTER_INTRO = "Nel caso avessi bisogno di ricontattarci, di seguito trovi i nostri canali di supporto:<br>"

HEADING_STYLE = (
    "box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, "
    "Arial, sans-serif; position: relative; font-size: 14px; color: rgba(0, 0, 0, 0.7);"
)
CLOSE_PANEL = "</table></td></tr></table></td></tr></table><br>"

ATTACHMENT_PLACEHOLDER = "%%LINK_ALLEGATI%%"


def _nl2br(value: Any) -> Markup:
    return Markup("<br>".join(escape(str(value or "")).splitlines()))


def _data_it(value: Any) -> str:
    """2026-05-14 → 14/05/2026 (lascia invariati i valori già scritti a mano)."""
    text = str(value or "")
    try:
        return date.fromisoformat(text).strftime("%d/%m/%Y")
    except ValueError:
        return text


def previous_month(today: date | None = None) -> tuple[str, int]:
    today = today or date.today()
    month, year = (12, today.year - 1) if today.month == 1 else (today.month - 1, today.year)
    return MESI[month - 1], year


def template_globals(today: date | None = None) -> dict[str, Any]:
    mese, anno = previous_month(today)
    today = today or date.today()
    return {
        "mese_precedente": mese,
        "anno_mese_precedente": anno,
        "oggi": today.strftime("%d/%m/%Y"),
        "mese_corrente": MESI[today.month - 1],
        "anno_corrente": today.year,
    }


def _make_env(autoescape: bool, strict: bool = False) -> SandboxedEnvironment:
    env = SandboxedEnvironment(autoescape=autoescape, undefined=StrictUndefined if strict else Undefined)
    env.filters["nl2br"] = _nl2br
    env.filters["data_it"] = _data_it
    return env


@lru_cache
def html_env() -> SandboxedEnvironment:
    return _make_env(autoescape=True)


@lru_cache
def text_env() -> SandboxedEnvironment:
    return _make_env(autoescape=False)


def template_context(values: dict[str, str], today: date | None = None) -> dict[str, Any]:
    """Valori del modulo accessibili come {{ campo }}; i trattini diventano trattini bassi."""
    ctx: dict[str, Any] = template_globals(today)
    for key, value in values.items():
        ctx[key.replace("-", "_")] = value
    ctx["campi"] = dict(values)
    return ctx


def check_template(source: str, *, html: bool = True) -> str | None:
    """Errore di sintassi leggibile, oppure None se il template è valido."""
    try:
        (html_env() if html else text_env()).from_string(source or "")
    except TemplateError as exc:
        line = getattr(exc, "lineno", None)
        return f"{exc.message if hasattr(exc, 'message') else exc}" + (f" (riga {line})" if line else "")
    return None


def render_default(value: str, today: date | None = None) -> str:
    """I valori predefiniti dei campi possono usare le variabili di data (es. mese precedente)."""
    if "{" not in value:
        return value
    try:
        return text_env().from_string(value).render(template_globals(today))
    except TemplateError:
        return value


@dataclass
class ServiceInput:
    service: MailService
    values: dict[str, str]


@dataclass
class ComposedMail:
    subject: str
    html: str
    cc: list[str]
    has_attachments: bool = False
    warnings: list[str] = field(default_factory=list)


def _service_block(item: ServiceInput, action: str, today: date | None) -> str:
    svc = item.service
    if svc.kind == "standard" and action != "attivazione":
        body: str = f"<p>{_nl2br(item.values.get('note', ''))}</p>"
    else:
        body = html_env().from_string(svc.body_template or "").render(template_context(item.values, today))
    heading = svc.heading if svc.kind == "exclusive" else (svc.heading or svc.name)
    title = f'<h2 style="{HEADING_STYLE}">{escape(heading)}</h2>\n' if heading else ""
    return f"<div>\n{title}{body}\n</div>\n"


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


def split_addresses(raw: str) -> list[str]:
    return [a.strip() for a in raw.replace(";", ",").split(",") if a.strip()]


def commerciale_in_cc_by_default(items: list[ServiceInput]) -> bool:
    """Regola di MailWriter2: alcuni servizi non mettono in copia il commerciale."""
    return not any(item.service.remove_commerciale_cc for item in items)


def final_cc(
    cc: str, items: list[ServiceInput], *, commerciale_address: str, include_commerciale: bool | None
) -> list[str]:
    """CC definitivo: indirizzi scelti a mano più, se previsto, il commerciale.

    include_commerciale=None applica la regola dei servizi; True/False è la scelta dell'utente.
    """
    if include_commerciale is None:
        include_commerciale = commerciale_in_cc_by_default(items)
    commerciale = commerciale_address.strip()
    addresses = [a for a in split_addresses(cc) if a.lower() != commerciale.lower()]
    if include_commerciale and commerciale:
        addresses.insert(0, commerciale)
    unique: dict[str, str] = {}
    for address in addresses:
        unique.setdefault(address.lower(), address)
    return list(unique.values())


def compose(
    items: list[ServiceInput],
    *,
    action: str,
    cc: str,
    commerciale_address: str,
    include_commerciale: bool | None = None,
    with_attachments: bool = False,
    today: date | None = None,
) -> ComposedMail:
    """Assembla l'email completa. Con allegati inserisce un segnaposto sostituito all'invio."""
    subject = SUBJECTS.get(action, "Richiesta servizi")
    intro = INTROS.get(action, "Gentile Cliente,<br>Ti ringraziamo per averci scelto.<br>")
    footer_intro = FOOTER_INTROS.get(action, DEFAULT_FOOTER_INTRO)
    blocks: list[str] = []

    for item in items:
        svc = item.service
        blocks.append(_service_block(item, action, today))
        if svc.subject_template:
            rendered = text_env().from_string(svc.subject_template).render(template_context(item.values, today))
            subject = " ".join(rendered.split()) or subject
        intro = svc.intro or intro
        footer_intro = svc.intro_footer or footer_intro

    cc_list = final_cc(cc, items, commerciale_address=commerciale_address, include_commerciale=include_commerciale)

    layout = {name: (LAYOUT_DIR / f"{name}.html").read_text(encoding="utf-8") for name in ("header", "mid", "footer")}
    html = layout["header"] + intro + layout["mid"] + "".join(blocks)
    if with_attachments:
        html += ATTACHMENT_PLACEHOLDER
    html += CLOSE_PANEL + footer_intro + layout["footer"]
    return ComposedMail(subject=subject, html=html, cc=cc_list, has_attachments=with_attachments)
