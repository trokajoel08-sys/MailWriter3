from app.models import User
from app.security import verify_password
from tests.conftest import csrf_from


def test_php_bcrypt_hash_is_accepted():
    import bcrypt

    php_style = bcrypt.hashpw(b"segreto-123", bcrypt.gensalt(4)).decode().replace("$2b$", "$2y$", 1)
    assert verify_password("segreto-123", php_style)
    assert not verify_password("sbagliata", php_style)


def test_login_rehashes_php_hash(client, db):
    import bcrypt

    php_style = bcrypt.hashpw(b"segreto-123", bcrypt.gensalt(4)).decode().replace("$2b$", "$2y$", 1)
    db.add(User(username="vecchio", password_hash=php_style, role="user", permissions=["mailwriter.use"]))
    db.commit()
    token = csrf_from(client.get("/login").text)
    response = client.post(
        "/login", data={"username": "vecchio", "password": "segreto-123", "csrf_token": token}, follow_redirects=False
    )
    assert response.status_code == 303
    db.expire_all()
    assert db.query(User).filter_by(username="vecchio").one().password_hash.startswith("$2b$")


def test_wrong_password(client, admin):
    token = csrf_from(client.get("/login").text)
    response = client.post("/login", data={"username": "admin", "password": "x", "csrf_token": token})
    assert response.status_code == 401
    assert "non corretti" in response.text


def test_user_without_permission_gets_403(client, db):
    from app.security import hash_password

    db.add(
        User(username="base", password_hash=hash_password("password-base"), role="user", permissions=["mailwriter.use"])
    )
    db.commit()
    token = csrf_from(client.get("/login").text)
    client.post("/login", data={"username": "base", "password": "password-base", "csrf_token": token})
    assert client.get("/admin/utenti").status_code == 403
    assert client.get("/").status_code == 200


def test_user_without_compose_goes_to_first_allowed_page(client, db):
    from app.security import hash_password

    db.add(
        User(
            username="mag",
            password_hash=hash_password("password-mag"),
            role="user",
            permissions=["magazzino.manage_products"],
        )
    )
    db.commit()
    token = csrf_from(client.get("/login").text)
    response = client.post(
        "/login", data={"username": "mag", "password": "password-mag", "csrf_token": token}, follow_redirects=False
    )
    assert response.headers["location"] == "/magazzino/prodotti"
    assert client.get("/", follow_redirects=False).headers["location"] == "/magazzino/prodotti"
