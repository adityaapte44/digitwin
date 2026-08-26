import json
import logging

from openai import AsyncOpenAI

from digitwin.config import get_settings
from digitwin.db.models.alert import Alert
from digitwin.db.models.org import Project
from digitwin.db.models.twin import TwinObject
from digitwin.schemas.ai import RULEstimate
from digitwin.services.ai.adapter import AIAdapter
from digitwin.services.ai.mock_adapter import MockAIAdapter
from digitwin.services.ai import prompts

logger = logging.getLogger(__name__)


class OpenAIAdapter(AIAdapter):
    """Real OpenAI Responses API implementation. Shares prompts.py with
    MockAIAdapter so behavior contracts stay identical across the switch;
    falls back to the mock adapter's logic if the API call fails, so a
    transient outage never breaks the demo.
    """

    mode = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._model = settings.openai_model
        self._fallback = MockAIAdapter()

    async def _respond(self, user_prompt: str) -> str:
        response = await self._client.responses.create(
            model=self._model,
            instructions=prompts.SYSTEM_PROMPT,
            input=user_prompt,
        )
        return response.output_text.strip()

    async def explain_alert(self, alert: Alert, twin_object: TwinObject, readings_summary: str) -> str:
        try:
            prompt = prompts.explain_alert_prompt(alert.title, alert.category, twin_object.name, readings_summary)
            return await self._respond(prompt)
        except Exception:
            logger.exception("OpenAI explain_alert failed, falling back to mock adapter")
            return await self._fallback.explain_alert(alert, twin_object, readings_summary)

    async def estimate_rul(self, twin_object: TwinObject, readings_summary: str) -> RULEstimate:
        try:
            prompt = prompts.rul_prompt(twin_object.name, twin_object.health_score, readings_summary) + (
                '\n\nRespond ONLY as JSON: {"days": <number>, "confidence": <0-1>, "rationale": "<text>"}'
            )
            raw = await self._respond(prompt)
            data = json.loads(raw)
            return RULEstimate(
                twin_object_id=twin_object.id,
                remaining_useful_life_days=float(data["days"]),
                confidence=float(data["confidence"]),
                rationale=str(data["rationale"]),
            )
        except Exception:
            logger.exception("OpenAI estimate_rul failed, falling back to mock adapter")
            return await self._fallback.estimate_rul(twin_object, readings_summary)

    async def daily_summary(self, project: Project, fleet_summary: str, alerts_summary: str) -> str:
        try:
            prompt = prompts.daily_summary_prompt(project.name, fleet_summary, alerts_summary)
            return await self._respond(prompt)
        except Exception:
            logger.exception("OpenAI daily_summary failed, falling back to mock adapter")
            return await self._fallback.daily_summary(project, fleet_summary, alerts_summary)

    async def answer_question(self, question: str, context: str) -> str:
        try:
            prompt = prompts.question_prompt(question, context)
            return await self._respond(prompt)
        except Exception:
            logger.exception("OpenAI answer_question failed, falling back to mock adapter")
            return await self._fallback.answer_question(question, context)
