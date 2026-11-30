"""Endpoints of saved proof attempts and run history."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.db.models import ProofAttempt, ProofRun, User
from app.schemas.attempt import (
    AttemptCreate,
    AttemptDetail,
    AttemptSummary,
    AttemptUpdate,
    RunOut,
)
from app.services import attempts as attempts_service

router = APIRouter(tags=["attempts"])


def _summary(attempt: ProofAttempt, last_status: str | None) -> AttemptSummary:
    return AttemptSummary(
        id=attempt.id,
        title=attempt.title,
        algorithm_slug=attempt.algorithm.slug,
        algorithm_title=attempt.algorithm.title,
        created_at=attempt.created_at,
        updated_at=attempt.updated_at,
        last_status=last_status,
    )


def _detail(attempt: ProofAttempt, last_status: str | None) -> AttemptDetail:
    return AttemptDetail(
        **_summary(attempt, last_status).model_dump(),
        proof_code=attempt.proof_code,
    )


def _run_out(run: ProofRun) -> RunOut:
    return RunOut(
        id=run.id,
        algorithm_slug=run.algorithm.slug,
        attempt_id=run.attempt_id,
        mode=run.mode,
        status=run.status,
        duration_ms=run.duration_ms,
        diagnostic=run.diagnostic,
        proof_code=run.proof_code,
        created_at=run.created_at,
    )


@router.post(
    "/attempts", response_model=AttemptDetail, status_code=status.HTTP_201_CREATED
)
def create_attempt(
    payload: AttemptCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> AttemptDetail:
    """Save a new proof attempt for the current user."""

    try:
        attempt = attempts_service.create_attempt(session, user, payload)
    except attempts_service.AttemptNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Алгоритм не найден.",
        ) from None
    return _detail(attempt, None)


@router.get("/attempts", response_model=list[AttemptSummary])
def read_attempts(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> list[AttemptSummary]:
    """List attempts of the current user."""

    items = attempts_service.list_attempts(session, user)
    statuses = attempts_service.last_status_by_attempt(session, [item.id for item in items])
    return [_summary(item, statuses.get(item.id)) for item in items]


@router.get("/attempts/{attempt_id}", response_model=AttemptDetail)
def read_attempt(
    attempt_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> AttemptDetail:
    """Return one owned attempt with its proof text."""

    try:
        attempt = attempts_service.get_attempt(session, user, attempt_id)
    except attempts_service.AttemptNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Попытка доказательства не найдена.",
        ) from None
    statuses = attempts_service.last_status_by_attempt(session, [attempt.id])
    return _detail(attempt, statuses.get(attempt.id))


@router.patch("/attempts/{attempt_id}", response_model=AttemptDetail)
def update_attempt(
    attempt_id: int,
    payload: AttemptUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> AttemptDetail:
    """Update the title or the proof text of an owned attempt."""

    try:
        attempt = attempts_service.update_attempt(session, user, attempt_id, payload)
    except attempts_service.AttemptNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Попытка доказательства не найдена.",
        ) from None
    statuses = attempts_service.last_status_by_attempt(session, [attempt.id])
    return _detail(attempt, statuses.get(attempt.id))


@router.delete("/attempts/{attempt_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attempt(
    attempt_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> None:
    """Delete an owned attempt."""

    try:
        attempts_service.delete_attempt(session, user, attempt_id)
    except attempts_service.AttemptNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Попытка доказательства не найдена.",
        ) from None


@router.get("/attempts/{attempt_id}/runs", response_model=list[RunOut])
def read_attempt_runs(
    attempt_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> list[RunOut]:
    """Return runs recorded for one owned attempt."""

    try:
        runs = attempts_service.list_attempt_runs(session, user, attempt_id, limit)
    except attempts_service.AttemptNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Попытка доказательства не найдена.",
        ) from None
    return [_run_out(run) for run in runs]


@router.get("/runs", response_model=list[RunOut])
def read_runs(
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> list[RunOut]:
    """Return the most recent runs of the current user."""

    return [_run_out(run) for run in attempts_service.list_runs(session, user, limit)]
