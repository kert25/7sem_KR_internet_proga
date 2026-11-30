"""Database-backed access to the algorithm catalogue."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Algorithm
from app.schemas.algorithm import AlgorithmWrite


def list_algorithms(session: Session, *, include_unpublished: bool = False) -> list[Algorithm]:
    """Return catalogue cards ordered by title."""

    statement = select(Algorithm).order_by(Algorithm.title)
    if not include_unpublished:
        statement = statement.where(Algorithm.is_published.is_(True))
    return list(session.scalars(statement).all())


def get_algorithm(session: Session, slug: str) -> Algorithm | None:
    """Find one algorithm card by its public slug."""

    return session.scalar(select(Algorithm).where(Algorithm.slug == slug))


def create_algorithm(session: Session, payload: AlgorithmWrite) -> Algorithm:
    """Insert a new algorithm card; the caller checks slug uniqueness."""

    algorithm = Algorithm(**payload.model_dump())
    session.add(algorithm)
    session.commit()
    session.refresh(algorithm)
    return algorithm


def replace_algorithm(
    session: Session, algorithm: Algorithm, payload: AlgorithmWrite
) -> Algorithm:
    """Replace every editable field of an existing card."""

    for field, value in payload.model_dump().items():
        setattr(algorithm, field, value)
    session.commit()
    session.refresh(algorithm)
    return algorithm
