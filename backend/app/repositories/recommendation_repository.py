from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.recommendation import RecommendationDetail, RecommendationRecord


def create_recommendation(
    db: Session,
    *,
    user_id: int,
    request_snapshot: dict,
    weights_snapshot: dict,
    algorithm_version: str,
    top_k: int,
    items: list[dict],
) -> RecommendationRecord:
    record = RecommendationRecord(
        user_id=user_id,
        request_snapshot=request_snapshot,
        weights_snapshot=weights_snapshot,
        algorithm_version=algorithm_version,
        result_count=len(items),
        top_k=top_k,
    )
    for rank, item in enumerate(items, start=1):
        record.details.append(
            RecommendationDetail(
                car_model_id=item["car_model_id"],
                rank=rank,
                total_score=item["total_score"],
                budget_score=item["budget_score"],
                energy_score=item["energy_score"],
                space_score=item["space_score"],
                economy_score=item["economy_score"],
                preference_score=item["preference_score"],
                reasons=item["reasons"],
            )
        )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_recommendation(db: Session, record_id: int, user_id: int | None = None) -> RecommendationRecord | None:
    stmt = (
        select(RecommendationRecord)
        .options(selectinload(RecommendationRecord.details).selectinload(RecommendationDetail.car_model))
        .where(RecommendationRecord.id == record_id)
    )
    if user_id is not None:
        stmt = stmt.where(RecommendationRecord.user_id == user_id)
    return db.scalar(stmt)
