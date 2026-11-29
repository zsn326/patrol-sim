from threading import RLock

from fastapi import HTTPException

from app.models import SceneResponse, SceneUpdate
from app.repositories.scene_repository import SceneRepository
from app.services.simulation import DEFAULT_OBSTACLES


GRID_WIDTH = 25
GRID_HEIGHT = 25
CELL_SIZE = 20
SCENE_WIDTH = 500
SCENE_HEIGHT = 500


def _rectangle_cells(
    obstacle: dict,
    cell_size: int = CELL_SIZE,
    grid_width: int = GRID_WIDTH,
    grid_height: int = GRID_HEIGHT,
) -> set[int]:
    start_column = max(0, obstacle["x"] // cell_size)
    end_column = min(
        grid_width - 1,
        max(start_column, (obstacle["x"] + obstacle["w"] - 1) // cell_size),
    )
    start_row = max(0, obstacle["y"] // cell_size)
    end_row = min(
        grid_height - 1,
        max(start_row, (obstacle["y"] + obstacle["h"] - 1) // cell_size),
    )
    return {
        row * grid_width + column
        for row in range(start_row, end_row + 1)
        for column in range(start_column, end_column + 1)
    }


class SceneService:
    """Thread-safe in-memory scene state with optimistic versioning."""

    def __init__(
        self,
        repository: SceneRepository | None = None,
        name: str = "默认厂区",
    ) -> None:
        self._lock = RLock()
        self._repository = repository
        initial_cells: set[int] = set()
        for obstacle in DEFAULT_OBSTACLES:
            initial_cells.update(_rectangle_cells(obstacle))
        self._scene_id = "default-site"
        self._name = name
        self._blocked_cells = initial_cells
        self._version = 1
        if self._repository:
            stored = self._repository.load(self._scene_id)
            if stored:
                self._name = stored["name"]
                self._blocked_cells = set(stored["blocked_cells"])
                self._version = stored["version"]
            else:
                self._repository.save(self._snapshot())

    def get_scene(self) -> SceneResponse:
        with self._lock:
            return self._snapshot()

    def replace_scene(self, update: SceneUpdate) -> SceneResponse:
        maximum_cell = GRID_WIDTH * GRID_HEIGHT
        normalized = sorted(set(update.blocked_cells))
        if normalized and (normalized[0] < 0 or normalized[-1] >= maximum_cell):
            raise HTTPException(
                status_code=422,
                detail=f"blocked_cells must be between 0 and {maximum_cell - 1}",
            )

        with self._lock:
            if (
                update.expected_version is not None
                and update.expected_version != self._version
            ):
                raise HTTPException(
                    status_code=409,
                    detail={
                        "message": "scene_version_conflict",
                        "current_version": self._version,
                    },
                )
            self._blocked_cells = set(normalized)
            if update.name is not None:
                self._name = update.name
            self._version += 1
            snapshot = self._snapshot()
            if self._repository:
                self._repository.save(snapshot)
            return snapshot

    def _snapshot(self) -> SceneResponse:
        return SceneResponse(
            scene_id=self._scene_id,
            name=self._name,
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            cell_size=CELL_SIZE,
            grid_width=GRID_WIDTH,
            grid_height=GRID_HEIGHT,
            blocked_cells=sorted(self._blocked_cells),
            version=self._version,
        )
