"""Definizione di un servizio email: campi del modulo e blocchi dell'email.

I campi hanno un ID interno stabile (es. ``f_7k2q``) generato dal builder: l'etichetta si
può rinominare senza rompere l'email, perché testi e righe si riferiscono all'ID.
Nei testi un valore si inserisce con un token ``{{f_7k2q}}``; ``{{f_7k2q.label}}`` dà
l'etichetta dell'opzione scelta e ``{{f_7k2q.chiave}}`` un attributo dell'opzione.
Le variabili di sistema sono ``{{sys.oggi}}``, ``{{sys.cliente}}`` e così via.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

FIELD_TYPES: dict[str, str] = {
    "text": "Testo",
    "number": "Numero",
    "email": "Email",
    "password": "Password",
    "select": "Select",
    "textarea": "Testo lungo",
    "date": "Data",
    "file": "Allegati",
}
WIDTHS: dict[str, str] = {"auto": "Auto", "quarter": "1/4", "third": "1/3", "half": "1/2", "full": "Intera"}
VISIBILITY: dict[str, str] = {
    "always": "Sempre",
    "hide_empty": "Nascondi se vuoto",
    "hide_empty_zero": "Nascondi se vuoto o 0",
}
OPERATORS: dict[str, str] = {
    "equals": "è uguale a",
    "not_equals": "è diverso da",
    "filled": "è compilato",
    "empty": "è vuoto",
    "ends_with": "finisce con",
    "not_ends_with": "non finisce con",
}
SYSTEM_VARS: dict[str, str] = {
    "cliente": "Cliente",
    "dominio": "Dominio principale",
    "oggi": "Oggi",
    "mese_precedente": "Mese precedente",
    "anno_mese_precedente": "Anno mese precedente",
    "operazione": "Operazione",
}
ACTIONS: dict[str, str] = {"attivazione": "Attivazione", "modifica": "Modifica", "disdetta": "Disdetta"}

ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
ATTR_RE = re.compile(r"^[a-z][a-z0-9_]{0,29}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
NUMBER_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")
TOKEN_RE = re.compile(r"\{\{\s*([a-z][a-z0-9_]*)(?:\.([a-z][a-z0-9_]*))?\s*\}\}")


class Option(BaseModel):
    value: str
    label: str = ""
    attrs: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _defaults(self) -> Option:
        self.value = self.value.strip()
        self.label = self.label.strip() or self.value
        bad = [k for k in self.attrs if not ATTR_RE.match(k) or k in ("label", "value")]
        if bad:
            raise ValueError(f"Attributi opzione non validi: {', '.join(bad)} (lettere minuscole, numeri, _).")
        return self


class Condition(BaseModel):
    field: str
    op: Literal["equals", "not_equals", "filled", "empty", "ends_with", "not_ends_with"] = "equals"
    value: str = ""


class FieldSpec(BaseModel):
    id: str
    label: str
    type: Literal["text", "number", "email", "password", "select", "textarea", "date", "file"] = "text"
    width: Literal["auto", "quarter", "third", "half", "full"] = "auto"
    required: bool = False
    placeholder: str = ""
    default: str = ""
    help: str = ""
    unit: str = ""
    min: int | None = None
    options: list[Option] = Field(default_factory=list)
    show_if: Condition | None = None
    # Operazioni in cui il campo compare (solo per i servizi): di base solo l'attivazione
    actions: list[Literal["attivazione", "modifica", "disdetta"]] = Field(default_factory=lambda: ["attivazione"])

    @field_validator("actions")
    @classmethod
    def _some_action(cls, value: list[str]) -> list[str]:
        unique = [a for a in ("attivazione", "modifica", "disdetta") if a in value]
        return unique or ["attivazione"]

    @field_validator("id")
    @classmethod
    def _valid_id(cls, value: str) -> str:
        if not ID_RE.match(value):
            raise ValueError(f'ID campo "{value}" non valido.')
        return value

    @field_validator("label")
    @classmethod
    def _valid_label(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Ogni campo deve avere un'etichetta.")
        return value

    @model_validator(mode="after")
    def _select_needs_options(self) -> FieldSpec:
        if self.type == "select" and not self.options:
            raise ValueError(f'Il campo "{self.label}" è una select senza opzioni.')
        if self.type != "select":
            self.options = []
        return self

    def option(self, value: str) -> Option | None:
        return next((o for o in self.options if o.value == value), None)


class Block(BaseModel):
    id: str
    type: Literal["text", "row"]
    text: str = ""
    field: str = ""
    label: str = ""
    visibility: Literal["always", "hide_empty", "hide_empty_zero"] = "hide_empty"
    layout: Literal["inline", "multiline"] = "inline"
    show_label: bool = True
    suffix: str = ""
    when: list[Condition] = Field(default_factory=list)


class SubjectRule(BaseModel):
    when: list[Condition] = Field(default_factory=list)
    text: str


class Advanced(BaseModel):
    enabled: bool = False
    body: str = ""
    subject: str = ""


class Definition(BaseModel):
    heading: str = ""
    intro: str = ""
    fields: list[FieldSpec] = Field(default_factory=list)
    blocks: list[Block] = Field(default_factory=list)
    subject: str = ""
    subject_rules: list[SubjectRule] = Field(default_factory=list)
    greeting: str = ""
    closing: str = ""
    commerciale_cc: bool = True
    advanced: Advanced = Field(default_factory=Advanced)

    def field(self, field_id: str) -> FieldSpec | None:
        return next((f for f in self.fields if f.id == field_id), None)

    @property
    def file_field(self) -> FieldSpec | None:
        return next((f for f in self.fields if f.type == "file"), None)


NOTE_FIELD = FieldSpec(
    id="note",
    label="Note su modifica o disdetta",
    type="textarea",
    width="full",
    required=True,
    placeholder="Descrivi cosa cambia per il cliente",
)


# --------------------------------------------------------------------------------------
# Controlli di coerenza al salvataggio
# --------------------------------------------------------------------------------------


def tokens_in(text: str) -> list[tuple[str, str | None]]:
    return [(m.group(1), m.group(2)) for m in TOKEN_RE.finditer(text or "")]


def check_definition(defn: Definition) -> list[str]:
    """Errori leggibili sulla definizione; lista vuota se è coerente."""
    errors: list[str] = []
    ids = [f.id for f in defn.fields]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        errors.append(f"ID campo duplicati: {', '.join(duplicates)}.")
    labels = [f.label.lower() for f in defn.fields]
    same_label = sorted({f.label for f in defn.fields if labels.count(f.label.lower()) > 1})
    if same_label:
        errors.append(f"Etichette ripetute: {', '.join(same_label)}. Ogni campo deve avere un nome diverso.")
    if len([f for f in defn.fields if f.type == "file"]) > 1:
        errors.append("È ammesso un solo campo Allegati per servizio.")
    by_id = {f.id: f for f in defn.fields}

    def check_ref(field_id: str, where: str) -> None:
        if field_id.startswith("sys."):
            if field_id[4:] not in SYSTEM_VARS:
                errors.append(f"{where}: variabile di sistema sconosciuta.")
        elif field_id not in by_id:
            errors.append(f"{where}: si riferisce a un campo che non esiste più.")

    def check_text(text: str, where: str) -> None:
        for name, attr in tokens_in(text):
            if name == "sys":
                if attr not in SYSTEM_VARS:
                    errors.append(f"{where}: variabile di sistema sconosciuta.")
                continue
            spec = by_id.get(name)
            if spec is None:
                errors.append(f"{where}: contiene un campo che non esiste più.")
            elif attr and attr != "label" and not any(attr in o.attrs for o in spec.options):
                errors.append(f'{where}: il campo "{spec.label}" non ha l\'attributo "{attr}".')

    for spec in defn.fields:
        if spec.show_if:
            check_ref(spec.show_if.field, f'Campo "{spec.label}", condizione')
    check_text(defn.intro, "Testo introduttivo")
    check_text(defn.subject, "Oggetto")
    for i, rule in enumerate(defn.subject_rules, 1):
        for cond in rule.when:
            check_ref(cond.field, f"Variante oggetto {i}, condizione")
        check_text(rule.text, f"Variante oggetto {i}")
    for i, block in enumerate(defn.blocks, 1):
        where = f"Blocco {i}"
        if block.type == "row":
            if not block.field:
                errors.append(f"{where}: scegli il campo da mostrare.")
            else:
                check_ref(block.field, where)
            check_text(block.suffix, where)
        else:
            check_text(block.text, where)
        for cond in block.when:
            check_ref(cond.field, f"{where}, condizione")
    return errors


# --------------------------------------------------------------------------------------
# Validazione dei valori inviati dal modulo
# --------------------------------------------------------------------------------------


def all_hold(conditions: list[Condition], lookup) -> bool:
    return all(condition_holds(c, lookup) for c in conditions)


def condition_holds(cond: Condition | None, lookup) -> bool:
    if cond is None:
        return True
    current = str(lookup(cond.field) or "").strip()
    target = cond.value.strip()
    match cond.op:
        case "equals":
            return current == target
        case "not_equals":
            return current != target
        case "filled":
            return bool(current)
        case "empty":
            return not current
        case "ends_with":
            return current.lower().endswith(target.lower())
        case "not_ends_with":
            return not current.lower().endswith(target.lower())
    return True


def visible_fields(fields: list[FieldSpec], values: dict[str, str], system: dict[str, str]) -> set[str]:
    def lookup(ref: str) -> str:
        return system.get(ref[4:], "") if ref.startswith("sys.") else values.get(ref, "")

    return {f.id for f in fields if condition_holds(f.show_if, lookup)}


def validate_values(
    fields: list[FieldSpec], raw: dict, system: dict[str, str]
) -> tuple[dict[str, str], dict[str, str]]:
    """(valori puliti, errori per campo). I campi nascosti e gli allegati non vengono validati."""
    values = {f.id: str(raw.get(f.id, "") or "").strip() for f in fields if f.type != "file"}
    shown = visible_fields(fields, values, system)
    clean: dict[str, str] = {}
    errors: dict[str, str] = {}
    for spec in fields:
        if spec.type == "file":
            continue
        if spec.id not in shown:
            clean[spec.id] = ""
            continue
        value = values[spec.id]
        clean[spec.id] = value
        if not value:
            if spec.required:
                errors[spec.id] = "Campo obbligatorio."
            continue
        if spec.type == "email" and not EMAIL_RE.match(value):
            errors[spec.id] = "Indirizzo email non valido."
        elif spec.type == "number":
            if not NUMBER_RE.match(value):
                errors[spec.id] = "Inserisci un numero."
            elif spec.min is not None and float(value.replace(",", ".")) < spec.min:
                errors[spec.id] = f"Il valore minimo è {spec.min}."
        elif spec.type == "select" and spec.option(value) is None:
            errors[spec.id] = "Scegli una delle opzioni proposte."
        elif spec.type == "date":
            try:
                date.fromisoformat(value)
            except ValueError:
                errors[spec.id] = "Data non valida."
    return clean, errors
