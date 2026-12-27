-- 【已废弃】历史清理脚本，仅作备份保留
-- 当前车型数据不带 DEMO 前缀，is_demo 也不再用作区分标记。
-- 清理 AutoMate AI 的 DEMO 汽车数据
-- 仅删除 car_brand.is_demo=1 的演示品牌；真实品牌不会删除。
-- MySQL 的外键 CASCADE 会同时清理对应的车系、车型、配置、图片、收藏和推荐明细。
USE automate_ai;
SET NAMES utf8mb4;

DELETE FROM car_brand WHERE is_demo = 1;

SELECT 'DEMO car data removed' AS result;
