"""Shared FastAPI dependencies: database session and authenticated user."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db import get_db
from app.db.models import User
from app.services.auth import resolve_session


def get_optional_user(
    request: Request, session: Session = Depends(get_db)
) -> User | None:
    """Return the session owner or ``None`` for an anonymous visitor."""

    token = request.cookies.get(get_settings().session_cookie_name, "")
    return resolve_session(session, token)


def get_current_user(
    request: Request, session: Session = Depends(get_db)
) -> User:
    """Require an authenticated session."""

    user = get_optional_user(request, session)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется вход в систему.",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Require the administrator role."""

    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для управления каталогом.",
        )
    return user
