"""Password, token CSRF e redirect sicuri."""

from __future__ import annotations

import hmac
import secrets

import anyio
import bcrypt


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def _check(password: str, password_hash: str) -> bool:
    # Gli hash PHP password_hash() ($2y$) ereditati da MailWriter2 sono bcrypt compatibili
    normalized = "$2b$" + password_hash[4:] if password_hash.startswith("$2y$") else password_hash
    try:
        return bcrypt.checkpw(password.encode("utf-8"), normalized.encode("ascii"))
    except ValueError:
        return False


async def hash_password(password: str) -> str:
    return await anyio.to_thread.run_sync(_hash, password)


async def verify_password(password: str, password_hash: str | None) -> bool:
    if not password or not password_hash:
        return False
    return await anyio.to_thread.run_sync(_check, password, password_hash)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def tokens_match(expected: str | None, provided: str | None) -> bool:
    return bool(expected and provided) and hmac.compare_digest(expected, provided)


def safe_next_url(url: str | None, default: str = "/") -> str:
    """Accetta solo percorsi interni (niente open redirect dopo il login)."""
    if not url or not url.startswith("/") or url.startswith("//") or "\\" in url:
        return default
    return url
