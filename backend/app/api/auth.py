"""Registration, authentication and session endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db import get_db
from app.db.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, UserOut
from app.services.auth import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    authenticate,
    end_session,
    register_user,
    start_session,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str) -> None:
    """Attach the HttpOnly session cookie to a response."""

    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    session: Session = Depends(get_db),
) -> User:
    """Create an account and sign the new user in."""

    try:
        user = register_user(session, payload)
    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким e-mail уже зарегистрирован.",
        ) from None

    _set_session_cookie(response, start_session(session, user))
    return user


@router.post("/login", response_model=UserOut)
def login(
    payload: LoginRequest,
    response: Response,
    session: Session = Depends(get_db),
) -> User:
    """Verify credentials and start a new session."""

    try:
        user = authenticate(session, payload.email, payload.password)
    except InvalidCredentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный e-mail или пароль.",
        ) from None

    _set_session_cookie(response, start_session(session, user))
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_db),
) -> Response:
    """Drop the server-side session and clear the cookie."""

    settings = get_settings()
    end_session(session, request.cookies.get(settings.session_cookie_name, ""))
    response.delete_cookie(settings.session_cookie_name, path="/")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserOut)
def read_current_user(user: User = Depends(get_current_user)) -> User:
    """Return the profile of the authenticated user."""

    return user
