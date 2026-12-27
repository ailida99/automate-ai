from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.core.response import ApiResponse, success
from app.db.session import get_db
from app.models.user import SysUser
from app.schemas.car import (
    BrandCreate,
    BrandOut,
    BrandUpdate,
    CarDetail,
    CarListResponse,
    CarModelCreate,
    CarModelUpdate,
    CompareRequest,
    CompareResponse,
    SeriesCreate,
    SeriesOut,
    SeriesUpdate,
)
from app.services import car_import_service, car_service

router = APIRouter(prefix="/cars", tags=["cars"])


@router.get("/brands", response_model=ApiResponse[list[BrandOut]], summary="品牌列表")
def list_brands(db: Session = Depends(get_db)) -> dict:
    return success(car_service.list_brands(db))


@router.post("/brands", response_model=ApiResponse[BrandOut], summary="创建品牌")
def create_brand(
    payload: BrandCreate,
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    brand = car_service.create_brand(db, payload)
    return success(car_service.brand_out(brand))


@router.put("/brands/{brand_id}", response_model=ApiResponse[BrandOut], summary="更新品牌")
def update_brand(
    brand_id: int,
    payload: BrandUpdate,
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    brand = car_service.update_brand(db, brand_id, payload)
    return success(car_service.brand_out(brand))


@router.get("/series", response_model=ApiResponse[list[SeriesOut]], summary="车系列表")
def list_series(
    brand_id: int | None = None,
    db: Session = Depends(get_db),
) -> dict:
    return success(car_service.list_series(db, brand_id))


@router.post("/series", response_model=ApiResponse[SeriesOut], summary="创建车系")
def create_series(
    payload: SeriesCreate,
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    series = car_service.create_series(db, payload)
    return success(car_service.series_out(series))


@router.put("/series/{series_id}", response_model=ApiResponse[SeriesOut], summary="更新车系")
def update_series(
    series_id: int,
    payload: SeriesUpdate,
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    series = car_service.update_series(db, series_id, payload)
    return success(car_service.series_out(series))


@router.get("", response_model=ApiResponse[CarListResponse], summary="汽车列表筛选")
def list_cars(
    brand_id: int | None = None,
    series_id: int | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    energy_type: str | None = None,
    car_type: str | None = None,
    seats_min: int | None = Query(default=None, ge=1),
    seats_exact: int | None = Query(default=None, ge=1),
    seats_max: int | None = Query(default=None, ge=1),
    range_min: int | None = Query(default=None, ge=0),
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    data = car_service.list_cars(
        db,
        brand_id=brand_id,
        series_id=series_id,
        min_price=min_price,
        max_price=max_price,
        energy_type=energy_type,
        car_type=car_type,
        seats_min=seats_min,
        seats_exact=seats_exact,
        seats_max=seats_max,
        range_min=range_min,
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return success(data)


@router.post("/compare", response_model=ApiResponse[CompareResponse], summary="车型对比")
def compare_cars(payload: CompareRequest, db: Session = Depends(get_db)) -> dict:
    return success(car_service.compare_cars(db, payload.car_ids).model_dump())


@router.post("/models", response_model=ApiResponse[CarDetail], summary="创建车型")
def create_model(
    payload: CarModelCreate,
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    model = car_service.create_model(db, payload)
    return success(car_service.car_detail(model).model_dump())


@router.put("/models/{car_id}", response_model=ApiResponse[CarDetail], summary="更新车型")
def update_model(
    car_id: int,
    payload: CarModelUpdate,
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    model = car_service.update_model(db, car_id, payload)
    return success(car_service.car_detail(model).model_dump())


@router.post("/import", response_model=ApiResponse[dict], summary="导入汽车数据 CSV/XLSX")
async def import_cars(
    file: UploadFile = File(...),
    _: SysUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    raw = await file.read()
    if len(raw) > 10 * 1024 * 1024:
        from app.core.exceptions import AppException

        raise AppException("导入文件不能超过 10 MB", status_code=413)
    rows = car_import_service.parse_upload(file, raw)
    result = car_import_service.import_rows(db, rows)
    return success(result)


@router.get("/{car_id}", response_model=ApiResponse[CarDetail], summary="车型详情")
def get_car(car_id: int, db: Session = Depends(get_db)) -> dict:
    model = car_service.get_car(db, car_id)
    return success(car_service.car_detail(model).model_dump())

