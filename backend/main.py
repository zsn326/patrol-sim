from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

robot_state = {"x": 250, "y": 250, "status": "idle"}
obstacles = [{"x": 100, "y": 100, "w": 50, "h": 50}, {"x": 400, "y": 300, "w": 80, "h": 80}]

@app.get("/api/status")
def get_status():
    return {"robot": robot_state, "obstacles": obstacles}

class MoveCommand(BaseModel):
    dx: int
    dy: int

@app.post("/api/move")
def move_robot(cmd: MoveCommand):
    robot_state["x"] = max(0, min(500, robot_state["x"] + cmd.dx))
    robot_state["y"] = max(0, min(500, robot_state["y"] + cmd.dy))
    robot_state["status"] = "moving"
    return {"message": "success", "robot": robot_state}
