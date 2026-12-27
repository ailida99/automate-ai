from __future__ import annotations

from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class CarBrand(TimestampMixin, Base):
    __tablename__ = "car_brand"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    english_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    country: Mapped[str | None] = mapped_column(String(60), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    series: Mapped[list[CarSeries]] = relationship(
        back_populates="brand", cascade="all, delete-orphan"
    )


class CarSeries(TimestampMixin, Base):
    __tablename__ = "car_series"
    __table_args__ = (UniqueConstraint("brand_id", "name", name="uq_car_series_brand_name"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    brand_id: Mapped[int] = mapped_column(
        ForeignKey("car_brand.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    brand: Mapped[CarBrand] = relationship(back_populates="series")
    models: Mapped[list[CarModel]] = relationship(
        back_populates="series", cascade="all, delete-orphan"
    )


class CarModel(TimestampMixin, Base):
    __tablename__ = "car_model"
    __table_args__ = (
        UniqueConstraint("series_id", "name", "model_year", name="uq_car_model_series_name_year"),
        Index("ix_car_model_filter", "series_id", "energy_type", "car_type", "price_min"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    series_id: Mapped[int] = mapped_column(
        ForeignKey("car_series.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    model_year: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    price_min: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    price_max: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    energy_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    car_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    seats: Mapped[int | None] = mapped_column(Integer, nullable=True)
    range_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fuel_consumption: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    electric_consumption: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    power_kw: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    torque_nm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    length_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    width_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wheelbase_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    drive_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    smart_driving_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    series: Mapped[CarSeries] = relationship(back_populates="models")
    specification: Mapped[CarSpecification | None] = relationship(
        back_populates="car_model", cascade="all, delete-orphan", uselist=False
    )
    images: Mapped[list[CarImage]] = relationship(
        back_populates="car_model", cascade="all, delete-orphan"
    )
    favorites = relationship("UserFavorite", back_populates="car_model")


class CarSpecification(TimestampMixin, Base):
    __tablename__ = "car_specification"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    car_model_id: Mapped[int] = mapped_column(
        ForeignKey("car_model.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    battery_capacity_kwh: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    fast_charge_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    engine: Mapped[str | None] = mapped_column(String(120), nullable=True)
    transmission: Mapped[str | None] = mapped_column(String(80), nullable=True)
    front_suspension: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rear_suspension: Mapped[str | None] = mapped_column(String(120), nullable=True)
    seat_material: Mapped[str | None] = mapped_column(String(80), nullable=True)
    screen_size: Mapped[str | None] = mapped_column(String(40), nullable=True)
    adas_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    airbags: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extra_specs: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    car_model: Mapped[CarModel] = relationship(back_populates="specification")


class CarImage(TimestampMixin, Base):
    __tablename__ = "car_image"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    car_model_id: Mapped[int] = mapped_column(
        ForeignKey("car_model.id", ondelete="CASCADE"), index=True, nullable=False
    )
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    image_type: Mapped[str] = mapped_column(String(40), default="exterior", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    car_model: Mapped[CarModel] = relationship(back_populates="images")