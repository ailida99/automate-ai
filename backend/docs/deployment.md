# AutoMate AI 部署说明

## 本地开发

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
python scripts\seed_demo_data.py
python run.py
```

本地默认使用 SQLite：

```text
data/automate_ai_dev.db
```

## Docker Compose

服务：

- `frontend`（Nginx + Vue 静态文件）
- `api`
- `mysql`
- `milvus`
- `etcd`
- `minio`

Redis 不参与本项目。

### 1. 准备环境变量

复制并编辑：

```powershell
cd backend
Copy-Item .env.example .env
```

必须填写：

```env
MYSQL_PASSWORD=你的MySQL应用密码
MYSQL_ROOT_PASSWORD=你的MySQL Root密码
JWT_SECRET=足够长的随机字符串
```

启用真实 RAG/LLM 时再填写：

```env
LLM_API_KEY=
LLM_BASE_URL=
LLM_MODEL=

EMBEDDING_API_KEY=
EMBEDDING_BASE_URL=
EMBEDDING_MODEL=
EMBEDDING_DIM=

RERANKER_API_KEY=
RERANKER_BASE_URL=
RERANKER_MODEL=

MILVUS_URI=http://milvus:19530
MILVUS_TOKEN=
MILVUS_COLLECTION=automate_ai_knowledge
```

### 2. 启动

```powershell
cd backend
docker compose up -d --build
```

API 容器启动时会自动执行：

```text
alembic upgrade head
```

宿主机访问地址：

```text
http://127.0.0.1:8001/docs
http://127.0.0.1:8001/api/v1/health/ready
```

### 3. 初始化演示数据

```powershell
docker compose exec api python scripts/seed_demo_data.py
```

演示账号：

```text
demo / Demo@123456
```

### 4. 查看日志

```powershell
docker compose logs -f api
docker compose logs -f mysql
docker compose logs -f milvus
```

### 5. 停止

```powershell
docker compose down
```

数据卷默认保留。不要随意执行 `docker compose down -v`。

## 静态部署检查

本机没有 Docker CLI 时，可以检查 Compose 结构：

```powershell
python scripts\check_deploy.py
```

检查内容：

- 必需服务是否存在
- Redis 是否误加入
- API 端口映射
- Alembic 自动迁移
- 健康检查
- 知识库持久化卷
- Dockerfile 和关键环境变量占位
## 一键启动

项目复制到 Ubuntu 后：

```bash
cd ~/automate-ai/backend
bash scripts/start-all.sh
```

脚本会：

- 自动从 `.env.example` 创建 `.env`（如果不存在）
- 构建并启动前端、API、MySQL、Milvus、etcd、MinIO
- 等待 API 健康检查通过
- 初始化可重复执行的演示数据
- 输出前端、Swagger 和健康检查地址

停止：

```bash
cd ~/automate-ai/backend
bash scripts/stop-all.sh
```

