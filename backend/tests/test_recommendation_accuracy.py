from __future__ import annotations

from fastapi.testclient import TestClient


def _headers(client: TestClient) -> dict[str, str]:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


def test_ev_sedan_accuracy(client: TestClient) -> None:
    response = client.post(
        "/api/v1/recommendations",
        headers=_headers(client),
        json={
            "budget_min": 10,
            "budget_max": 20,
            "energy_types": ["纯电"],
            "car_types": ["轿车"],
            "usage_scenes": ["通勤"],
            "economy_preference": "high",
            "space_preference": "medium",
            "top_k": 2,
            "use_profile": False,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] == 2
    assert data["items"][0]["car"]["name"] == "星河 S1 2026款"
    assert all(item["car"]["energy_type"] == "纯电" for item in data["items"])
    assert all(0 <= float(item["total_score"]) <= 100 for item in data["items"])
    assert float(data["items"][0]["total_score"]) >= float(data["items"][1]["total_score"])


def test_phev_suv_accuracy(client: TestClient) -> None:
    response = client.post(
        "/api/v1/recommendations",
        headers=_headers(client),
        json={
            "energy_types": ["插电混动"],
            "car_types": ["SUV"],
            "usage_scenes": ["家庭出行"],
            "seats_min": 5,
            "top_k": 5,
            "use_profile": False,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] == 2
    assert data["items"][0]["car"]["car_type"] == "SUV"
    assert data["items"][0]["car"]["energy_type"] == "插电混动"


def test_no_match_still_creates_record(client: TestClient) -> None:
    response = client.post(
        "/api/v1/recommendations",
        headers=_headers(client),
        json={"budget_min": 1, "budget_max": 5, "top_k": 3, "use_profile": False},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] == 0
    assert data["items"] == []
    saved = client.get(f"/api/v1/recommendations/{data['id']}", headers=_headers(client))
    assert saved.status_code == 200
    assert saved.json()["data"]["result_count"] == 0

def test_antislip_preference_uses_four_wheel_drive(client: TestClient) -> None:
    response = client.post(
        "/api/v1/recommendations",
        headers=_headers(client),
        json={"drive_types": ["四驱"], "top_k": 5, "use_profile": False},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] >= 1
    assert all(item["car"]["drive_type"] == "四驱" for item in data["items"])

def test_safety_preference_with_rain_uses_four_wheel_and_safety_reason(client: TestClient) -> None:
    response = client.post(
        "/api/v1/recommendations",
        headers=_headers(client),
        json={
            "drive_types": ["四驱"],
            "safety_preference": "high",
            "top_k": 5,
            "use_profile": False,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] >= 1
    assert all(item["car"]["drive_type"] == "四驱" for item in data["items"])
    assert any("安全配置更完整" in reason for item in data["items"] for reason in item["reasons"])

