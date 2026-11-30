"""Registration, sign-in and server-side session management."""

from __future__ import annotations

from datetime import UTC, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    hash_password,
    new_session_token,
    token_fingerprint,
    verify_password,
)
from app.db.models import User, UserSession, utcnow
from app.schemas.auth import RegisterRequest


class EmailAlreadyRegistered(Exception):
    """Raised when a registration request reuses an existing e-mail address."""


class InvalidCredentials(Exception):
    """Raised when e-mail or password does not match a stored account."""


def register_user(session: Session, payload: RegisterRequest) -> User:
    """Create a user account after checking e-mail uniqueness."""

    email = payload.email.lower()
    existing = session.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise EmailAlreadyRegistered

    user = User(
        email=email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="user",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def authenticate(session: Session, email: str, password: str) -> User:
    """Verify credentials and return the matching user."""

    user = session.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentials
    return user


def start_session(session: Session, user: User) -> str:
    """Create a server-side session and return the raw token for the cookie."""

    settings = get_settings()
    token = new_session_token()
    session.add(
        UserSession(
            token_fingerprint=token_fingerprint(token),
            user_id=user.id,
            expires_at=utcnow() + timedelta(hours=settings.session_ttl_hours),
        )
    )
    session.commit()
    return token


def resolve_session(session: Session, token: str) -> User | None:
    """Return the owner of a valid session token, dropping expired sessions."""

    if not token:
        return None

    fingerprint = token_fingerprint(token)
    stored = session.get(UserSession, fingerprint)
    if stored is None:
        return None

    expires_at = stored.expires_at
    if expires_at.tzinfo is None:  # SQLite returns naive datetimes
        expires_at = expires_at.replace(tzinfo=UTC)

    if expires_at <= utcnow():
        session.delete(stored)
        session.commit()
        return None

    return session.get(User, stored.user_id)


def end_session(session: Session, token: str) -> None:
    """Delete one session; unknown tokens are ignored."""

    if not token:
        return
    stored = session.get(UserSession, token_fingerprint(token))
    if stored is not None:
        session.delete(stored)
        session.commit()
