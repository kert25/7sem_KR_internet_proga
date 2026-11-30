"""Tests of registration, authentication and session handling."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import unique_email


def _register(client: TestClient, email: str, password: str = "prooflab123"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": "Студент", "password": password},
    )


def test_registration_creates_session_and_profile(client: TestClient) -> None:
    email = unique_email()

    response = _register(client, email)

    assert response.status_code == 201, response.text
    assert response.json()["email"] == email
    assert response.json()["role"] == "user"
    assert "password" not in response.json()

    profile = client.get("/api/v1/auth/me")
    assert profile.status_code == 200
    assert profile.json()["email"] == email


def test_duplicate_email_is_rejected(client: TestClient) -> None:
    email = unique_email()
    assert _register(client, email).status_code == 201

    second = _register(client, email)

    assert second.status_code == 409


def test_weak_password_is_rejected(client: TestClient) -> None:
    response = _register(client, unique_email(), password="onlyletters")

    assert response.status_code == 422


def test_login_with_wrong_password_returns_unauthorized(client: TestClient) -> None:
    email = unique_email()
    assert _register(client, email).status_code == 201

    client.post("/api/v1/auth/logout")
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "wrong-password-1"}
    )

    assert response.status_code == 401


def test_logout_invalidates_session(client: TestClient) -> None:
    assert _register(client, unique_email()).status_code == 201

    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_anonymous_profile_request_returns_unauthorized(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
