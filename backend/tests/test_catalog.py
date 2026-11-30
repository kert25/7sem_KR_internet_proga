"""Tests of the public catalogue endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

VALID_PROOF = "by\n  exact member_le_maximumFrom initial value tail membership\n"


def test_health_check_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_catalog_contains_seeded_algorithms(client: TestClient) -> None:
    response = client.get("/api/v1/algorithms")

    assert response.status_code == 200
    slugs = {algorithm["slug"] for algorithm in response.json()}
    assert {"maximum-in-list", "linear-search"} <= slugs


def test_algorithm_detail_contains_specification(client: TestClient) -> None:
    response = client.get("/api/v1/algorithms/maximum-in-list")

    assert response.status_code == 200
    body = response.json()
    assert body["preconditions"]
    assert body["postconditions"]
    assert "{{USER_PROOF}}" in body["proof_template"]


def test_unknown_algorithm_returns_not_found(client: TestClient) -> None:
    response = client.get("/api/v1/algorithms/missing")

    assert response.status_code == 404


def test_verification_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/algorithms/maximum-in-list/verify",
        json={"proof_code": VALID_PROOF},
    )

    assert response.status_code == 401


def test_auto_prove_requires_authentication(client: TestClient) -> None:
    response = client.post("/api/v1/algorithms/maximum-in-list/auto-prove")

    assert response.status_code == 401
