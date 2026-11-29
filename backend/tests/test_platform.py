import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.database import Database
from app.main import create_app
from app.repositories.report_repository import ReportRepository
from app.repositories.task_repository import TaskRepository


class PlatformFoundationTests(unittest.TestCase):
    def test_app_exposes_v1_compatibility_routes_and_health(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "test.db")
            app = create_app(database=database)
            paths = set(app.openapi()["paths"])

        self.assertTrue(
            {
                "/",
                "/health",
                "/api/map",
                "/api/status",
                "/api/move",
                "/api/v2/scene",
                "/api/v2/navigation/path",
                "/api/v2/tasks",
                "/api/v2/tasks/current",
                "/api/v2/tasks/current/advance",
                "/api/v2/tasks/current/cancel",
                "/api/v2/tasks/current/anomalies",
                "/api/v2/tasks/current/finish",
                "/api/v2/tasks/current/report",
                "/api/v2/agent/parse",
            }
            <= paths
        )
        self.assertEqual(app.state.settings.app_version, "2.0.0-phase3")

    def test_settings_can_use_an_explicit_database_path(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.db"
            settings = Settings(database_path=path)

            self.assertEqual(settings.database_path, path)
            self.assertEqual(settings.app_version, "2.0.0-phase3")

    def test_database_initializes_v2_tables(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "platform.db")
            database.initialize()

            self.assertTrue(database.ping())
            self.assertTrue(
                {"tasks", "task_events", "telemetry_samples", "reports"}
                <= database.table_names()
            )
            self.assertIn("scenes", database.table_names())

    def test_repositories_persist_tasks_and_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "repository.db")
            database.initialize()
            tasks = TaskRepository(database)
            reports = ReportRepository(database)

            tasks.create(
                "task-001",
                "inspection",
                intent={"region": "top_right"},
                route=[{"x": 100, "y": 100}],
                scene_version=3,
            )
            reports.save(
                "task-001",
                "巡检完成。",
                {"duration_seconds": 86, "anomaly_count": 0},
            )

            self.assertEqual(tasks.count(), 1)
            saved = reports.get("task-001")
            self.assertIsNotNone(saved)
            self.assertEqual(saved["facts"]["duration_seconds"], 86)


if __name__ == "__main__":
    unittest.main()
