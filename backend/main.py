from copy import deepcopy

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

MAP_WIDTH = 500
MAP_HEIGHT = 500
INITIAL_ROBOT_STATE = {
    "x": 250,
    "y": 250,
    "heading": 0,
    "direction": "east",
    "status": "idle",
}
OBSTACLES = [
    {"x": 100, "y": 100, "w": 50, "h": 50},
    {"x": 400, "y": 300, "w": 80, "h": 80},
]

app = FastAPI(
    title="智能巡检机器人二维仿真 API",
    description="提供地图、机器人状态和手动移动控制。",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

robot_state = deepcopy(INITIAL_ROBOT_STATE)


class MoveCommand(BaseModel):
    dx: int
    dy: int


def _heading_for(dx: int, dy: int) -> tuple[int, str]:
    """Return a canvas-compatible heading (0=east, clockwise) and its name."""
    if dx > 0:
        return 0, "east"
    if dx < 0:
        return 180, "west"
    if dy < 0:
        return 270, "north"
    if dy > 0:
        return 90, "south"
    return robot_state["heading"], robot_state["direction"]


@app.get("/")
def root():
    return {
        "name": "智能巡检机器人二维仿真 API",
        "docs": "/docs",
        "status": "/api/status",
    }


@app.get("/api/map")
def get_map():
    return {
        "width": MAP_WIDTH,
        "height": MAP_HEIGHT,
        "obstacles": deepcopy(OBSTACLES),
    }


@app.get("/api/status")
def get_status():
    return {
        "robot": deepcopy(robot_state),
        "obstacles": deepcopy(OBSTACLES),
        "map": {"width": MAP_WIDTH, "height": MAP_HEIGHT},
    }


@app.post("/api/move")
def move_robot(cmd: MoveCommand):
    robot_state["x"] = max(0, min(MAP_WIDTH, robot_state["x"] + cmd.dx))
    robot_state["y"] = max(0, min(MAP_HEIGHT, robot_state["y"] + cmd.dy))
    robot_state["heading"], robot_state["direction"] = _heading_for(cmd.dx, cmd.dy)
    robot_state["status"] = "moving" if cmd.dx or cmd.dy else "idle"
    return {"message": "success", "robot": deepcopy(robot_state)}
