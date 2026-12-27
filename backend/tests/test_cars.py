from __future__ import annotations

from decimal import Decimal

from fastapi.testclient import TestClient


def _demo_headers(client: TestClient) -> dict[str, str]:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "demo", "password": "Demo@123456"},
    )
    token = login.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_brand_and_car_list(client: TestClient) -> None:
    brands = client.get("/api/v1/cars/brands")
    assert brands.status_code == 200
    assert len(brands.json()["data"]) == 5

    cars = client.get("/api/v1/cars")
    assert cars.status_code == 200
    payload = cars.json()["data"]
    assert payload["total"] == 20
    assert all(item["is_demo"] is False for item in payload["items"])

    ev_cars = client.get("/api/v1/cars", params={"energy_type": "纯电"})
    assert ev_cars.status_code == 200
    assert ev_cars.json()["data"]["total"] == 9


def test_car_detail_and_compare(client: TestClient) -> None:
    cars = client.get("/api/v1/cars").json()["data"]["items"]
    car_id = cars[0]["id"]

    detail = client.get(f"/api/v1/cars/{car_id}")
    assert detail.status_code == 200
    data = detail.json()["data"]
    assert data["id"] == car_id
    assert data["specification"] is not None
    assert data["images"]

    compare = client.post(
        "/api/v1/cars/compare",
        json={"car_ids": [cars[0]["id"], cars[1]["id"]]},
    )
    assert compare.status_code == 200
    assert len(compare.json()["data"]["cars"]) == 2


def test_car_write_requires_auth_and_favorite_flow(client: TestClient) -> None:
    denied = client.post(
        "/api/v1/cars/brands",
        json={"name": "DEMO 未授权品牌"},
    )
    assert denied.status_code == 401

    headers = _demo_headers(client)
    cars = client.get("/api/v1/cars").json()["data"]["items"]
    car_id = cars[0]["id"]
    favorite = client.post(f"/api/v1/users/favorites/{car_id}", headers=headers)
    assert favorite.status_code in {200, 409}
    favorites = client.get("/api/v1/users/favorites", headers=headers)
    assert favorites.status_code == 200
    assert any(item["id"] == car_id for item in favorites.json()["data"])


def test_price_filter(client: TestClient) -> None:
    result = client.get("/api/v1/cars", params={"min_price": 15, "max_price": 20})
    assert result.status_code == 200
    assert all(Decimal(str(item["price_max"])) >= Decimal("15") for item in result.json()["data"]["items"])

def test_csv_import_upsert(client: TestClient) -> None:
    headers = _demo_headers(client)
    csv_content = """brand_name,series_name,model_name,model_year,price_min,price_max,energy_type,car_type,seats,range_km,power_kw,is_demo
DEMO 导入品牌,DEMO 导入车系,DEMO 导入车型 2026款,2026,9.98,12.98,纯电,轿车,5,430,120,true
"""
    response = client.post(
        "/api/v1/cars/import",
        headers=headers,
        files={"file": ("demo-cars.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    result = response.json()["data"]
    assert result["created"] == 1
    assert result["failed"] == 0

    search = client.get("/api/v1/cars", params={"keyword": "DEMO 导入车型"})
    assert search.status_code == 200
    assert search.json()["data"]["total"] == 1


