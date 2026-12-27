from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.core.response import ApiResponse, success
from app.db.session import get_db
from app.models.user import SysUser
from app.schemas.auth import UserPublic
from app.schemas.car import CarListItem
from app.schemas.user import ProfileOut, ProfileUpdate
from app.services import car_service, user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=ApiResponse[UserPublic], summary="当前用户")
def get_me(current_user: SysUser = Depends(get_current_user)) -> dict:
    return success(UserPublic.model_validate(current_user).model_dump())


@router.get("/profile", response_model=ApiResponse[ProfileOut], summary="获取购车画像")
def get_profile(
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = current_user.profile
    if profile is None:
        from app.repositories import user_repository

        profile = user_repository.update_profile(db, current_user, {})
    return success(ProfileOut.model_validate(profile).model_dump())


@router.put("/profile", response_model=ApiResponse[ProfileOut], summary="更新购车画像")
def update_profile(
    payload: ProfileUpdate,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = user_service.update_user_profile(db, current_user, payload)
    return success(ProfileOut.model_validate(profile).model_dump())


@router.get("/favorites", response_model=ApiResponse[list[CarListItem]], summary="收藏车型列表")
def get_favorites(
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    models = user_service.list_favorites(db, current_user.id)
    return success([car_service.car_list_item(model) for model in models])


@router.post("/favorites/{car_id}", response_model=ApiResponse[dict], summary="收藏车型")
def add_favorite(
    car_id: int,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    favorite = user_service.add_favorite(db, current_user.id, car_id)
    return success({"id": favorite.id, "car_model_id": favorite.car_model_id})


@router.delete("/favorites/{car_id}", response_model=ApiResponse[dict], summary="取消收藏")
def remove_favorite(
    car_id: int,
    current_user: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    user_service.remove_favorite(db, current_user.id, car_id)
    return success({"car_model_id": car_id}, message="已取消收藏")
