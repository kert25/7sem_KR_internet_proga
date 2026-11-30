"""Password hashing and session token helpers.

The module intentionally relies on the Python standard library only: PBKDF2-HMAC-SHA256
for password storage and an opaque random session identifier whose SHA-256 fingerprint
is stored in the database.  No third-party cryptography package is required, which keeps
the deployment reproducible on the laboratory stand.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

_PBKDF2_ALGORITHM = "pbkdf2_sha256"
_PBKDF2_ITERATIONS = 260_000
_SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Derive a salted PBKDF2 hash encoded as ``pbkdf2_sha256$iterations$salt$hash``."""

    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"{_PBKDF2_ALGORITHM}${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    """Check a password against an encoded hash without leaking timing information."""

    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$")
    except ValueError:
        return False

    if algorithm != _PBKDF2_ALGORITHM:
        return False

    try:
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        rounds = int(iterations)
    except ValueError:
        return False

    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
    return hmac.compare_digest(actual, expected)


def new_session_token() -> str:
    """Return an unguessable session identifier handed to the browser."""

    return secrets.token_urlsafe(32)


def token_fingerprint(token: str) -> str:
    """Return the value stored in the database instead of the raw session token."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()
