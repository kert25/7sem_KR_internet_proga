"""Tests of saved attempts, ownership isolation and administrator rights."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import unique_email


def _register(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": unique_email(), "display_name": "Студент", "password": "prooflab123"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _create_attempt(client: TestClient, title: str = "Попытка 1") -> dict:
    response = client.post(
        "/api/v1/attempts",
        json={
            "algorithm_slug": "maximum-in-list",
            "title": title,
            "proof_code": "by\n  trivial\n",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_attempt_lifecycle(client: TestClient) -> None:
    _register(client)
    attempt = _create_attempt(client)

    listed = client.get("/api/v1/attempts")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [attempt["id"]]

    updated = client.patch(
        f"/api/v1/attempts/{attempt['id']}",
        json={"title": "Новое название"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Новое название"

    deleted = client.delete(f"/api/v1/attempts/{attempt['id']}")
    assert deleted.status_code == 204
    assert client.get("/api/v1/attempts").json() == []


def test_attempt_for_unknown_algorithm_is_rejected(client: TestClient) -> None:
    _register(client)

    response = client.post(
        "/api/v1/attempts",
        json={
            "algorithm_slug": "does-not-exist",
            "title": "Попытка",
            "proof_code": "by\n  trivial\n",
        },
    )

    assert response.status_code == 404


def test_attempts_of_other_users_are_invisible(client: TestClient) -> None:
    _register(client)
    attempt = _create_attempt(client)
    client.post("/api/v1/auth/logout")

    _register(client)
    response = client.get(f"/api/v1/attempts/{attempt['id']}")

    assert response.status_code == 404


def test_run_attached_to_attempt_requires_ownership(client: TestClient) -> None:
    _register(client)
    attempt = _create_attempt(client)
    client.post("/api/v1/auth/logout")

    _register(client)
    response = client.post(
        "/api/v1/algorithms/maximum-in-list/verify",
        json={"proof_code": "by\n  trivial\n", "attempt_id": attempt["id"]},
    )

    assert response.status_code == 404


def test_attempt_history_collects_runs(client: TestClient) -> None:
    _register(client)
    attempt = _create_attempt(client)

    client.post(
        "/api/v1/algorithms/maximum-in-list/verify",
        json={
            "proof_code": "by\n  exact member_le_maximumFrom initial value tail membership\n",
            "attempt_id": attempt["id"],
        },
    )

    runs = client.get(f"/api/v1/attempts/{attempt['id']}/runs")
    assert runs.status_code == 200
    assert len(runs.json()) == 1
    assert runs.json()[0]["status"] == "proved"

    detail = client.get(f"/api/v1/attempts/{attempt['id']}")
    assert detail.json()["last_status"] == "proved"


def test_catalog_management_requires_admin(client: TestClient, registered) -> None:
    client, _user = registered

    response = client.post("/api/v1/admin/algorithms", json={})

    assert response.status_code == 403


def test_admin_can_create_algorithm(client: TestClient, admin_client: TestClient) -> None:
    payload = {
        "slug": "sum-of-list",
        "title": "Сумма элементов списка",
        "category": "Обработка последовательностей",
        "difficulty": "Начальный",
        "short_description": "Вычисление суммы элементов списка.",
        "description": "Алгоритм сворачивает список функцией сложения.",
        "input_data": "Список натуральных чисел.",
        "output_data": "Натуральное число — сумма элементов.",
        "preconditions": "Дополнительные предусловия отсутствуют.",
        "postconditions": "Результат равен сумме элементов списка.",
        "pseudocode": "total = 0\nfor value in values:\n    total += value\nreturn total",
        "proof_template": (
            "import ProofLab\n\nnamespace ProofLab\n\n"
            "theorem sum_correct : True := {{USER_PROOF}}\n\nend ProofLab\n"
        ),
        "default_proof": "by\n  trivial\n",
        "auto_proof_hints": ["by\n  trivial"],
        "is_published": True,
    }

    response = admin_client.post("/api/v1/admin/algorithms", json=payload)

    assert response.status_code == 201, response.text
    assert response.json()["slug"] == "sum-of-list"

    duplicate = admin_client.post("/api/v1/admin/algorithms", json=payload)
    assert duplicate.status_code == 409
