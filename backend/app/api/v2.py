from fastapi import APIRouter, Request

from app.models import PathRequest, PathResponse, SceneResponse, SceneUpdate
from app.services.navigation import AStarPathfinder
from app.services.scene import (
    CELL_SIZE,
    GRID_HEIGHT,
    GRID_WIDTH,
    SceneService,
)


router = APIRouter(prefix="/api/v2")


def _scene(request: Request) -> SceneService:
    return request.app.state.scene


@router.get("/scene", response_model=SceneResponse)
def get_scene(request: Request) -> SceneResponse:
    return _scene(request).get_scene()


@router.put("/scene", response_model=SceneResponse)
def update_scene(update: SceneUpdate, request: Request) -> SceneResponse:
    return _scene(request).replace_scene(update)


@router.post("/navigation/path", response_model=PathResponse)
def plan_path(command: PathRequest, request: Request) -> PathResponse:
    scene = _scene(request).get_scene()
    navigator = AStarPathfinder(
        grid_width=GRID_WIDTH,
        grid_height=GRID_HEIGHT,
        cell_size=CELL_SIZE,
    )
    result = navigator.find_path(
        command.start,
        command.goal,
        scene.blocked_cells,
    )
    result.scene_version = scene.version
    return result
