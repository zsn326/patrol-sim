import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models import MoveCommand
from app.services.simulation import SimulationService


class PatrolSimApiTests(unittest.TestCase):
    def setUp(self):
        self.simulation = SimulationService()

    def test_status_contains_map_and_robot_state(self):
        payload = self.simulation.get_status()

        self.assertEqual(payload.map.width, 500)
        self.assertEqual(payload.map.height, 500)
        self.assertEqual(
            payload.robot.model_dump(),
            {
                "x": 250,
                "y": 250,
                "heading": 0,
                "direction": "east",
                "status": "idle",
            },
        )
        self.assertGreaterEqual(len(payload.obstacles), 1)

    def test_move_updates_position_and_heading(self):
        payload = self.simulation.move(MoveCommand(dx=20, dy=-20))

        self.assertEqual(payload.robot.x, 270)
        self.assertEqual(payload.robot.y, 230)
        self.assertEqual(payload.robot.heading, 0)
        self.assertEqual(payload.robot.direction, "east")
        self.assertEqual(payload.robot.status, "moving")

    def test_robot_cannot_leave_map(self):
        self.simulation.move(MoveCommand(dx=10_000, dy=10_000))
        lowered = self.simulation.move(MoveCommand(dx=-20_000, dy=-20_000))

        self.assertEqual(lowered.robot.x, 0)
        self.assertEqual(lowered.robot.y, 0)
        self.assertEqual(lowered.robot.direction, "west")

    def test_vertical_movement_reports_direction(self):
        up = self.simulation.move(MoveCommand(dx=0, dy=-20))
        self.assertEqual(up.robot.heading, 270)
        self.assertEqual(up.robot.direction, "north")

        down = self.simulation.move(MoveCommand(dx=0, dy=20))
        self.assertEqual(down.robot.heading, 90)
        self.assertEqual(down.robot.direction, "south")

    def test_map_endpoint_returns_obstacles(self):
        payload = self.simulation.get_map()

        self.assertEqual(payload.width, 500)
        self.assertEqual(payload.height, 500)
        self.assertEqual(len(payload.obstacles), 2)


if __name__ == "__main__":
    unittest.main()
