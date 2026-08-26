import random

from digitwin.db.models.alert import Alert
from digitwin.db.models.org import Project
from digitwin.db.models.twin import TwinObject
from digitwin.schemas.ai import RULEstimate
from digitwin.services.ai.adapter import AIAdapter

CATEGORY_EXPLANATIONS = {
    "battery": "a rapid voltage/charge drop, consistent with a discharge fault or a failing cell",
    "motor_current": "a sustained current spike, consistent with a mechanical jam or bearing wear increasing load",
    "temperature": "a temperature runaway beyond the safe operating band, consistent with degraded cooling or motor overload",
    "lidar": "a gap in LiDAR returns, consistent with a sensor dropout or an obstructed field of view",
}


class MockAIAdapter(AIAdapter):
    """Deterministic, zero-cost stand-in for a real LLM call. Responses are
    built from the actual numbers passed in (not lorem ipsum) using simple
    rule-based templates, so the app is fully demoable offline. Swapping in
    OpenAIAdapter (by setting OPENAI_API_KEY) preserves the same method
    contracts and roughly the same tone.
    """

    mode = "mock"

    async def explain_alert(self, alert: Alert, twin_object: TwinObject, readings_summary: str) -> str:
        cause = CATEGORY_EXPLANATIONS.get(alert.category, "an out-of-range reading versus this object's recent baseline")
        return (
            f"{twin_object.name} triggered a {alert.severity.value} '{alert.category}' alert. "
            f"Recent telemetry ({readings_summary}) suggests {cause}. "
            f"Recommend inspecting {twin_object.name} before its next duty cycle."
        )

    async def estimate_rul(self, twin_object: TwinObject, readings_summary: str) -> RULEstimate:
        health = twin_object.health_score
        rul_days = max(0.0, round((health / 100.0) * 30 - random.uniform(0, 2), 1))
        confidence = round(min(0.95, max(0.4, health / 120.0)), 2)
        return RULEstimate(
            twin_object_id=twin_object.id,
            remaining_useful_life_days=rul_days,
            confidence=confidence,
            rationale=(
                f"Health score is {health:.1f}/100 based on recent telemetry ({readings_summary}); "
                f"extrapolating current degradation trend yields ~{rul_days} days to next required maintenance."
            ),
        )

    async def daily_summary(self, project: Project, fleet_summary: str, alerts_summary: str) -> str:
        return (
            f"Daily summary for {project.name}: {fleet_summary}. "
            f"Over the last 24h: {alerts_summary}. "
            "No action required beyond items already flagged in the alert feed."
        )

    async def answer_question(self, question: str, context: str) -> str:
        q = question.lower()
        if "battery" in q:
            hint = "Check the battery sensor trend below — a steep drop over a short window usually indicates a discharge fault rather than normal usage drain."
        elif "motor" in q or "degrad" in q:
            hint = "Look at motor_current relative to velocity — sustained elevated current at normal speed usually points to mechanical wear."
        elif "predict" in q or "fail" in q:
            hint = "Based on current health scores, any twin object trending below 60 is the most likely near-term failure candidate."
        else:
            hint = "See the relevant readings below for the specifics behind this."
        return f"{hint}\n\nContext used:\n{context}"
