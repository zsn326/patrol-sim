# 后端说明

后端使用 FastAPI 提供二维地图、机器人状态和手动移动接口。V2 Phase 0
已将 API、仿真服务和数据仓储分层，机器人状态由 `SimulationService`
管理，任务和报告等业务数据使用 SQLite 持久化。

Phase 3 增加 DeepSeek Function Calling、正则规则降级和结构化巡检日报。

## 功能与环境

- `GET /api/map`：获取地图尺寸和障碍物。
- `GET /api/status`：获取机器人、障碍物和地图状态。
- `POST /api/move`：发送 `dx`、`dy` 位移指令。
- `GET /api/v2/scene`：获取 25×25 场景网格和版本。
- `PUT /api/v2/scene`：保存障碍网格，支持乐观版本校验。
- `POST /api/v2/navigation/path`：执行 A* 路径规划。
- `POST /api/v2/tasks`：创建多点巡检任务。
- `GET /api/v2/tasks/current`：获取当前任务快照。
- `POST /api/v2/tasks/current/advance`：推进一格或结束巡检点停留。
- `POST /api/v2/tasks/current/cancel`：取消正在执行的任务。
- `POST /api/v2/tasks/current/anomalies`：记录巡检异常。
- `POST /api/v2/tasks/current/finish`：结束当前任务。
- `POST /api/v2/tasks/current/report`：生成结构化巡检日报。
- `POST /api/v2/agent/parse`：自然语言解析并自动生成 A* 路径。
- `GET /health`：检查服务与 SQLite 是否可用。
- Python 版本：3.10 或更高版本。

V1 接口路径保持不变，V2 接口使用 `/api/v2` 命名空间。

## 本地启动

从仓库根目录执行：

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

服务地址为 <http://127.0.0.1:8000>，交互式接口文档为
<http://127.0.0.1:8000/docs>，健康检查为
<http://127.0.0.1:8000/health>。

默认数据库为 `backend/data/patrol.db`，可通过 `PATROL_DB_PATH`
环境变量修改。允许的前端来源可通过逗号分隔的
`PATROL_ALLOWED_ORIGINS` 配置。

## DeepSeek 配置

在 `backend/.env` 中配置：

```dotenv
DEEPSEEK_API_KEY=sk-你的DeepSeek密钥
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
LLM_TIMEOUT_SECONDS=12
LLM_MAX_RETRIES=1
```

服务启动时读取该文件，修改后需要重启后端。API Key 不会返回给前端。
未配置 Key 或模型调用失败时，解析自动回退到方向正则，日报自动回退到
模板生成。

## 接口验证

获取状态：

```bash
curl http://127.0.0.1:8000/api/status
```

发送向右移动 20、向上移动 20 的指令：

```bash
curl -X POST http://127.0.0.1:8000/api/move \
  -H 'Content-Type: application/json' \
  -d '{"dx":20,"dy":-20}'
```

预期返回 HTTP 200，机器人坐标更新，`status` 为 `moving`，并包含 `heading` 和 `direction` 字段。坐标始终限制在 `0..500`。

## 自动检查

```bash
source venv/bin/activate
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

测试覆盖状态字段、地图接口、方向更新、地图边界约束、A* 路径、
障碍膨胀、不可达处理、场景版本冲突、任务状态机、进度同步、动态重规划
和 V2 HTTP 接口。

测试还覆盖 V1 路由兼容、SQLite 初始化、任务仓储和报告仓储。

Phase 3 测试覆盖 Function Calling 参数解析、规则降级、无 Key 场景、
异常记录、点位事实汇总和结构化日报生成。测试使用 Mock，不会发起真实
计费请求。

## 目录结构

```text
main.py                  uvicorn 兼容入口
app/main.py              FastAPI 应用工厂
app/api/                 路由层
app/services/            仿真与后续业务服务
app/repositories/        任务、报告等持久化仓储
app/database.py          SQLite 初始化和连接
tests/                   后端自动测试
```

## 场景接口示例

保存空障碍场景：

```bash
curl -X PUT http://127.0.0.1:8000/api/v2/scene \
  -H 'Content-Type: application/json' \
  -d '{"blocked_cells":[],"expected_version":1}'
```

规划路径：

```bash
curl -X POST http://127.0.0.1:8000/api/v2/navigation/path \
  -H 'Content-Type: application/json' \
  -d '{"start":{"x":250,"y":250},"goal":{"x":450,"y":50}}'
```

## 任务接口示例

创建三点巡检任务：

```bash
curl -X POST http://127.0.0.1:8000/api/v2/tasks \
  -H 'Content-Type: application/json' \
  -d '{"waypoints":[{"x":290,"y":250},{"x":450,"y":250},{"x":450,"y":50}]}'
```

推进一步：

```bash
curl -X POST http://127.0.0.1:8000/api/v2/tasks/current/advance
```

任务状态包括：

- `moving`：机器人正在前往巡检点。
- `inspecting`：机器人已到达巡检点并停留检查。
- `completed`：全部巡检点完成。
- `blocked`：障碍变化后无可行路线。
- `cancelled`：用户取消。

## Agent 与日报接口

自然语言解析并自动寻路：

```bash
curl -X POST http://127.0.0.1:8000/api/v2/agent/parse \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"去检查右上角，有异常就报警"}'
```

记录模拟异常：

```bash
curl -X POST http://127.0.0.1:8000/api/v2/tasks/current/anomalies \
  -H 'Content-Type: application/json' \
  -d '{"description":"设备温度超出阈值"}'
```

结束任务并生成日报：

```bash
curl -X POST http://127.0.0.1:8000/api/v2/tasks/current/finish
curl -X POST http://127.0.0.1:8000/api/v2/tasks/current/report
```

## Docker

在仓库根目录执行 `docker compose up --build backend` 可单独构建并启动后端。
