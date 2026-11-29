import json
from datetime import datetime, timezone

from app.models import (
    PatrolReport,
    ReportFacts,
    ReportSections,
)
from app.repositories.report_repository import ReportRepository
from app.services.llm import DeepSeekClient, LLMError
from app.services.task_engine import TaskEngine


class ReportService:
    def __init__(
        self,
        task_engine: TaskEngine,
        llm_client: DeepSeekClient,
        report_repository: ReportRepository,
    ) -> None:
        self.task_engine = task_engine
        self.llm_client = llm_client
        self.report_repository = report_repository

    def generate(self) -> PatrolReport | None:
        facts = self.task_engine.report_facts()
        if facts is None:
            return None

        provider = "deepseek"
        try:
            sections = self.llm_client.generate_report(facts)
        except LLMError:
            provider = "template"
            sections = self._template_report(facts)

        report = PatrolReport(
            task_id=facts.task_id,
            provider=provider,
            generated_at=datetime.now(timezone.utc).isoformat(),
            facts=facts,
            sections=sections,
        )
        self.report_repository.save(
            task_id=report.task_id,
            narrative=json.dumps(
                report.sections.model_dump(),
                ensure_ascii=False,
            ),
            facts=report.facts.model_dump(),
            provider=report.provider,
        )
        return report

    def _template_report(self, facts: ReportFacts) -> ReportSections:
        visited_count = len(facts.visited_waypoints)
        if facts.anomaly_count == 0:
            anomaly_summary = "本次巡检未记录异常。"
            risk_level = "low"
            recommendations = ["保持当前巡检频次，并持续关注设备状态。"]
        elif facts.anomaly_count == 1:
            anomaly_summary = f"本次巡检记录到 1 条异常：{facts.anomalies[0]}。"
            risk_level = "medium"
            recommendations = ["复核异常位置并安排维护人员现场确认。"]
        else:
            anomaly_summary = (
                f"本次巡检记录到 {facts.anomaly_count} 条异常："
                + "；".join(facts.anomalies)
                + "。"
            )
            risk_level = "high"
            recommendations = [
                "优先处理高风险异常点。",
                "安排加密巡检并复核设备运行状态。",
            ]

        return ReportSections(
            summary=(
                f"任务 {facts.task_id} 当前状态为 {facts.status}，"
                f"耗时约 {facts.duration_seconds} 秒。"
            ),
            coverage=(
                f"共设置 {facts.total_waypoints} 个巡检点，"
                f"实际到达 {visited_count} 个。"
            ),
            anomaly_summary=anomaly_summary,
            risk_level=risk_level,
            recommendations=recommendations,
        )
