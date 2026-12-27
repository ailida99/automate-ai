from __future__ import annotations

from dataclasses import asdict
from decimal import Decimal
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models.user import SysUser
from app.recommendation.scoring import (
    RecommendationCriteria,
    ScoringWeights,
    build_candidate_stats,
    score_car,
)
from app.repositories import car_repository, recommendation_repository
from app.schemas.recommendation import RecommendationItem, RecommendationRequest, RecommendationResponse
from app.services.car_service import car_detail


def _profile_value(profile: Any, key: str, default: Any) -> Any:
    value = getattr(profile, key, None) if profile else None
    return default if value in (None, [], {}) else value


def build_criteria(user: SysUser, payload: RecommendationRequest) -> RecommendationCriteria:
    profile = user.profile if payload.use_profile else None
    budget_min = payload.budget_min if payload.budget_min is not None else _profile_value(profile, "budget_min", None)
    budget_max = payload.budget_max if payload.budget_max is not None else _profile_value(profile, "budget_max", None)
    if budget_min is not None and budget_max is not None and budget_min > budget_max:
        raise AppException("最低预算不能高于最高预算", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)

    return RecommendationCriteria(
        budget_min=float(budget_min) if budget_min is not None else None,
        budget_max=float(budget_max) if budget_max is not None else None,
        brand_ids=tuple(payload.brand_ids or _profile_value(profile, "preferred_brand_ids", [])),
        car_types=tuple(payload.car_types or _profile_value(profile, "car_types", [])),
        energy_types=tuple(payload.energy_types or _profile_value(profile, "energy_types", [])),
        drive_types=tuple(payload.drive_types or []),
        safety_preference=payload.safety_preference,
        seats_min=payload.seats_min,
        seats_exact=payload.seats_exact,
        seats_max=payload.seats_max,
        range_min=payload.range_min,
        usage_scenes=tuple(payload.usage_scenes or _profile_value(profile, "usage_scenes", [])),
        space_preference=payload.space_preference or _profile_value(profile, "space_preference", None),
        economy_preference=payload.economy_preference or _profile_value(profile, "economy_preference", None),
        comfort_preference=payload.comfort_preference or _profile_value(profile, "comfort_preference", None),
        power_preference=payload.power_preference or _profile_value(profile, "power_preference", None),
        include_demo=payload.include_demo,
    )


def _criteria_snapshot(criteria: RecommendationCriteria) -> dict:
    data = asdict(criteria)
    data["brand_ids"] = list(data["brand_ids"])
    data["car_types"] = list(data["car_types"])
    data["energy_types"] = list(data["energy_types"])
    data["drive_types"] = list(data["drive_types"])
    data["usage_scenes"] = list(data["usage_scenes"])
    return data


def _recommendation_item(car: Any, rank: int, score: Any) -> RecommendationItem:
    return RecommendationItem(
        rank=rank,
        car=car_detail(car),
        total_score=Decimal(str(round(score.total_score * 100, 2))),
        budget_score=Decimal(str(round(score.budget_score * 100, 2))),
        energy_score=Decimal(str(round(score.energy_score * 100, 2))),
        space_score=Decimal(str(round(score.space_score * 100, 2))),
        economy_score=Decimal(str(round(score.economy_score * 100, 2))),
        preference_score=Decimal(str(round(score.preference_score * 100, 2))),
        reasons=list(score.reasons),
    )


def recommend(db: Session, user: SysUser, payload: RecommendationRequest) -> RecommendationResponse:
    settings = get_settings()
    criteria = build_criteria(user, payload)
    weights = ScoringWeights.from_json(settings.recommendation_weights_json).normalized()
    candidates = car_repository.list_recommendation_candidates(
        db,
        brand_ids=list(criteria.brand_ids),
        car_types=list(criteria.car_types),
        energy_types=list(criteria.energy_types),
        drive_types=list(criteria.drive_types),
        budget_min=Decimal(str(criteria.budget_min)) if criteria.budget_min is not None else None,
        budget_max=Decimal(str(criteria.budget_max)) if criteria.budget_max is not None else None,
        seats_min=criteria.seats_min,
        seats_exact=criteria.seats_exact,
        seats_max=criteria.seats_max,
        range_min=criteria.range_min,
        include_demo=criteria.include_demo,
        limit=settings.recommendation_max_candidates,
    )

    scored: list[tuple[Any, Any]] = []
    if candidates:
        stats = build_candidate_stats(candidates)
        scored = [(car, score_car(car, criteria, weights, stats)) for car in candidates]
        scored.sort(key=lambda pair: (-pair[1].total_score, float(pair[0].price_min), pair[0].id))

    top_k = min(payload.top_k or settings.recommendation_default_top_k, 10)
    selected = scored[:top_k]
    item_payloads = [
        {
            "car_model_id": car.id,
            "total_score": round(score.total_score * 100, 2),
            "budget_score": round(score.budget_score * 100, 2),
            "energy_score": round(score.energy_score * 100, 2),
            "space_score": round(score.space_score * 100, 2),
            "economy_score": round(score.economy_score * 100, 2),
            "preference_score": round(score.preference_score * 100, 2),
            "reasons": list(score.reasons),
        }
        for car, score in selected
    ]
    snapshot = _criteria_snapshot(criteria)
    record = recommendation_repository.create_recommendation(
        db,
        user_id=user.id,
        request_snapshot=snapshot,
        weights_snapshot=weights.as_dict(),
        algorithm_version=settings.recommendation_algorithm_version,
        top_k=top_k,
        items=item_payloads,
    )

    items = [
        _recommendation_item(car, rank, score)
        for rank, (car, score) in enumerate(selected, start=1)
    ]
    return RecommendationResponse(
        id=record.id,
        created_at=record.created_at,
        algorithm_version=record.algorithm_version,
        request=snapshot,
        weights=weights.as_dict(),
        result_count=len(items),
        items=items,
    )


def get_recommendation_response(db: Session, record_id: int, user_id: int) -> RecommendationResponse:
    record = recommendation_repository.get_recommendation(db, record_id, user_id=user_id)
    if not record:
        raise AppException("推荐记录不存在", status_code=status.HTTP_404_NOT_FOUND)
    items: list[RecommendationItem] = []
    for detail in sorted(record.details, key=lambda item: item.rank):
        if detail.car_model is None:
            continue
        items.append(
            RecommendationItem(
                rank=detail.rank,
                car=car_detail(detail.car_model),
                total_score=detail.total_score,
                budget_score=detail.budget_score,
                energy_score=detail.energy_score,
                space_score=detail.space_score,
                economy_score=detail.economy_score,
                preference_score=detail.preference_score,
                reasons=list(detail.reasons or []),
            )
        )
    return RecommendationResponse(
        id=record.id,
        created_at=record.created_at,
        algorithm_version=record.algorithm_version,
        request=record.request_snapshot,
        weights=record.weights_snapshot,
        result_count=record.result_count,
        items=items,
    )



