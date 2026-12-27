from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.car import CarBrand, CarImage, CarModel, CarSeries, CarSpecification


def _model_load_options():
    return (
        selectinload(CarModel.series).selectinload(CarSeries.brand),
        selectinload(CarModel.specification),
        selectinload(CarModel.images),
    )


def list_brands(db: Session) -> list[CarBrand]:
    return list(db.scalars(select(CarBrand).order_by(CarBrand.name)).all())


def get_brand(db: Session, brand_id: int) -> CarBrand | None:
    return db.get(CarBrand, brand_id)


def get_brand_by_name(db: Session, name: str) -> CarBrand | None:
    return db.scalar(select(CarBrand).where(CarBrand.name == name))


def create_brand(db: Session, values: dict) -> CarBrand:
    brand = CarBrand(**values)
    db.add(brand)
    db.commit()
    db.refresh(brand)
    return brand


def update_brand(db: Session, brand: CarBrand, values: dict) -> CarBrand:
    for key, value in values.items():
        setattr(brand, key, value)
    db.commit()
    db.refresh(brand)
    return brand


def list_series(db: Session, brand_id: int | None = None) -> list[CarSeries]:
    stmt = select(CarSeries).options(selectinload(CarSeries.brand)).order_by(CarSeries.name)
    if brand_id:
        stmt = stmt.where(CarSeries.brand_id == brand_id)
    return list(db.scalars(stmt).all())


def get_series(db: Session, series_id: int) -> CarSeries | None:
    return db.scalar(
        select(CarSeries).options(selectinload(CarSeries.brand)).where(CarSeries.id == series_id)
    )


def create_series(db: Session, values: dict) -> CarSeries:
    series = CarSeries(**values)
    db.add(series)
    db.commit()
    db.refresh(series)
    return series


def update_series(db: Session, series: CarSeries, values: dict) -> CarSeries:
    for key, value in values.items():
        setattr(series, key, value)
    db.commit()
    db.refresh(series)
    return series


def _apply_car_filters(stmt, *, brand_id, series_id, min_price, max_price, energy_type, drive_type, car_type, seats_min, seats_exact, seats_max, range_min, keyword):
    if brand_id:
        stmt = stmt.where(CarSeries.brand_id == brand_id)
    if series_id:
        stmt = stmt.where(CarModel.series_id == series_id)
    if min_price is not None:
        stmt = stmt.where(CarModel.price_max >= min_price)
    if max_price is not None:
        stmt = stmt.where(CarModel.price_min <= max_price)
    if energy_type:
        stmt = stmt.where(CarModel.energy_type == energy_type)
    if drive_type:
        stmt = stmt.where(CarModel.drive_type == drive_type)
    if car_type:
        stmt = stmt.where(CarModel.car_type == car_type)
    if seats_min is not None:
        stmt = stmt.where(CarModel.seats >= seats_min)
    if seats_exact is not None:
        stmt = stmt.where(CarModel.seats == seats_exact)
    if seats_max is not None:
        stmt = stmt.where(CarModel.seats <= seats_max)
    if range_min is not None:
        stmt = stmt.where(CarModel.range_km >= range_min)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        stmt = stmt.where(
            CarModel.name.like(pattern)
            | CarSeries.name.like(pattern)
            | CarBrand.name.like(pattern)
        )
    return stmt


