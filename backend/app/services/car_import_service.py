from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
from io import BytesIO, StringIO

from fastapi import UploadFile, status
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.repositories import car_repository
from app.schemas.car import CarModelCreate


def _bool_value(value: object) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "y", "是"}


def _decimal_value(value: object) -> Decimal | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"无效数字: {text}") from exc


def _int_value(value: object) -> int | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError as exc:
        raise ValueError(f"无效整数: {text}") from exc


def parse_csv(raw: bytes) -> list[dict]:
    text = raw.decode("utf-8-sig", errors="replace")
    return [dict(row) for row in csv.DictReader(StringIO(text))]


def parse_xlsx(raw: bytes) -> list[dict]:
    workbook = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(value or "").strip() for value in rows[0]]
    return [dict(zip(headers, values, strict=False)) for values in rows[1:] if any(value is not None for value in values)]


def parse_upload(file: UploadFile, raw: bytes) -> list[dict]:
    suffix = (file.filename or "").lower().rsplit(".", 1)[-1]
    if suffix == "csv":
        return parse_csv(raw)
    if suffix in {"xlsx", "xlsm"}:
        return parse_xlsx(raw)
    raise AppException("仅支持 CSV、XLSX 文件", status_code=status.HTTP_400_BAD_REQUEST)


def _row_to_model(row: dict, series_id: int) -> CarModelCreate:
    return CarModelCreate(
        series_id=series_id,
        name=str(row.get("model_name") or "").strip(),
        model_year=_int_value(row.get("model_year")),
        price_min=_decimal_value(row.get("price_min")),
        price_max=_decimal_value(row.get("price_max")),
        energy_type=str(row.get("energy_type") or "").strip(),
        car_type=str(row.get("car_type") or "").strip(),
        seats=_int_value(row.get("seats")),
        range_km=_int_value(row.get("range_km")),
        fuel_consumption=_decimal_value(row.get("fuel_consumption")),
        electric_consumption=_decimal_value(row.get("electric_consumption")),
        power_kw=_decimal_value(row.get("power_kw")),
        torque_nm=_int_value(row.get("torque_nm")),
        length_mm=_int_value(row.get("length_mm")),
        width_mm=_int_value(row.get("width_mm")),
        height_mm=_int_value(row.get("height_mm")),
        wheelbase_mm=_int_value(row.get("wheelbase_mm")),
        drive_type=str(row.get("drive_type") or "").strip() or None,
        smart_driving_level=str(row.get("smart_driving_level") or "").strip() or None,
        description=str(row.get("description") or "").strip() or None,
        is_demo=_bool_value(row.get("is_demo")),
        images=[item.strip() for item in str(row.get("image_urls") or "").split("|") if item.strip()],
    )


def import_rows(db: Session, rows: list[dict]) -> dict:
    created = 0
    updated = 0
    errors: list[dict] = []

    for index, row in enumerate(rows, start=2):
        try:
            brand_name = str(row.get("brand_name") or "").strip()
            series_name = str(row.get("series_name") or "").strip()
            model_name = str(row.get("model_name") or "").strip()
            if not brand_name or not series_name or not model_name:
                raise ValueError("brand_name、series_name、model_name 不能为空")

            brand = car_repository.get_brand_by_name(db, brand_name)
            if not brand:
                brand = car_repository.create_brand(
                    db,
                    {
                        "name": brand_name,
                        "country": str(row.get("brand_country") or "").strip() or None,
                        "description": str(row.get("brand_description") or "").strip() or None,
                        "is_demo": _bool_value(row.get("is_demo")),
                    },
                )

            series = next(
                (item for item in car_repository.list_series(db, brand.id) if item.name == series_name),
                None,
            )
            if not series:
                series = car_repository.create_series(
                    db,
                    {
                        "brand_id": brand.id,
                        "name": series_name,
                        "level": str(row.get("series_level") or "").strip() or None,
                        "is_demo": _bool_value(row.get("is_demo")),
                    },
                )

            payload = _row_to_model(row, series.id)
            existing = car_repository.get_model_by_unique_key(
                db, series.id, payload.name, payload.model_year
            )
            if existing:
                car_repository.update_model(
                    db,
                    existing,
                    payload.model_dump(exclude={"series_id", "specification", "images"}),
                )
                updated += 1
            else:
                car_repository.create_model(
                    db,
                    payload.model_dump(exclude={"specification", "images"}),
                    images=payload.images,
                )
                created += 1
        except Exception as exc:
            errors.append({"row": index, "error": str(exc)})

    return {
        "created": created,
        "updated": updated,
        "failed": len(errors),
        "errors": errors[:20],
    }
