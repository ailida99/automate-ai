-- 【已废弃】历史 MySQL 初始化数据，仅作备份保留
-- 新环境请使用 python scripts/seed_demo_data.py 写入车型目录，
-- 本文件中的车名带 DEMO 前缀，重新导入会让对话重新出现演示字样。
-- AutoMate AI MySQL 8 demo data
-- 用法：
--   mysql -u automate -p automate_ai < scripts/mysql_data.sql
-- 所有车型均为 DEMO 数据，不代表真实车辆参数。

USE automate_ai;
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- ============================================================
-- DEMO 用户
-- ============================================================
INSERT INTO sys_user
(username, email, password_hash, is_active, is_superuser, created_at, updated_at)
VALUES
('demo', 'demo@example.com',
 '$argon2id$v=19$m=65536,t=3,p=4$120wSG6tCE4X8Ilp3kvYbA$iKOlgCrh2YovDbTLX4mWAAAm800zif47u+cxSG8sdso',
 1, 0, NOW(), NOW())
ON DUPLICATE KEY UPDATE
  id = LAST_INSERT_ID(id),
  email = VALUES(email),
  password_hash = VALUES(password_hash),
  is_active = VALUES(is_active);
SET @demo_user_id = LAST_INSERT_ID();

INSERT INTO user_profile
(user_id, budget_min, budget_max, preferred_brand_ids, energy_types, car_types,
 usage_scenes, space_preference, economy_preference, comfort_preference,
 power_preference, extra_preferences, notes, created_at, updated_at)
VALUES
(@demo_user_id, 10.00, 30.00, JSON_ARRAY(), JSON_ARRAY('纯电', '插电混动'),
 JSON_ARRAY('轿车', 'SUV'), JSON_ARRAY('通勤', '家庭出行'),
 'medium', 'high', 'medium', 'medium', JSON_OBJECT(),
 'DEMO 用户画像，用于本地功能测试', NOW(), NOW())
ON DUPLICATE KEY UPDATE
  budget_min = VALUES(budget_min),
  budget_max = VALUES(budget_max),
  energy_types = VALUES(energy_types),
  car_types = VALUES(car_types),
  usage_scenes = VALUES(usage_scenes),
  space_preference = VALUES(space_preference),
  economy_preference = VALUES(economy_preference),
  comfort_preference = VALUES(comfort_preference),
  power_preference = VALUES(power_preference),
  notes = VALUES(notes),
  updated_at = NOW();

