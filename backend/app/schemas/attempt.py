"""Schemas of proof attempts and run history."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AttemptCreate(BaseModel):
    """Payload that creates a saved proof attempt."""

    model_config = ConfigDict(extra="forbid")

    algorithm_slug: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=160)
    proof_code: str = Field(min_length=1, max_length=20_000)


class AttemptUpdate(BaseModel):
    """Editable fields of an existing attempt."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=160)
    proof_code: str | None = Field(default=None, min_length=1, max_length=20_000)


class AttemptSummary(BaseModel):
    """List item describing one saved attempt."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    algorithm_slug: str
    algorithm_title: str
    created_at: datetime
    updated_at: datetime
    last_status: str | None = None


class AttemptDetail(AttemptSummary):
    """Saved attempt together with the editable proof text."""

    proof_code: str


class RunOut(BaseModel):
    """One recorded proof-engine invocation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    algorithm_slug: str
    attempt_id: int | None
    mode: str
    status: str
    duration_ms: int
    diagnostic: str
    proof_code: str
    created_at: datetime
