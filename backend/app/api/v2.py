from fastapi import APIRouter, HTTPException, Request

from app.models import (
    AgentPlanRequest,
    AgentPlanResponse,
    AnomalyRequest,
    CreateTaskRequest,
    CurrentTaskResponse,
    PathRequest,
    PathResponse,
    SceneMutationResponse,
    SceneResponse,
    SceneUpdate,
    TaskSnapshot,
    PatrolReport,
)
from app.services.navigation import AStarPathfinder
from app.services.scene import (
    CELL_SIZE,
    GRID_HEIGHT,
    GRID_WIDTH,
    SceneService,
)
from app.services.task_engine import (
    MissionUnreachable,
    TaskConflict,
    TaskEngine,
)
from app.services.agent import AgentParseError, AgentService
from app.services.report import ReportService


router = APIRouter(prefix="/api/v2")


def _scene(request: Request) -> SceneService:
    return request.app.state.scene


def _tasks(request: Request) -> TaskEngine:
    return request.app.state.task_engine


def _agent(request: Request) -> AgentService:
    return request.app.state.agent


def _reports(request: Request) -> ReportService:
    return request.app.state.report_service


@router.get("/scene", response_model=SceneResponse)
def get_scene(request: Request) -> SceneResponse:
    return _scene(request).get_scene()


@router.put("/scene", response_model=SceneMutationResponse)
def update_scene(update: SceneUpdate, request: Request) -> SceneMutationResponse:
    scene = _scene(request).replace_scene(update)
    task_update = _tasks(request).handle_scene_change(scene)
    return SceneMutationResponse(scene=scene, task_update=task_update)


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


@router.post("/tasks", response_model=TaskSnapshot)
def create_task(command: CreateTaskRequest, request: Request) -> TaskSnapshot:
    try:
        return _tasks(request).start(command)
    except TaskConflict as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except MissionUnreachable as error:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "mission_unreachable",
                "reason": error.reason,
                "waypoint_index": error.waypoint_index,
            },
        ) from error


@router.get("/tasks/current", response_model=CurrentTaskResponse)
def get_current_task(request: Request) -> CurrentTaskResponse:
    return CurrentTaskResponse(task=_tasks(request).current())


@router.post("/tasks/current/advance", response_model=TaskSnapshot)
def advance_task(request: Request) -> TaskSnapshot:
    snapshot = _tasks(request).advance()
    if snapshot is None:
        raise HTTPException(status_code=404, detail="no active task")
    return snapshot


@router.post("/tasks/current/cancel", response_model=TaskSnapshot)
def cancel_task(request: Request) -> TaskSnapshot:
    snapshot = _tasks(request).cancel()
    if snapshot is None:
        raise HTTPException(status_code=404, detail="no task")
    return snapshot


@router.post("/tasks/current/anomalies", response_model=TaskSnapshot)
def record_anomaly(
    command: AnomalyRequest,
    request: Request,
) -> TaskSnapshot:
    snapshot = _tasks(request).record_anomaly(command.description)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="no task")
    return snapshot


@router.post("/tasks/current/finish", response_model=TaskSnapshot)
def finish_task(request: Request) -> TaskSnapshot:
    snapshot = _tasks(request).finish()
    if snapshot is None:
        raise HTTPException(status_code=404, detail="no task")
    return snapshot


@router.post("/agent/parse", response_model=AgentPlanResponse)
def parse_agent_command(
    command: AgentPlanRequest,
    request: Request,
) -> AgentPlanResponse:
    try:
        return _agent(request).parse_and_plan(command.prompt)
    except AgentParseError as error:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "agent_parse_failed",
                "reason": str(error),
            },
        ) from error


@router.post("/tasks/current/report", response_model=PatrolReport)
def generate_report(request: Request) -> PatrolReport:
    report = _reports(request).generate()
    if report is None:
        raise HTTPException(status_code=404, detail="no task")
    return report