-- ============================================================
-- 品牌
-- ============================================================
INSERT INTO car_brand
(name, english_name, country, logo_url, description, status, is_demo, created_at, updated_at)
VALUES
('DEMO 星河汽车', 'DEMO Xinghe', '示例国家', NULL,
 '用于开发的演示品牌，不代表真实汽车参数。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @brand_xinghe = LAST_INSERT_ID();

INSERT INTO car_brand
(name, english_name, country, logo_url, description, status, is_demo, created_at, updated_at)
VALUES
('DEMO 远山汽车', 'DEMO Yuanshan', '示例国家', NULL,
 '用于开发的演示品牌，不代表真实汽车参数。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @brand_yuanshan = LAST_INSERT_ID();

-- ============================================================
-- 车系
-- ============================================================
INSERT INTO car_series
(brand_id, name, level, description, status, is_demo, created_at, updated_at)
VALUES
(@brand_xinghe, 'DEMO 星河 S 系列', '轿车',
 '用于开发的演示车系，不代表真实车型参数。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @series_s = LAST_INSERT_ID();

INSERT INTO car_series
(brand_id, name, level, description, status, is_demo, created_at, updated_at)
VALUES
(@brand_yuanshan, 'DEMO 远山 SUV 系列', 'SUV',
 '用于开发的演示车系，不代表真实车型参数。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @series_x5 = LAST_INSERT_ID();

-- ============================================================
-- 车型 1：DEMO 星河 S1
-- ============================================================
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_s, 'DEMO 星河 S1 2026款', 2026, 12.98, 15.98, '纯电', '轿车',
 5, 520, NULL, 13.20, 150, 310,
 4720, 1880, 1490, 2820, '后驱', 'L2',
 'DEMO 数据：面向城市通勤的纯电轿车示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
 id = LAST_INSERT_ID(id), price_min = VALUES(price_min), price_max = VALUES(price_max),
 energy_type = VALUES(energy_type), car_type = VALUES(car_type), seats = VALUES(seats),
 range_km = VALUES(range_km), electric_consumption = VALUES(electric_consumption),
 power_kw = VALUES(power_kw), torque_nm = VALUES(torque_nm), description = VALUES(description);
SET @model_s1 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_s1, 60.00, 30, '示例电机', '单速', '示例前悬架', '示例后悬架',
 '示例材质', '15.6英寸', 'L2', 6, JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE
 battery_capacity_kwh = VALUES(battery_capacity_kwh), fast_charge_minutes = VALUES(fast_charge_minutes),
 engine = VALUES(engine), transmission = VALUES(transmission), seat_material = VALUES(seat_material),
 screen_size = VALUES(screen_size), adas_level = VALUES(adas_level), airbags = VALUES(airbags),
 extra_specs = VALUES(extra_specs), updated_at = NOW();

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_s1, 'https://placehold.co/800x450?text=DEMO+S1', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM car_image WHERE car_model_id = @model_s1 AND url = 'https://placehold.co/800x450?text=DEMO+S1'
);

-- ============================================================
-- 车型 2：DEMO 远山 X5
-- ============================================================
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_x5, 'DEMO 远山 X5 2026款', 2026, 18.98, 24.98, '插电混动', 'SUV',
 5, 1100, 5.20, 16.80, 200, 420,
 4780, 1930, 1700, 2860, '四驱', 'L2+',
 'DEMO 数据：面向家庭出行的插混 SUV 示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
 id = LAST_INSERT_ID(id), price_min = VALUES(price_min), price_max = VALUES(price_max),
 energy_type = VALUES(energy_type), car_type = VALUES(car_type), seats = VALUES(seats),
 range_km = VALUES(range_km), fuel_consumption = VALUES(fuel_consumption),
 electric_consumption = VALUES(electric_consumption), power_kw = VALUES(power_kw),
 torque_nm = VALUES(torque_nm), description = VALUES(description);
SET @model_x5 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_x5, 32.00, 35, '示例混动发动机', '示例混动变速箱', '示例前悬架', '示例后悬架',
 '示例材质', '15.6英寸', 'L2+', 8, JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE
 battery_capacity_kwh = VALUES(battery_capacity_kwh), fast_charge_minutes = VALUES(fast_charge_minutes),
 engine = VALUES(engine), transmission = VALUES(transmission), seat_material = VALUES(seat_material),
 screen_size = VALUES(screen_size), adas_level = VALUES(adas_level), airbags = VALUES(airbags),
 extra_specs = VALUES(extra_specs), updated_at = NOW();

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_x5, 'https://placehold.co/800x450?text=DEMO+X5', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM car_image WHERE car_model_id = @model_x5 AND url = 'https://placehold.co/800x450?text=DEMO+X5'
);

-- ============================================================
-- 车型 3：DEMO 星河 S2
-- ============================================================
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_s, 'DEMO 星河 S2 2026款', 2026, 16.98, 19.98, '纯电', '轿车',
 5, 650, NULL, 14.10, 180, 350,
 4800, 1900, 1480, 2900, '后驱', 'L2+',
 'DEMO 数据：偏舒适与长续航的纯电轿车示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
 id = LAST_INSERT_ID(id), price_min = VALUES(price_min), price_max = VALUES(price_max),
 energy_type = VALUES(energy_type), car_type = VALUES(car_type), seats = VALUES(seats),
 range_km = VALUES(range_km), electric_consumption = VALUES(electric_consumption),
 power_kw = VALUES(power_kw), torque_nm = VALUES(torque_nm), description = VALUES(description);
SET @model_s2 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_s2, 78.00, 25, '示例电机', '单速', '示例前悬架', '示例后悬架',
 '示例材质', '15.6英寸', 'L2+', 8, JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE
 battery_capacity_kwh = VALUES(battery_capacity_kwh), fast_charge_minutes = VALUES(fast_charge_minutes),
 engine = VALUES(engine), transmission = VALUES(transmission), seat_material = VALUES(seat_material),
 screen_size = VALUES(screen_size), adas_level = VALUES(adas_level), airbags = VALUES(airbags),
 extra_specs = VALUES(extra_specs), updated_at = NOW();

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_s2, 'https://placehold.co/800x450?text=DEMO+S2', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM car_image WHERE car_model_id = @model_s2 AND url = 'https://placehold.co/800x450?text=DEMO+S2'
);

-- ============================================================
-- 扩展 DEMO 数据：燃油、插混、MPV、纯电 SUV
-- ============================================================
INSERT INTO car_series
(brand_id, name, level, description, status, is_demo, created_at, updated_at)
VALUES
(@brand_xinghe, 'DEMO 星河 MPV 系列', 'MPV',
 '用于开发的演示车系，不代表真实车型参数。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @series_mpv = LAST_INSERT_ID();

-- DEMO 星河 S3：插混轿车
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_s, 'DEMO 星河 S3 2026款', 2026, 14.98, 17.98, '插电混动', '轿车',
 5, 1200, 5.50, 15.00, 160, 300, 4780, 1880, 1480, 2820, '前驱', 'L2+',
 'DEMO 数据：低油耗插混轿车示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @model_s3 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_s3, 18.00, 30, '示例混动发动机', '示例混动变速箱', '示例前悬架',
 '示例后悬架', '示例材质', '15.6英寸', 'L2+', 8,
 JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_s3, 'https://placehold.co/800x450?text=DEMO+S3', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL WHERE NOT EXISTS (
 SELECT 1 FROM car_image WHERE car_model_id=@model_s3 AND url='https://placehold.co/800x450?text=DEMO+S3'
);

-- DEMO 星河 S4：燃油轿车
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_s, 'DEMO 星河 S4 2026款', 2026, 10.98, 13.98, '燃油', '轿车',
 5, 700, 6.20, NULL, 130, 250, 4680, 1810, 1460, 2760, '前驱', 'L2',
 'DEMO 数据：入门燃油轿车示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @model_s4 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_s4, NULL, NULL, '示例 1.5T 发动机', '示例 CVT', '示例前悬架',
 '示例后悬架', '示例材质', '12.8英寸', 'L2', 6,
 JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_s4, 'https://placehold.co/800x450?text=DEMO+S4', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL WHERE NOT EXISTS (
 SELECT 1 FROM car_image WHERE car_model_id=@model_s4 AND url='https://placehold.co/800x450?text=DEMO+S4'
);

-- DEMO 星河 M1：纯电七座 MPV
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_mpv, 'DEMO 星河 M1 2026款', 2026, 22.98, 28.98, '纯电', 'MPV',
 7, 600, NULL, 17.50, 200, 360, 5100, 1950, 1800, 3100, '前驱', 'L2+',
 'DEMO 数据：纯电七座 MPV 示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @model_m1 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_m1, 90.00, 30, '示例电机', '单速', '示例前悬架', '示例后悬架',
 '示例材质', '15.6英寸', 'L2+', 9, JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_m1, 'https://placehold.co/800x450?text=DEMO+M1', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL WHERE NOT EXISTS (
 SELECT 1 FROM car_image WHERE car_model_id=@model_m1 AND url='https://placehold.co/800x450?text=DEMO+M1'
);

-- DEMO 远山 X3：纯电 SUV
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_x5, 'DEMO 远山 X3 2026款', 2026, 12.98, 16.98, '纯电', 'SUV',
 5, 480, NULL, 15.00, 140, 280, 4650, 1880, 1680, 2750, '前驱', 'L2',
 'DEMO 数据：城市纯电 SUV 示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @model_x3 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_x3, 55.00, 30, '示例电机', '单速', '示例前悬架', '示例后悬架',
 '示例材质', '13.2英寸', 'L2', 6, JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_x3, 'https://placehold.co/800x450?text=DEMO+X3', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL WHERE NOT EXISTS (
 SELECT 1 FROM car_image WHERE car_model_id=@model_x3 AND url='https://placehold.co/800x450?text=DEMO+X3'
);

-- DEMO 远山 X7：燃油七座 SUV
INSERT INTO car_model
(series_id, name, model_year, price_min, price_max, energy_type, car_type,
 seats, range_km, fuel_consumption, electric_consumption, power_kw, torque_nm,
 length_mm, width_mm, height_mm, wheelbase_mm, drive_type, smart_driving_level,
 description, status, is_demo, created_at, updated_at)
VALUES
(@series_x5, 'DEMO 远山 X7 2026款', 2026, 25.98, 32.98, '燃油', 'SUV',
 7, 750, 8.80, NULL, 220, 400, 4950, 1960, 1800, 2950, '四驱', 'L2+',
 'DEMO 数据：燃油七座 SUV 示例。', 'active', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);
SET @model_x7 = LAST_INSERT_ID();

INSERT INTO car_specification
(car_model_id, battery_capacity_kwh, fast_charge_minutes, engine, transmission,
 front_suspension, rear_suspension, seat_material, screen_size, adas_level,
 airbags, extra_specs, created_at, updated_at)
VALUES
(@model_x7, NULL, NULL, '示例 2.0T 发动机', '示例 8AT', '示例前悬架',
 '示例后悬架', '示例材质', '15.6英寸', 'L2+', 9,
 JSON_OBJECT('note', '演示配置，不可作为真实购车依据'), NOW(), NOW())
ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id);

INSERT INTO car_image (car_model_id, url, image_type, sort_order, is_primary, created_at, updated_at)
SELECT @model_x7, 'https://placehold.co/800x450?text=DEMO+X7', 'exterior', 0, 1, NOW(), NOW()
FROM DUAL WHERE NOT EXISTS (
 SELECT 1 FROM car_image WHERE car_model_id=@model_x7 AND url='https://placehold.co/800x450?text=DEMO+X7'
);

-- 收藏示例
INSERT IGNORE INTO user_favorite
(user_id, car_model_id, created_at, updated_at)
VALUES
(@demo_user_id, @model_s1, NOW(), NOW());

SELECT 'AutoMate AI demo data imported' AS result,
       @demo_user_id AS demo_user_id,
       @brand_xinghe AS brand_xinghe_id,
       @brand_yuanshan AS brand_yuanshan_id;
