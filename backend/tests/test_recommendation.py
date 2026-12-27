from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.recommendation.scoring import (
    RecommendationCriteria,
    ScoringWeights,
    build_candidate_stats,
    score_car,
)


def _car(
    car_id: int,
    *,
    price_min: float,
    price_max: float,
    energy_type: str,
    electric_consumption: float | None,
    fuel_consumption: float | None,
    power_kw: float,
    wheelbase_mm: int,
    length_mm: int,
    range_km: int,
):
    return SimpleNamespace(
        id=car_id,
        price_min=price_min,
        price_max=price_max,
        energy_type=energy_type,
        electric_consumption=electric_consumption,
        fuel_consumption=fuel_consumption,
        power_kw=power_kw,
        wheelbase_mm=wheelbase_mm,
        length_mm=length_mm,
        seats=5,
        range_km=range_km,
        smart_driving_level="L2",
    )


def test_weights_normalization() -> None:
    weights = ScoringWeights.from_json('{"budget":30,"energy":20,"space":20,"economy":15,"preference":15}')
    assert abs(sum(weights.as_dict().values()) - 1.0) < 1e-9
    assert weights.budget == 0.30


def test_scoring_prefers_matching_ev() -> None:
    ev = _car(
        1,
        price_min=12.98,
        price_max=15.98,
        energy_type="纯电",
        electric_consumption=13.2,
        fuel_consumption=None,
        power_kw=150,
        wheelbase_mm=2820,
        length_mm=4720,
        range_km=520,
    )
    phev = _car(
        2,
        price_min=18.98,
        price_max=24.98,
        energy_type="插电混动",
        electric_consumption=16.8,
        fuel_consumption=5.2,
        power_kw=200,
        wheelbase_mm=2860,
        length_mm=4780,
        range_km=1100,
    )
    stats = build_candidate_stats([ev, phev])
    criteria = RecommendationCriteria(
        budget_min=10,
        budget_max=20,
        energy_types=("纯电",),
        car_types=("轿车",),
        usage_scenes=("通勤",),
        economy_preference="high",
        space_preference="medium",
    )
    weights = ScoringWeights()
    ev_score = score_car(ev, criteria, weights, stats)
    phev_score = score_car(phev, criteria, weights, stats)
    assert ev_score.energy_score == 1.0
    assert phev_score.energy_score == 0.0
    assert ev_score.total_score > phev_score.total_score
    assert ev_score.reasons


def _demo_headers(client: TestClient) -> dict[str, str]:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    token = login.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_recommendation_api_and_record(client: TestClient) -> None:
    headers = _demo_headers(client)
    response = client.post(
        "/api/v1/recommendations",
        headers=headers,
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
            "include_demo": True,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] == 2
    assert all(item["car"]["energy_type"] == "纯电" for item in data["items"])
    assert data["items"][0]["total_score"] >= data["items"][1]["total_score"]
    assert data["weights"]["budget"] == 0.30

    record = client.get(f"/api/v1/recommendations/{data['id']}", headers=headers)
    assert record.status_code == 200
    assert record.json()["data"]["result_count"] == data["result_count"]


def test_recommendation_hard_filter_and_auth(client: TestClient) -> None:
    denied = client.post("/api/v1/recommendations", json={"top_k": 1})
    assert denied.status_code == 401

    headers = _demo_headers(client)
    response = client.post(
        "/api/v1/recommendations",
        headers=headers,
        json={
            "energy_types": ["插电混动"],
            "car_types": ["SUV"],
            "top_k": 5,
            "use_profile": False,
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["result_count"] == 2
    assert data["items"][0]["car"]["car_type"] == "SUV"
    assert data["items"][0]["car"]["energy_type"] == "插电混动"
