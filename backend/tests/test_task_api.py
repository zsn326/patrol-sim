import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.database import Database
from app.main import create_app


class TaskApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = Database(Path(self.temporary_directory.name) / "task-api.db")
        self.app = create_app(database=database)
        self.client = TestClient(self.app)
        scene = self.client.get("/api/v2/scene").json()
        response = self.client.put(
            "/api/v2/scene",
            json={"blocked_cells": [], "expected_version": scene["version"]},
        )
        self.scene_version = response.json()["scene"]["version"]

    def tearDown(self):
        self.client.close()
        self.temporary_directory.cleanup()

    def test_task_api_starts_advances_and_cancels(self):
        created = self.client.post(
            "/api/v2/tasks",
            json={
                "waypoints": [
                    {"x": 290, "y": 250},
                    {"x": 450, "y": 250},
                ]
            },
        )
        self.assertEqual(created.status_code, 200)
        task = created.json()
        self.assertEqual(task["status"], "moving")
        self.assertEqual(task["completed_waypoints"], 0)
        self.assertEqual(task["total_waypoints"], 2)

        current = self.client.get("/api/v2/tasks/current")
        self.assertEqual(current.status_code, 200)
        self.assertEqual(current.json()["task"]["task_id"], task["task_id"])

        advanced = self.client.post("/api/v2/tasks/current/advance")
        self.assertEqual(advanced.status_code, 200)
        self.assertNotEqual(advanced.json()["robot"], task["robot"])

        inspected = advanced.json()
        for _ in range(20):
            if inspected["status"] == "inspecting":
                break
            inspected = self.client.post("/api/v2/tasks/current/advance").json()
        self.assertEqual(inspected["status"], "inspecting")
        self.assertEqual(inspected["completed_waypoints"], 1)
        self.assertEqual(inspected["progress_percent"], 50)
        self.assertEqual(inspected["robot"]["status"], "inspecting")

        cancelled = self.client.post("/api/v2/tasks/current/cancel")
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json()["status"], "cancelled")
        self.assertEqual(cancelled.json()["robot"]["status"], "idle")

    def test_unreachable_mission_returns_409(self):
        wall = [row * 25 + 12 for row in range(25)]
        self.client.put(
            "/api/v2/scene",
            json={
                "blocked_cells": wall,
                "expected_version": self.scene_version,
            },
        )

        response = self.client.post(
            "/api/v2/tasks",
            json={"waypoints": [{"x": 450, "y": 250}]},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["message"], "mission_unreachable")

    def test_scene_change_returns_immediate_task_replan(self):
        self.client.post(
            "/api/move",
            json={"dx": -240, "dy": -240},
        )
        task = self.client.post(
            "/api/v2/tasks",
            json={"waypoints": [{"x": 290, "y": 10}]},
        ).json()
        self.client.post("/api/v2/tasks/current/advance")
        self.client.post("/api/v2/tasks/current/advance")
        obstacle = [7, 32, 57, 82]

        response = self.client.put(
            "/api/v2/scene",
            json={
                "blocked_cells": obstacle,
                "expected_version": task["scene_version"],
            },
        )

        self.assertEqual(response.status_code, 200)
        task_update = response.json()["task_update"]
        self.assertEqual(task_update["task_id"], task["task_id"])
        self.assertTrue(task_update["replanned"])
        self.assertEqual(task_update["route_revision"], 2)
        self.assertTrue(any(point["y"] > 10 for point in task_update["path"]))


if __name__ == "__main__":
    unittest.main()
