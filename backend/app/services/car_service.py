from __future__ import annotations

from decimal import Decimal

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.car import CarBrand, CarModel, CarSeries
from app.repositories import car_repository
from app.schemas.car import (
    BrandCreate,
    BrandUpdate,
    CarDetail,
    CarListItem,
    CarModelCreate,
    CarModelUpdate,
    CompareResponse,
    SeriesCreate,
    SeriesUpdate,
    SpecificationOut,
)


def brand_out(brand: CarBrand) -> dict:
    return {
        "id": brand.id,
        "name": brand.name,
        "english_name": brand.english_name,
        "country": brand.country,
        "logo_url": brand.logo_url,
        "description": brand.description,
        "status": brand.status,
        "is_demo": brand.is_demo,
        "created_at": brand.created_at,
        "updated_at": brand.updated_at,
    }


def series_out(series: CarSeries) -> dict:
    return {
        "id": series.id,
        "brand_id": series.brand_id,
        "brand_name": series.brand.name if series.brand else None,
        "name": series.name,
        "level": series.level,
        "description": series.description,
        "status": series.status,
        "is_demo": series.is_demo,
        "created_at": series.created_at,
        "updated_at": series.updated_at,
    }


def car_list_item(model: CarModel) -> CarListItem:
    return CarListItem(
        id=model.id,
        brand_id=model.series.brand.id,
        brand_name=model.series.brand.name,
        series_id=model.series.id,
        series_name=model.series.name,
        name=model.name,
        model_year=model.model_year,
        price_min=model.price_min,
        price_max=model.price_max,
        energy_type=model.energy_type,
        car_type=model.car_type,
        seats=model.seats,
        range_km=model.range_km,
        fuel_consumption=model.fuel_consumption,
        electric_consumption=model.electric_consumption,
        power_kw=model.power_kw,
        drive_type=model.drive_type,
        smart_driving_level=model.smart_driving_level,
        is_demo=model.is_demo,
    )


def car_detail(model: CarModel) -> CarDetail:
    item = car_list_item(model)
    specification = (
        SpecificationOut.model_validate(model.specification).model_dump()
        if model.specification
        else None
    )
    images = [
        {
            "id": image.id,
            "url": image.url,
            "image_type": image.image_type,
            "sort_order": image.sort_order,
            "is_primary": image.is_primary,
        }
        for image in sorted(model.images, key=lambda image: (image.sort_order, image.id))
    ]
    return CarDetail(
        **item.model_dump(),
        description=model.description,
        torque_nm=model.torque_nm,
        length_mm=model.length_mm,
        width_mm=model.width_mm,
        height_mm=model.height_mm,
        wheelbase_mm=model.wheelbase_mm,
        specification=specification,
        images=images,
    )


def list_brands(db: Session) -> list[dict]:
    return [brand_out(brand) for brand in car_repository.list_brands(db)]


def list_series(db: Session, brand_id: int | None = None) -> list[dict]:
    return [series_out(series) for series in car_repository.list_series(db, brand_id)]


def list_cars(
    db: Session,
    *,
    brand_id: int | None,
    series_id: int | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    energy_type: str | None,
    car_type: str | None,
    seats_min: int | None,
    seats_exact: int | None = None,
    seats_max: int | None = None,
    range_min: int | None,
    keyword: str | None,
    page: int,
    page_size: int,
    drive_type: str | None = None,
) -> dict:
    models, total = car_repository.list_models(
        db,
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
        page=page,
        page_size=page_size,
    )
    return {
        "items": [car_list_item(item) for item in models],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def get_car(db: Session, car_id: int) -> CarModel:
    model = car_repository.get_model(db, car_id)
    if not model:
        raise AppException("车型不存在", status_code=status.HTTP_404_NOT_FOUND)
    return model


def create_brand(db: Session, payload: BrandCreate) -> CarBrand:
    if car_repository.get_brand_by_name(db, payload.name):
        raise AppException("品牌名称已存在", status_code=status.HTTP_409_CONFLICT)
    return car_repository.create_brand(db, payload.model_dump())


def update_brand(db: Session, brand_id: int, payload: BrandUpdate) -> CarBrand:
    brand = car_repository.get_brand(db, brand_id)
    if not brand:
        raise AppException("品牌不存在", status_code=status.HTTP_404_NOT_FOUND)
    values = payload.model_dump(exclude_unset=True)
    if values.get("name") and values["name"] != brand.name:
        if car_repository.get_brand_by_name(db, values["name"]):
            raise AppException("品牌名称已存在", status_code=status.HTTP_409_CONFLICT)
    return car_repository.update_brand(db, brand, values)


def create_series(db: Session, payload: SeriesCreate) -> CarSeries:
    if not car_repository.get_brand(db, payload.brand_id):
        raise AppException("品牌不存在", status_code=status.HTTP_404_NOT_FOUND)
    return car_repository.create_series(db, payload.model_dump())


def update_series(db: Session, series_id: int, payload: SeriesUpdate) -> CarSeries:
    series = car_repository.get_series(db, series_id)
    if not series:
        raise AppException("车系不存在", status_code=status.HTTP_404_NOT_FOUND)
    return car_repository.update_series(db, series, payload.model_dump(exclude_unset=True))


def create_model(db: Session, payload: CarModelCreate) -> CarModel:
    if not car_repository.get_series(db, payload.series_id):
        raise AppException("车系不存在", status_code=status.HTTP_404_NOT_FOUND)
    if payload.price_min > payload.price_max:
        raise AppException("最低指导价不能高于最高指导价", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    if car_repository.get_model_by_unique_key(db, payload.series_id, payload.name, payload.model_year):
        raise AppException("同车系同年度车型已存在", status_code=status.HTTP_409_CONFLICT)
    values = payload.model_dump(exclude={"specification", "images"})
    specification = payload.specification.model_dump() if payload.specification else None
    return car_repository.create_model(db, values, specification=specification, images=payload.images)


def update_model(db: Session, car_id: int, payload: CarModelUpdate) -> CarModel:
    model = car_repository.get_model(db, car_id)
    if not model:
        raise AppException("车型不存在", status_code=status.HTTP_404_NOT_FOUND)
    values = payload.model_dump(exclude_unset=True, exclude={"specification"})
    if values.get("price_min") is not None and values["price_min"] > model.price_max:
        raise AppException("最低指导价不能高于当前最高指导价", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    if values.get("price_max") is not None and values["price_max"] < model.price_min:
        raise AppException("最高指导价不能低于当前最低指导价", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    if values:
        model = car_repository.update_model(db, model, values)
    if payload.specification is not None:
        car_repository.upsert_specification(db, model, payload.specification.model_dump())
        model = car_repository.get_model(db, car_id)
    return model


def compare_cars(db: Session, car_ids: list[int]) -> CompareResponse:
    if len(set(car_ids)) != len(car_ids):
        raise AppException("对比车型不能重复", status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    models = car_repository.get_models_by_ids(db, car_ids)
    if len(models) != len(car_ids):
        found = {model.id for model in models}
        missing = "、".join(str(car_id) for car_id in car_ids if car_id not in found)
        raise AppException(f"没找到车型：{missing}", status_code=status.HTTP_404_NOT_FOUND)
    return CompareResponse(cars=[car_detail(model) for model in models])

