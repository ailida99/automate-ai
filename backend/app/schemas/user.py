from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    budget_min: Decimal | None = Field(default=None, ge=0)
    budget_max: Decimal | None = Field(default=None, ge=0)
    preferred_brand_ids: list[int] = Field(default_factory=list)
    energy_types: list[str] = Field(default_factory=list)
    car_types: list[str] = Field(default_factory=list)
    usage_scenes: list[str] = Field(default_factory=list)
    space_preference: str | None = Field(default=None, max_length=20)
    economy_preference: str | None = Field(default=None, max_length=20)
    comfort_preference: str | None = Field(default=None, max_length=20)
    power_preference: str | None = Field(default=None, max_length=20)
    extra_preferences: dict = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=2000)


class ProfileOut(ProfileUpdate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime