from __future__ import annotations

from fastapi.testclient import TestClient


def test_full_user_to_agent_flow(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={
            "username": "integration_user",
            "email": "integration_user@example.com",
            "password": "Password123!",
        },
    )
    assert register.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "integration_user", "password": "Password123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    profile = client.put(
        "/api/v1/users/profile",
        headers=headers,
        json={
            "budget_min": 10,
            "budget_max": 20,
            "energy_types": ["纯电"],
            "car_types": ["轿车"],
            "usage_scenes": ["通勤"],
        },
    )
    assert profile.status_code == 200

    cars = client.get("/api/v1/cars", params={"energy_type": "纯电"})
    assert cars.status_code == 200
    assert cars.json()["data"]["total"] >= 2
    car_id = cars.json()["data"]["items"][0]["id"]

    favorite = client.post(f"/api/v1/users/favorites/{car_id}", headers=headers)
    assert favorite.status_code in {200, 409}

    recommendation = client.post(
        "/api/v1/recommendations",
        headers=headers,
        json={
            "budget_min": 10,
            "budget_max": 20,
            "energy_types": ["纯电"],
            "car_types": ["轿车"],
            "usage_scenes": ["通勤"],
            "top_k": 2,
            "use_profile": True,
        },
    )
    assert recommendation.status_code == 200
    recommendation_data = recommendation.json()["data"]
    assert recommendation_data["result_count"] == 2
    assert recommendation_data["items"][0]["car"]["energy_type"] == "纯电"

    session = client.post("/api/v1/chat/sessions", headers=headers, json={"title": "全链路测试"})
    assert session.status_code == 200
    session_id = session.json()["data"]["session_id"]

    chat = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": "预算10到20万，纯电轿车，主要通勤", "stream": False},
    )
    assert chat.status_code == 200
    chat_data = chat.json()["data"]
    assert chat_data["intent"] == "recommend"
    assert {"get_user_profile", "search_cars", "recommend_cars"}.issubset(chat_data["tool_results"].keys())
    assert chat_data["recommendations"]["result_count"] >= 1

    history = client.get(f"/api/v1/chat/sessions/{session_id}/messages", headers=headers)
    assert history.status_code == 200
    assert len(history.json()["data"]["messages"]) == 2

    health = client.get("/api/v1/health/ready")
    assert health.status_code == 200