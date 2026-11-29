import json

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

from app.config import Settings
from app.models import ReportFacts, ReportSections


class LLMError(Exception):
    pass


class InspectionIntent(BaseModel):
    x: int = Field(ge=0, le=500)
    y: int = Field(ge=0, le=500)
    alarm_on_anomaly: bool = False
    explanation: str = ""


MISSION_TOOL = {
    "type": "function",
    "function": {
        "name": "create_inspection_plan",
        "description": "将一个巡检自然语言请求转换为地图上的巡检坐标。",
        "parameters": {
            "type": "object",
            "properties": {
                "x": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 500,
                    "description": "巡检目标在地图上的 x 坐标",
                },
                "y": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 500,
                    "description": "巡检目标在地图上的 y 坐标，原点在左上角",
                },
                "alarm_on_anomaly": {
                    "type": "boolean",
                    "description": "用户要求发现异常时报警时为 true",
                },
                "explanation": {
                    "type": "string",
                    "description": "一句简短中文说明",
                },
            },
            "required": [
                "x",
                "y",
                "alarm_on_anomaly",
                "explanation",
            ],
            "additionalProperties": False,
        },
    },
}

REPORT_TOOL = {
    "type": "function",
    "function": {
        "name": "submit_patrol_report",
        "description": "根据后端提供的巡检事实生成结构化中文日报。",
        "parameters": {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "coverage": {"type": "string"},
                "anomaly_summary": {"type": "string"},
                "risk_level": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                },
                "recommendations": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": [
                "summary",
                "coverage",
                "anomaly_summary",
                "risk_level",
                "recommendations",
            ],
            "additionalProperties": False,
        },
    },
}


class DeepSeekClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.deepseek_api_key)

    def parse_inspection(self, prompt: str) -> InspectionIntent:
        if not self.is_configured:
            raise LLMError("DEEPSEEK_API_KEY is not configured")

        try:
            response = self._get_client().chat.completions.create(
                model=self.settings.deepseek_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是工业巡检调度助手。地图为 500x500，原点在左上角，"
                            "x 向右、y 向下。根据用户指令调用 create_inspection_plan，"
                            "返回一个合法目标坐标。不要执行动作，只返回函数参数。"
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                tools=[MISSION_TOOL],
                tool_choice={
                    "type": "function",
                    "function": {"name": "create_inspection_plan"},
                },
                temperature=0,
                extra_body={"thinking": {"type": "disabled"}},
            )
            tool_call = response.choices[0].message.tool_calls[0]
            return InspectionIntent.model_validate_json(
                tool_call.function.arguments
            )
        except (IndexError, TypeError, ValidationError, json.JSONDecodeError) as error:
            raise LLMError("DeepSeek returned an invalid inspection plan") from error
        except Exception as error:
            raise LLMError(f"DeepSeek request failed: {error}") from error

    def generate_report(self, facts: ReportFacts) -> ReportSections:
        if not self.is_configured:
            raise LLMError("DEEPSEEK_API_KEY is not configured")

        try:
            response = self._get_client().chat.completions.create(
                model=self.settings.deepseek_model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是工业巡检报告助手。只能使用输入中的数字与事实，"
                            "不得编造未提供的异常。调用 submit_patrol_report，"
                            "输出简洁、可执行的中文巡检日报。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": facts.model_dump_json(),
                    },
                ],
                tools=[REPORT_TOOL],
                tool_choice={
                    "type": "function",
                    "function": {"name": "submit_patrol_report"},
                },
                temperature=0.2,
                extra_body={"thinking": {"type": "disabled"}},
            )
            tool_call = response.choices[0].message.tool_calls[0]
            return ReportSections.model_validate_json(tool_call.function.arguments)
        except (IndexError, TypeError, ValidationError, json.JSONDecodeError) as error:
            raise LLMError("DeepSeek returned an invalid patrol report") from error
        except Exception as error:
            raise LLMError(f"DeepSeek request failed: {error}") from error

    def _get_client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(
                api_key=self.settings.deepseek_api_key,
                base_url=self.settings.deepseek_base_url,
                timeout=self.settings.llm_timeout_seconds,
                max_retries=self.settings.llm_max_retries,
            )
        return self._client
