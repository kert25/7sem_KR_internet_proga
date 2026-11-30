"""Saved proof attempts and the immutable run history."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Algorithm, ProofAttempt, ProofRun, User
from app.schemas.attempt import AttemptCreate, AttemptUpdate
from app.schemas.algorithm import AutoProofResponse, ProofVerificationResponse


class AttemptNotFound(Exception):
    """Raised when an attempt does not exist or belongs to another user."""


def create_attempt(session: Session, user: User, payload: AttemptCreate) -> ProofAttempt:
    """Create and persist a new attempt for the given algorithm slug."""

    algorithm = session.scalar(
        select(Algorithm).where(Algorithm.slug == payload.algorithm_slug)
    )
    if algorithm is None:
        raise AttemptNotFound

    attempt = ProofAttempt(
        user_id=user.id,
        algorithm_id=algorithm.id,
        title=payload.title.strip(),
        proof_code=payload.proof_code,
    )
    session.add(attempt)
    session.commit()
    session.refresh(attempt)
    return attempt


def list_attempts(session: Session, user: User) -> list[ProofAttempt]:
    """Return attempts of one user, most recently updated first."""

    statement = (
        select(ProofAttempt)
        .where(ProofAttempt.user_id == user.id)
        .order_by(ProofAttempt.updated_at.desc(), ProofAttempt.id.desc())
    )
    return list(session.scalars(statement).all())


def get_attempt(session: Session, user: User, attempt_id: int) -> ProofAttempt:
    """Load an attempt enforcing ownership."""

    attempt = session.get(ProofAttempt, attempt_id)
    if attempt is None or attempt.user_id != user.id:
        raise AttemptNotFound
    return attempt


def update_attempt(
    session: Session, user: User, attempt_id: int, payload: AttemptUpdate
) -> ProofAttempt:
    """Apply a partial update to an owned attempt."""

    attempt = get_attempt(session, user, attempt_id)
    if payload.title is not None:
        attempt.title = payload.title.strip()
    if payload.proof_code is not None:
        attempt.proof_code = payload.proof_code
    session.commit()
    session.refresh(attempt)
    return attempt


def delete_attempt(session: Session, user: User, attempt_id: int) -> None:
    """Delete an owned attempt together with its runs."""

    attempt = get_attempt(session, user, attempt_id)
    session.delete(attempt)
    session.commit()


def last_status_by_attempt(
    session: Session, attempt_ids: list[int]
) -> dict[int, str]:
    """Return the status of the most recent run for every listed attempt."""

    if not attempt_ids:
        return {}

    statement = (
        select(ProofRun.attempt_id, ProofRun.status, ProofRun.id)
        .where(ProofRun.attempt_id.in_(attempt_ids))
        .order_by(ProofRun.id.desc())
    )
    result: dict[int, str] = {}
    for attempt_id, status, _run_id in session.execute(statement):
        if attempt_id is not None and attempt_id not in result:
            result[attempt_id] = status
    return result


def record_run(
    session: Session,
    user: User,
    algorithm: Algorithm,
    *,
    mode: str,
    proof_code: str,
    attempt_id: int | None,
    response: ProofVerificationResponse | AutoProofResponse,
) -> ProofRun:
    """Persist the outcome of one proof-engine invocation."""

    run = ProofRun(
        user_id=user.id,
        algorithm_id=algorithm.id,
        attempt_id=attempt_id,
        mode=mode,
        status=response.status,
        duration_ms=response.duration_ms,
        proof_code=proof_code,
        template_snapshot=algorithm.proof_template,
        diagnostic=response.diagnostic,
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def list_runs(session: Session, user: User, limit: int = 50) -> list[ProofRun]:
    """Return the most recent runs of one user."""

    statement = (
        select(ProofRun)
        .where(ProofRun.user_id == user.id)
        .order_by(ProofRun.id.desc())
        .limit(limit)
    )
    return list(session.scalars(statement).all())


def list_attempt_runs(
    session: Session, user: User, attempt_id: int, limit: int = 50
) -> list[ProofRun]:
    """Return runs attached to an owned attempt."""

    get_attempt(session, user, attempt_id)
    statement = (
        select(ProofRun)
        .where(ProofRun.attempt_id == attempt_id)
        .order_by(ProofRun.id.desc())
        .limit(limit)
    )
    return list(session.scalars(statement).all())
