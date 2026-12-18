"""Motore dei template: trasforma la definizione a blocchi di un servizio in HTML email.

Ogni valore viene formattato in base al tipo di campo (a capo, date italiane, numeri con
unità) ed escapato; i testi dei blocchi sono testo semplice con ``**grassetto**``, link
automatici e paragrafi separati da una riga vuota. La modalità avanzata, attivabile solo
in modo esplicito dal builder, usa un template Jinja in sandbox.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from typing import Any

from jinja2 import TemplateError, Undefined
from jinja2.sandbox import SandboxedEnvironment
from markupsafe import Markup, escape

from app.core.cache import TTLCache
from app.mail.schema import (
    ACTIONS,
    SYSTEM_VARS,
    TOKEN_RE,
    Block,
    Definition,
    FieldSpec,
    all_hold,
    visible_fields,
)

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
HEADING_STYLE = (
    "box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, "
    "Arial, sans-serif; position: relative; font-size: 14px; color: rgba(0, 0, 0, 0.7);"
)
URL_RE = re.compile(r"(https?://[^\s<>\"\x00]+[^\s<>\"\x00.,;:!?)\]])")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.S)


# --------------------------------------------------------------------------------------
# Variabili di sistema e formattazione
# --------------------------------------------------------------------------------------


def previous_month(today: date) -> tuple[str, int]:
    month, year = (12, today.year - 1) if today.month == 1 else (today.month - 1, today.year)
    return MESI[month - 1], year


def system_values(*, action: str = "attivazione", cliente: str = "", dominio: str = "", today: date | None = None):
    today = today or date.today()
    mese, anno = previous_month(today)
    return {
        "cliente": cliente.strip(),
        "dominio": dominio.strip(),
        "oggi": today.strftime("%d/%m/%Y"),
        "mese_precedente": mese,
        "anno_mese_precedente": str(anno),
        "operazione": ACTIONS.get(action, action.capitalize()),
    }


def nl2br(value: Any) -> Markup:
    return Markup("<br>".join(escape(str(value or "")).splitlines()))


def data_it(value: Any) -> str:
    """2026-05-14 → 14/05/2026; un testo già scritto a mano resta com'è."""
    text = str(value or "")
    try:
        return date.fromisoformat(text).strftime("%d/%m/%Y")
    except ValueError:
        return text


def numero_it(value: Any) -> str:
    """1234.5 → 1.234,5 (separatori italiani)."""
    text = str(value or "").strip().replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return str(value or "")
    whole, _, decimals = f"{number:,.6f}".rstrip("0").rstrip(".").partition(".")
    whole = whole.replace(",", ".")
    return f"{whole},{decimals}" if decimals else whole


def format_value(spec: FieldSpec, raw: str) -> Markup:
    if not raw:
        return Markup("")
    if spec.type == "textarea":
        return nl2br(raw)
    if spec.type == "date":
        return escape(data_it(raw))
    if spec.type == "number":
        text = numero_it(raw)
        return escape(f"{text} {spec.unit}".strip() if spec.unit else text)
    return escape(raw)


def is_blank(raw: str, visibility: str) -> bool:
    text = (raw or "").strip()
    return not text or (visibility == "hide_empty_zero" and text in ("0", "0,0", "0.0"))


# --------------------------------------------------------------------------------------
# Rendering dei testi con token
# --------------------------------------------------------------------------------------


