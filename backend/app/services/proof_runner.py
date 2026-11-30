"""Controlled execution boundary for Lean 4 proof verification.

The module owns the only place where the backend starts an external process.  User
input never reaches a shell: a proof block is inserted into an approved Lean
template, the resulting file is written to a private temporary directory and Lean is
started with an explicit argument vector.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import tempfile
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings

USER_PROOF_MARKER = "{{USER_PROOF}}"
MAX_DIAGNOSTIC_LENGTH = 8_000
_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")
_EXACT_SUGGESTION = re.compile(r"Try this:\s*(.+)")
_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_AUTOMATIC_CANDIDATES = (
    "by\n  exact?",
    "by\n  simp",
    "by\n  simp_all",
)


@dataclass(frozen=True)
class ProofRunResult:
    """Result of exactly one Lean invocation."""

    status: str
    duration_ms: int
    diagnostic: str
    engine_available: bool
    proof_code: str | None = None


@dataclass(frozen=True)
class AutoProofResult:
    """Result of the automatic proof search over a list of candidate scripts."""

    status: str
    duration_ms: int
    diagnostic: str
    engine_available: bool
    proof_code: str | None
    tried_candidates: int


def split_command(command: str) -> list[str]:
    """Split a configured command line preserving Windows backslashes.

    ``shlex.split`` in POSIX mode treats a backslash as an escape character, so the
    command ``C:\\tools\\lake.exe env lean`` would turn into ``C:toolslake.exe``.  The
    non-POSIX mode keeps backslashes and surrounding quotes, which are stripped here.
    """

    parts = shlex.split(command, posix=False)
    return [part.strip().strip('"').strip("'") for part in parts if part.strip()]


def _attempt_word(count: int) -> str:
    """Pick the Russian noun form for a number of attempts."""

    if count % 10 == 1 and count % 100 != 11:
        return "попытку"
    if count % 10 in {2, 3, 4} and count % 100 not in {12, 13, 14}:
        return "попытки"
    return "попыток"


def _clean_diagnostic(text: str) -> str:
    """Remove ANSI colouring and cap the length of an engine diagnostic."""

    cleaned = _ANSI_ESCAPE.sub("", text).strip()
    if len(cleaned) <= MAX_DIAGNOSTIC_LENGTH:
        return cleaned
    return f"{cleaned[:MAX_DIAGNOSTIC_LENGTH]}\n… вывод сокращён"


class ProofRunner:
    """Build and run one Lean file per verification request."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def verify(self, template: str, proof_code: str) -> ProofRunResult:
        """Insert a proof block into an approved template and invoke Lean."""

        self._check_template(template)
        self._check_size(proof_code)
        result = self._run(self._compose(template, proof_code))
        return ProofRunResult(
            status=result.status,
            duration_ms=result.duration_ms,
            diagnostic=result.diagnostic,
            engine_available=result.engine_available,
            proof_code=proof_code,
        )

    def auto_prove(self, template: str, hints: Sequence[str]) -> AutoProofResult:
        """Try known proof scripts, then the built-in tactic suggestions."""

        self._check_template(template)
        started = time.perf_counter()
        deadline = started + self._settings.auto_prove_total_seconds
        candidates: list[str] = []

        for hint in hints:
            if hint.strip() and hint not in candidates:
                candidates.append(hint)
        for candidate in _AUTOMATIC_CANDIDATES:
            if candidate not in candidates:
                candidates.append(candidate)

        tried = 0
        last_diagnostic = "Автоматический поиск доказательства не дал результата."
        for candidate in candidates:
            if time.perf_counter() > deadline:
                last_diagnostic = (
                    "Исчерпан бюджет времени автоматического поиска доказательства."
                )
                break
            tried += 1
            result = self.verify(template, candidate)

            if result.status in {"engine_unavailable", "timeout"}:
                return AutoProofResult(
                    status=result.status,
                    duration_ms=self._elapsed(started),
                    diagnostic=result.diagnostic,
                    engine_available=result.engine_available,
                    proof_code=None,
                    tried_candidates=tried,
                )

            if result.status == "proved":
                return AutoProofResult(
                    status="proved",
                    duration_ms=self._elapsed(started),
                    diagnostic=(
                        "Доказательство найдено автоматически "
                        f"за {tried} {_attempt_word(tried)}.\n{result.diagnostic}"
                    ),
                    engine_available=True,
                    proof_code=candidate,
                    tried_candidates=tried,
                )

            suggestion = self._extract_suggestion(result.diagnostic)
            if suggestion is not None:
                confirmed = self.verify(template, suggestion)
                tried += 1
                if confirmed.status == "proved":
                    return AutoProofResult(
                        status="proved",
                        duration_ms=self._elapsed(started),
                        diagnostic=(
                            "Доказательство найдено автоматически: Lean предложил "
                            f"тактику `{suggestion.strip()}`.\n{confirmed.diagnostic}"
                        ),
                        engine_available=True,
                        proof_code=suggestion,
                        tried_candidates=tried,
                    )

            last_diagnostic = result.diagnostic

        return AutoProofResult(
            status="not_proved",
            duration_ms=self._elapsed(started),
            diagnostic=last_diagnostic,
            engine_available=True,
            proof_code=None,
            tried_candidates=tried,
        )

    # -- internals ---------------------------------------------------------

    def _run(self, source: str) -> ProofRunResult:
        """Write the source to a temporary directory and run Lean on it."""

        command = split_command(self._settings.lean_command)
        if not command:
            return ProofRunResult(
                status="engine_unavailable",
                duration_ms=0,
                diagnostic="Команда proof engine не настроена.",
                engine_available=False,
            )

        started = time.perf_counter()
        try:
            with tempfile.TemporaryDirectory(prefix="prooflab-run-") as directory:
                source_path = Path(directory) / "Proof.lean"
                source_path.write_text(source, encoding="utf-8")
                process = subprocess.Popen(  # noqa: S603 - fixed argument vector
                    [*command, str(source_path)],
                    cwd=str(self._settings.lean_project_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    shell=False,
                    creationflags=_CREATE_NO_WINDOW,
                )
                try:
                    stdout, stderr = process.communicate(
                        timeout=self._settings.proof_timeout_seconds
                    )
                except subprocess.TimeoutExpired:
                    self._terminate(process)
                    stdout, stderr = process.communicate()
                    return ProofRunResult(
                        status="timeout",
                        duration_ms=self._elapsed(started),
                        diagnostic=(
                            "Превышено допустимое время проверки доказательства "
                            f"({self._settings.proof_timeout_seconds} с)."
                        ),
                        engine_available=True,
                    )
        except FileNotFoundError:
            return ProofRunResult(
                status="engine_unavailable",
                duration_ms=self._elapsed(started),
                diagnostic=(
                    "Lean 4 не установлен или команда proof engine недоступна. "
                    "Установите Lean 4 и настройте переменную LEAN_COMMAND."
                ),
                engine_available=False,
            )
        except OSError as error:
            return ProofRunResult(
                status="engine_unavailable",
                duration_ms=self._elapsed(started),
                diagnostic=f"Не удалось запустить proof engine: {error}.",
                engine_available=False,
            )

        diagnostic = _clean_diagnostic(f"{stdout}\n{stderr}")
        if process.returncode == 0:
            return ProofRunResult(
                status="proved",
                duration_ms=self._elapsed(started),
                diagnostic=diagnostic or "Доказательство успешно проверено Lean 4.",
                engine_available=True,
            )
        return ProofRunResult(
            status="not_proved",
            duration_ms=self._elapsed(started),
            diagnostic=diagnostic or "Lean 4 не смог подтвердить доказательство.",
            engine_available=True,
        )

    @staticmethod
    def _terminate(process: subprocess.Popen[str]) -> None:
        """Kill Lean together with its child processes."""

        if os.name == "nt":
            subprocess.run(  # noqa: S603, S607 - taskkill is a Windows builtin tool
                ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                capture_output=True,
                check=False,
                creationflags=_CREATE_NO_WINDOW,
            )
            return
        process.kill()

    def _compose(self, template: str, proof_code: str) -> str:
        self._check_template(template)
        return template.replace(USER_PROOF_MARKER, proof_code)

    @staticmethod
    def _check_template(template: str) -> None:
        if template.count(USER_PROOF_MARKER) != 1:
            raise ValueError("Шаблон доказательства должен содержать один маркер вставки.")

    def _check_size(self, proof_code: str) -> None:
        if len(proof_code) > self._settings.proof_source_limit:
            raise ValueError("Размер доказательства превышает допустимый предел.")

    @staticmethod
    def _extract_suggestion(diagnostic: str) -> str | None:
        """Turn an ``exact?`` hint into a proof block accepted by the template."""

        match = _EXACT_SUGGESTION.search(diagnostic)
        if match is None:
            return None
        tactic = match.group(1).strip()
        if not tactic:
            return None
        return f"by\n  {tactic}"

    @staticmethod
    def _elapsed(started: float) -> int:
        return round((time.perf_counter() - started) * 1000)
