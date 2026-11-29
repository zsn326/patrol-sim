import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models import Point
from app.services.navigation import AStarPathfinder, cell_center, point_to_cell


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.navigator = AStarPathfinder(
            grid_width=5,
            grid_height=5,
            cell_size=20,
        )

    def test_open_grid_produces_shortest_path(self):
        start = Point(x=10, y=10)
        goal = Point(x=90, y=10)

        result = self.navigator.find_path(start, goal, blocked_cells=[])

        self.assertTrue(result.reachable)
        self.assertEqual(result.grid_path, [0, 1, 2, 3, 4])
        self.assertEqual(result.distance, 80)
        self.assertEqual(result.clearance_cells, 1)
        self.assertEqual(result.path[0].x, 10)
        self.assertEqual(result.path[-1].x, 90)

    def test_full_barrier_makes_goal_unreachable(self):
        barrier = [2, 7, 12, 17, 22]

        result = self.navigator.find_path(
            Point(x=10, y=10),
            Point(x=90, y=90),
            blocked_cells=barrier,
            obstacle_radius=0,
        )

        self.assertFalse(result.reachable)
        self.assertEqual(result.reason, "no_path")
        self.assertEqual(result.path, [])

    def test_path_detours_through_open_cell(self):
        barrier_with_gap = [2, 7, 12, 17]

        result = self.navigator.find_path(
            Point(x=10, y=10),
            Point(x=90, y=90),
            blocked_cells=barrier_with_gap,
            obstacle_radius=0,
        )

        self.assertTrue(result.reachable)
        self.assertIn(22, result.grid_path)
        self.assertNotIn(2, result.grid_path)

    def test_inflated_obstacle_blocks_start(self):
        blocked = [6]

        result = self.navigator.find_path(
            Point(x=10, y=10),
            Point(x=90, y=90),
            blocked_cells=blocked,
            obstacle_radius=1,
        )

        self.assertFalse(result.reachable)
        self.assertEqual(result.reason, "start_blocked")
        self.assertEqual(result.clearance_cells, 1)

    def test_cell_and_point_conversion_round_trip(self):
        point = Point(x=110, y=70)
        cell = point_to_cell(point, cell_size=20, grid_width=5)

        self.assertEqual(cell, 19)
        self.assertEqual(cell_center(cell, cell_size=20, grid_width=5), Point(x=90, y=70))


if __name__ == "__main__":
    unittest.main()
