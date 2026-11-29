from collections.abc import Iterable
from heapq import heappop, heappush

from app.models import PathResponse, Point


def point_to_cell(point: Point, cell_size: int, grid_width: int) -> int:
    column = min(point.x // cell_size, grid_width - 1)
    row = min(point.y // cell_size, grid_width - 1)
    return row * grid_width + column


def cell_center(cell: int, cell_size: int, grid_width: int) -> Point:
    row, column = divmod(cell, grid_width)
    return Point(
        x=column * cell_size + cell_size // 2,
        y=row * cell_size + cell_size // 2,
    )


def inflate_cells(
    blocked_cells: Iterable[int],
    grid_width: int,
    grid_height: int,
    radius: int,
) -> set[int]:
    inflated: set[int] = set()
    for cell in blocked_cells:
        row, column = divmod(cell, grid_width)
        for next_row in range(max(0, row - radius), min(grid_height, row + radius + 1)):
            for next_column in range(
                max(0, column - radius),
                min(grid_width, column + radius + 1),
            ):
                inflated.add(next_row * grid_width + next_column)
    return inflated


class AStarPathfinder:
    """Four-direction A* pathfinder over a fixed occupancy grid."""

    def __init__(self, grid_width: int, grid_height: int, cell_size: int) -> None:
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.cell_size = cell_size

    def find_path(
        self,
        start: Point,
        goal: Point,
        blocked_cells: Iterable[int],
        obstacle_radius: int = 1,
    ) -> PathResponse:
        blocked = inflate_cells(
            blocked_cells,
            grid_width=self.grid_width,
            grid_height=self.grid_height,
            radius=obstacle_radius,
        )
        start_cell = point_to_cell(start, self.cell_size, self.grid_width)
        goal_cell = point_to_cell(goal, self.cell_size, self.grid_width)

        if start_cell in blocked:
            return self._unreachable(
                "start_blocked", start, goal, obstacle_radius
            )
        if goal_cell in blocked:
            return self._unreachable(
                "goal_blocked", start, goal, obstacle_radius
            )

        frontier: list[tuple[int, int]] = [(0, start_cell)]
        came_from: dict[int, int] = {}
        costs = {start_cell: 0}

        while frontier:
            _, current = heappop(frontier)
            if current == goal_cell:
                grid_path = self._reconstruct(came_from, start_cell, goal_cell)
                path = [
                    cell_center(cell, self.cell_size, self.grid_width)
                    for cell in grid_path
                ]
                distance = max(0, len(path) - 1) * self.cell_size
                return PathResponse(
                    reachable=True,
                    start=start,
                    goal=goal,
                    grid_path=grid_path,
                    path=path,
                    waypoints=[goal],
                    distance=distance,
                    clearance_cells=obstacle_radius,
                    scene_version=0,
                )

            current_row, current_column = divmod(current, self.grid_width)
            for neighbor in self._neighbors(current, current_row, current_column):
                if neighbor in blocked:
                    continue
                next_cost = costs[current] + 1
                if next_cost >= costs.get(neighbor, 10**9):
                    continue
                costs[neighbor] = next_cost
                came_from[neighbor] = current
                priority = next_cost + self._heuristic(neighbor, goal_cell)
                heappush(frontier, (priority, neighbor))

        return self._unreachable("no_path", start, goal, obstacle_radius)

    def _neighbors(self, cell: int, row: int, column: int) -> Iterable[int]:
        if row > 0:
            yield cell - self.grid_width
        if row + 1 < self.grid_height:
            yield cell + self.grid_width
        if column > 0:
            yield cell - 1
        if column + 1 < self.grid_width:
            yield cell + 1

    def _heuristic(self, cell: int, goal: int) -> int:
        row, column = divmod(cell, self.grid_width)
        goal_row, goal_column = divmod(goal, self.grid_width)
        return abs(row - goal_row) + abs(column - goal_column)

    def _reconstruct(
        self,
        came_from: dict[int, int],
        start: int,
        goal: int,
    ) -> list[int]:
        path = [goal]
        while path[-1] != start:
            path.append(came_from[path[-1]])
        path.reverse()
        return path

    def _unreachable(
        self,
        reason: str,
        start: Point,
        goal: Point,
        clearance_cells: int,
    ) -> PathResponse:
        return PathResponse(
            reachable=False,
            reason=reason,
            start=start,
            goal=goal,
            grid_path=[],
            path=[],
            waypoints=[goal],
            distance=0,
            clearance_cells=clearance_cells,
            scene_version=0,
        )
