"""Schema dei campi dei moduli servizio e validazione lato server.

Ogni servizio descrive i propri campi come lista di dizionari:

    {"name": "dominio", "label": "Dominio", "type": "text", "required": true,
     "placeholder": "example.com", "col": 5,
     "options": [{"value": "...", "label": "..."}],        # solo select
     "show_if": {"field": "select", "equals": "rinnovo"}}   # campo condizionale

Tipi supportati: text, email, number, textarea, select, date, password, file.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

FIELD_TYPES = {
    "text": "Testo",
    "textarea": "Testo lungo",
    "email": "Email",
    "number": "Numero",
    "select": "Scelta da elenco",
    "date": "Data",
    "file": "Allegati (Nextcloud)",
}

NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{0,49}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
RESERVED_NAMES = {"note", "action", "csrf_token"}


class SelectOption(BaseModel):
    value: str
    label: str


class ShowIf(BaseModel):
    field: str
    equals: str


class FieldSpec(BaseModel):
    name: str
    label: str
    type: str = "text"
    required: bool = False
    placeholder: str = ""
    default: str = ""
    help: str = ""
    col: int = Field(default=6, ge=2, le=12)
    min: int | None = None
    options: list[SelectOption] = Field(default_factory=list)
    show_if: ShowIf | None = None

    @field_validator("name")
    @classmethod
    def _valid_name(cls, value: str) -> str:
        value = value.strip()
        if not NAME_RE.match(value):
            raise ValueError(
                f'Nome campo "{value}" non valido: usa lettere minuscole, numeri, - o _ (inizia con una lettera).'
            )
        return value

    @field_validator("type")
    @classmethod
    def _valid_type(cls, value: str) -> str:
        if value not in FIELD_TYPES:
            raise ValueError(f'Tipo campo "{value}" non supportato.')
        return value

    @model_validator(mode="after")
    def _select_needs_options(self) -> FieldSpec:
        if self.type == "select" and not self.options:
            raise ValueError(f'Il campo "{self.label}" è un elenco ma non ha opzioni.')
        return self


def parse_fields(raw: list[dict[str, Any]] | None) -> list[FieldSpec]:
    specs = [FieldSpec.model_validate(item) for item in raw or []]
    names = [s.name for s in specs]
    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        raise ValueError(f"Nomi campo duplicati: {', '.join(sorted(duplicates))}.")
    if len([s for s in specs if s.type == "file"]) > 1:
        raise ValueError("È ammesso un solo campo allegati per servizio.")
    return specs


NOTE_FIELD = FieldSpec(
    name="note",
    label="Note su modifica o disdetta",
    type="textarea",
    required=True,
    placeholder="Descrivi cosa cambia per il cliente…",
    col=12,
)


def fields_for_action(specs: list[FieldSpec], *, kind: str, action: str) -> list[FieldSpec]:
    """I servizi standard in modifica/disdetta chiedono solo una nota libera."""
    if kind == "standard" and action != "attivazione":
        return [NOTE_FIELD]
    return specs


def is_visible(spec: FieldSpec, values: dict[str, str]) -> bool:
    return spec.show_if is None or values.get(spec.show_if.field, "") == spec.show_if.equals


def validate_values(specs: list[FieldSpec], raw: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Restituisce (valori puliti, errori per campo). I campi nascosti da show_if vengono ignorati."""
    values = {s.name: str(raw.get(s.name, "") or "").strip() for s in specs if s.type != "file"}
    clean: dict[str, str] = {}
    errors: dict[str, str] = {}
    for spec in specs:
        if spec.type == "file" or not is_visible(spec, values):
            continue
        value = values.get(spec.name, "")
        if not value:
            if spec.required:
                errors[spec.name] = "Campo obbligatorio."
            clean[spec.name] = ""
            continue
        if spec.type == "email" and not EMAIL_RE.match(value):
            errors[spec.name] = "Indirizzo email non valido."
        elif spec.type == "number":
            if not re.fullmatch(r"-?\d+", value):
                errors[spec.name] = "Inserisci un numero intero."
            elif spec.min is not None and int(value) < spec.min:
                errors[spec.name] = f"Il valore minimo è {spec.min}."
        elif spec.type == "select" and value not in {o.value for o in spec.options}:
            errors[spec.name] = "Scegli una delle opzioni proposte."
        clean[spec.name] = value
    return clean, errors
