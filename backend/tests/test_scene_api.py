import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.database import Database
from app.main import create_app


class SceneApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = Database(Path(self.temporary_directory.name) / "scene-api.db")
        self.app = create_app(database=database)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.temporary_directory.cleanup()

    def test_get_scene_returns_25_by_25_contract(self):
        response = self.client.get("/api/v2/scene")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["grid_width"], 25)
        self.assertEqual(payload["grid_height"], 25)
        self.assertEqual(payload["cell_size"], 20)
        self.assertEqual(payload["version"], 1)
        self.assertGreater(len(payload["blocked_cells"]), 0)

    def test_update_scene_normalizes_cells_and_increments_version(self):
        response = self.client.put(
            "/api/v2/scene",
            json={
                "name": "测试厂区",
                "blocked_cells": [5, 5, 6],
                "expected_version": 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["scene"]
        self.assertEqual(payload["name"], "测试厂区")
        self.assertEqual(payload["blocked_cells"], [5, 6])
        self.assertEqual(payload["version"], 2)

    def test_stale_scene_update_returns_conflict(self):
        self.client.put(
            "/api/v2/scene",
            json={"blocked_cells": [], "expected_version": 1},
        )

        response = self.client.put(
            "/api/v2/scene",
            json={"blocked_cells": [1], "expected_version": 1},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["current_version"], 2)

    def test_invalid_cell_index_returns_422(self):
        response = self.client.put(
            "/api/v2/scene",
            json={"blocked_cells": [625], "expected_version": 1},
        )

        self.assertEqual(response.status_code, 422)

    def test_navigation_endpoint_returns_path_and_scene_version(self):
        self.client.put(
            "/api/v2/scene",
            json={"blocked_cells": [], "expected_version": 1},
        )

        response = self.client.post(
            "/api/v2/navigation/path",
            json={
                "start": {"x": 250, "y": 250},
                "goal": {"x": 450, "y": 50},
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["reachable"])
        self.assertGreater(len(payload["path"]), 1)
        self.assertEqual(payload["waypoints"], [{"x": 450, "y": 50}])
        self.assertEqual(payload["scene_version"], 2)

    def test_navigation_endpoint_reports_unreachable_goal(self):
        barrier = [row * 25 + 2 for row in range(25)]
        self.client.put(
            "/api/v2/scene",
            json={"blocked_cells": barrier, "expected_version": 1},
        )

        response = self.client.post(
            "/api/v2/navigation/path",
            json={
                "start": {"x": 10, "y": 10},
                "goal": {"x": 90, "y": 90},
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["reachable"])
        self.assertEqual(payload["reason"], "no_path")

    def test_saved_scene_survives_app_restart(self):
        self.client.put(
            "/api/v2/scene",
            json={"name": "持久化厂区", "blocked_cells": [7, 8], "expected_version": 1},
        )
        restarted_app = create_app(database=self.app.state.database)
        restarted_client = TestClient(restarted_app)

        response = restarted_client.get("/api/v2/scene")
        restarted_client.close()

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["name"], "持久化厂区")
        self.assertEqual(payload["blocked_cells"], [7, 8])
        self.assertEqual(payload["version"], 2)


if __name__ == "__main__":
    unittest.main()