@dataclass
class Context:
    """Valori di un servizio durante il rendering."""

    definition: Definition
    values: dict[str, str]
    system: dict[str, str]
    shown: set[str]

    def raw(self, ref: str) -> str:
        if ref.startswith("sys."):
            return self.system.get(ref[4:], "")
        if ref not in self.shown:
            return ""
        return self.values.get(ref, "")

    def token(self, name: str, attr: str | None) -> Markup:
        if name == "sys":
            return escape(self.system.get(attr or "", ""))
        spec = self.definition.field(name)
        raw = self.raw(name)
        if spec is None or not raw:
            return Markup("")
        if attr is None:
            return format_value(spec, raw)
        option = spec.option(raw)
        if option is None:
            return Markup("")
        return escape(option.label if attr == "label" else option.attrs.get(attr, ""))

    def plain(self, text: str) -> str:
        """Token sostituiti con il valore in testo semplice (per l'oggetto dell'email)."""

        def repl(match: re.Match) -> str:
            name, attr = match.group(1), match.group(2)
            if name == "sys":
                return self.system.get(attr or "", "")
            spec = self.definition.field(name)
            raw = self.raw(name)
            if spec is None or not raw:
                return ""
            if attr:
                option = spec.option(raw)
                return (option.label if attr == "label" else option.attrs.get(attr, "")) if option else ""
            if spec.type == "date":
                return data_it(raw)
            if spec.type == "number":
                return f"{numero_it(raw)} {spec.unit}".strip()
            return " ".join(raw.split())

        return " ".join(TOKEN_RE.sub(repl, text or "").split())

    def rich(self, text: str, *, paragraphs: bool) -> Markup:
        """Testo dei blocchi: escape, token, **grassetto**, link e paragrafi."""
        values: list[Markup] = []

        def stash(match: re.Match) -> str:
            values.append(self.token(match.group(1), match.group(2)))
            return f"\x00{len(values) - 1}\x00"

        source = TOKEN_RE.sub(stash, (text or "").replace("\r\n", "\n"))

        def inline(chunk: str) -> str:
            html = "<br>".join(str(escape(chunk)).split("\n"))
            html = re.sub(r"\x00(\d+)\x00", lambda m: str(values[int(m.group(1))]), html)
            html = URL_RE.sub(r'<a href="\1">\1</a>', html)
            return BOLD_RE.sub(r"<strong>\1</strong>", html)

        if not paragraphs:
            return Markup(inline(source.strip()))
        parts = [p.strip() for p in re.split(r"\n\s*\n", source) if p.strip()]
        return Markup("\n".join(f"<p>{inline(p)}</p>" for p in parts))


def render_block(block: Block, ctx: Context) -> str:
    if not all_hold(block.when, ctx.raw):
        return ""
    if block.type == "text":
        return ctx.rich(block.text, paragraphs=True)
    spec = ctx.definition.field(block.field) if not block.field.startswith("sys.") else None
    raw = ctx.raw(block.field)
    if block.visibility != "always" and is_blank(raw, block.visibility):
        return ""
    value = format_value(spec, raw) if spec is not None else escape(raw)
    suffix = ctx.rich(block.suffix, paragraphs=False) if block.suffix else Markup("")
    if suffix and value:
        value = value + suffix if str(suffix).startswith((",", ".", ")")) else Markup(f"{value} {suffix}")
    label = block.label.strip() or (spec.label if spec else SYSTEM_VARS.get(block.field[4:], ""))
    if not block.show_label or not label:
        return f"<p>{value}</p>"
    separator = "<br>" if block.layout == "multiline" else " "
    return f"<p><strong>{escape(label)}:</strong>{separator}{value}</p>"


# --------------------------------------------------------------------------------------
# Modalità avanzata (Jinja in sandbox)
# --------------------------------------------------------------------------------------


def _jinja(autoescape: bool) -> SandboxedEnvironment:
    env = SandboxedEnvironment(autoescape=autoescape, undefined=Undefined)
    env.filters.update(nl2br=nl2br, data_it=data_it, numero=numero_it)
    return env


@lru_cache
def html_env() -> SandboxedEnvironment:
    return _jinja(True)


@lru_cache
def text_env() -> SandboxedEnvironment:
    return _jinja(False)


