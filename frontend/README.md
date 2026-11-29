# 前端说明

前端使用 Vue 3、Vite 和 HTML Canvas 展示巡检地图。机器人位置、朝向和状态来自统一 API Client，并由 Pinia 管理。控制面板提供上下左右移动按钮。

## 环境要求

- Node.js 22 或兼容版本
- 已启动的后端服务

## 本地启动

```bash
npm ci
npm run dev
```

浏览器访问 <http://127.0.0.1:5173>。默认请求 `http://127.0.0.1:8000/api`。

V2 Phase 0 已包含以下路由：

- `/`：调度员视角，保留 V1 控制流程。
- `/manager`：厂长视角路由骨架。

业务状态位于 `src/stores`，HTTP 访问集中在 `src/api/client.js`。

如后端地址不同，可通过环境变量指定包含 `/api` 的完整前缀：

```bash
VITE_API_BASE_URL=http://127.0.0.1:9000/api npm run dev
```

## 构建

```bash
npm run build
```

生产文件输出到 `dist/`。Docker 构建时使用同源 `/api` 前缀，由 Nginx 反向代理到后端。
