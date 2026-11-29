from copy import deepcopy

from app.models import (
    Direction,
    MapDimensions,
    MapResponse,
    MoveCommand,
    MoveResponse,
    Obstacle,
    RobotState,
    RobotStatus,
    StatusResponse,
    Point,
)


MAP_WIDTH = 500
MAP_HEIGHT = 500
INITIAL_ROBOT_STATE = {
    "x": 250,
    "y": 250,
    "heading": 0,
    "direction": "east",
    "status": "idle",
}
DEFAULT_OBSTACLES = (
    {"x": 100, "y": 100, "w": 50, "h": 50},
    {"x": 400, "y": 300, "w": 80, "h": 80},
)


class SimulationService:
    """Owns mutable single-robot simulation state."""

    def __init__(
        self,
        initial_robot: dict | None = None,
        obstacles: list[dict] | tuple[dict, ...] | None = None,
    ) -> None:
        self._initial_robot = deepcopy(initial_robot or INITIAL_ROBOT_STATE)
        self._default_obstacles = deepcopy(list(obstacles or DEFAULT_OBSTACLES))
        self.robot = RobotState.model_validate(self._initial_robot)
        self.obstacles = [
            Obstacle.model_validate(obstacle) for obstacle in self._default_obstacles
        ]
        self.map = MapDimensions(width=MAP_WIDTH, height=MAP_HEIGHT)

    def reset(self) -> None:
        self.robot = RobotState.model_validate(self._initial_robot)
        self.obstacles = [
            Obstacle.model_validate(obstacle) for obstacle in self._default_obstacles
        ]

    def get_map(self) -> MapResponse:
        return MapResponse(
            **self.map.model_dump(),
            obstacles=[obstacle.model_copy(deep=True) for obstacle in self.obstacles],
        )

    def get_status(self) -> StatusResponse:
        return StatusResponse(
            robot=self.robot.model_copy(deep=True),
            obstacles=[obstacle.model_copy(deep=True) for obstacle in self.obstacles],
            map=self.map.model_copy(deep=True),
        )

    def move(self, command: MoveCommand) -> MoveResponse:
        self.robot.x = max(0, min(self.map.width, self.robot.x + command.dx))
        self.robot.y = max(0, min(self.map.height, self.robot.y + command.dy))
        heading, direction = self._heading_for(command.dx, command.dy)
        self.robot.heading = heading
        self.robot.direction = direction
        self.robot.status = "moving" if command.dx or command.dy else "idle"
        return MoveResponse(message="success", robot=self.robot.model_copy(deep=True))

    def move_to(self, point: Point, status: RobotStatus = "moving") -> RobotState:
        dx = point.x - self.robot.x
        dy = point.y - self.robot.y
        heading, direction = self._heading_for(dx, dy)
        self.robot.x = point.x
        self.robot.y = point.y
        self.robot.heading = heading
        self.robot.direction = direction
        self.robot.status = status
        return self.robot.model_copy(deep=True)

    def set_status(self, status: RobotStatus) -> RobotState:
        self.robot.status = status
        return self.robot.model_copy(deep=True)

    def _heading_for(self, dx: int, dy: int) -> tuple[int, Direction]:
        if dx > 0:
            return 0, "east"
        if dx < 0:
            return 180, "west"
        if dy < 0:
            return 270, "north"
        if dy > 0:
            return 90, "south"
        return self.robot.heading, self.robot.direction
