from typing import Literal

from pydantic import BaseModel, Field


Direction = Literal["east", "south", "west", "north"]
RobotStatus = Literal["idle", "moving"]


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
