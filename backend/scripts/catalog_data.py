"""车型目录数据源。

seed_demo_data.py 和 upgrade_catalog.py 共用这一份数据，保证新装环境和已有
数据库得到同一套车型。这里的参数用于推荐与对比流程演示，不是厂商官方数据。
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

# 旧版本用 “DEMO ” 前缀标记示例数据，这个名字会被 Agent 直接复述给用户，
# 迁移时统一替换成正常车名。
LEGACY_BRAND_NAMES = {
    "DEMO 星河汽车": "星河汽车",
    "DEMO 远山汽车": "远山汽车",
    "DEMO 导入品牌": "云程汽车",
}

LEGACY_SERIES_NAMES = {
    "DEMO 星河 S 系列": "星河 S 系列",
    "DEMO 星河 MPV 系列": "星河 M 系列",
    "DEMO 远山 SUV 系列": "远山 X 系列",
    "DEMO 导入车系": "云程 A 系列",
}

LEGACY_MODEL_NAMES = {
    "DEMO 星河 S1 2026款": "星河 S1 2026款",
    "DEMO 星河 S2 2026款": "星河 S2 2026款",
    "DEMO 星河 S3 2026款": "星河 S3 2026款",
    "DEMO 星河 S4 2026款": "星河 S4 2026款",
    "DEMO 星河 M1 2026款": "星河 M1 2026款",
    "DEMO 远山 X3 2026款": "远山 X3 2026款",
    "DEMO 远山 X5 2026款": "远山 X5 2026款",
    "DEMO 远山 X7 2026款": "远山 X7 2026款",
    "DEMO 导入车型 2026款": "云程 A3 2026款",
}

LEGACY_TEXT_REPLACEMENTS = (
    ("DEMO 数据：", ""),
    ("用于开发的演示品牌，不代表真实汽车参数。", "覆盖城市通勤与家用的乘用车品牌。"),
    ("用于开发的演示车系，不代表真实车型参数。", "该品牌的主力产品序列。"),
    ("演示配置，不可作为真实购车依据", ""),
)


def _dec(value: float | int | str | None) -> Decimal | None:
    return None if value is None else Decimal(str(value))


def _engine(energy_type: str, power_kw: float) -> str:
    if energy_type == "纯电":
        return "永磁同步电机"
    if energy_type == "插电混动":
        return "1.5T 混动专用发动机 + 驱动电机"
    return "2.0T 涡轮增压发动机" if power_kw > 160 else "1.5T 涡轮增压发动机"


def _transmission(energy_type: str) -> str:
    if energy_type == "纯电":
        return "单速减速器"
    if energy_type == "插电混动":
        return "E-CVT 电子无级变速"
    return "8AT 手自一体"


def build_model(
    name: str,
    price: tuple[float, float],
    energy_type: str,
    car_type: str,
    seats: int,
    range_km: int,
    power_kw: float,
    drive_type: str,
    size: tuple[int, int, int],
    wheelbase_mm: int,
    *,
    torque_nm: int | None = None,
    battery_kwh: float | None = None,
    fast_charge_minutes: int | None = None,
    fuel_consumption: float | None = None,
    electric_consumption: float | None = None,
    smart_driving_level: str = "L2",
    description: str = "",
    model_year: int = 2026,
) -> dict[str, Any]:
    """把简短的车型描述展开成入库需要的完整结构。"""

    length_mm, width_mm, height_mm = size
    values = {
        "name": name,
        "model_year": model_year,
        "price_min": _dec(price[0]),
        "price_max": _dec(price[1]),
        "energy_type": energy_type,
        "car_type": car_type,
        "seats": seats,
        "range_km": range_km,
        "fuel_consumption": _dec(fuel_consumption),
        "electric_consumption": _dec(electric_consumption),
        "power_kw": _dec(power_kw),
        "torque_nm": torque_nm,
        "length_mm": length_mm,
        "width_mm": width_mm,
        "height_mm": height_mm,
        "wheelbase_mm": wheelbase_mm,
        "drive_type": drive_type,
        "smart_driving_level": smart_driving_level,
        "description": description,
        "status": "active",
        "is_demo": False,
    }

    extra_specs: dict[str, Any] = {"驱动形式": drive_type}
    if energy_type in {"纯电", "插电混动"}:
        extra_specs["电池类型"] = "磷酸铁锂"

    specification = {
        "battery_capacity_kwh": _dec(battery_kwh),
        "fast_charge_minutes": fast_charge_minutes,
        "engine": _engine(energy_type, power_kw),
        "transmission": _transmission(energy_type),
        "front_suspension": "麦弗逊式独立悬架",
        "rear_suspension": "多连杆式独立悬架",
        "seat_material": "仿皮",
        "screen_size": "17.2英寸" if car_type == "MPV" else "15.6英寸",
        "adas_level": smart_driving_level,
        "airbags": 8 if seats >= 7 else 6,
        "extra_specs": extra_specs,
    }

    slug = name.replace(" ", "+").replace("2026款", "")
    return {
        "values": values,
        "specification": specification,
        "images": [f"https://placehold.co/800x450?text={slug}"],
    }


def catalog() -> list[dict[str, Any]]:
    """返回完整品牌树，品牌 → 车系 → 车型。"""

    return [
        {
            "name": "星河汽车",
            "english_name": "Xinghe",
            "country": "中国",
            "description": "以城市纯电轿车和家用 MPV 为主，产品集中在 11 万至 30 万区间。",
            "series": [
                {
                    "name": "星河 S 系列",
                    "level": "轿车",
                    "description": "面向城市通勤的轿车序列，覆盖纯电、插电混动和燃油三种动力。",
                    "models": [
                        build_model(
                            "星河 S1 2026款", (12.98, 15.98), "纯电", "轿车", 5, 520, 150, "后驱",
                            (4720, 1880, 1490), 2820, torque_nm=310, battery_kwh=60,
                            fast_charge_minutes=30, electric_consumption=13.2,
                            description="城市通勤纯电轿车，520 公里续航配 30 分钟快充，日常用车成本较低。",
                        ),
                        build_model(
                            "星河 S2 2026款", (16.98, 19.98), "纯电", "轿车", 5, 650, 200, "后驱",
                            (4880, 1900, 1500), 2900, torque_nm=360, battery_kwh=78,
                            fast_charge_minutes=25, electric_consumption=12.8,
                            smart_driving_level="L2+",
                            description="长续航纯电轿车，650 公里续航，后排空间和高速稳定性是主要卖点。",
                        ),
                        build_model(
                            "星河 S3 2026款", (14.98, 17.98), "插电混动", "轿车", 5, 1200, 160, "前驱",
                            (4780, 1880, 1490), 2790, torque_nm=320, battery_kwh=18.4,
                            fast_charge_minutes=35, fuel_consumption=4.9, electric_consumption=15.6,
                            description="可油可电的插混轿车，综合续航 1200 公里，适合充电条件一般的家庭。",
                        ),
                        build_model(
                            "星河 S4 2026款", (10.98, 13.98), "燃油", "轿车", 5, 700, 130, "前驱",
                            (4700, 1820, 1470), 2730, torque_nm=250, fuel_consumption=6.2,
                            description="入门燃油轿车，保养便宜、加油方便，适合预算有限的首次购车。",
                        ),
                        build_model(
                            "星河 S5 2026款", (21.98, 26.98), "纯电", "轿车", 5, 720, 250, "四驱",
                            (4950, 1930, 1500), 2950, torque_nm=450, battery_kwh=86,
                            fast_charge_minutes=22, electric_consumption=13.8,
                            smart_driving_level="L2+",
                            description="四驱纯电轿车，720 公里续航兼顾长途，双电机在湿滑路面更稳。",
                        ),
                    ],
                },
                {
                    "name": "星河 M 系列",
                    "level": "MPV",
                    "description": "面向多孩家庭和商务接待的 MPV 序列。",
                    "models": [
                        build_model(
                            "星河 M1 2026款", (22.98, 28.98), "纯电", "MPV", 7, 600, 180, "后驱",
                            (5150, 1990, 1820), 3100, torque_nm=350, battery_kwh=90,
                            fast_charge_minutes=30, electric_consumption=16.5,
                            description="七座纯电 MPV，二排独立座椅，适合多孩家庭日常接送。",
                        ),
                        build_model(
                            "星河 M2 2026款", (24.98, 31.98), "插电混动", "MPV", 7, 1100, 200, "前驱",
                            (5200, 2000, 1830), 3120, torque_nm=380, battery_kwh=35,
                            fast_charge_minutes=28, fuel_consumption=5.8, electric_consumption=17.2,
                            description="插混七座 MPV，纯电通勤加长途用油，适合经常跑高速的家庭。",
                        ),
                    ],
                },
            ],
        },
        {
            "name": "远山汽车",
            "english_name": "Yuanshan",
            "country": "中国",
            "description": "专注 SUV 的品牌，覆盖入门代步到七座长途的完整价格带。",
            "series": [
                {
                    "name": "远山 X 系列",
                    "level": "SUV",
                    "description": "城市与长途兼顾的 SUV 序列。",
                    "models": [
                        build_model(
                            "远山 X1 2026款", (8.98, 11.98), "燃油", "SUV", 5, 620, 110, "前驱",
                            (4520, 1840, 1670), 2680, torque_nm=210, fuel_consumption=6.8,
                            smart_driving_level="L1",
                            description="入门小型燃油 SUV，价格低、保养便宜，适合城市代步。",
                        ),
                        build_model(
                            "远山 X3 2026款", (12.98, 16.98), "纯电", "SUV", 5, 480, 150, "前驱",
                            (4650, 1880, 1680), 2750, torque_nm=310, battery_kwh=55,
                            fast_charge_minutes=30, electric_consumption=15.2,
                            description="紧凑纯电 SUV，480 公里续航，适合有固定车位和家充的用户。",
                        ),
                        build_model(
                            "远山 X5 2026款", (18.98, 24.98), "插电混动", "SUV", 5, 1100, 200, "四驱",
                            (4820, 1920, 1720), 2850, torque_nm=420, battery_kwh=32,
                            fast_charge_minutes=28, fuel_consumption=5.2, electric_consumption=16.8,
                            smart_driving_level="L2+",
                            description="四驱插混 SUV，综合续航 1100 公里，雨雪和湿滑路面更稳。",
                        ),
                        build_model(
                            "远山 X7 2026款", (25.98, 32.98), "燃油", "SUV", 7, 750, 220, "四驱",
                            (4950, 1960, 1800), 2950, torque_nm=400, fuel_consumption=8.8,
                            smart_driving_level="L2+",
                            description="七座燃油 SUV，空间和长途能力突出，油耗相对偏高。",
                        ),
                        build_model(
                            "远山 X9 2026款", (27.98, 34.98), "纯电", "SUV", 6, 620, 260, "四驱",
                            (4980, 1970, 1760), 2980, torque_nm=500, battery_kwh=95,
                            fast_charge_minutes=24, electric_consumption=17.6,
                            smart_driving_level="L2+",
                            description="六座纯电 SUV，二排独立座椅，兼顾长途续航和乘坐舒适性。",
                        ),
                    ],
                },
            ],
        },
        {
            "name": "云程汽车",
            "english_name": "Yuncheng",
            "country": "中国",
            "description": "主打十万级性价比市场，车型配置务实。",
            "series": [
                {
                    "name": "云程 A 系列",
                    "level": "轿车",
                    "description": "十万元级别的家用轿车序列。",
                    "models": [
                        build_model(
                            "云程 A3 2026款", (9.98, 12.98), "纯电", "轿车", 5, 430, 120, "前驱",
                            (4610, 1810, 1480), 2670, torque_nm=240, battery_kwh=48,
                            fast_charge_minutes=32, electric_consumption=13.6,
                            description="十万级纯电轿车，430 公里续航，适合城市通勤和短途出行。",
                        ),
                        build_model(
                            "云程 A5 2026款", (11.98, 14.98), "插电混动", "轿车", 5, 1050, 140, "前驱",
                            (4680, 1820, 1485), 2700, torque_nm=280, battery_kwh=16,
                            fast_charge_minutes=35, fuel_consumption=4.6, electric_consumption=14.8,
                            description="入门插混轿车，馈电油耗低，没有固定充电桩也能正常使用。",
                        ),
                    ],
                },
            ],
        },
        {
            "name": "极川汽车",
            "english_name": "Jichuan",
            "country": "中国",
            "description": "偏运动和性能取向的纯电品牌。",
            "series": [
                {
                    "name": "极川 GT 系列",
                    "level": "轿车",
                    "description": "强调加速和操控的纯电轿车序列。",
                    "models": [
                        build_model(
                            "极川 GT 2026款", (28.98, 35.98), "纯电", "轿车", 5, 700, 350, "四驱",
                            (4980, 1960, 1450), 2980, torque_nm=620, battery_kwh=100,
                            fast_charge_minutes=20, electric_consumption=15.4,
                            smart_driving_level="L2+",
                            description="双电机四驱性能轿车，350 千瓦功率，加速和操控是核心卖点。",
                        ),
                        build_model(
                            "极川 GT Lite 2026款", (19.98, 24.98), "纯电", "轿车", 5, 600, 220, "后驱",
                            (4900, 1900, 1460), 2920, torque_nm=400, battery_kwh=78,
                            fast_charge_minutes=25, electric_consumption=13.9,
                            description="后驱纯电运动轿车，动力响应快，价格比四驱版本更容易接受。",
                        ),
                    ],
                },
            ],
        },
        {
            "name": "青野汽车",
            "english_name": "Qingye",
            "country": "中国",
            "description": "面向家庭和户外出行的品牌，SUV 与 MPV 并行。",
            "series": [
                {
                    "name": "青野 T 系列",
                    "level": "SUV",
                    "description": "家用与轻越野兼顾的 SUV 序列。",
                    "models": [
                        build_model(
                            "青野 T3 2026款", (13.98, 17.98), "燃油", "SUV", 5, 650, 145, "前驱",
                            (4700, 1870, 1710), 2780, torque_nm=285, fuel_consumption=7.4,
                            description="紧凑燃油 SUV，底盘偏高，日常通勤和周末出游都能覆盖。",
                        ),
                        build_model(
                            "青野 T5 2026款", (17.98, 22.98), "插电混动", "SUV", 6, 1150, 210, "四驱",
                            (4830, 1910, 1740), 2860, torque_nm=430, battery_kwh=30,
                            fast_charge_minutes=28, fuel_consumption=5.4, electric_consumption=16.2,
                            description="六座四驱插混 SUV，二排独立座椅，适合一家三代出行。",
                        ),
                        build_model(
                            "青野 T7 2026款", (24.98, 29.98), "燃油", "SUV", 7, 780, 200, "四驱",
                            (4980, 1950, 1820), 2940, torque_nm=380, fuel_consumption=9.1,
                            smart_driving_level="L2+",
                            description="七座燃油 SUV，带四驱系统，适合经常跑长途和走非铺装路面。",
                        ),
                    ],
                },
                {
                    "name": "青野 V 系列",
                    "level": "MPV",
                    "description": "家用 MPV 序列。",
                    "models": [
                        build_model(
                            "青野 V6 2026款", (20.98, 26.98), "插电混动", "MPV", 7, 1050, 180, "前驱",
                            (5180, 1995, 1810), 3100, torque_nm=360, battery_kwh=30,
                            fast_charge_minutes=30, fuel_consumption=6.1, electric_consumption=17.4,
                            description="插混七座 MPV，纯电可覆盖日常接送，长途用油没有续航焦虑。",
                        ),
                    ],
                },
            ],
        },
    ]
