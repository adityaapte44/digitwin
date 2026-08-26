from abc import ABC, abstractmethod

from digitwin.db.models.alert import Alert
from digitwin.db.models.org import Project
from digitwin.db.models.twin import TwinObject
from digitwin.schemas.ai import RULEstimate


class AIAdapter(ABC):
    """Interface implemented by both MockAIAdapter (default, offline, free)
    and OpenAIAdapter (real Responses API calls). Every AI-facing code path
    in the app — sweep_anomalies, /ai/ask, /ai/insights, the stub LangGraph
    Coordinator/Prediction nodes — goes through this interface so swapping
    implementations never changes a caller.
    """

    mode: str

    @abstractmethod
    async def explain_alert(self, alert: Alert, twin_object: TwinObject, readings_summary: str) -> str: ...

    @abstractmethod
    async def estimate_rul(self, twin_object: TwinObject, readings_summary: str) -> RULEstimate: ...

    @abstractmethod
    async def daily_summary(self, project: Project, fleet_summary: str, alerts_summary: str) -> str: ...

    @abstractmethod
    async def answer_question(self, question: str, context: str) -> str: ...


def get_ai_adapter() -> AIAdapter:
    from digitwin.config import get_settings

    settings = get_settings()
    if settings.openai_api_key:
        from digitwin.services.ai.openai_adapter import OpenAIAdapter

        return OpenAIAdapter()

    from digitwin.services.ai.mock_adapter import MockAIAdapter

    return MockAIAdapter()