def list_models(
    db: Session,
    *,
    brand_id: int | None = None,
    series_id: int | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    energy_type: str | None = None,
    drive_type: str | None = None,
    car_type: str | None = None,
    seats_min: int | None = None,
    seats_exact: int | None = None,
    seats_max: int | None = None,
    range_min: int | None = None,
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[CarModel], int]:
    base = select(CarModel).join(CarSeries).join(CarBrand).where(CarModel.status == "active")
    base = _apply_car_filters(
        base,
        brand_id=brand_id,
        series_id=series_id,
        min_price=min_price,
        max_price=max_price,
        energy_type=energy_type,
        drive_type=drive_type,
        car_type=car_type,
        seats_min=seats_min,
        seats_exact=seats_exact,
        seats_max=seats_max,
        range_min=range_min,
        keyword=keyword,
    )
    count_stmt = select(func.count()).select_from(base.subquery())
    total = int(db.scalar(count_stmt) or 0)
    stmt = (
        base.options(*_model_load_options())
        .order_by(CarModel.price_min, CarModel.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(stmt).all()), total


def get_model(db: Session, car_id: int) -> CarModel | None:
    return db.scalar(
        select(CarModel).options(*_model_load_options()).where(CarModel.id == car_id)
    )


def get_models_by_ids(db: Session, car_ids: list[int]) -> list[CarModel]:
    rows = list(
        db.scalars(
            select(CarModel).options(*_model_load_options()).where(CarModel.id.in_(car_ids))
        ).all()
    )
    by_id = {row.id: row for row in rows}
    return [by_id[item] for item in car_ids if item in by_id]


def get_model_by_unique_key(db: Session, series_id: int, name: str, model_year: int) -> CarModel | None:
    return db.scalar(
        select(CarModel).where(
            CarModel.series_id == series_id,
            CarModel.name == name,
            CarModel.model_year == model_year,
        )
    )


def create_model(db: Session, values: dict, specification: dict | None = None, images: list[str] | None = None) -> CarModel:
    model = CarModel(**values)
    if specification:
        model.specification = CarSpecification(**specification)
    for index, url in enumerate(images or []):
        model.images.append(CarImage(url=url, sort_order=index, is_primary=index == 0))
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


def update_model(db: Session, model: CarModel, values: dict) -> CarModel:
    for key, value in values.items():
        setattr(model, key, value)
    db.commit()
    db.refresh(model)
    return model


def upsert_specification(db: Session, model: CarModel, values: dict) -> CarSpecification:
    spec = model.specification or CarSpecification(car_model_id=model.id)
    for key, value in values.items():
        setattr(spec, key, value)
    db.add(spec)
    db.commit()
    db.refresh(spec)
    model.specification = spec
    return spec

def list_recommendation_candidates(
    db: Session,
    *,
    brand_ids: list[int] | None = None,
    car_types: list[str] | None = None,
    energy_types: list[str] | None = None,
    drive_types: list[str] | None = None,
    budget_min: Decimal | None = None,
    budget_max: Decimal | None = None,
    seats_min: int | None = None,
    seats_exact: int | None = None,
    seats_max: int | None = None,
    range_min: int | None = None,
    include_demo: bool = True,
    limit: int = 500,
) -> list[CarModel]:
    stmt = (
        select(CarModel)
        .join(CarSeries)
        .join(CarBrand)
        .where(
            CarModel.status == "active",
            CarSeries.status == "active",
            CarBrand.status == "active",
        )
    )
    if brand_ids:
        stmt = stmt.where(CarSeries.brand_id.in_(brand_ids))
    if car_types:
        stmt = stmt.where(CarModel.car_type.in_(car_types))
    if energy_types:
        stmt = stmt.where(CarModel.energy_type.in_(energy_types))
    if drive_types:
        stmt = stmt.where(CarModel.drive_type.in_(drive_types))
    if budget_min is not None:
        stmt = stmt.where(CarModel.price_max >= budget_min)
    if budget_max is not None:
        stmt = stmt.where(CarModel.price_min <= budget_max)
    if seats_min is not None:
        stmt = stmt.where(CarModel.seats >= seats_min)
    if seats_exact is not None:
        stmt = stmt.where(CarModel.seats == seats_exact)
    if seats_max is not None:
        stmt = stmt.where(CarModel.seats <= seats_max)
    if range_min is not None:
        stmt = stmt.where(CarModel.range_km >= range_min)
    if not include_demo:
        stmt = stmt.where(CarModel.is_demo.is_(False))
    stmt = stmt.options(*_model_load_options()).order_by(CarModel.price_min, CarModel.id).limit(limit)
    return list(db.scalars(stmt).all())





