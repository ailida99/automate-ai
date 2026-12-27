from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class RecommendationRecord(TimestampMixin, Base):
    __tablename__ = "recommendation_record"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("sys_user.id", ondelete="CASCADE"), index=True, nullable=False
    )
    request_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    weights_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(40), nullable=False)
    result_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    top_k: Mapped[int] = mapped_column(Integer, default=5, nullable=False)

    details: Mapped[list[RecommendationDetail]] = relationship(
        back_populates="record", cascade="all, delete-orphan", order_by="RecommendationDetail.rank"
    )


class RecommendationDetail(TimestampMixin, Base):
    __tablename__ = "recommendation_detail"
    __table_args__ = (
        UniqueConstraint("recommendation_id", "rank", name="uq_recommendation_rank"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendation_record.id", ondelete="CASCADE"), index=True, nullable=False
    )
    car_model_id: Mapped[int] = mapped_column(
        ForeignKey("car_model.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    total_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    budget_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    energy_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    space_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    economy_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    preference_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    reasons: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    record: Mapped[RecommendationRecord] = relationship(back_populates="details")
    car_model = relationship("CarModel")