def check_advanced(body: str, subject: str) -> list[str]:
    errors = []
    for label, source, env in (("Corpo avanzato", body, html_env()), ("Oggetto avanzato", subject, text_env())):
        try:
            env.from_string(source or "")
        except TemplateError as exc:
            line = getattr(exc, "lineno", None)
            errors.append(f"{label}: {getattr(exc, 'message', exc)}" + (f" (riga {line})" if line else ""))
    return errors


def advanced_context(ctx: Context) -> dict[str, Any]:
    data: dict[str, Any] = {**ctx.system, "sys": ctx.system}
    for spec in ctx.definition.fields:
        data[spec.id] = ctx.raw(spec.id)
    data["campi"] = {spec.label: ctx.raw(spec.id) for spec in ctx.definition.fields}
    return data


# --------------------------------------------------------------------------------------
# Servizio compilato
# --------------------------------------------------------------------------------------


@dataclass
class Rendered:
    html: str
    subject: str
    greeting: str
    closing: str


class CompiledService:
    """Definizione validata e template avanzati già compilati, riusabili tra le richieste."""

    def __init__(self, name: str, kind: str, definition: Definition):
        self.name = name
        self.kind = kind
        self.definition = definition
        adv = definition.advanced
        self.body_template = html_env().from_string(adv.body) if adv.enabled and adv.body.strip() else None
        self.subject_template = text_env().from_string(adv.subject) if adv.enabled and adv.subject.strip() else None

    def heading(self) -> str:
        heading = self.definition.heading.strip()
        if heading or self.kind == "exclusive":
            return heading
        return self.name

    def render(self, values: dict[str, str], system: dict[str, str]) -> Rendered:
        defn = self.definition
        ctx = Context(defn, values, system, visible_fields(defn.fields, values, system))
        heading = self.heading()
        parts = [f'<h2 style="{HEADING_STYLE}">{escape(heading)}</h2>'] if heading else []
        if self.body_template is not None:
            parts.append(self.body_template.render(advanced_context(ctx)))
        else:
            if defn.intro.strip():
                parts.append(ctx.rich(defn.intro, paragraphs=True))
            parts.extend(html for block in defn.blocks if (html := render_block(block, ctx)))
        return Rendered(
            html="<div>\n" + "\n".join(parts) + "\n</div>\n",
            subject=self._subject(ctx),
            greeting=ctx.rich(defn.greeting, paragraphs=False) if defn.greeting.strip() else "",
            closing=ctx.rich(defn.closing, paragraphs=False) if defn.closing.strip() else "",
        )

    def render_rows(self, values: dict[str, str], system: dict[str, str], field_ids: set[str]) -> list[str]:
        """Solo le righe dei campi indicati, per le email di modifica e disdetta."""
        defn = self.definition
        ctx = Context(defn, values, system, visible_fields(defn.fields, values, system))
        blocks = [b for b in defn.blocks if b.type == "row" and b.field in field_ids]
        return [html for block in blocks if (html := render_block(block, ctx))]

    def _subject(self, ctx: Context) -> str:
        if self.subject_template is not None:
            return " ".join(self.subject_template.render(advanced_context(ctx)).split())
        for rule in self.definition.subject_rules:
            if all_hold(rule.when, ctx.raw):
                return ctx.plain(rule.text)
        return ctx.plain(self.definition.subject)


_compiled = TTLCache(ttl=3600, max_items=256)


def compiled(service) -> CompiledService:
    """Servizio compilato, in cache per (id, versione): un salvataggio invalida da solo la cache."""
    key = (service.id, service.version, service.name, service.kind)
    found = _compiled.get(key)
    if found is None:
        found = CompiledService(service.name, service.kind, Definition.model_validate(service.definition or {}))
        _compiled.set(key, found)
    return found


def render_default(value: str, system: dict[str, str]) -> str:
    """I valori predefiniti dei campi possono contenere variabili di sistema (es. mese precedente)."""
    if "{{" not in value:
        return value
    return TOKEN_RE.sub(lambda m: system.get(m.group(2) or "", "") if m.group(1) == "sys" else "", value)
