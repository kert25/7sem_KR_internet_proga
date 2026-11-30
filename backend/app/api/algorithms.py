"""Public catalogue endpoints and proof verification."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db import get_db
from app.db.models import Algorithm, User
from app.schemas.algorithm import (
    AlgorithmDetail,
    AlgorithmSummary,
    AutoProofResponse,
    ProofVerificationRequest,
    ProofVerificationResponse,
)
from app.services import algorithm_catalog, attempts
from app.services.proof_runner import ProofRunner

router = APIRouter(prefix="/algorithms", tags=["algorithms"])


def _load_algorithm(session: Session, slug: str) -> Algorithm:
    algorithm = algorithm_catalog.get_algorithm(session, slug)
    if algorithm is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Алгоритм не найден.",
        )
    return algorithm


def _check_attempt_ownership(
    session: Session, user: User, algorithm: Algorithm, attempt_id: int | None
) -> None:
    """Ensure that a run can only be attached to the caller's own attempt."""

    if attempt_id is None:
        return
    try:
        attempt = attempts.get_attempt(session, user, attempt_id)
    except attempts.AttemptNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Попытка доказательства не найдена.",
        ) from None
    if attempt.algorithm_id != algorithm.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Попытка относится к другому алгоритму.",
        )


@router.get("", response_model=list[AlgorithmSummary])
def read_algorithms(session: Session = Depends(get_db)) -> list[Algorithm]:
    """Return published algorithm cards."""

    return algorithm_catalog.list_algorithms(session)


@router.get("/{slug}", response_model=AlgorithmDetail)
def read_algorithm(slug: str, session: Session = Depends(get_db)) -> Algorithm:
    """Return the full educational specification of one algorithm."""

    return _load_algorithm(session, slug)


@router.post("/{slug}/verify", response_model=ProofVerificationResponse)
def verify_proof(
    slug: str,
    payload: ProofVerificationRequest,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> ProofVerificationResponse:
    """Check a user proof block against the approved Lean template."""

    algorithm = _load_algorithm(session, slug)
    _check_attempt_ownership(session, user, algorithm, payload.attempt_id)

    runner = ProofRunner(get_settings())
    try:
        result = runner.verify(algorithm.proof_template, payload.proof_code)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    response = ProofVerificationResponse(
        status=result.status,
        duration_ms=result.duration_ms,
        diagnostic=result.diagnostic,
        engine_available=result.engine_available,
    )
    run = attempts.record_run(
        session,
        user,
        algorithm,
        mode="manual",
        proof_code=payload.proof_code,
        attempt_id=payload.attempt_id,
        response=response,
    )
    return response.model_copy(update={"run_id": run.id})


@router.post("/{slug}/auto-prove", response_model=AutoProofResponse)
def auto_prove(
    slug: str,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> AutoProofResponse:
    """Search for a proof automatically using known scripts and Lean suggestions."""

    algorithm = _load_algorithm(session, slug)

    runner = ProofRunner(get_settings())
    result = runner.auto_prove(algorithm.proof_template, algorithm.auto_proof_hints or [])

    response = AutoProofResponse(
        status=result.status,
        duration_ms=result.duration_ms,
        diagnostic=result.diagnostic,
        engine_available=result.engine_available,
        proof_code=result.proof_code,
        tried_candidates=result.tried_candidates,
    )
    attempts.record_run(
        session,
        user,
        algorithm,
        mode="auto",
        proof_code=result.proof_code or "(автопоиск: доказательство не найдено)",
        attempt_id=None,
        response=response,
    )
    return response
