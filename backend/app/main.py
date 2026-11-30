"""FastAPI entry point of the ProofLab backend."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, algorithms, attempts, auth
from app.core.config import get_settings
from app.db import SessionLocal, create_schema
from app.db.seed import seed_initial_data


@asynccontextmanager
async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
    """Prepare the schema and the initial catalogue before serving requests."""

    settings = get_settings()
    if settings.bootstrap_schema:
        create_schema()
    if settings.seed_initial_data:
        with SessionLocal() as session:
            seed_initial_data(session)
    yield


def create_app() -> FastAPI:
    """Build the ASGI application with routers, CORS and health check."""

    settings = get_settings()
    application = FastAPI(
        title="ProofLab API",
        version="1.0.0",
        description=(
            "API веб-системы автоматической проверки корректности алгоритмов "
            "на основе интерактивного доказательства теорем в Lean 4."
        ),
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )

    application.include_router(auth.router, prefix=settings.api_prefix)
    application.include_router(algorithms.router, prefix=settings.api_prefix)
    application.include_router(attempts.router, prefix=settings.api_prefix)
    application.include_router(admin.router, prefix=settings.api_prefix)

    @application.get("/health", tags=["system"])
    def health_check() -> dict[str, str]:
        """Lightweight liveness probe used by the interface and by deployment."""

        return {"status": "ok"}

    return application


app = create_app()
