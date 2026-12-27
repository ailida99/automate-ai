from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from app.agents.intent import rule_intent
from app.repositories import car_repository

ENERGY_ALIASES = {
    "纯电": "纯电",
    "电动": "纯电",
    "电车": "纯电",
    "插电混动": "插电混动",
    "插混": "插电混动",
    "混动": "插电混动",
    "油电混动": "插电混动",
    "燃油": "燃油",
    "油车": "燃油",
    "汽油": "燃油",
}

CAR_TYPE_ALIASES = {
    "suv": "SUV",
    "越野车": "SUV",
    "越野": "SUV",
    "轿车": "轿车",
    "小轿车": "轿车",
    "三厢": "轿车",
    "mpv": "MPV",
    "商务车": "MPV",
    "保姆车": "MPV",
    "跑车": "跑车",
    "轿跑": "跑车",
    "皮卡": "皮卡",
}
CAR_TYPES = ("SUV", "轿车", "MPV", "跑车", "皮卡")

USAGE_WORDS = {
    "通勤": "通勤",
    "代步": "通勤",
    "上下班": "通勤",
    "家庭": "家庭出行",
    "家用": "家庭出行",
    "带娃": "家庭出行",
    "接送": "家庭出行",
    "全家": "家庭出行",
    "长途": "长途",
    "自驾": "长途",
    "跑高速": "长途",
    "跨城": "长途",
    "性能": "性能",
    "运动": "性能",
    "操控": "性能",
    "商务": "商务",
    "接待": "商务",
}

KNOWN_BRANDS = (
    "奥迪", "宝马", "奔驰", "丰田", "本田", "比亚迪", "特斯拉", "大众", "吉利",
    "长安", "奇瑞", "理想", "蔚来", "小鹏", "问界", "极氪", "领克", "沃尔沃",
    "凯迪拉克", "雷克萨斯", "保时捷", "路虎", "捷豹", "福特", "别克", "雪佛兰",
    "现代", "起亚", "日产", "马自达", "哈弗", "坦克", "传祺", "埃安", "零跑",
    "哪吒", "小米", "智己", "岚图", "阿维塔", "极越",
    "星河汽车", "远山汽车", "云程汽车", "极川汽车", "青野汽车",
)

PREFERENCE_WORDS = {
    "空间": "space_preference",
    "宽敞": "space_preference",
    "后排": "space_preference",
    "舒适": "comfort_preference",
    "静音": "comfort_preference",
    "底盘": "comfort_preference",
    "动力": "power_preference",
    "加速": "power_preference",
    "性能": "power_preference",
    "省油": "economy_preference",
    "省电": "economy_preference",
    "经济": "economy_preference",
    "油耗低": "economy_preference",
}

CHINESE_NUMBERS = {
    "两": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
    "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12,
}

_CN_DIGITS = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_NUMBER = r"(?:\d+(?:\.\d+)?|[一二两三四五六七八九十百]+)"


def detect_intent(message: str) -> str:
    """兼容旧调用，实际逻辑在 intent.rule_intent。"""

    return rule_intent(message)[0]


def _to_number(token: str) -> float | None:
    token = token.strip()
    if not token:
        return None
    if re.fullmatch(r"\d+(?:\.\d+)?", token):
        return float(token)

    if "百" in token:
        head, _, tail = token.partition("百")
        hundreds = _CN_DIGITS.get(head, 1) if head else 1
        rest = 0
        if tail:
            parsed = _to_number(tail)
            rest = parsed or 0
        return hundreds * 100 + rest
    if "十" in token:
        head, _, tail = token.partition("十")
        tens = _CN_DIGITS.get(head, 1) if head else 1
        ones = _CN_DIGITS.get(tail, 0) if tail else 0
        return tens * 10 + ones
    if len(token) == 1:
        return float(_CN_DIGITS[token]) if token in _CN_DIGITS else None
    return None


def _number(text: str) -> float | None:
    match = re.search(_NUMBER, text)
    return _to_number(match.group(0)) if match else None


def extract_budget(message: str) -> tuple[float | None, float | None]:
    text = message.replace(" ", "")

    range_match = re.search(
        rf"({_NUMBER})\s*(?:-|~|到|至|—)\s*({_NUMBER})\s*(?:万|w|W|万元)",
        text,
    )
    if range_match:
        low = _to_number(range_match.group(1))
        high = _to_number(range_match.group(2))
        if low is not None and high is not None:
            return min(low, high), max(low, high)

    max_match = re.search(
        rf"(?:预算|不超过|最多|控制在|上限)\s*({_NUMBER})\s*(?:万|w|W|万元)",
        text,
    )
    if max_match:
        value = _to_number(max_match.group(1))
        if value is not None:
            return None, value

    # 英文写法：200k 表示 20 万，而不是 200 万。
    thousand_match = re.search(r"(\d+(?:\.\d+)?)\s*k", text, flags=re.IGNORECASE)
    if thousand_match:
        return None, float(thousand_match.group(1)) / 10

    # 直接写元的金额：200000 元等于 20 万。
    yuan_match = re.search(r"(\d{5,})\s*元?", text)
    if yuan_match:
        return None, float(yuan_match.group(1)) / 10000

    around_match = re.search(rf"({_NUMBER})\s*(?:万|w|W)\s*(?:左右|上下|以内|出头)?", text)
    if around_match:
        value = _to_number(around_match.group(1))
        if value is not None:
            return None, value
    return None, None


