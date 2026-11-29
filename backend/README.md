# 后端说明

后端使用 FastAPI 提供二维地图、机器人状态和手动移动接口。机器人状态保存在进程内存中，服务重启后恢复到地图中心 `(250, 250)`。

## 功能与环境

- `GET /api/map`：获取地图尺寸和障碍物。
- `GET /api/status`：获取机器人、障碍物和地图状态。
- `POST /api/move`：发送 `dx`、`dy` 位移指令。
- Python 版本：3.10 或更高版本。

## 本地启动

从仓库根目录执行：

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

服务地址为 <http://127.0.0.1:8000>，交互式接口文档为 <http://127.0.0.1:8000/docs>。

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
python -m unittest discover -s tests -v
```

测试覆盖状态字段、地图接口、方向更新和地图边界约束。

## Docker

在仓库根目录执行 `docker compose up --build backend` 可单独构建并启动后端。
