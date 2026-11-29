from typing import Literal

from pydantic import BaseModel, Field


Direction = Literal["east", "south", "west", "north"]
RobotStatus = Literal["idle", "moving", "inspecting"]


class Obstacle(BaseModel):
    x: int
    y: int
    w: int = Field(gt=0)
    h: int = Field(gt=0)


class MapDimensions(BaseModel):
    width: int = 500
    height: int = 500


class RobotState(BaseModel):
    x: int
    y: int
    heading: int
    direction: Direction
    status: RobotStatus


class MoveCommand(BaseModel):
    dx: int
    dy: int


class MapResponse(MapDimensions):
    obstacles: list[Obstacle]


class StatusResponse(BaseModel):
    robot: RobotState
    obstacles: list[Obstacle]
    map: MapDimensions


class MoveResponse(BaseModel):
    message: Literal["success"]
    robot: RobotState


class ServiceInfo(BaseModel):
    name: str
    version: str
    docs: str
    status: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
    database: Literal["ok"]
    version: str


class Point(BaseModel):
    x: int = Field(ge=0, le=500)
    y: int = Field(ge=0, le=500)


class SceneResponse(BaseModel):
    scene_id: str
    name: str
    width: int
    height: int
    cell_size: int
    grid_width: int
    grid_height: int
    blocked_cells: list[int]
    version: int


class SceneUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    blocked_cells: list[int]
    expected_version: int | None = Field(default=None, ge=0)


class PathRequest(BaseModel):
    start: Point
    goal: Point


class PathResponse(BaseModel):
    reachable: bool
    reason: Literal["start_blocked", "goal_blocked", "no_path"] | None = None
    start: Point
    goal: Point
    grid_path: list[int]
    path: list[Point]
    waypoints: list[Point]
    distance: int
    clearance_cells: int
    scene_version: int


TaskStatus = Literal[
    "moving",
    "inspecting",
    "completed",
    "blocked",
    "cancelled",
    "failed",
]


class CreateTaskRequest(BaseModel):
    waypoints: list[Point] = Field(min_length=1, max_length=20)


class TaskSnapshot(BaseModel):
    task_id: str
    status: TaskStatus
    robot: RobotState
    waypoints: list[Point]
    path: list[Point]
    completed_waypoints: int
    total_waypoints: int
    active_waypoint_index: int | None = None
    progress_percent: int
    route_revision: int
    scene_version: int
    anomaly_count: int = 0
    started_at: str | None = None
    replanned: bool = False
    reason: str | None = None


class CurrentTaskResponse(BaseModel):
    task: TaskSnapshot | None = None


class SceneMutationResponse(BaseModel):
    scene: SceneResponse
    task_update: TaskSnapshot | None = None


class AgentPlanRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=500)


class AgentPlanResponse(BaseModel):
    source: Literal["deepseek", "rule"]
    target: Point
    waypoints: list[Point]
    alarm_on_anomaly: bool
    path: PathResponse
    explanation: str


class AnomalyRequest(BaseModel):
    description: str = Field(min_length=1, max_length=200)


class ReportFacts(BaseModel):
    task_id: str
    status: str
    duration_seconds: int
    visited_waypoints: list[Point]
    total_waypoints: int
    anomaly_count: int
    anomalies: list[str]
    route_revisions: int


class ReportSections(BaseModel):
    summary: str
    coverage: str
    anomaly_summary: str
    risk_level: Literal["low", "medium", "high"]
    recommendations: list[str]


class PatrolReport(BaseModel):
    task_id: str
    provider: Literal["deepseek", "template"]
    generated_at: str
    facts: ReportFacts
    sections: ReportSections
