"""Administrative endpoints for the algorithm catalogue."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db import get_db
from app.db.models import Algorithm, User
from app.schemas.algorithm import AlgorithmDetail, AlgorithmWrite
from app.services import algorithm_catalog

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post(
    "/algorithms", response_model=AlgorithmDetail, status_code=status.HTTP_201_CREATED
)
def create_algorithm(
    payload: AlgorithmWrite,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_db),
) -> Algorithm:
    """Add an algorithm card; the administrator only manages the catalogue."""

    if algorithm_catalog.get_algorithm(session, payload.slug) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Алгоритм с таким идентификатором уже существует.",
        )
    return algorithm_catalog.create_algorithm(session, payload)


@router.put("/algorithms/{slug}", response_model=AlgorithmDetail)
def replace_algorithm(
    slug: str,
    payload: AlgorithmWrite,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_db),
) -> Algorithm:
    """Replace an existing algorithm card."""

    algorithm = algorithm_catalog.get_algorithm(session, slug)
    if algorithm is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Алгоритм не найден.",
        )
    if payload.slug != slug:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Идентификатор алгоритма нельзя изменить.",
        )
    return algorithm_catalog.replace_algorithm(session, algorithm, payload)
