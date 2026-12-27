from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.core.response import ApiResponse, success
from app.db.session import get_db
from app.models.user import SysUser
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=ApiResponse[UserPublic], summary="用户注册")
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    user = auth_service.register_user(db, payload)
    return success(UserPublic.model_validate(user).model_dump())


@router.post("/login", response_model=ApiResponse[TokenResponse], summary="用户登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict:
    user = auth_service.authenticate_user(db, payload)
    data = auth_service.issue_token(user)
    return success(
        TokenResponse(
            access_token=data["access_token"],
            token_type=data["token_type"],
            expires_in=data["expires_in"],
            user=UserPublic.model_validate(data["user"]),
        ).model_dump()
    )


@router.post("/logout", response_model=ApiResponse[dict], summary="退出登录")
def logout(current_user: SysUser = Depends(get_current_user)) -> dict:
    # JWT 为无状态 token，客户端收到成功后删除本地 token 即可。
    return success({"user_id": current_user.id, "message": "已退出登录"})