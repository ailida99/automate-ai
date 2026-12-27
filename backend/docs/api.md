# AutoMate AI API 文档

统一前缀：

```text
/api/v1
```

统一成功响应：

```json
{
  "code": 200,
  "message": "success",
  "data": {},
  "timestamp": 0
}
```

需要认证的接口使用：

```http
Authorization: Bearer <access_token>
```

## 认证

### POST /auth/register

```json
{
  "username": "demo_user",
  "email": "demo@example.com",
  "password": "Password123!"
}
```

### POST /auth/login

```json
{
  "username": "demo",
  "password": "Demo@123456"
}
```

### POST /auth/logout

无状态 JWT，退出后客户端删除本地 Token。

## 用户

- `GET /users/me`
- `GET /users/profile`
- `PUT /users/profile`
- `GET /users/favorites`
- `POST /users/favorites/{car_id}`
- `DELETE /users/favorites/{car_id}`

购车画像示例：

```json
{
  "budget_min": 10,
  "budget_max": 25,
  "preferred_brand_ids": [1],
  "energy_types": ["纯电", "插电混动"],
  "car_types": ["轿车", "SUV"],
  "usage_scenes": ["通勤", "家庭出行"],
  "space_preference": "high",
  "economy_preference": "high",
  "comfort_preference": "medium",
  "power_preference": "medium"
}
```

## 汽车

- `GET /cars`
- `GET /cars/{car_id}`
- `GET /cars/brands`
- `GET /cars/series`
- `POST /cars/brands`
- `PUT /cars/brands/{brand_id}`
- `POST /cars/series`
- `PUT /cars/series/{series_id}`
- `POST /cars/models`
- `PUT /cars/models/{car_id}`
- `POST /cars/compare`
- `POST /cars/import`

列表筛选参数：

```text
brand_id, series_id, min_price, max_price, energy_type,
car_type, seats_min, range_min, keyword, page, page_size
```

车型对比：

```json
{
  "car_ids": [1, 2]
}
```

## 推荐

### POST /recommendations

```json
{
  "budget_min": 10,
  "budget_max": 20,
  "brand_ids": [],
  "car_types": ["轿车"],
  "energy_types": ["纯电"],
  "seats_min": 5,
  "range_min": 400,
  "usage_scenes": ["通勤"],
  "space_preference": "medium",
  "economy_preference": "high",
  "comfort_preference": "medium",
  "power_preference": "medium",
  "top_k": 3,
  "use_profile": true,
  "include_demo": true
}
```

### GET /recommendations/{record_id}

返回已保存的推荐快照、权重、车型和评分。

## 知识库

- `POST /knowledge/documents`
- `GET /knowledge/documents`
- `POST /knowledge/rebuild`
- `GET /knowledge/search?q=续航&top_k=6`
- `POST /knowledge/ask`

知识问答：

```json
{
  "query": "纯电汽车续航受什么影响？",
  "top_k": 6
}
```

未配置 Embedding 或 Milvus 时，检索接口返回 `503`，不会伪造结果。

## 对话 Agent

### POST /chat/sessions

```json
{
  "title": "购车咨询"
}
```

### GET /chat/sessions

返回当前用户的历史会话列表，包括标题、消息数量和最后一条消息摘要。

### POST /chat/messages

同步返回：

```json
{
  "session_id": "会话ID",
  "message": "预算10到20万，纯电轿车，主要通勤",
  "stream": false
}
```

SSE 返回时设置 `stream=true`，事件类型：

- `status`
- `tool_result`
- `token`
- `done`
- `error`

### GET /chat/sessions/{session_id}/messages

返回会话历史消息。

## 健康检查

- `GET /health/live`
- `GET /health/ready`

