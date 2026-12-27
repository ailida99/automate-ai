# AutoMate AI Backend

AutoMate AI 智能汽车推荐 Agent 后端。

当前完成：

- 第一阶段：项目基础架构
- 第二阶段：用户认证、购车画像、汽车数据管理和查询
- 第三阶段：确定性推荐算法、多维评分、Top-K 和推荐记录
- 第四阶段：知识文档上传、分块、Embedding、Milvus 检索、Reranker 和知识问答
- 第五阶段：LangGraph Agent、工具调用、多轮上下文、条件提取、SSE 和 Agent 日志

Redis 未引入。

## 已实现

### 基础架构

- FastAPI 应用工厂与 `/api/v1` 路由
- 统一响应、异常处理、JSON 日志、`X-Request-ID`
- SQLAlchemy 2.0、Alembic
- JWT 密码哈希和 Token 工具
- LLM、Embedding、Reranker、Milvus 配置占位
- Dockerfile 与 Docker Compose

### 第五阶段业务

Agent 工作流：

```text
会话消息
→ 意图识别
→ 购车条件提取
→ 条件是否完整
├── 不完整：主动追问并保存上下文
└── 完整：路由到专业工具
    ├── search_cars
    ├── recommend_cars
    ├── compare_cars
    ├── get_car_detail
    ├── search_knowledge
    └── get_user_profile
→ 生成回答
→ SSE 流式返回
```

支持意图：

- 汽车推荐
- 车型对比
- 车型详情
- 汽车知识问答
- 普通对话

多轮上下文保存在 `conversation.context_json`，可以继承上一轮待补充的购车条件。

### 第四阶段业务

知识处理流程：

```text
文档上传
→ 文本解析与清洗
→ Chunk 分块
→ Embedding 向量化
→ Milvus 存储
→ 向量检索
→ BGE Reranker 重排序
→ LLM 生成知识答案
```

支持文件：

- Markdown
- TXT
- PDF
- DOCX

知识文档元信息、来源、处理状态和 Chunk 数量保存在 MySQL `knowledge_document` 表；向量和文本片段保存在 Milvus。

### 第三阶段业务

- 结构化推荐需求参数
- 用户画像与请求参数合并
- 硬性条件过滤
- 多维加权评分
- Top-K 排序
- 推荐理由生成
- 推荐记录和推荐明细保存

默认评分权重：

```text
预算匹配  30%
能源类型  20%
空间表现  20%
经济性    15%
用户偏好  15%
```

权重通过环境变量调整：

```env
RECOMMENDATION_WEIGHTS_JSON={"budget":0.30,"energy":0.20,"space":0.20,"economy":0.15,"preference":0.15}
```

### 第二阶段业务

- 用户注册、登录、退出
- JWT Bearer 认证
- 当前用户与购车画像
- 用户收藏车型
- 品牌、车系、车型的创建和更新
- 车型列表筛选、详情查询
- 2～3 款车型参数对比
- CSV / XLSX 汽车数据导入与幂等更新
- 内置车型数据集与 CSV 导入示例

## 本地启动

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python run.py
```

访问：

- Swagger: http://127.0.0.1:8001/docs
- Live: http://127.0.0.1:8001/api/v1/health/live
- Ready: http://127.0.0.1:8001/api/v1/health/ready

## 数据库

第一阶段本地默认使用 SQLite：

```env
DATABASE_URL=sqlite:///./data/automate_ai_dev.db
```

MySQL 连接串预留：

```env
DATABASE_URL=mysql+pymysql://automate:你的密码@127.0.0.1:3306/automate_ai?charset=utf8mb4
```

执行迁移：

```powershell
alembic upgrade head
```

生成/更新迁移：

```powershell
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

MySQL 初始化 SQL：

```text
scripts/mysql_schema.sql
```

## 演示数据

```powershell
python scripts/seed_demo_data.py
```

演示账号：

```text
用户名：demo
密码：Demo@123456
```

