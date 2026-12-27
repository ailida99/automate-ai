from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.agents.router import detect_intent, extract_requirements, find_car_ids
from app.db.session import get_session_factory


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("推荐一辆15万左右的纯电SUV", "recommend"),
        ("对比 1 和 2", "compare"),
        ("查看车型 1 的详情", "detail"),
        ("纯电汽车续航受什么影响", "knowledge"),
        ("你好，请介绍一下你自己", "general"),
    ],
)
def test_intent_regression(message: str, expected: str) -> None:
    assert detect_intent(message) == expected


def test_requirement_extraction_and_car_id_resolution() -> None:
    with get_session_factory()() as db:
        requirements = extract_requirements(
            "预算10到20万，纯电SUV，7座，续航500，家庭出行，空间大",
            {},
            db,
        )
        assert requirements["budget_min"] == 10
        assert requirements["budget_max"] == 20
        assert requirements["energy_types"] == ["纯电"]
        assert requirements["seats_exact"] == 7
        assert requirements["range_min"] == 500
        assert "家庭出行" in requirements["usage_scenes"]
        assert requirements["space_preference"] == "high"

        ids = find_car_ids("对比 1 和 2", {}, db)
        assert len(ids) >= 2

        anti_slip = extract_requirements("下雨天，安全系数高的车有没有推荐", {}, db)
        assert anti_slip["drive_types"] == ["四驱"]
        assert anti_slip["safety_preference"] == "high"

        chinese_seats = extract_requirements("推荐一台七座SUV，家庭出行", {}, db)
        assert chinese_seats["seats_exact"] == 7

        exact_seats = extract_requirements("只想要四个座位的车，其他数量不考虑", {}, db)
        assert exact_seats["seats_exact"] == 4
        assert "seats_min" not in exact_seats

        at_least_seats = extract_requirements("至少七座，家庭出行", {}, db)
        assert at_least_seats["seats_min"] == 7
        assert "seats_exact" not in at_least_seats

        above_seats = extract_requirements("七座以上", {}, db)
        assert above_seats["seats_min"] == 7
        assert "seats_exact" not in above_seats

        max_seats = extract_requirements("最多五座，城市通勤", {}, db)
        assert max_seats["seats_max"] == 5
        assert "seats_exact" not in max_seats


def test_follow_up_then_success(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={"username": "followup_user", "email": "followup@example.com", "password": "Password123!"},
    )
    assert register.status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "followup_user", "password": "Password123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    session_id = client.post("/api/v1/chat/sessions", headers=headers, json={}).json()["data"]["session_id"]

    first = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": "我想买辆车", "stream": False},
    ).json()["data"]
    assert first["need_followup"] is True

    second = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={
            "session_id": session_id,
            "message": "预算10到20万，纯电轿车，主要通勤",
            "stream": False,
        },
    ).json()["data"]
    assert second["need_followup"] is False
    assert second["recommendations"] is not None
from app.agents.router import detect_requested_brand


def test_unsupported_brand_is_not_recommended(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    session_id = client.post("/api/v1/chat/sessions", headers=headers, json={}).json()["data"]["session_id"]
    result = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": "想买一台奥迪A6，需要多少钱", "stream": False},
    ).json()["data"]
    assert result["intent"] == "detail"
    assert result["need_followup"] is False
    assert result["recommendations"] is None
    assert "奥迪" in result["answer"]
    assert "没有" in result["answer"]


def test_external_brand_detection() -> None:
    assert detect_requested_brand("想买一台奥迪A6") == "奥迪"
    assert detect_requested_brand("帮我查比亚迪汉") == "比亚迪"

def test_raining_safety_chat_filters_four_wheel_drive(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    session_id = client.post("/api/v1/chat/sessions", headers=headers, json={}).json()["data"]["session_id"]
    result = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={
            "session_id": session_id,
            "message": "下雨天时，安全系数高的车有没有推荐的",
            "stream": False,
        },
    ).json()["data"]
    assert result["intent"] == "recommend"
    assert result["recommendations"] is not None
    items = result["recommendations"]["items"]
    assert items
    assert all(item["car"]["drive_type"] == "四驱" for item in items)
    assert any("安全配置更完整" in reason for item in items for reason in item["reasons"])

def test_history_session_list(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    created = client.post("/api/v1/chat/sessions", headers=headers, json={"title": "新会话"})
    session_id = created.json()["data"]["session_id"]
    sent = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": "你好", "stream": False},
    )
    assert sent.status_code == 200

    history = client.get("/api/v1/chat/sessions", headers=headers)
    assert history.status_code == 200
    sessions = history.json()["data"]
    matched = next(item for item in sessions if item["session_id"] == session_id)
    assert matched["message_count"] == 2
    assert matched["last_message"]
    assert matched["title"] == "你好"

def test_seven_seat_chat_does_not_return_five_seat_cars(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={"username": "seven_seat_user", "email": "seven_seat@example.com", "password": "Password123!"},
    )
    assert register.status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "seven_seat_user", "password": "Password123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    session_id = client.post("/api/v1/chat/sessions", headers=headers, json={}).json()["data"]["session_id"]
    result = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": "推荐一台七座SUV，家庭出行", "stream": False},
    ).json()["data"]
    items = (result.get("recommendations") or {}).get("items", [])
    assert items
    assert all(item["car"]["seats"] >= 7 for item in items)
    assert all(item["car"]["car_type"] == "SUV" for item in items)



def test_exact_four_seat_chat_returns_no_substitute(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    session_id = client.post("/api/v1/chat/sessions", headers=headers, json={}).json()["data"]["session_id"]
    result = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={
            "session_id": session_id,
            "message": "只想要四个座位的车，其他数量不考虑",
            "stream": False,
        },
    ).json()["data"]
    assert result["intent"] == "recommend"
    items = (result.get("recommendations") or {}).get("items", [])
    assert items == []
    assert "4 座" in result["answer"]
    assert "不会用其他座位数" in result["answer"]


def test_delete_chat_session(client: TestClient) -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}
    session_id = client.post("/api/v1/chat/sessions", headers=headers, json={"title": "待删除会话"}).json()["data"]["session_id"]

    before = client.get("/api/v1/chat/sessions", headers=headers).json()["data"]
    assert any(item["session_id"] == session_id for item in before)

    deleted = client.delete(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["data"]["deleted"] is True

    after = client.get("/api/v1/chat/sessions", headers=headers).json()["data"]
    assert all(item["session_id"] != session_id for item in after)

    again = client.delete(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert again.status_code == 404
