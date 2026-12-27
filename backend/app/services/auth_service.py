from __future__ import annotations

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import SysUser
from app.repositories import user_repository
from app.schemas.auth import LoginRequest, RegisterRequest


def register_user(db: Session, payload: RegisterRequest) -> SysUser:
    if user_repository.get_user_by_username(db, payload.username):
        raise AppException("用户名已存在", status_code=status.HTTP_409_CONFLICT)
    if user_repository.get_user_by_email(db, payload.email):
        raise AppException("邮箱已注册", status_code=status.HTTP_409_CONFLICT)
    return user_repository.create_user(
        db,
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )


def authenticate_user(db: Session, payload: LoginRequest) -> SysUser:
    user = user_repository.get_user_by_username(db, payload.username)
    if not user or not verify_password(payload.password, user.password_hash):
        raise AppException("用户名或密码错误", status_code=status.HTTP_401_UNAUTHORIZED)
    if not user.is_active:
        raise AppException("用户已被禁用", status_code=status.HTTP_403_FORBIDDEN)
    return user


def issue_token(user: SysUser) -> dict:
    settings = get_settings()
    return {
        "access_token": create_access_token(str(user.id)),
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": user,
    }