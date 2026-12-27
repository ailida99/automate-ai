from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.car import CarModel, CarSeries
from app.models.user import SysUser, UserFavorite, UserProfile


def get_user_by_id(db: Session, user_id: int) -> SysUser | None:
    return db.scalar(
        select(SysUser)
        .options(selectinload(SysUser.profile))
        .where(SysUser.id == user_id)
    )


def get_user_by_username(db: Session, username: str) -> SysUser | None:
    return db.scalar(
        select(SysUser)
        .options(selectinload(SysUser.profile))
        .where(SysUser.username == username)
    )


def get_user_by_email(db: Session, email: str) -> SysUser | None:
    return db.scalar(
        select(SysUser)
        .options(selectinload(SysUser.profile))
        .where(SysUser.email == email.lower())
    )


def create_user(
    db: Session,
    *,
    username: str,
    email: str,
    password_hash: str,
    is_superuser: bool = False,
) -> SysUser:
    user = SysUser(
        username=username,
        email=email.lower(),
        password_hash=password_hash,
        is_superuser=is_superuser,
    )
    user.profile = UserProfile()
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_profile(db: Session, user: SysUser, values: dict) -> UserProfile:
    profile = user.profile or UserProfile(user_id=user.id)
    for key, value in values.items():
        setattr(profile, key, value)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    user.profile = profile
    return profile


def get_favorite(db: Session, user_id: int, car_model_id: int) -> UserFavorite | None:
    return db.scalar(
        select(UserFavorite).where(
            UserFavorite.user_id == user_id,
            UserFavorite.car_model_id == car_model_id,
        )
    )


def add_favorite(db: Session, user_id: int, car_model_id: int) -> UserFavorite:
    favorite = UserFavorite(user_id=user_id, car_model_id=car_model_id)
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


def remove_favorite(db: Session, favorite: UserFavorite) -> None:
    db.delete(favorite)
    db.commit()


def list_favorite_models(db: Session, user_id: int) -> list[CarModel]:
    return list(
        db.scalars(
            select(CarModel)
            .join(UserFavorite, UserFavorite.car_model_id == CarModel.id)
            .options(
                selectinload(CarModel.series).selectinload(CarSeries.brand),
                selectinload(CarModel.specification),
                selectinload(CarModel.images),
            )
            .where(UserFavorite.user_id == user_id)
            .order_by(UserFavorite.created_at.desc())
        ).all()
    )
