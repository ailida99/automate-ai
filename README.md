# AutoMate AI · 智能汽车推荐 Agent

用一句自然语言描述预算、用车场景和偏好，Agent 自动调用车型库、推荐算法和汽车知识库，给出**可解释**的选车建议。

这是一个面向求职展示的全栈项目，重点不在"接一个大模型接口"，而在于把**结构化数据、可解释推荐算法、RAG 知识库和多轮对话**串成一条完整链路。

![智能顾问对话](docs/images/chat.png)

## 为什么做这个项目

选车的信息分散在参数表、测评视频和论坛里，普通用户很难把"预算 20 万、家里有孩子、偶尔跑长途"翻译成具体的车型条件。

市面上大多数"AI 选车"只是把参数丢给大模型让它自由发挥，容易出现编造价格、答非所问的问题。这个项目尝试换一种做法：

- 车型参数存在结构化数据库里，**价格和配置来自 SQL 查询，模型不负责编造**
- 推荐结果由**硬性过滤 + 多维加权评分**算出，每一分都有依据
- 汽车知识走 **RAG 检索**，回答附带引用来源
- 大模型只负责理解和表达，不参与事实计算

## 功能一览

| 模块 | 能力 |
|---|---|
| 智能顾问 | 多轮对话、条件追问、指代理解、SSE 流式输出、工具调用过程可见 |
| 选车中心 | 20 款车型、按品牌/能源/车型/价格筛选、详情、2～3 款对比、收藏 |
| 购车画像 | 预算、能源类型、车型偏好、使用场景、空间/经济性/动力优先级 |
| 汽车知识库 | 14 篇知识文档、向量检索、重排、回答带引用 |
| 账号体系 | JWT 注册登录、个人数据隔离 |

<img src="docs/images/cars.png" width="49%" /> <img src="docs/images/profile.png" width="49%" />

## 技术架构

```mermaid
flowchart LR
    U[Vue 3 前端] -->|REST / SSE| A[FastAPI]
    A --> G[LangGraph Agent]
    G --> R[意图识别<br/>规则 + LLM + Embedding]
    G --> T[6 个业务工具]
    T --> DB[(MySQL / SQLite<br/>车型与用户)]
    T --> V[(Milvus<br/>知识向量库)]
    T --> S[推荐引擎<br/>过滤 + 加权评分]
    G --> L[LLM 服务]
    V --> E[Embedding / Reranker]
```

请求链路：

1. 前端把问题通过 `/api/v1/chat/messages` 发给后端，默认走 SSE
2. LangGraph 依次执行 `preprocess → understand → 路由到具体节点 → finalize`
3. `understand` 节点判断意图并抽取结构化条件（预算、能源、座位、场景等）
4. 对应节点调用工具：查车型、算推荐、做对比、检索知识库
5. 结果交给 LLM 组织语言，前端边接收边渲染

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue 3 + TypeScript + Vite + Element Plus + Pinia |
| 后端 | FastAPI + SQLAlchemy 2 + Alembic + Pydantic v2 |
| Agent | LangGraph（StateGraph + 条件路由） |
| 检索 | Milvus（支持 Lite / 独立部署）+ Embedding + Reranker |
| 数据库 | SQLite（本地开发）/ MySQL 8（部署） |
| 部署 | Docker Compose、Nginx |

## 几个关键设计

### 1. 用状态机管理 Agent，而不是一段长提示词

`app/agents/nodes.py` 用 LangGraph 定义了 8 个节点：预处理、意图理解、推荐、对比、详情、知识问答、普通对话、追问。意图决定走哪条分支，节点只做一件事，方便单独测试和替换。

相比把所有逻辑塞进一个 prompt，这样做的好处是：工具调用可控、失败可降级、每一步都能记录到 `agent_execution_log`。

### 2. 三层意图识别，避免"换个说法就听不懂"

`app/agents/intent.py` 按顺序尝试三种方式：