def parse_count(value: str) -> int | None:
    value = value.strip()
    if value.isdigit():
        return int(value)
    return CHINESE_NUMBERS.get(value)


def extract_requirements(message: str, context: dict[str, Any], db: Session) -> dict[str, Any]:
    previous = dict(context.get("requirements") or {})
    text = message.strip()
    lowered = text.lower()

    budget_min, budget_max = extract_budget(text)
    if budget_min is not None:
        previous["budget_min"] = budget_min
    if budget_max is not None:
        previous["budget_max"] = budget_max

    energy_types = [normalized for alias, normalized in ENERGY_ALIASES.items() if alias in lowered]
    if "新能源" in lowered:
        energy_types.extend(["纯电", "插电混动"])
    if energy_types:
        previous["energy_types"] = list(dict.fromkeys(energy_types))

    car_types = [normalized for alias, normalized in CAR_TYPE_ALIASES.items() if alias in lowered]
    if car_types:
        previous["car_types"] = list(dict.fromkeys(car_types))

    seats = re.search(r"([一二两三四五六七八九十\d]+)\s*(?:个座位|个座|人座|座)", text)
    if seats:
        parsed_seats = parse_count(seats.group(1))
        if parsed_seats is not None:
            if any(marker in text for marker in ("至少", "不少于", "及以上", "以上", "起")):
                previous["seats_min"] = parsed_seats
                previous.pop("seats_exact", None)
                previous.pop("seats_max", None)
            elif any(marker in text for marker in ("以下", "以内", "不超过", "最多")):
                previous["seats_max"] = parsed_seats
                previous.pop("seats_exact", None)
                previous.pop("seats_min", None)
            else:
                previous["seats_exact"] = parsed_seats
                previous.pop("seats_min", None)
                previous.pop("seats_max", None)

    range_match = re.search(r"(?:续航|能跑|跑)\s*(\d+)\s*(?:公里|km)?", lowered)
    if range_match:
        previous["range_min"] = int(range_match.group(1))
    else:
        reverse_range = re.search(r"(\d+)\s*(?:公里|km)\s*(?:以上|起的)?\s*续航", lowered)
        if reverse_range:
            previous["range_min"] = int(reverse_range.group(1))

    scenes = [scene for word, scene in USAGE_WORDS.items() if word in lowered]
    if scenes:
        previous["usage_scenes"] = list(dict.fromkeys(scenes))

    if any(word in text for word in ("防滑", "雨雪", "冰雪", "湿滑", "四驱", "下雨", "雨天", "积水")):
        previous["drive_types"] = ["四驱"]
    if any(word in text for word in ("安全", "安全系数", "气囊", "碰撞", "主动安全")):
        previous["safety_preference"] = "high"

    # 新手更看重好开和容错，不该直接推高功率性能车。
    if any(word in text for word in ("新手", "刚拿驾照", "第一次买车", "第一辆车", "第一台车")):
        previous["safety_preference"] = "high"
        previous["power_preference"] = "low"

    for word, key in PREFERENCE_WORDS.items():
        if word in text:
            previous[key] = "high"

    # 用数据库中的品牌名称匹配，避免把品牌名直接拼进 SQL。
    brands = car_repository.list_brands(db)
    matched_brand_ids = []
    for brand in brands:
        candidates = [brand.name, brand.english_name or "", brand.name.replace("DEMO ", "")]
        if any(candidate and candidate.lower() in lowered for candidate in candidates):
            matched_brand_ids.append(brand.id)
    if matched_brand_ids:
        previous["brand_ids"] = matched_brand_ids

    return previous


def find_car_ids(message: str, context: dict[str, Any], db: Session) -> list[int]:
    previous = list((context.get("requirements") or {}).get("car_ids") or [])
    explicit = re.findall(r"(?:车型|车|ID|编号)\s*(\d+)", message, flags=re.IGNORECASE)
    pair = re.findall(r"(?:对比|比较)\s*(\d+)\s*(?:和|与|、|,|跟)\s*(\d+)", message)
    ids = [int(item) for item in explicit]
    for pair_item in pair:
        ids.extend(int(item) for item in pair_item)

    if not ids:
        models, _ = car_repository.list_models(db, page=1, page_size=500)
        text = message.lower()
        for model in models:
            full = model.name.replace("DEMO ", "").strip()
            without_year = full.replace("2026款", "").strip()
            candidates = {full, without_year}
            short = without_year.split(" ")[-1] if " " in without_year else ""
            if len(short) >= 2:
                candidates.add(short)
            if any(candidate and candidate.lower() in text for candidate in candidates):
                ids.append(model.id)
    return list(dict.fromkeys(previous + ids))


def detect_requested_brand(message: str) -> str | None:
    text = message.lower()
    for brand in sorted(KNOWN_BRANDS, key=len, reverse=True):
        if brand.lower() in text:
            return brand
    return None


def vehicle_brand_exists(db: Session, brand_name: str) -> bool:
    brands = car_repository.list_brands(db)
    if any(brand_name.lower() in (brand.name or "").lower() for brand in brands):
        return True
    models, _ = car_repository.list_models(db, page=1, page_size=500)
    return any(
        brand_name.lower() in ((model.name or "") + " " + (model.series.name or "")).lower()
        for model in models
    )
