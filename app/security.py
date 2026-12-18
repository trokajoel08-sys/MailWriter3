"""Password, token CSRF e helper di sicurezza."""

from __future__ import annotations

import hmac
import secrets

import bcrypt


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(password: str, password_hash: str | None) -> bool:
    """Verifica anche gli hash PHP `password_hash()` ($2y$) ereditati da MailWriter2."""
    if not password or not password_hash:
        return False
    normalized = password_hash
    if normalized.startswith("$2y$"):
        normalized = "$2b$" + normalized[4:]
    try:
        return bcrypt.checkpw(password.encode("utf-8"), normalized.encode("ascii"))
    except ValueError:
        return False


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def csrf_matches(expected: str | None, provided: str | None) -> bool:
    return bool(expected and provided) and hmac.compare_digest(expected, provided)


def safe_next_url(url: str | None, default: str = "/") -> str:
    """Accetta solo redirect interni (evita open redirect dopo il login)."""
    if not url or not url.startswith("/") or url.startswith("//") or "\\" in url:
        return default
    return url
