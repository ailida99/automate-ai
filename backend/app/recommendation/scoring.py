from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from fastapi import status

from app.core.exceptions import AppException


@dataclass(frozen=True)
class ScoringWeights:
    budget: float = 0.30
    energy: float = 0.20
    space: float = 0.20
    economy: float = 0.15
    preference: float = 0.15

    def normalized(self) -> "ScoringWeights":
        values = self.as_dict()
        if any(value < 0 for value in values.values()):
            raise AppException("推荐权重不能为负数", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
        total = sum(values.values())
        if total <= 0:
            raise AppException("推荐权重总和必须大于 0", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return ScoringWeights(**{key: value / total for key, value in values.items()})

    def as_dict(self) -> dict[str, float]:
        return {
            "budget": float(self.budget),
            "energy": float(self.energy),
            "space": float(self.space),
            "economy": float(self.economy),
            "preference": float(self.preference),
        }

    @classmethod
    def from_json(cls, raw: str) -> "ScoringWeights":
        try:
            data = json.loads(raw)
            return cls(
                budget=float(data.get("budget", 0.30)),
                energy=float(data.get("energy", 0.20)),
                space=float(data.get("space", 0.20)),
                economy=float(data.get("economy", 0.15)),
                preference=float(data.get("preference", 0.15)),
            ).normalized()
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise AppException("推荐权重配置格式错误", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from exc


@dataclass(frozen=True)
class RecommendationCriteria:
    budget_min: float | None = None
    budget_max: float | None = None
    brand_ids: tuple[int, ...] = ()
    car_types: tuple[str, ...] = ()
    energy_types: tuple[str, ...] = ()
    drive_types: tuple[str, ...] = ()
    safety_preference: str | None = None
    seats_min: int | None = None
    seats_exact: int | None = None
    seats_max: int | None = None
    range_min: int | None = None
    usage_scenes: tuple[str, ...] = ()
    space_preference: str | None = None
    economy_preference: str | None = None
    comfort_preference: str | None = None
    power_preference: str | None = None
    include_demo: bool = True


@dataclass(frozen=True)
class CandidateStats:
    space_min: float
    space_max: float
    economy_min: float
    economy_max: float
    power_min: float
    power_max: float
    range_min: float
    range_max: float


@dataclass(frozen=True)
class CarScore:
    budget_score: float
    energy_score: float
    space_score: float
    economy_score: float
    preference_score: float
    total_score: float
    reasons: tuple[str, ...]


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _normalize(value: float, low: float, high: float) -> float:
    if high <= low:
        return 0.5
    return _clamp((value - low) / (high - low))


def _price_mid(car: Any) -> float:
    return (float(car.price_min) + float(car.price_max)) / 2


def _space_metric(car: Any) -> float:
    wheelbase = float(car.wheelbase_mm or 0)
    length = float(car.length_mm or 0)
    seats = float(car.seats or 5)
    return wheelbase * 0.55 + length * 0.25 + seats * 30


def _economy_metric(car: Any) -> float:
    fuel = float(car.fuel_consumption or 0)
    electric = float(car.electric_consumption or 0)
    # 统一成近似使用成本指数：燃油按 8，电量按 0.6 折算，仅用于排序。
    return fuel * 8 + electric * 0.6


def _power_metric(car: Any) -> float:
    return float(car.power_kw or 0)


def _range_metric(car: Any) -> float:
    return float(car.range_km or 0)


def _smart_level_score(level: str | None) -> float:
    text = (level or "").upper()
    if "L3" in text:
        return 1.0
    if "L2+" in text or "L2 PLUS" in text:
        return 0.8
    if "L2" in text:
        return 0.6
    return 0.4


def build_candidate_stats(cars: list[Any]) -> CandidateStats:
    spaces = [_space_metric(car) for car in cars]
    economies = [_economy_metric(car) for car in cars]
    powers = [_power_metric(car) for car in cars]
    ranges = [_range_metric(car) for car in cars]
    return CandidateStats(
        space_min=min(spaces),
        space_max=max(spaces),
        economy_min=min(economies),
        economy_max=max(economies),
        power_min=min(powers),
        power_max=max(powers),
        range_min=min(ranges),
        range_max=max(ranges),
    )


def _preference_target(level: str | None, neutral: float = 0.65) -> float:
    return {"low": 0.30, "medium": 0.60, "high": 0.90}.get((level or "").lower(), neutral)


def _budget_score(car: Any, criteria: RecommendationCriteria) -> float:
    low = criteria.budget_min
    high = criteria.budget_max
    if low is None and high is None:
        return 1.0

    price_min = float(car.price_min)
    price_max = float(car.price_max)
    midpoint = (price_min + price_max) / 2
    if low is not None and high is not None:
        if low <= midpoint <= high:
            return 1.0
        overlap = min(price_max, high) - max(price_min, low)
        if overlap >= 0:
            span = max(price_max - price_min, 0.01)
            return _clamp(0.45 + 0.55 * overlap / span)
        return 0.0
    if high is not None:
        if midpoint <= high:
            return 1.0
        return 0.5 if price_min <= high else 0.0
    if midpoint >= low:
        return 1.0
    return 0.5 if price_max >= low else 0.0


def _energy_score(car: Any, criteria: RecommendationCriteria) -> float:
    if not criteria.energy_types:
        return 1.0
    return 1.0 if car.energy_type in criteria.energy_types else 0.0


def _space_score(car: Any, stats: CandidateStats, preference: str | None) -> float:
    normalized = _normalize(_space_metric(car), stats.space_min, stats.space_max)
    if preference is None:
        return round(0.5 + normalized * 0.5, 4)
    target = _preference_target(preference)
    return round(_clamp(1 - abs(normalized - target)), 4)


def _economy_score(car: Any, stats: CandidateStats, preference: str | None) -> float:
    raw = _economy_metric(car)
    normalized = 1 - _normalize(raw, stats.economy_min, stats.economy_max)
    if preference is None:
        return round(_clamp(normalized), 4)
    target = _preference_target(preference)
    return round(_clamp(0.55 * normalized + 0.45 * (1 - abs(normalized - target))), 4)


def _power_score(car: Any, stats: CandidateStats, preference: str | None) -> float:
    normalized = _normalize(_power_metric(car), stats.power_min, stats.power_max)
    if preference is None:
        return round(normalized, 4)
    target = _preference_target(preference)
    return round(_clamp(1 - abs(normalized - target)), 4)


def _usage_score(scene: str, car: Any, stats: CandidateStats, space_norm: float, economy_norm: float) -> float:
    scene = (scene or "").lower()
    range_norm = _normalize(_range_metric(car), stats.range_min, stats.range_max)
    power_norm = _normalize(_power_metric(car), stats.power_min, stats.power_max)
    if "通勤" in scene or "代步" in scene:
        return 0.55 * economy_norm + 0.45 * (1 - abs(space_norm - 0.45))
    if "家庭" in scene:
        seat_bonus = 1.0 if (car.seats or 0) >= 5 else 0.3
        return 0.6 * space_norm + 0.4 * seat_bonus
    if "长途" in scene:
        return 0.7 * range_norm + 0.3 * power_norm
    if "性能" in scene or "运动" in scene:
        return 0.8 * power_norm + 0.2 * (1 - abs(space_norm - 0.35))
    if "商务" in scene:
        return 0.6 * space_norm + 0.4 * _smart_level_score(car.smart_driving_level)
    return 0.5


def _safety_proxy(car: Any) -> float:
    specification = getattr(car, "specification", None)
    airbags = float(specification.airbags or 0) if specification else 0.0
    adas = _smart_level_score(car.smart_driving_level)
    drive = 1.0 if (car.drive_type or "") == "四驱" else 0.45
    return _clamp(0.45 * min(airbags / 10, 1.0) + 0.35 * adas + 0.20 * drive)


def _preference_score(car: Any, criteria: RecommendationCriteria, stats: CandidateStats) -> float:
    space_norm = _normalize(_space_metric(car), stats.space_min, stats.space_max)
    economy_norm = 1 - _normalize(_economy_metric(car), stats.economy_min, stats.economy_max)
    components: list[float] = []

    if criteria.safety_preference:
        safety = _safety_proxy(car)
        target = _preference_target(criteria.safety_preference)
        components.append(_clamp(0.4 * safety + 0.6 * (1 - abs(safety - target))))

    if criteria.comfort_preference:
        comfort_proxy = 0.55 * space_norm + 0.45 * _smart_level_score(car.smart_driving_level)
        target = _preference_target(criteria.comfort_preference)
        components.append(_clamp(1 - abs(comfort_proxy - target)))

    if criteria.power_preference:
        components.append(_power_score(car, stats, criteria.power_preference))

    if criteria.usage_scenes:
        components.extend(
            _usage_score(scene, car, stats, space_norm, economy_norm)
            for scene in criteria.usage_scenes
        )

    if not components:
        return 0.65
    return round(sum(components) / len(components), 4)


def score_car(
    car: Any,
    criteria: RecommendationCriteria,
    weights: ScoringWeights,
    stats: CandidateStats,
) -> CarScore:
    budget = round(_budget_score(car, criteria), 4)
    energy = round(_energy_score(car, criteria), 4)
    space = _space_score(car, stats, criteria.space_preference)
    economy = _economy_score(car, stats, criteria.economy_preference)
    preference = _preference_score(car, criteria, stats)
    total = (
        budget * weights.budget
        + energy * weights.energy
        + space * weights.space
        + economy * weights.economy
        + preference * weights.preference
    )

    reasons: list[str] = []
    if budget >= 0.85:
        reasons.append("价格与预算匹配")
    if energy >= 0.9 and criteria.energy_types:
        reasons.append("能源类型符合需求")
    if space >= 0.8:
        reasons.append("空间表现符合偏好")
    if economy >= 0.8:
        reasons.append("能耗和使用成本较优")
    if preference >= 0.8:
        reasons.append("使用场景和综合偏好匹配")
    if criteria.safety_preference and _safety_proxy(car) >= 0.65:
        reasons.append("安全配置更完整")
    if not reasons:
        reasons.append("在预算、能源、空间和成本之间较为均衡")

    return CarScore(
        budget_score=budget,
        energy_score=energy,
        space_score=space,
        economy_score=economy,
        preference_score=preference,
        total_score=round(_clamp(total), 4),
        reasons=tuple(reasons[:4]),
    )



