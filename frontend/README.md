# AutoMate AI Frontend

Vue 3 + TypeScript + Vite + Element Plus 前端。

## 页面

- `/login`：登录、注册
- `/chat`：智能顾问，SSE 流式对话，展示推荐、对比和知识来源
- `/cars`：车型筛选、详情、收藏和车型对比
- `/profile`：购车画像和收藏管理

## 本地启动

```powershell
npm install
npm run dev
```

默认地址：

```text
http://127.0.0.1:5175
```

开发代理把 `/api` 转发到：

```text
http://127.0.0.1:8001
```

## 生产构建

```powershell
npm run build
```

Docker Compose 使用 `nginx` 提供静态文件，并把 `/api` 反向代理到 `api:8000`。