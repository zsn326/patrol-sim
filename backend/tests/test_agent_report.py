import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.config import Settings
from app.database import Database
from app.main import create_app
from app.models import (
    CreateTaskRequest,
    Point,
    ReportSections,
    SceneUpdate,
)
from app.services.agent import AgentService, RuleIntentParser
from app.services.llm import DeepSeekClient, InspectionIntent, LLMError
from app.services.scene import SceneService
from app.services.simulation import SimulationService


class FakeAgentLLM:
    def parse_inspection(self, prompt):
        return InspectionIntent(
            x=100,
            y=200,
            alarm_on_anomaly=True,
            explanation="模型解析完成。",
        )


class FailingAgentLLM:
    def parse_inspection(self, prompt):
        raise LLMError("timeout")


class FakeReportLLM:
    def generate_report(self, facts):
        return ReportSections(
            summary=f"巡检耗时 {facts.duration_seconds} 秒。",
            coverage=f"覆盖 {facts.total_waypoints} 个点位。",
            anomaly_summary=f"共发现 {facts.anomaly_count} 条异常。",
            risk_level="medium",
            recommendations=["安排复核。"],
        )


class AgentAndReportTests(unittest.TestCase):
    def test_deepseek_client_parses_function_call_arguments(self):
        calls = []

        class FakeCompletions:
            def create(self, **kwargs):
                calls.append(kwargs)
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                tool_calls=[
                                    SimpleNamespace(
                                        function=SimpleNamespace(
                                            arguments=(
                                                '{"x":450,"y":50,'
                                                '"alarm_on_anomaly":true,'
                                                '"explanation":"右上区域"}'
                                            )
                                        )
                                    )
                                ]
                            )
                        )
                    ]
                )

        settings = Settings(
            deepseek_api_key="test-key",
            deepseek_model="deepseek-flash",
        )
        client = DeepSeekClient(settings)
        client._client = SimpleNamespace(
            chat=SimpleNamespace(completions=FakeCompletions())
        )

        intent = client.parse_inspection("检查右上角")

        self.assertEqual((intent.x, intent.y), (450, 50))
        self.assertEqual(calls[0]["tool_choice"]["function"]["name"], "create_inspection_plan")
        self.assertEqual(calls[0]["model"], "deepseek-flash")

    def test_rule_parser_supports_corners_and_directions(self):
        parser = RuleIntentParser()

        upper_right = parser.parse("去检查右上角，有异常就报警")
        left = parser.parse("向左检查")
        explicit = parser.parse("前往 (120, 240)")

        self.assertEqual((upper_right.x, upper_right.y), (450, 50))
        self.assertTrue(upper_right.alarm_on_anomaly)
        self.assertEqual((left.x, left.y), (50, 250))
        self.assertEqual((explicit.x, explicit.y), (120, 240))

    def test_agent_uses_function_call_result(self):
        agent = AgentService(
            SimulationService(),
            SceneService(),
            FakeAgentLLM(),
        )

        response = agent.parse_and_plan("检查某个区域")

        self.assertEqual(response.source, "deepseek")
        self.assertEqual(response.target, Point(x=100, y=200))
        self.assertTrue(response.path.reachable)

    def test_agent_falls_back_to_rules_when_llm_fails(self):
        agent = AgentService(
            SimulationService(),
            SceneService(),
            FailingAgentLLM(),
        )

        response = agent.parse_and_plan("去检查右下角")

        self.assertEqual(response.source, "rule")
        self.assertEqual(response.target, Point(x=450, y=450))
        self.assertIn("规则降级", response.explanation)

    def test_agent_api_works_without_api_key(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(
                database_path=Path(directory) / "agent-api.db",
                deepseek_api_key=None,
            )
            app = create_app(settings=settings)
            client = TestClient(app)

            response = client.post(
                "/api/v2/agent/parse",
                json={"prompt": "去检查右上角，有异常就报警"},
            )
            client.close()

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["source"], "rule")
        self.assertEqual(payload["target"], {"x": 450, "y": 50})
        self.assertTrue(payload["alarm_on_anomaly"])
        self.assertTrue(payload["path"]["reachable"])

    def test_report_api_collects_visited_points_and_anomalies(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(
                database_path=Path(directory) / "report-api.db",
                deepseek_api_key=None,
            )
            app = create_app(settings=settings)
            client = TestClient(app)
            scene = client.get("/api/v2/scene").json()
            client.put(
                "/api/v2/scene",
                json={"blocked_cells": [], "expected_version": scene["version"]},
            )
            client.post("/api/move", json={"dx": -240, "dy": -240})
            created = client.post(
                "/api/v2/tasks",
                json={"waypoints": [{"x": 90, "y": 10}]},
            )
            self.assertEqual(created.status_code, 200)

            task = created.json()
            for _ in range(20):
                if task["status"] == "inspecting":
                    break
                task = client.post("/api/v2/tasks/current/advance").json()
            self.assertEqual(task["status"], "inspecting")

            anomaly = client.post(
                "/api/v2/tasks/current/anomalies",
                json={"description": "设备温度异常"},
            )
            self.assertEqual(anomaly.status_code, 200)
            self.assertEqual(anomaly.json()["anomaly_count"], 1)
            client.post("/api/v2/tasks/current/finish")

            report_response = client.post("/api/v2/tasks/current/report")
            client.close()

        self.assertEqual(report_response.status_code, 200)
        report = report_response.json()
        self.assertEqual(report["provider"], "template")
        self.assertEqual(report["facts"]["anomaly_count"], 1)
        self.assertEqual(
            report["facts"]["visited_waypoints"],
            [{"x": 90, "y": 10}],
        )
        self.assertIn("设备温度异常", report["sections"]["anomaly_summary"])

    def test_report_service_accepts_structured_llm_output(self):
        from app.repositories.report_repository import ReportRepository
        from app.repositories.task_repository import TaskRepository
        from app.services.report import ReportService
        from app.services.task_engine import TaskEngine

        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "llm-report.db")
            database.initialize()
            simulation = SimulationService(
                initial_robot={
                    "x": 10,
                    "y": 10,
                    "heading": 0,
                    "direction": "east",
                    "status": "idle",
                }
            )
            scene = SceneService()
            scene.replace_scene(
                SceneUpdate(
                    blocked_cells=[],
                    expected_version=scene.get_scene().version,
                )
            )
            engine = TaskEngine(
                simulation,
                scene,
                TaskRepository(database),
            )
            engine.start(
                CreateTaskRequest(waypoints=[Point(x=90, y=10)])
            )
            service = ReportService(
                engine,
                FakeReportLLM(),
                ReportRepository(database),
            )

            report = service.generate()

        self.assertEqual(report.provider, "deepseek")
        self.assertEqual(report.sections.risk_level, "medium")


if __name__ == "__main__":
    unittest.main()
