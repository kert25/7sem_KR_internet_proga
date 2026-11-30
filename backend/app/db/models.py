"""ORM models of the ProofLab domain."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    """Return the current moment as a timezone-aware UTC value."""

    return datetime.now(UTC)


class User(Base):
    """Registered person who owns proof attempts."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    attempts: Mapped[list[ProofAttempt]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    sessions: Mapped[list[UserSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def is_admin(self) -> bool:
        """Tell whether the user may edit the algorithm catalog."""

        return self.role == "admin"


class UserSession(Base):
    """Server-side session; the browser only keeps an opaque identifier."""

    __tablename__ = "user_sessions"

    token_fingerprint: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="sessions")


class Algorithm(Base):
    """Educational card and formal template of one supported algorithm."""

    __tablename__ = "algorithms"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(80))
    difficulty: Mapped[str] = mapped_column(String(40))
    short_description: Mapped[str] = mapped_column(String(400))
    description: Mapped[str] = mapped_column(Text)
    input_data: Mapped[str] = mapped_column(Text)
    output_data: Mapped[str] = mapped_column(Text)
    preconditions: Mapped[str] = mapped_column(Text)
    postconditions: Mapped[str] = mapped_column(Text)
    invariant_description: Mapped[str | None] = mapped_column(Text, default=None)
    pseudocode: Mapped[str] = mapped_column(Text)

    proof_template: Mapped[str] = mapped_column(Text)
    default_proof: Mapped[str] = mapped_column(Text)
    auto_proof_hints: Mapped[list[str]] = mapped_column(JSON, default=list)

    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class ProofAttempt(Base):
    """Named draft of a proof owned by exactly one user."""

    __tablename__ = "proof_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    algorithm_id: Mapped[int] = mapped_column(
        ForeignKey("algorithms.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(160))
    proof_code: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="attempts")
    algorithm: Mapped[Algorithm] = relationship()
    runs: Mapped[list[ProofRun]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", passive_deletes=True
    )


class ProofRun(Base):
    """Immutable record of one proof-engine invocation."""

    __tablename__ = "proof_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    algorithm_id: Mapped[int] = mapped_column(
        ForeignKey("algorithms.id", ondelete="CASCADE"), index=True
    )
    attempt_id: Mapped[int | None] = mapped_column(
        ForeignKey("proof_attempts.id", ondelete="CASCADE"), default=None, index=True
    )
    mode: Mapped[str] = mapped_column(String(16), default="manual")
    status: Mapped[str] = mapped_column(String(32))
    duration_ms: Mapped[int] = mapped_column(default=0)
    proof_code: Mapped[str] = mapped_column(Text)
    template_snapshot: Mapped[str] = mapped_column(Text, default="")
    diagnostic: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )

    attempt: Mapped[ProofAttempt | None] = relationship(back_populates="runs")
    algorithm: Mapped[Algorithm] = relationship()
