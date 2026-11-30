"""Pydantic schemas of the algorithm catalogue and proof verification."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class AlgorithmSummary(BaseModel):
    """Compact algorithm representation for the catalog page."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    category: str
    short_description: str
    difficulty: str


class AlgorithmDetail(AlgorithmSummary):
    """Full educational and formal description of an algorithm."""

    description: str
    input_data: str
    output_data: str
    preconditions: str
    postconditions: str
    invariant_description: str | None = None
    pseudocode: str
    default_proof: str = Field(
        description="Initial Lean proof block offered in the workspace."
    )
    proof_template: str = Field(
        description="Approved Lean template; the user block is inserted at {{USER_PROOF}}."
    )


class AlgorithmWrite(BaseModel):
    """Payload used by an administrator to create or update an algorithm card."""

    model_config = ConfigDict(extra="forbid")

    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=64)
    title: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    difficulty: str = Field(min_length=1, max_length=40)
    short_description: str = Field(min_length=1, max_length=400)
    description: str = Field(min_length=1)
    input_data: str = Field(min_length=1)
    output_data: str = Field(min_length=1)
    preconditions: str = Field(min_length=1)
    postconditions: str = Field(min_length=1)
    invariant_description: str | None = None
    pseudocode: str = Field(min_length=1)
    proof_template: str = Field(min_length=1)
    default_proof: str = Field(min_length=1, max_length=20_000)
    auto_proof_hints: list[str] = Field(default_factory=list)
    is_published: bool = True


class ProofVerificationRequest(BaseModel):
    """Proof text that will be embedded into an approved Lean template."""

    model_config = ConfigDict(extra="forbid")

    proof_code: str = Field(min_length=1, max_length=20_000)
    attempt_id: int | None = Field(
        default=None, description="Attempt the run should be attached to."
    )


class ProofVerificationResponse(BaseModel):
    """Normalized result of one proof-engine invocation."""

    status: str
    duration_ms: int
    diagnostic: str
    engine_available: bool
    run_id: int | None = None


class AutoProofResponse(ProofVerificationResponse):
    """Result of the automatic proof search."""

    proof_code: str | None = None
    tried_candidates: int = 0
