"""Flussi del magazzino: categorie, prodotti, noleggio, riscatto, rientro, annullo, garanzie."""

from datetime import date

import pytest

from app.domain import DomainError
from app.domain import magazzino as m
from app.models import Customer, Product, WarrantyType


@pytest.fixture()
def setup(db, admin):
    ptype = m.create_type(db, "Firewall", admin)
    attr = m.add_attribute(db, ptype.id, "Modello", admin)
    customer = m.save_customer(db, None, "Cliente Spa", "info@cliente.it", admin)
    return ptype, attr, customer


def _products(db, ptype, attr, admin, serials="SN1\nSN2, SN3"):
    return m.create_products(
        db,
        serials_raw=serials,
        type_id=ptype.id,
        status="disponibile",
        notes="",
        attributes={attr.id: "FG-60F"},
        user=admin,
    )


def test_bulk_create_and_duplicates(db, admin, setup):
    ptype, attr, _ = setup
    created = _products(db, ptype, attr, admin)
    assert [p.serial_number for p in created] == ["SN1", "SN2", "SN3"]
    with pytest.raises(DomainError):
        _products(db, ptype, attr, admin, "SN2")
    result = m.search_products(db, type_id=ptype.id, attributes={attr.id: "60F"})
    assert result.total == 3


def test_rental_lifecycle(db, admin, setup):
    ptype, attr, customer = setup
    _products(db, ptype, attr, admin)
    wt = m.save_warranty_type(db, None, name="FortiCare 12", provider="Fortinet", months=12, description="", user=admin)
    rentals = m.create_assignments(
        db,
        serials_raw="SN1 SN2",
        customer_id=customer.id,
        assignment_type="noleggio",
        price="25,50",
        billing_cycle="monthly",
        start="2026-01-15",
        end="",
        notes="",
        warranty_type_id=wt.id,
        user=admin,
    )
    assert len(rentals) == 2
    assert db.get(Product, rentals[0].product_id).status == "assegnato"
    assert str(rentals[0].price) == "25.50"
    warranty = db.get(Product, rentals[0].product_id).warranties[0]
    assert warranty.end_date == date(2027, 1, 15)

    # un prodotto assegnato non si può assegnare di nuovo
    with pytest.raises(DomainError):
        m.create_assignments(
            db,
            serials_raw="SN1",
            customer_id=customer.id,
            assignment_type="vendita",
            price="1",
            billing_cycle="one_time",
            start="2026-02-01",
            end="",
            notes="",
            warranty_type_id=None,
            user=admin,
        )

    m.complete_rental(db, rentals[0].id, admin)
    assert db.get(Product, rentals[0].product_id).status == "usato"

    sale = m.redeem_rental(db, rentals[1].id, "100", admin)
    assert sale.assignment_type == "vendita"
    assert db.get(Product, rentals[1].product_id).status == "venduto"


def test_cancel_restores_status(db, admin, setup):
    ptype, attr, customer = setup
    _products(db, ptype, attr, admin, "SN9")
    [sale] = m.create_assignments(
        db,
        serials_raw="SN9",
        customer_id=customer.id,
        assignment_type="vendita",
        price="10",
        billing_cycle="one_time",
        start="2026-03-01",
        end="",
        notes="",
        warranty_type_id=None,
        user=admin,
    )
    m.cancel_assignment(db, sale.id, admin)
    assert db.get(Product, sale.product_id).status == "disponibile"


def test_delete_rules(db, admin, setup):
    ptype, attr, customer = setup
    [product] = _products(db, ptype, attr, admin, "SN5")
    with pytest.raises(DomainError):
        m.delete_type(db, ptype.id, admin)  # ha prodotti
    with pytest.raises(DomainError):
        m.delete_product(db, product.id, admin)  # non è dismesso
    m.bulk_set_status(db, [product.id], "dismesso", admin)
    m.delete_product(db, product.id, admin)
    assert db.get(Product, product.id) is None


def test_warranty_status_filter(db, admin, setup):
    ptype, attr, _ = setup
    _products(db, ptype, attr, admin, "W1 W2")
    wt = db.get(
        WarrantyType, m.save_warranty_type(db, None, name="Base", provider="", months=1, description="", user=admin).id
    )
    today = date(2026, 6, 1)
    m.save_warranty(db, None, serial="W1", warranty_type_id=wt.id, start="2026-05-15", end="", notes="", user=admin)
    m.save_warranty(
        db, None, serial="W2", warranty_type_id=wt.id, start="2025-01-01", end="2025-02-01", notes="", user=admin
    )
    assert m.search_warranties(db, status="expiring", today=today).total == 1
    assert m.search_warranties(db, status="expired", today=today).total == 1
    assert m.search_warranties(db, status="active", today=today).total == 0


def test_http_flow(logged, db):
    c = logged
    c.post("/magazzino/categorie", data={"name": "Switch", "csrf_token": c.csrf})
    from app.models import ProductType

    ptype = db.query(ProductType).filter_by(name="Switch").one()
    r = c.post(
        "/magazzino/prodotti/nuovo",
        data={"product_type_id": ptype.id, "serials": "A1\nA2", "status": "disponibile", "csrf_token": c.csrf},
    )
    assert "2 prodotti aggiunti al magazzino." in r.text
    assert "A1" in c.get("/magazzino/prodotti?serial=A1").text
    c.post("/magazzino/clienti", data={"name": "ACME", "csrf_token": c.csrf})
    customer = db.query(Customer).filter_by(name="ACME").one()
    r = c.post(
        "/magazzino/assegnazioni/nuova",
        data={
            "serials": "A1",
            "customer_id": customer.id,
            "assignment_type": "vendita",
            "price": "99",
            "billing_cycle": "one_time",
            "start_date": "2026-12-01",
            "csrf_token": c.csrf,
        },
        follow_redirects=True,
    )
    assert "1 prodotto venduto." in r.text
    export = c.get("/magazzino/export.xlsx")
    assert export.status_code == 200
    assert export.content[:2] == b"PK"
    dashboard = c.get("/dashboard")
    assert dashboard.status_code == 200
    assert "Giacenza per categoria" in dashboard.text
