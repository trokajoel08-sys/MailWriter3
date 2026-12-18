"""Tutte le pagine principali si aprono per un amministratore (smoke test dei template)."""

import pytest

PAGES = [
    "/",
    "/dashboard",
    "/profilo",
    "/magazzino/prodotti",
    "/magazzino/prodotti/nuovo",
    "/magazzino/assegnazioni",
    "/magazzino/assegnazioni/nuova",
    "/magazzino/clienti",
    "/magazzino/garanzie",
    "/magazzino/categorie",
    "/magazzino/tipi-garanzia",
    "/magazzino/registro",
    "/strumenti/acronis",
    "/strumenti/proxmox",
    "/admin/servizi",
    "/admin/servizi/nuovo",
    "/admin/servizi/s-1",
    "/admin/servizi/e-3",
    "/admin/destinatari",
    "/admin/utenti",
    "/admin/utenti/nuovo",
    "/admin/strumenti",
    "/admin/log",
]


@pytest.mark.parametrize("path", PAGES)
def test_page_renders(logged, path):
    response = logged.get(path)
    assert response.status_code == 200, response.text[:2000]
    assert "<html" in response.text


def test_anonymous_redirects_to_login(client):
    response = client.get("/magazzino/prodotti", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_api_requires_auth_with_json(client):
    response = client.get("/api/destinatari?q=ab")
    assert response.status_code == 401
    assert response.json()["ok"] is False


def test_unknown_page_is_friendly_404(logged):
    response = logged.get("/non-esiste")
    assert response.status_code == 404
    assert "Pagina non trovata" in response.text


def test_healthz(client):
    assert client.get("/healthz").text == "ok"
