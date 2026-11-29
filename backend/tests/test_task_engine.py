import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models import CreateTaskRequest, Point, SceneUpdate
from app.services.scene import SceneService
from app.services.simulation import SimulationService
from app.services.task_engine import TaskConflict, TaskEngine


class TaskEngineTests(unittest.TestCase):
    def setUp(self):
        self.scene = SceneService()
        self.scene.replace_scene(
            SceneUpdate(
                blocked_cells=[],
                expected_version=self.scene.get_scene().version,
            )
        )
        self.simulation = SimulationService(
            initial_robot={
                "x": 10,
                "y": 10,
                "heading": 0,
                "direction": "east",
                "status": "idle",
            }
        )
        self.engine = TaskEngine(self.simulation, self.scene)

    def test_task_moves_inspects_and_completes(self):
        task = self.engine.start(
            CreateTaskRequest(
                waypoints=[Point(x=90, y=10), Point(x=170, y=10)]
            )
        )

        self.assertEqual(task.status, "moving")
        self.assertEqual(task.progress_percent, 0)
        self.assertTrue(any(step.status == "inspecting" for step in self._run_task()))

        completed = self.engine.current()
        self.assertEqual(completed.status, "completed")
        self.assertEqual(completed.completed_waypoints, 2)
        self.assertEqual(completed.progress_percent, 100)
        self.assertEqual(completed.robot.status, "idle")

    def test_advance_moves_robot_one_grid_center_at_a_time(self):
        task = self.engine.start(
            CreateTaskRequest(waypoints=[Point(x=90, y=10)])
        )
        first_x = task.path[0].x
        next_snapshot = self.engine.advance()

        self.assertEqual(first_x, 10)
        self.assertEqual(next_snapshot.robot.x, 30)
        self.assertLessEqual(
            abs(next_snapshot.robot.x - first_x),
            20,
        )

    def test_scene_change_replans_around_new_obstacle(self):
        task = self.engine.start(
            CreateTaskRequest(waypoints=[Point(x=290, y=10)])
        )
        self.engine.advance()
        self.engine.advance()
        obstacle = [7, 32, 57, 82]
        updated_scene = self.scene.replace_scene(
            SceneUpdate(
                blocked_cells=obstacle,
                expected_version=self.scene.get_scene().version,
            )
        )

        replanned = self.engine.handle_scene_change(updated_scene)

        self.assertEqual(replanned.task_id, task.task_id)
        self.assertTrue(replanned.replanned)
        self.assertEqual(replanned.status, "moving")
        self.assertEqual(replanned.route_revision, 2)
        self.assertTrue(any(point.y > 10 for point in replanned.path))

    def test_scene_change_blocks_task_when_no_route_exists(self):
        self.engine.start(CreateTaskRequest(waypoints=[Point(x=290, y=10)]))
        self.engine.advance()
        wall = [row * 25 + 12 for row in range(25)]
        updated_scene = self.scene.replace_scene(
            SceneUpdate(
                blocked_cells=wall,
                expected_version=self.scene.get_scene().version,
            )
        )

        blocked = self.engine.handle_scene_change(updated_scene)

        self.assertEqual(blocked.status, "blocked")
        self.assertEqual(blocked.reason, "no_path")
        self.assertTrue(blocked.replanned)
        self.assertEqual(blocked.robot.status, "idle")

    def test_active_task_conflict_and_cancel(self):
        self.engine.start(CreateTaskRequest(waypoints=[Point(x=90, y=10)]))

        with self.assertRaises(TaskConflict):
            self.engine.start(CreateTaskRequest(waypoints=[Point(x=50, y=50)]))

        cancelled = self.engine.cancel()
        self.assertEqual(cancelled.status, "cancelled")
        self.assertEqual(cancelled.robot.status, "idle")

    def _run_task(self):
        snapshots = []
        for _ in range(100):
            snapshot = self.engine.advance()
            snapshots.append(snapshot)
            if snapshot.status in {"completed", "blocked", "cancelled", "failed"}:
                break
        return snapshots


if __name__ == "__main__":
    unittest.main()
