"""Runtime configuration for the ProofLab API service."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from shutil import which

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent


def _default_lean_command() -> str:
    """Locate Lake in PATH or in elan's per-user installation directory."""

    lake_in_path = which("lake")
    if lake_in_path:
        return f'"{lake_in_path}" env lean'

    elan_lake = Path.home() / ".elan" / "bin" / "lake.exe"
    if elan_lake.is_file():
        return f'"{elan_lake}" env lean'
    return "lake env lean"


class Settings(BaseSettings):
    """Application settings loaded from environment variables when present."""

    app_name: str = "ProofLab"
    api_prefix: str = "/api/v1"

    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'prooflab.db').as_posix()}"
    bootstrap_schema: bool = True
    seed_initial_data: bool = True

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    lean_command: str = _default_lean_command()
    lean_project_dir: Path = PROJECT_ROOT / "lean"
    proof_timeout_seconds: int = 20
    proof_source_limit: int = 20_000
    auto_prove_total_seconds: int = 90

    session_cookie_name: str = "prooflab_session"
    session_ttl_hours: int = 24 * 7
    cookie_secure: bool = False

    admin_email: str = "admin@prooflab.ru"
    admin_password: str = "prooflab-admin"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return one cached settings object for the process."""

    return Settings()
