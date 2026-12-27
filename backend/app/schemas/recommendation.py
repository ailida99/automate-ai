from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.car import CarDetail


class RecommendationRequest(BaseModel):
    budget_min: Decimal | None = Field(default=None, ge=0)
    budget_max: Decimal | None = Field(default=None, ge=0)
    brand_ids: list[int] = Field(default_factory=list)
    car_types: list[str] = Field(default_factory=list)
    energy_types: list[str] = Field(default_factory=list)
    drive_types: list[str] = Field(default_factory=list)
    safety_preference: str | None = Field(default=None, max_length=20)
    seats_min: int | None = Field(default=None, ge=1, le=60)
    seats_exact: int | None = Field(default=None, ge=1, le=60)
    seats_max: int | None = Field(default=None, ge=1, le=60)
    range_min: int | None = Field(default=None, ge=0)
    usage_scenes: list[str] = Field(default_factory=list)
    space_preference: str | None = Field(default=None, max_length=20)
    economy_preference: str | None = Field(default=None, max_length=20)
    comfort_preference: str | None = Field(default=None, max_length=20)
    power_preference: str | None = Field(default=None, max_length=20)
    top_k: int | None = Field(default=None, ge=1, le=10)
    use_profile: bool = True
    include_demo: bool = True


class RecommendationItem(BaseModel):
    rank: int
    car: CarDetail
    total_score: Decimal
    budget_score: Decimal
    energy_score: Decimal
    space_score: Decimal
    economy_score: Decimal
    preference_score: Decimal
    reasons: list[str]


class RecommendationResponse(BaseModel):
    id: int
    created_at: datetime
    algorithm_version: str
    request: dict
    weights: dict
    result_count: int
    items: list[RecommendationItem]



