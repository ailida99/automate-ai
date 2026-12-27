from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.core.response import ApiResponse, success
from app.db.session import get_db
from app.models.user import SysUser
from app.recommendation.engine import get_recommendation_response, recommend
from app.schemas.recommendation import RecommendationRequest, RecommendationResponse

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.post("", response_model=ApiResponse[RecommendationResponse], summary="生成车型推荐")
def create_recommendation(
    payload: RecommendationRequest,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    result = recommend(db, current_user, payload)
    return success(result.model_dump(mode="json"))


@router.get("/{record_id}", response_model=ApiResponse[RecommendationResponse], summary="查询推荐记录")
def get_recommendation(
    record_id: int,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    result = get_recommendation_response(db, record_id, current_user.id)
    return success(result.model_dump(mode="json"))