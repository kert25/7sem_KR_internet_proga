"""End-to-end tests that run the real Lean 4 proof engine."""

from __future__ import annotations

from fastapi.testclient import TestClient

MAXIMUM_PROOF = "by\n  exact member_le_maximumFrom initial value tail membership\n"
LINEAR_SEARCH_PROOF = "by\n  exact linearSearch_absent values notFound\n"


def test_valid_maximum_proof_is_proved(client: TestClient, registered) -> None:
    client, _user = registered

    response = client.post(
        "/api/v1/algorithms/maximum-in-list/verify",
        json={"proof_code": MAXIMUM_PROOF},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "proved"
    assert body["engine_available"] is True
    assert body["run_id"] is not None


def test_incomplete_proof_is_not_proved(client: TestClient, registered) -> None:
    client, _user = registered

    response = client.post(
        "/api/v1/algorithms/maximum-in-list/verify",
        json={"proof_code": "by\n  trivial\n"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_proved"
    assert body["diagnostic"]


def test_linear_search_proof_is_proved(client: TestClient, registered) -> None:
    client, _user = registered

    response = client.post(
        "/api/v1/algorithms/linear-search/verify",
        json={"proof_code": LINEAR_SEARCH_PROOF},
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "proved"


def test_auto_prove_finds_maximum_proof(client: TestClient, registered) -> None:
    client, _user = registered

    response = client.post("/api/v1/algorithms/maximum-in-list/auto-prove")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "proved"
    assert body["proof_code"]
    assert body["tried_candidates"] >= 1


def test_runs_are_recorded_in_history(client: TestClient, registered) -> None:
    client, _user = registered
    client.post(
        "/api/v1/algorithms/maximum-in-list/verify",
        json={"proof_code": MAXIMUM_PROOF},
    )

    response = client.get("/api/v1/runs")

    assert response.status_code == 200
    history = response.json()
    assert len(history) >= 1
    assert history[0]["algorithm_slug"] == "maximum-in-list"
    assert history[0]["status"] == "proved"
