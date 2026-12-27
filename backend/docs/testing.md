# AutoMate AI 测试说明

## 运行测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

测试使用独立的 SQLite 测试库，每个测试函数会重新创建表并灌入明确标记的 DEMO 数据。

## 覆盖模块

- 健康检查与统一响应
- JWT 密码哈希和 Token
- 用户注册、登录、画像
- 品牌、车系、车型查询
- 车型详情、对比、筛选
- 推荐算法权重、预算、能源和经济性
- 推荐记录和明细持久化
- 知识文档分块、上传、检索、问答和重建降级
- LangGraph 推荐工具链
- 多轮条件追问和上下文继承
- SSE `status / token / done`
- Agent 执行日志

## 推荐准确性场景

已覆盖：

1. 预算 10～20 万、纯电、轿车、通勤：推荐纯电轿车。
2. 插混 SUV、家庭出行：只返回匹配的插混 SUV。
3. 预算 1～5 万：没有匹配车型，但仍保存空推荐记录。

## 迁移检查

```powershell
alembic check
```

期望：

```text
No new upgrade operations detected.
```

## 依赖检查

```powershell
pip check
```

期望：

```text
No broken requirements found.
```
