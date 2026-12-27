#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "[提示] 已从 .env.example 创建 .env"
  echo "[提示] 上线前请修改 MYSQL_PASSWORD、MYSQL_ROOT_PASSWORD、JWT_SECRET"
fi

if docker info >/dev/null 2>&1; then
  DOCKER=(docker)
else
  DOCKER=(sudo docker)
fi

echo "=============================================="
echo " 启动 AutoMate AI 全栈项目"
echo " 项目目录: $ROOT_DIR"
echo "=============================================="

"${DOCKER[@]}" compose up -d --build

echo "等待 API 就绪..."
READY=0
for _ in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8001/api/v1/health/ready >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 3
done

if [[ "$READY" != "1" ]]; then
  echo "[失败] API 未在预期时间内就绪，请查看日志："
  "${DOCKER[@]}" compose logs --tail=120 api
  exit 1
fi

echo "初始化演示数据（可重复执行）..."
"${DOCKER[@]}" compose exec -T api python scripts/seed_demo_data.py || true

IP="$(hostname -I | awk '{print $1}')"
echo
echo "=============================================="
echo " 启动完成"
echo " 前端:    http://$IP:5175"
echo " Swagger: http://$IP:8001/docs"
echo " 健康检查: http://$IP:8001/api/v1/health/ready"
echo " 演示账号: demo / Demo@123456"
echo "=============================================="
"${DOCKER[@]}" compose ps
