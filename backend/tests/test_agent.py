from __future__ import annotations

from fastapi.testclient import TestClient


def _register_and_login(client: TestClient) -> dict[str, str]:
    username = "phase5_user"
    register = client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": "phase5@example.com", "password": "Password123!"},
    )
    assert register.status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "Password123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


def _new_session(client: TestClient, headers: dict[str, str]) -> str:
    response = client.post("/api/v1/chat/sessions", headers=headers, json={"title": "测试会话"})
    assert response.status_code == 200
    return response.json()["data"]["session_id"]


def _send(client: TestClient, headers: dict[str, str], session_id: str, message: str) -> dict:
    response = client.post(
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": message, "stream": False},
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_multi_turn_recommendation_and_history(client: TestClient) -> None:
    headers = _register_and_login(client)
    session_id = _new_session(client, headers)

    first = _send(client, headers, session_id, "我想买辆车")
    assert first["intent"] == "recommend"
    assert first["need_followup"] is True
    assert "预算" in first["answer"]

    second = _send(client, headers, session_id, "预算10到20万，纯电轿车，主要通勤")
    assert second["intent"] == "recommend"
    assert second["need_followup"] is False
    assert second["recommendations"] is not None
    assert second["recommendations"]["result_count"] >= 1
    assert "recommend_cars" in second["tool_results"]
    assert "search_cars" in second["tool_results"]

    history = client.get(f"/api/v1/chat/sessions/{session_id}/messages", headers=headers)
    assert history.status_code == 200
    messages = history.json()["data"]["messages"]
    assert len(messages) == 4
    assert messages[0]["role"] == "user"
    assert messages[-1]["role"] == "assistant"


def test_compare_detail_knowledge_and_general(client: TestClient) -> None:
    headers = _register_and_login(client)
    session_id = _new_session(client, headers)

    compared = _send(client, headers, session_id, "对比 1 和 2")
    assert compared["intent"] == "compare"
    assert compared["comparison"] is not None
    assert len(compared["comparison"]["cars"]) == 2
    assert "compare_cars" in compared["tool_results"]

    detail = _send(client, headers, session_id, "查看车型 1 的详情")
    assert detail["intent"] == "detail"
    assert "get_car_detail" in detail["tool_results"]

    knowledge = _send(client, headers, session_id, "纯电汽车续航受什么影响")
    assert knowledge["intent"] == "knowledge"
    assert knowledge["tool_results"]["search_knowledge"]["status"] == "error"

    general = _send(client, headers, session_id, "你好，你是谁")
    assert general["intent"] == "general"
    assert general["answer"]


def test_sse_stream_returns_done_event(client: TestClient) -> None:
    headers = _register_and_login(client)
    session_id = _new_session(client, headers)
    with client.stream(
        "POST",
        "/api/v1/chat/messages",
        headers=headers,
        json={"session_id": session_id, "message": "你好", "stream": True},
    ) as response:
        assert response.status_code == 200
        body = "".join(response.iter_text())
    assert "event: status" in body
    assert "event: token" in body
    assert "event: done" in body
    assert "session_id" in body
