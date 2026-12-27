from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from app.core.exceptions import AppException
from app.db.session import get_session_factory
from app.repositories import user_repository
from app.schemas.car import CompareRequest
from app.schemas.recommendation import RecommendationRequest
from app.services import car_service
from app.services.knowledge_service import get_knowledge_service
from app.recommendation.engine import recommend


def _session():
    return get_session_factory()()


@tool
def search_cars(
    brand_id: int | None = None,
    series_id: int | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    energy_type: str | None = None,
    drive_type: str | None = None,
    car_type: str | None = None,
    seats_min: int | None = None,
    seats_exact: int | None = None,
    seats_max: int | None = None,
    range_min: int | None = None,
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    """查询符合条件的汽车列表，返回结构化车型信息。"""
    with _session() as db:
        data = car_service.list_cars(
            db,
            brand_id=brand_id,
            series_id=series_id,
            min_price=min_price,
            max_price=max_price,
            energy_type=energy_type,
            drive_type=drive_type,
            car_type=car_type,
            seats_min=seats_min,
            seats_exact=seats_exact,
            seats_max=seats_max,
            range_min=range_min,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )
        return {
            "items": [item.model_dump(mode="json") for item in data["items"]],
            "total": data["total"],
            "page": data["page"],
            "page_size": data["page_size"],
        }


@tool
def recommend_cars(user_id: int, requirements: dict[str, Any]) -> dict[str, Any]:
    """根据用户 ID 和结构化购车条件调用推荐算法，返回 Top-K 车型和评分。"""
    with _session() as db:
        user = user_repository.get_user_by_id(db, user_id)
        if not user:
            return {"status": "error", "message": "用户不存在"}
        request = RecommendationRequest(**requirements)
        result = recommend(db, user, request)
        return result.model_dump(mode="json")


@tool
def compare_cars(car_ids: list[int]) -> dict[str, Any]:
    """对比 2 到 3 款车型，返回来自数据库的真实配置参数。"""
    with _session() as db:
        result = car_service.compare_cars(db, CompareRequest(car_ids=car_ids).car_ids)
        return result.model_dump(mode="json")


@tool
def get_car_detail(car_id: int) -> dict[str, Any]:
    """根据车型 ID 查询车型详情、配置和图片。"""
    with _session() as db:
        model = car_service.get_car(db, car_id)
        return car_service.car_detail(model).model_dump(mode="json")


@tool
def search_knowledge(query: str, top_k: int = 6) -> dict[str, Any]:
    """检索汽车知识库，返回相关知识和来源；向量配置缺失时返回明确错误。"""
    try:
        hits = get_knowledge_service().search(query, top_k=top_k)
        return {
            "status": "ok",
            "hits": [
                {
                    "document_id": hit.document_id,
                    "chunk_index": hit.chunk_index,
                    "title": hit.title,
                    "source": hit.source,
                    "content": hit.content,
                    "score": hit.score,
                }
                for hit in hits
            ],
        }
    except AppException as exc:
        return {"status": "error", "message": exc.message}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


@tool
def get_user_profile(user_id: int) -> dict[str, Any]:
    """获取用户购车画像和偏好，用于推荐条件合并。"""
    with _session() as db:
        user = user_repository.get_user_by_id(db, user_id)
        if not user:
            return {"status": "error", "message": "用户不存在"}
        profile = user.profile
        return {
            "status": "ok",
            "user_id": user.id,
            "profile": {
                "budget_min": str(profile.budget_min) if profile and profile.budget_min is not None else None,
                "budget_max": str(profile.budget_max) if profile and profile.budget_max is not None else None,
                "preferred_brand_ids": profile.preferred_brand_ids if profile else [],
                "energy_types": profile.energy_types if profile else [],
                "car_types": profile.car_types if profile else [],
                "usage_scenes": profile.usage_scenes if profile else [],
                "space_preference": profile.space_preference if profile else None,
                "economy_preference": profile.economy_preference if profile else None,
                "comfort_preference": profile.comfort_preference if profile else None,
                "power_preference": profile.power_preference if profile else None,
            },
        }


AGENT_TOOLS = [search_cars, recommend_cars, compare_cars, get_car_detail, search_knowledge, get_user_profile]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}