1. **规则打分**：关键词和正则，处理"对比""多少钱"这类明确信号
2. **大模型判断**：处理口语化表达，例如"家里添了二胎想换个大点的车"
3. **Embedding 相似度**：把用户句子和每类意图的示例句做向量比较，前两种都没把握时兜底

顺带解决了两个实际问题：

- 模型容易把"二胎"推断成"必须七座"，这类硬性条件现在必须有原文依据
- "换成 SUV""这两台哪个好"这类追问会继承上一轮条件和候选车型

### 3. 可解释的推荐算法

推荐流程分成两步：先按预算、能源、车型、座位、续航做**硬性过滤**，再对候选车做多维加权评分。

默认权重：预算 30%、能源 20%、空间 20%、经济性 15%、偏好 15%，每个维度都会生成一条推荐理由返回给前端，也作为 LLM 生成文案的依据。

### 4. RAG 链路可降级

知识库支持分块、Embedding、Milvus 写入、向量检索和 Reranker 重排。当 Embedding 或 Milvus 未配置时：

- 文档仍然保存和分块，状态标记为 `stored`
- 重建索引返回 `skipped`
- 检索接口返回 503，而不是假装成功

这样本地没配向量库也能跑通主流程，部署时再开启完整能力。

## 目录结构

```text
automate-ai/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph 节点、意图识别、工具
│   │   ├── api/v1/          # 路由
│   │   ├── recommendation/  # 过滤与评分算法
│   │   ├── rag/             # 分块、Embedding、Milvus、重排
│   │   ├── repositories/    # 数据访问
│   │   └── services/        # 业务编排
│   ├── scripts/             # 种子数据、车型目录、部署脚本
│   ├── tests/               # pytest 测试
│   └── docs/                # 接口、部署、测试说明
├── frontend/
│   └── src/                 # 对话、选车、画像页面
└── docs/images/             # README 截图
```

## 快速开始

### 方式一：Docker Compose（含 MySQL + Milvus）

```bash
cd backend
cp .env.example .env        # 填入 LLM / Embedding 的 Key
docker compose up -d --build
```

启动后：

- 前端 http://localhost:5175
- 接口文档 http://localhost:8001/docs

### 方式二：本地开发

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python scripts/seed_demo_data.py
python run.py
```

```bash
cd frontend
npm install
npm run dev
```

未安装 Milvus 时，可以把 `VECTOR_STORE_URI` 指向一个本地文件使用 Milvus Lite，或先不配置向量库，主流程仍然可用。

演示账号：

```text
用户名：demo
密码：Demo@123456
```

## 接口概览

| 分类 | 接口 |
|---|---|
| 认证 | `POST /api/v1/auth/register`、`/login`、`/logout` |
| 车型 | `GET /api/v1/cars`、`/cars/{id}`、`/cars/brands`、`/cars/compare` |
| 推荐 | `POST /api/v1/recommendations`、`GET /api/v1/recommendations/{id}` |
| 对话 | `POST /api/v1/chat/sessions`、`POST /api/v1/chat/messages`（SSE） |
| 知识库 | `POST /api/v1/knowledge/documents`、`/ask`、`/rebuild` |

完整说明见 [backend/docs/api.md](backend/docs/api.md)。

## 测试

```bash
cd backend
pytest
```

覆盖健康检查、认证与权限、车型筛选与导入、推荐评分与硬过滤、知识库检索、Agent 多轮工具调用和全链路流程。

## 已知限制

- 车型库为项目自建的示例数据集（5 个品牌、20 款车型），价格和参数用于演示推荐流程，**不代表任何厂商的官方数据**
- 推荐权重目前是人工设定，没有用真实用户行为数据校准
- 知识库文档需要人工维护
- 对话依赖外部 LLM 和 Embedding 服务，网络异常时会降级为规则回答

## 后续计划

- [ ] 接入真实车型数据源，补充保值率、故障率等长期指标
- [ ] 用线上点击和收藏行为校准推荐权重
- [ ] 增加推荐效果评估集（给定需求，检查 Top3 是否合理）
- [ ] 补充 CI：pytest + 前端构建
