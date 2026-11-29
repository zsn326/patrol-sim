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

## 分层 Canvas

场景地图由 `src/components/map/SimulationMap.vue` 管理，按从下到上顺序分为：

1. 底图图层：显示半透明厂区图片。
2. 场景图层：显示 25×25 网格、障碍物和地图边界。
3. 导航图层：显示 A* 路线和巡检目标点。
4. 机器人图层：显示机器人位置和朝向。
5. 交互图层：接收指针事件并显示框选预览。

场景、路径和机器人状态分别由 Pinia Store 管理。每一层都使用独立的
500×500 Canvas，CSS 负责响应式缩放。

## 任务动画

`src/composables/useTaskAnimation.js` 使用 `requestAnimationFrame` 在相邻
网格中心之间进行平滑插值。每一小段动画结束后调用任务推进接口，后端
更新机器人位置、巡检点进度和任务状态。

检测到 `route_revision` 增加时，动画会从当前显示位置直接切换到新路线，
不会回到起点或瞬间跳点。

`src/stores/task.js` 保存当前任务，并提供：

- 多点任务创建。
- 单格推进。
- 巡检点停留。
- 进度与状态标签。
- 取消任务。

如后端地址不同，可通过环境变量指定包含 `/api` 的完整前缀：

```bash
VITE_API_BASE_URL=http://127.0.0.1:9000/api npm run dev
```

## 构建

```bash
npm run build
```

生产文件输出到 `dist/`。Docker 构建时使用同源 `/api` 前缀，由 Nginx 反向代理到后端。

## 自动测试

```bash
npm test
```

测试覆盖地图坐标限制、网格索引、单元格中心、矩形框选、快速涂抹插值
和障碍集合更新。
