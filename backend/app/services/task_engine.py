from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

from app.models import (
    CreateTaskRequest,
    Point,
    RobotState,
    SceneResponse,
    TaskSnapshot,
    ReportFacts,
)
from app.repositories.task_repository import TaskRepository
from app.services.navigation import (
    AStarPathfinder,
    inflate_cells,
    point_to_cell,
)
from app.services.scene import (
    CELL_SIZE,
    GRID_HEIGHT,
    GRID_WIDTH,
    SceneService,
)
from app.services.simulation import SimulationService


ACTIVE_STATUSES = {"moving", "inspecting"}


class MissionUnreachable(Exception):
    def __init__(self, reason: str, waypoint_index: int) -> None:
        super().__init__(reason)
        self.reason = reason
        self.waypoint_index = waypoint_index


class TaskConflict(Exception):
    pass


@dataclass
class _ActiveTask:
    task_id: str
    status: str
    waypoints: list[Point]
    remaining_path: list[Point]
    completed_waypoints: int
    route_revision: int
    scene_version: int
    started_at: datetime
    visited_waypoints: list[Point]
    anomalies: list[str]
    completed_at: datetime | None = None
    replanned: bool = False
    reason: str | None = None


class TaskEngine:
    """Deterministic state machine for the current single-robot mission."""

    def __init__(
        self,
        simulation: SimulationService,
        scene: SceneService,
        task_repository: TaskRepository | None = None,
    ) -> None:
        self.simulation = simulation
        self.scene = scene
        self.task_repository = task_repository
        self._lock = RLock()
        self._task: _ActiveTask | None = None
        self._navigator = AStarPathfinder(
            grid_width=GRID_WIDTH,
            grid_height=GRID_HEIGHT,
            cell_size=CELL_SIZE,
        )

    def current(self) -> TaskSnapshot | None:
        with self._lock:
            return self._snapshot() if self._task else None

    def start(self, command: CreateTaskRequest) -> TaskSnapshot:
        with self._lock:
            if self._task and self._task.status in ACTIVE_STATUSES:
                raise TaskConflict("an active task already exists")

            scene = self.scene.get_scene()
            start = self._robot_point()
            route = self._plan_mission(start, command.waypoints, scene)
            self._task = _ActiveTask(
                task_id=f"task-{uuid4().hex[:10]}",
                status="moving",
                waypoints=[waypoint.model_copy(deep=True) for waypoint in command.waypoints],
                remaining_path=route,
                completed_waypoints=0,
                route_revision=1,
                scene_version=scene.version,
                started_at=datetime.now(timezone.utc),
                visited_waypoints=[],
                anomalies=[],
            )
            self.simulation.set_status("moving")
            if self._has_reached_waypoint(self._task.waypoints[0]):
                self._mark_waypoint_arrival()
            if self.task_repository:
                self.task_repository.create(
                    task_id=self._task.task_id,
                    task_type="inspection",
                    status=self._task.status,
                    intent={
                        "waypoints": [
                            waypoint.model_dump()
                            for waypoint in self._task.waypoints
                        ]
                    },
                    route=[point.model_dump() for point in self._task.remaining_path],
                    scene_version=self._task.scene_version,
                )
            self._persist("task_started")
            return self._snapshot()

    def advance(self) -> TaskSnapshot | None:
        with self._lock:
            if self._task is None:
                return None

            task = self._task
            if task.status not in ACTIVE_STATUSES:
                return self._snapshot()

            if task.status == "inspecting":
                if task.completed_waypoints >= len(task.waypoints):
                    task.status = "completed"
                    task.completed_at = datetime.now(timezone.utc)
                    self.simulation.set_status("idle")
                else:
                    task.status = "moving"
                    self.simulation.set_status("moving")
                task.replanned = False
                self._persist("task_advanced")
                return self._snapshot()

            if len(task.remaining_path) <= 1:
                if self._has_reached_waypoint(task.waypoints[task.completed_waypoints]):
                    self._mark_waypoint_arrival()
                else:
                    self._block_task("no_path")
                return self._snapshot()

            next_point = task.remaining_path[1]
            self.simulation.move_to(next_point, "moving")
            task.remaining_path = task.remaining_path[1:]

            active_index = task.completed_waypoints
            if self._has_reached_waypoint(task.waypoints[active_index]):
                self._mark_waypoint_arrival()

            task.replanned = False
            self._persist("task_advanced")
            return self._snapshot()

    def handle_scene_change(self, scene: SceneResponse) -> TaskSnapshot | None:
        with self._lock:
            if self._task is None or self._task.status not in ACTIVE_STATUSES:
                return None

            task = self._task
            task.scene_version = scene.version
            if not self._remaining_path_is_blocked(scene.blocked_cells):
                task.replanned = False
                return self._snapshot()

            remaining_waypoints = task.waypoints[task.completed_waypoints :]
            if not remaining_waypoints:
                task.status = "completed"
                task.completed_at = datetime.now(timezone.utc)
                self.simulation.set_status("idle")
                task.replanned = False
                self._persist("task_completed")
                return self._snapshot()

            try:
                new_route = self._plan_mission(
                    self._robot_point(),
                    remaining_waypoints,
                    scene,
                )
            except MissionUnreachable as error:
                self._block_task(error.reason)
                task.replanned = True
                self._persist("task_blocked", {"reason": error.reason})
                return self._snapshot()

            if new_route != task.remaining_path:
                task.remaining_path = new_route
                task.route_revision += 1
                if task.status == "moving":
                    self.simulation.set_status("moving")
            task.replanned = True
            self._persist("task_replanned", {"route_revision": task.route_revision})
            return self._snapshot()

    def cancel(self) -> TaskSnapshot | None:
        with self._lock:
            if self._task is None:
                return None
            if self._task.status in ACTIVE_STATUSES:
                self._task.status = "cancelled"
                self._task.reason = "cancelled_by_user"
                self._task.replanned = False
                self._task.completed_at = datetime.now(timezone.utc)
                self.simulation.set_status("idle")
                self._persist("task_cancelled")
            return self._snapshot()

    def finish(self) -> TaskSnapshot | None:
        with self._lock:
            if self._task is None:
                return None
            if self._task.status in ACTIVE_STATUSES:
                self._task.status = "completed"
                self._task.reason = "ended_by_user"
                self._task.completed_at = datetime.now(timezone.utc)
                self._task.replanned = False
                self.simulation.set_status("idle")
                self._persist("task_finished")
            return self._snapshot()

    def record_anomaly(self, description: str) -> TaskSnapshot | None:
        with self._lock:
            if self._task is None:
                return None
            robot = self.simulation.robot
            record = f"({robot.x},{robot.y}) {description}"
            self._task.anomalies.append(record)
            self._persist(
                "anomaly_recorded",
                {"description": description, "x": robot.x, "y": robot.y},
            )
            return self._snapshot()

    def report_facts(self) -> ReportFacts | None:
        with self._lock:
            if self._task is None:
                return None
            task = self._task
            ended_at = task.completed_at or datetime.now(timezone.utc)
            duration = max(
                0,
                round((ended_at - task.started_at).total_seconds()),
            )
            return ReportFacts(
                task_id=task.task_id,
                status=task.status,
                duration_seconds=duration,
                visited_waypoints=[
                    point.model_copy(deep=True) for point in task.visited_waypoints
                ],
                total_waypoints=len(task.waypoints),
                anomaly_count=len(task.anomalies),
                anomalies=list(task.anomalies),
                route_revisions=task.route_revision,
            )

    def _plan_mission(
        self,
        start: Point,
        waypoints: list[Point],
        scene: SceneResponse,
    ) -> list[Point]:
        route = [start]
        cursor = start
        for index, waypoint in enumerate(waypoints):
            result = self._navigator.find_path(
                cursor,
                waypoint,
                scene.blocked_cells,
                obstacle_radius=1,
            )
            if not result.reachable:
                raise MissionUnreachable(result.reason or "no_path", index)
            if result.path:
                route.extend(result.path[1:])
                cursor = result.path[-1]
        return route

    def _remaining_path_is_blocked(self, blocked_cells: list[int]) -> bool:
        inflated = inflate_cells(
            blocked_cells,
            grid_width=GRID_WIDTH,
            grid_height=GRID_HEIGHT,
            radius=1,
        )
        return any(
            point_to_cell(point, CELL_SIZE, GRID_WIDTH) in inflated
            for point in self._task.remaining_path
        )

    def _has_reached_waypoint(self, waypoint: Point) -> bool:
        robot = self.simulation.robot
        return point_to_cell(
            Point(x=robot.x, y=robot.y), CELL_SIZE, GRID_WIDTH
        ) == point_to_cell(waypoint, CELL_SIZE, GRID_WIDTH)

    def _robot_point(self) -> Point:
        robot = self.simulation.robot
        return Point(x=robot.x, y=robot.y)

    def _block_task(self, reason: str) -> None:
        if self._task is None:
            return
        self._task.status = "blocked"
        self._task.reason = reason
        self._task.completed_at = datetime.now(timezone.utc)
        self.simulation.set_status("idle")

    def _mark_waypoint_arrival(self) -> None:
        if self._task is None:
            return
        self._task.completed_waypoints += 1
        self._task.status = "inspecting"
        self._task.visited_waypoints.append(
            self._task.waypoints[self._task.completed_waypoints - 1].model_copy(
                deep=True
            )
        )
        self.simulation.set_status("inspecting")

    def _persist(self, event_type: str, payload: dict | None = None) -> None:
        if self._task is None or self.task_repository is None:
            return
        self.task_repository.update(
            task_id=self._task.task_id,
            status=self._task.status,
            route=[point.model_dump() for point in self._task.remaining_path],
            scene_version=self._task.scene_version,
            event_type=event_type,
            event_payload=payload,
            completed=self._task.status
            in {"completed", "blocked", "cancelled", "failed"},
        )

    def _snapshot(self) -> TaskSnapshot:
        if self._task is None:
            raise RuntimeError("no task")
        task = self._task
        total = len(task.waypoints)
        active_index = (
            task.completed_waypoints
            if task.status in ACTIVE_STATUSES and task.completed_waypoints < total
            else None
        )
        robot: RobotState = self.simulation.robot.model_copy(deep=True)
        return TaskSnapshot(
            task_id=task.task_id,
            status=task.status,
            robot=robot,
            waypoints=[waypoint.model_copy(deep=True) for waypoint in task.waypoints],
            path=[point.model_copy(deep=True) for point in task.remaining_path],
            completed_waypoints=task.completed_waypoints,
            total_waypoints=total,
            active_waypoint_index=active_index,
            progress_percent=round(task.completed_waypoints / total * 100),
            route_revision=task.route_revision,
            scene_version=task.scene_version,
            anomaly_count=len(task.anomalies),
            started_at=task.started_at.isoformat(),
            replanned=task.replanned,
            reason=task.reason,
        )
