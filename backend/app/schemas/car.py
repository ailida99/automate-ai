from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BrandCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    english_name: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=60)
    logo_url: str | None = Field(default=None, max_length=500)
    description: str | None = None
    is_demo: bool = False


class BrandUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    english_name: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=60)
    logo_url: str | None = Field(default=None, max_length=500)
    description: str | None = None
    status: str | None = Field(default=None, max_length=20)
    is_demo: bool | None = None


class BrandOut(BrandCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    created_at: datetime
    updated_at: datetime


class SeriesCreate(BaseModel):
    brand_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=100)
    level: str | None = Field(default=None, max_length=40)
    description: str | None = None
    is_demo: bool = False


class SeriesUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    level: str | None = Field(default=None, max_length=40)
    description: str | None = None
    status: str | None = Field(default=None, max_length=20)
    is_demo: bool | None = None


class SeriesOut(SeriesCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brand_name: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class SpecificationUpsert(BaseModel):
    battery_capacity_kwh: Decimal | None = None
    fast_charge_minutes: int | None = None
    engine: str | None = Field(default=None, max_length=120)
    transmission: str | None = Field(default=None, max_length=80)
    front_suspension: str | None = Field(default=None, max_length=120)
    rear_suspension: str | None = Field(default=None, max_length=120)
    seat_material: str | None = Field(default=None, max_length=80)
    screen_size: str | None = Field(default=None, max_length=40)
    adas_level: str | None = Field(default=None, max_length=40)
    airbags: int | None = Field(default=None, ge=0)
    extra_specs: dict = Field(default_factory=dict)


class SpecificationOut(SpecificationUpsert):
    model_config = ConfigDict(from_attributes=True)

    id: int
    car_model_id: int


class CarImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    image_type: str
    sort_order: int
    is_primary: bool


class CarModelCreate(BaseModel):
    series_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=120)
    model_year: int = Field(ge=2000, le=2100)
    price_min: Decimal = Field(ge=0)
    price_max: Decimal = Field(ge=0)
    energy_type: str = Field(min_length=1, max_length=40)
    car_type: str = Field(min_length=1, max_length=40)
    seats: int | None = Field(default=None, ge=1, le=60)
    range_km: int | None = Field(default=None, ge=0)
    fuel_consumption: Decimal | None = Field(default=None, ge=0)
    electric_consumption: Decimal | None = Field(default=None, ge=0)
    power_kw: Decimal | None = Field(default=None, ge=0)
    torque_nm: int | None = Field(default=None, ge=0)
    length_mm: int | None = Field(default=None, ge=0)
    width_mm: int | None = Field(default=None, ge=0)
    height_mm: int | None = Field(default=None, ge=0)
    wheelbase_mm: int | None = Field(default=None, ge=0)
    drive_type: str | None = Field(default=None, max_length=40)
    smart_driving_level: str | None = Field(default=None, max_length=40)
    description: str | None = None
    is_demo: bool = False
    specification: SpecificationUpsert | None = None
    images: list[str] = Field(default_factory=list)


class CarModelUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    model_year: int | None = Field(default=None, ge=2000, le=2100)
    price_min: Decimal | None = Field(default=None, ge=0)
    price_max: Decimal | None = Field(default=None, ge=0)
    energy_type: str | None = Field(default=None, max_length=40)
    car_type: str | None = Field(default=None, max_length=40)
    seats: int | None = Field(default=None, ge=1, le=60)
    range_km: int | None = Field(default=None, ge=0)
    fuel_consumption: Decimal | None = Field(default=None, ge=0)
    electric_consumption: Decimal | None = Field(default=None, ge=0)
    power_kw: Decimal | None = Field(default=None, ge=0)
    torque_nm: int | None = Field(default=None, ge=0)
    length_mm: int | None = Field(default=None, ge=0)
    width_mm: int | None = Field(default=None, ge=0)
    height_mm: int | None = Field(default=None, ge=0)
    wheelbase_mm: int | None = Field(default=None, ge=0)
    drive_type: str | None = Field(default=None, max_length=40)
    smart_driving_level: str | None = Field(default=None, max_length=40)
    description: str | None = None
    status: str | None = Field(default=None, max_length=20)
    is_demo: bool | None = None
    specification: SpecificationUpsert | None = None


class CarListItem(BaseModel):
    id: int
    brand_id: int
    brand_name: str
    series_id: int
    series_name: str
    name: str
    model_year: int
    price_min: Decimal
    price_max: Decimal
    energy_type: str
    car_type: str
    seats: int | None
    range_km: int | None
    fuel_consumption: Decimal | None
    electric_consumption: Decimal | None
    power_kw: Decimal | None
    drive_type: str | None
    smart_driving_level: str | None
    is_demo: bool


class CarDetail(CarListItem):
    description: str | None
    torque_nm: int | None
    length_mm: int | None
    width_mm: int | None
    height_mm: int | None
    wheelbase_mm: int | None
    specification: SpecificationOut | None
    images: list[CarImageOut] = Field(default_factory=list)


class CarListResponse(BaseModel):
    items: list[CarListItem]
    total: int
    page: int
    page_size: int


class CompareRequest(BaseModel):
    car_ids: list[int] = Field(min_length=2, max_length=3)


class CompareResponse(BaseModel):
    cars: list[CarDetail]