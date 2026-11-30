"""Unit tests of the Lean execution boundary."""

from __future__ import annotations

from app.core.config import Settings
from app.services.proof_runner import ProofRunner, split_command


def test_split_command_keeps_windows_backslashes() -> None:
    command = r'"C:\Users\student\.elan\bin\lake.exe" env lean'

    parts = split_command(command)

    assert parts == [r"C:\Users\student\.elan\bin\lake.exe", "env", "lean"]


def test_runner_reports_absent_proof_engine() -> None:
    runner = ProofRunner(Settings(lean_command="command-that-does-not-exist"))
    template = "theorem smoke_test : True := {{USER_PROOF}}"

    result = runner.verify(template, "by trivial")

    assert result.status == "engine_unavailable"
    assert result.engine_available is False


def test_template_without_marker_is_rejected() -> None:
    runner = ProofRunner(Settings())

    try:
        runner.verify("theorem broken : True := by trivial", "by trivial")
    except ValueError as error:
        assert "маркер" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("ValueError expected")


def test_oversized_proof_is_rejected() -> None:
    runner = ProofRunner(Settings(proof_source_limit=10))

    try:
        runner.verify("theorem a : True := {{USER_PROOF}}", "by\n  trivial\n")
    except ValueError as error:
        assert "превышает" in str(error)
    else:  # pragma: no cover - defensive
        raise AssertionError("ValueError expected")
