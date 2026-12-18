"""Composizione dell'email completa e regola del commerciale in copia."""

import pytest
from sqlalchemy import select

from app.mail.compose import Item, commerciale_by_default, compose, final_cc
from app.models import Service

pytestmark = pytest.mark.anyio
CC = "commerciale@opiquad.it"


async def services(db, *ids):
    rows = (await db.scalars(select(Service).where(Service.id.in_(ids)))).all()
    return sorted(rows, key=lambda s: ids.index(s.id))


async def test_commerciale_rule(db):
    (m365,) = await services(db, "s-2")
    (password,) = await services(db, "e-4")
    assert final_cc("", [m365], commerciale=CC, include=None) == [CC]
    assert final_cc("", [password], commerciale=CC, include=None) == []
    assert final_cc("a@b.it; commerciale@OPIQUAD.it", [password], commerciale=CC, include=True) == [CC, "a@b.it"]
    assert final_cc("a@b.it, A@b.it", [m365], commerciale=CC, include=False) == ["a@b.it"]
    assert commerciale_by_default([m365]) is True


async def test_compose_several_services(db):
    zimbra, m365 = await services(db, "s-1", "s-2")
    mail = compose(
        [Item(zimbra, {}), Item(m365, {})],
        action="attivazione",
        cliente="Rossi Srl",
        dominio="rossi.it",
    )
    assert mail.subject
    assert "Microsoft 365" in mail.html or "MICROSOFT 365" in mail.html.upper()
    assert mail.html.lstrip().lower().startswith("<!doctype html")


async def test_modifica_uses_the_note(db):
    (m365,) = await services(db, "s-2")
    mail = compose([Item(m365, {"note": "Aggiunte 3 licenze"})], action="modifica", cliente="", dominio="")
    assert "Aggiunte 3 licenze" in mail.html
