from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient


def test_register_login_and_profile(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={
            "username": "phase2_user",
            "email": "phase2_user@example.com",
            "password": "Password123!",
        },
    )
    assert register.status_code == 200
    assert register.json()["data"]["username"] == "phase2_user"

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "phase2_user", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["data"]["username"] == "phase2_user"

    updated = client.put(
        "/api/v1/users/profile",
        headers=headers,
        json={
            "budget_min": 15,
            "budget_max": 25,
            "energy_types": ["纯电"],
            "usage_scenes": ["通勤"],
        },
    )
    assert updated.status_code == 200
    assert Decimal(str(updated.json()["data"]["budget_max"])) == Decimal("25")


def test_protected_endpoint_requires_token(client: TestClient) -> None:
    response = client.get("/api/v1/users/me")
    assert response.status_code == 401
    assert response.json()["code"] == 401


def test_demo_user_login(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["token_type"] == "bearer"
