from __future__ import annotations

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.car import CarModel
from app.models.user import SysUser, UserFavorite, UserProfile
from app.repositories import car_repository, user_repository
from app.schemas.user import ProfileUpdate


def update_user_profile(db: Session, user: SysUser, payload: ProfileUpdate) -> UserProfile:
    values = payload.model_dump(exclude_unset=True)
    if values.get("budget_min") is not None and values.get("budget_max") is not None:
        if values["budget_min"] > values["budget_max"]:
            raise AppException("最低预算不能高于最高预算", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    return user_repository.update_profile(db, user, values)


def add_favorite(db: Session, user_id: int, car_model_id: int) -> UserFavorite:
    if not car_repository.get_model(db, car_model_id):
        raise AppException("车型不存在", status_code=status.HTTP_404_NOT_FOUND)
    if user_repository.get_favorite(db, user_id, car_model_id):
        raise AppException("已经收藏过该车型", status_code=status.HTTP_409_CONFLICT)
    return user_repository.add_favorite(db, user_id, car_model_id)


def remove_favorite(db: Session, user_id: int, car_model_id: int) -> None:
    favorite = user_repository.get_favorite(db, user_id, car_model_id)
    if not favorite:
        raise AppException("收藏记录不存在", status_code=status.HTTP_404_NOT_FOUND)
    user_repository.remove_favorite(db, favorite)


def list_favorites(db: Session, user_id: int) -> list[CarModel]:
    return user_repository.list_favorite_models(db, user_id)