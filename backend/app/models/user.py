from __future__ import annotations

from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class SysUser(TimestampMixin, Base):
    __tablename__ = "sys_user"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    profile: Mapped[UserProfile | None] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )
    favorites: Mapped[list[UserFavorite]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserProfile(TimestampMixin, Base):
    __tablename__ = "user_profile"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("sys_user.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    budget_min: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    budget_max: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    preferred_brand_ids: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    energy_types: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    car_types: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    usage_scenes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    space_preference: Mapped[str | None] = mapped_column(String(20), nullable=True)
    economy_preference: Mapped[str | None] = mapped_column(String(20), nullable=True)
    comfort_preference: Mapped[str | None] = mapped_column(String(20), nullable=True)
    power_preference: Mapped[str | None] = mapped_column(String(20), nullable=True)
    extra_preferences: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[SysUser] = relationship(back_populates="profile")


class UserFavorite(TimestampMixin, Base):
    __tablename__ = "user_favorite"
    __table_args__ = (UniqueConstraint("user_id", "car_model_id", name="uq_user_favorite"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("sys_user.id", ondelete="CASCADE"), index=True, nullable=False
    )
    car_model_id: Mapped[int] = mapped_column(
        ForeignKey("car_model.id", ondelete="CASCADE"), index=True, nullable=False
    )

    user: Mapped[SysUser] = relationship(back_populates="favorites")
    car_model = relationship("CarModel", back_populates="favorites")