车型库内置 5 个品牌、20 款车型，参数为项目自建数据，用于推荐流程演示。
脚本可重复执行：已有的品牌、车系、车型会被更新，不会重复插入，也不会删除用户收藏和推荐记录。

CSV 导入示例：

```text
scripts/demo_cars.csv
```

导入接口：

```text
POST /api/v1/cars/import
Content-Type: multipart/form-data
字段：file
```

## 主要接口

认证：

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`

用户：

- `GET /api/v1/users/me`
- `GET /api/v1/users/profile`
- `PUT /api/v1/users/profile`
- `GET /api/v1/users/favorites`
- `POST /api/v1/users/favorites/{car_id}`
- `DELETE /api/v1/users/favorites/{car_id}`

汽车：

- `GET /api/v1/cars`
- `GET /api/v1/cars/{car_id}`
- `GET /api/v1/cars/brands`
- `GET /api/v1/cars/series`
- `POST /api/v1/cars/brands`
- `PUT /api/v1/cars/brands/{brand_id}`
- `POST /api/v1/cars/series`
- `PUT /api/v1/cars/series/{series_id}`
- `POST /api/v1/cars/models`
- `PUT /api/v1/cars/models/{car_id}`
- `POST /api/v1/cars/compare`
- `POST /api/v1/cars/import`

汽车列表支持：

- `brand_id`
- `series_id`
- `min_price`
- `max_price`
- `energy_type`
- `car_type`
- `seats_min`
- `range_min`
- `keyword`
- `page`
- `page_size`

## 测试

```powershell
pytest -q
```

## 待配置

- `LLM_API_KEY`
- `EMBEDDING_API_KEY` / `EMBEDDING_BASE_URL`
- `RERANKER_API_KEY` / `RERANKER_BASE_URL`
- Milvus 地址与 Token
- MySQL 密码
- `JWT_SECRET`

真实 API Key 和数据库密码不要提交到 Git。
推荐：

- `POST /api/v1/recommendations`
- `GET /api/v1/recommendations/{record_id}`

推荐请求示例：

```json
{
  "budget_min": 10,
  "budget_max": 20,
  "energy_types": ["纯电"],
  "car_types": ["轿车"],
  "usage_scenes": ["通勤"],
  "economy_preference": "high",
  "space_preference": "medium",
  "top_k": 2,
  "use_profile": false,
  "include_demo": true
}
```

推荐记录保存在：

- `recommendation_record`
- `recommendation_detail`
知识库：

- `POST /api/v1/knowledge/documents`
- `GET /api/v1/knowledge/documents`
- `POST /api/v1/knowledge/rebuild`
- `GET /api/v1/knowledge/search`
- `POST /api/v1/knowledge/ask`

知识库配置：

```env
EMBEDDING_API_KEY=
EMBEDDING_BASE_URL=
EMBEDDING_MODEL=BAAI/bge-m3
EMBEDDING_DIM=1024

MILVUS_URI=http://127.0.0.1:19530
MILVUS_TOKEN=
MILVUS_COLLECTION=automate_ai_knowledge

RERANKER_API_KEY=
RERANKER_BASE_URL=
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
```

未填写 Embedding/LLM/Milvus 配置时：

- 文档仍会保存和分块，状态为 `stored`
- 重建索引返回 `skipped`
- 向量检索接口返回 `503`，不会伪装成功

知识文档存放在 `data/knowledge/`，通过 `POST /api/v1/knowledge/documents` 上传，
上传后会自动切分并写入 Milvus；重建索引使用 `POST /api/v1/knowledge/rebuild`。
对话：

- `POST /api/v1/chat/sessions`
- `POST /api/v1/chat/messages`
- `GET /api/v1/chat/sessions/{session_id}/messages`

`POST /chat/messages` 默认返回 SSE，事件包括：

- `status`
- `tool_result`
- `token`
- `done`
- `error`

如果请求体设置：

```json
{"stream": false}
```

则返回普通 JSON。

Agent 执行日志保存在：

```text
agent_execution_log
```

