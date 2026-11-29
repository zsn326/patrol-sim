import re

from app.models import (
    AgentPlanResponse,
    Point,
)
from app.services.llm import DeepSeekClient, InspectionIntent, LLMError
from app.services.navigation import AStarPathfinder
from app.services.scene import CELL_SIZE, GRID_HEIGHT, GRID_WIDTH, SceneService
from app.services.simulation import SimulationService


class AgentParseError(Exception):
    pass


RULE_TARGETS = (
    (
        re.compile(r"右上|东北|上方右侧|右侧上方"),
        Point(x=450, y=50),
    ),
    (
        re.compile(r"右下|东南|下方右侧|右侧下方"),
        Point(x=450, y=450),
    ),
    (
        re.compile(r"左上|西北|上方左侧|左侧上方"),
        Point(x=50, y=50),
    ),
    (
        re.compile(r"左下|西南|下方左侧|左侧下方"),
        Point(x=50, y=450),
    ),
    (
        re.compile(r"上方|上部|北侧|北边|向上|向上方"),
        Point(x=250, y=50),
    ),
    (
        re.compile(r"下方|下部|南侧|南边|向下|向下方"),
        Point(x=250, y=450),
    ),
    (
        re.compile(r"左侧|左边|左方|西侧|西边|向左"),
        Point(x=50, y=250),
    ),
    (
        re.compile(r"右侧|右边|右方|东侧|东边|向右"),
        Point(x=450, y=250),
    ),
)


class RuleIntentParser:
    def parse(self, prompt: str) -> InspectionIntent:
        coordinate_match = re.search(
            r"[（(\[]?\s*(\d{1,3})\s*[,，]\s*(\d{1,3})\s*[)）\]]?",
            prompt,
        )
        if coordinate_match:
            x, y = (int(value) for value in coordinate_match.groups())
            if x <= 500 and y <= 500:
                return InspectionIntent(
                    x=x,
                    y=y,
                    alarm_on_anomaly=bool(re.search(r"异常|报警|告警", prompt)),
                    explanation="使用用户提供的坐标。",
                )

        for pattern, point in RULE_TARGETS:
            if pattern.search(prompt):
                return InspectionIntent(
                    x=point.x,
                    y=point.y,
                    alarm_on_anomaly=bool(re.search(r"异常|报警|告警", prompt)),
                    explanation=f"规则匹配到地图方位 {pattern.pattern}。",
                )

        raise AgentParseError("无法从指令中识别巡检方向或坐标")


class AgentService:
    def __init__(
        self,
        simulation: SimulationService,
        scene: SceneService,
        llm_client: DeepSeekClient,
    ) -> None:
        self.simulation = simulation
        self.scene = scene
        self.llm_client = llm_client
        self.rule_parser = RuleIntentParser()
        self.navigator = AStarPathfinder(
            grid_width=GRID_WIDTH,
            grid_height=GRID_HEIGHT,
            cell_size=CELL_SIZE,
        )

    def parse_and_plan(self, prompt: str) -> AgentPlanResponse:
        source = "deepseek"
        try:
            intent = self.llm_client.parse_inspection(prompt)
        except LLMError:
            source = "rule"
            try:
                intent = self.rule_parser.parse(prompt)
            except AgentParseError:
                raise

        target = Point(x=intent.x, y=intent.y)
        robot = self.simulation.robot
        path = self.navigator.find_path(
            Point(x=robot.x, y=robot.y),
            target,
            self.scene.get_scene().blocked_cells,
            obstacle_radius=1,
        )
        path.scene_version = self.scene.get_scene().version
        explanation = intent.explanation
        if source == "rule":
            explanation = f"模型不可用，已规则降级。{explanation}"
        return AgentPlanResponse(
            source=source,
            target=target,
            waypoints=[target],
            alarm_on_anomaly=intent.alarm_on_anomaly,
            path=path,
            explanation=explanation,
        )
