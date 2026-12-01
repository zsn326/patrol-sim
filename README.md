# 基于 Web 的智能巡检机器人二维仿真系统

这是一个可在浏览器中运行的巡检机器人二维仿真项目，完成者为单人项目维护者
`zsn326`。页面展示地图、障碍物和机器人，用户可通过方向按钮发出移动指令，
并实时查看机器人位置、朝向和运行状态。

当前 V2 工作分支为 `feat/v2-platform`。Phase 0 已完成平台架构基座，Phase 1 完成数字孪生场景和 A* 导航，Phase 2 完成巡检任务和动态重规划，Phase 3 已接入 DeepSeek Function Calling、规则降级和 AI 巡检日报。

## 在线演示

部署报名提交后，由培训班工作组统一提供公网展示地址。

## 功能

- 500 × 500 二维地图、边界、网格和障碍物可视化。
- 通过 Web 页面手动控制机器人上下左右移动。
- 后端限制机器人坐标，避免机器人移出地图边界。
- 页面显示机器人坐标、朝向角度、方向名称和运行状态。
- 提供地图、机器人状态和移动控制 API。
- 包含后端自动测试、前端构建检查和 Docker Compose 部署配置。
- 预留调度员、厂长两种角色路由和 V2 任务、遥测、报告数据表。
- 支持上传并半透明显示厂区底图。
- 支持画笔、框选和橡皮编辑障碍网格，场景保存到 SQLite。
- 支持障碍膨胀、A* 绕障、巡检目标显示和不可达反馈。
- 支持多点巡检任务状态机：`moving → inspecting → completed`。
- 机器人沿后端路径逐格平滑移动，不会在网格间瞬移。
- 任务运行中修改障碍并保存后，后端立即检测并重新规划路线。
- 右侧面板显示已到达巡检点数、百分比和当前路线修订版本。
- 支持“去检查右上角”等自然语言任务，自动解析坐标并生成 A* 路径。
- DeepSeek 超时、报错或未配置 Key 时自动使用正则规则降级。
- 任务结束或手动结束后，将点位、耗时和异常记录生成结构化中文日报。

## 技术选型

- 前端：Vue 3、Vite、HTML Canvas。
- 前端架构：Vue Router、Pinia、统一 API Client。
- 后端：FastAPI、Pydantic、Uvicorn、SQLite。
- 仿真逻辑：Python 内存状态与二维坐标约束。
- CI：GitHub Actions。
- 部署：Docker Compose、Nginx。

## 快速启动

先启动后端：

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

再打开一个终端启动前端：

```bash
cd frontend
npm ci
npm run dev
```

浏览器访问 <http://127.0.0.1:5173>。后端接口文档位于 <http://127.0.0.1:8000/docs>。

也可从仓库根目录执行 `docker compose up --build`，然后访问 <http://127.0.0.1:8080>。

## DeepSeek 配置

复制配置示例并填写 API Key：

```bash
cp backend/.env.example backend/.env
```

```dotenv
DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
LLM_TIMEOUT_SECONDS=12
LLM_MAX_RETRIES=1
```

`backend/.env` 已被 Git 忽略。API Key 只能由后端读取，不能使用 `VITE_*`
变量暴露到前端。未配置 Key 时，自然语言解析和日报仍可通过规则降级完整演示。

## 检查命令

```bash
cd backend
venv/bin/python -m unittest discover -s tests -v

cd ../frontend
npm test
npm run build
```

后端测试依赖需执行 `pip install -r backend/requirements-dev.txt`。

## 项目文档

- [项目需求](docs/01_项目需求.md)
- [小组分工](docs/02_小组分工.md)
- [项目架构与接口](docs/03_项目架构与接口.md)
- [运行与结业提交](docs/04_运行与结业提交.md)

## 目录结构

```text
backend/    FastAPI 服务、仿真状态和自动测试
frontend/   Vue 页面、Canvas 地图和手动控制面板
docs/       需求、架构、运行和结业文档
compose.yaml
```

## V2 路由

- `/`：调度员工作台，保留 V1 手动控制能力。
- `/manager`：厂长大屏路由骨架，后续阶段接入 KPI、轨迹和 AI 日报。
