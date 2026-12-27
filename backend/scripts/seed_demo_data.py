"""写入演示账号和车型目录。

可重复执行：已存在的品牌、车系、车型会被更新而不是重复插入，
旧版本带 “DEMO ” 前缀的数据会就地改名，保留原有 ID 与关联记录。
"""

from __future__ import annotations

import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_engine, get_session_factory
from app.models.car import CarBrand, CarImage, CarModel, CarSeries, CarSpecification
from app.repositories import car_repository, user_repository
from scripts.catalog_data import (
    LEGACY_BRAND_NAMES,
    LEGACY_MODEL_NAMES,
    LEGACY_SERIES_NAMES,
    LEGACY_TEXT_REPLACEMENTS,
    catalog,
)

DEMO_PASSWORD = os.getenv("DEMO_USER_PASSWORD", "Demo@123456")


def _clean_text(value: str | None) -> str | None:
    if not value:
        return value
    text = value
    for old, new in LEGACY_TEXT_REPLACEMENTS:
        text = text.replace(old, new)
    text = text.replace("DEMO", "").replace("演示", "").replace("示例", "")
    return text.strip() or None


def _rename_legacy_rows(db: Any) -> int:
    """就地重命名旧数据，避免删除车型导致收藏和推荐记录失效。"""

    changed = 0
    for brand in db.scalars(select(CarBrand)).all():
        target = LEGACY_BRAND_NAMES.get(brand.name)
        if target is None and brand.name.startswith("DEMO "):
            target = brand.name[5:].strip()
        if target:
            brand.name = target
            changed += 1
        brand.is_demo = False
        brand.description = _clean_text(brand.description)

    for series in db.scalars(select(CarSeries)).all():
        target = LEGACY_SERIES_NAMES.get(series.name)
        if target is None and series.name.startswith("DEMO "):
            target = series.name[5:].strip()
        if target:
            series.name = target
            changed += 1
        series.is_demo = False
        series.description = _clean_text(series.description)

    for model in db.scalars(select(CarModel)).all():
        target = LEGACY_MODEL_NAMES.get(model.name)
        if target is None and model.name.startswith("DEMO "):
            target = model.name[5:].strip()
        if target:
            model.name = target
            changed += 1
        model.is_demo = False
        model.description = _clean_text(model.description)
        if model.specification:
            model.specification.engine = _clean_text(model.specification.engine)
            model.specification.front_suspension = _clean_text(model.specification.front_suspension)
            model.specification.rear_suspension = _clean_text(model.specification.rear_suspension)
            model.specification.seat_material = _clean_text(model.specification.seat_material)
            extra = dict(model.specification.extra_specs or {})
            extra.pop("note", None)
            model.specification.extra_specs = extra
        for image in model.images:
            if "DEMO" in image.url:
                image.url = image.url.replace("DEMO+", "").replace("DEMO", "")

    if changed:
        db.commit()
    return changed


def _sync_specification(model: CarModel, specification: dict[str, Any]) -> None:
    if model.specification is None:
        model.specification = CarSpecification(**specification)
        return
    for key, value in specification.items():
        setattr(model.specification, key, value)


def _sync_images(model: CarModel, urls: list[str]) -> None:
    if [image.url for image in model.images] == urls:
        return
    model.images.clear()
    for index, url in enumerate(urls):
        model.images.append(CarImage(url=url, sort_order=index, is_primary=index == 0))


def seed(verbose: bool = True) -> None:
    Base.metadata.create_all(bind=get_engine())
    db = get_session_factory()()
    try:
        user = user_repository.get_user_by_username(db, "demo")
        if not user:
            user = user_repository.create_user(
                db,
                username="demo",
                email="demo@example.com",
                password_hash=hash_password(DEMO_PASSWORD),
            )
            user.profile.budget_min = Decimal("10.00")
            user.profile.budget_max = Decimal("30.00")
            user.profile.energy_types = ["纯电", "插电混动"]
            user.profile.car_types = ["轿车", "SUV"]
            user.profile.usage_scenes = ["通勤", "家庭出行"]
            db.commit()

        renamed = _rename_legacy_rows(db)

        seeded_models: list[CarModel] = []
        for brand_data in catalog():
            brand = car_repository.get_brand_by_name(db, brand_data["name"])
            if brand is None:
                brand = car_repository.create_brand(
                    db,
                    {
                        "name": brand_data["name"],
                        "english_name": brand_data.get("english_name"),
                        "country": brand_data.get("country"),
                        "description": brand_data.get("description"),
                        "status": "active",
                        "is_demo": False,
                    },
                )
            else:
                car_repository.update_brand(
                    db,
                    brand,
                    {
                        "english_name": brand_data.get("english_name"),
                        "country": brand_data.get("country"),
                        "description": brand_data.get("description"),
                        "is_demo": False,
                    },
                )

            for series_data in brand_data["series"]:
                series = next(
                    (item for item in car_repository.list_series(db, brand.id) if item.name == series_data["name"]),
                    None,
                )
                if series is None:
                    series = car_repository.create_series(
                        db,
                        {
                            "brand_id": brand.id,
                            "name": series_data["name"],
                            "level": series_data.get("level"),
                            "description": series_data.get("description"),
                            "status": "active",
                            "is_demo": False,
                        },
                    )

                for model_data in series_data["models"]:
                    values = dict(model_data["values"])
                    specification = dict(model_data["specification"])
                    images = list(model_data["images"])
                    existing = car_repository.get_model_by_unique_key(
                        db, series.id, values["name"], values["model_year"]
                    )
                    if existing is None:
                        existing = car_repository.create_model(
                            db,
                            {**values, "series_id": series.id},
                            specification=specification,
                            images=images,
                        )
                    else:
                        for key, value in values.items():
                            setattr(existing, key, value)
                        _sync_specification(existing, specification)
                        _sync_images(existing, images)
                        db.commit()
                    seeded_models.append(existing)

        if seeded_models and not user_repository.get_favorite(db, user.id, seeded_models[0].id):
            user_repository.add_favorite(db, user.id, seeded_models[0].id)

        if verbose:
            print(f"车型目录已就绪：{len(seeded_models)} 款车型，{renamed} 条旧记录已改名。")
            print("演示账号：demo")
            print(f"演示密码：{DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
