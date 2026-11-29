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
