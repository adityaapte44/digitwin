"""Real: when a twin object is in scope, fetches it and calls the shared
AIAdapter's `estimate_rul` (mock or OpenAI, depending on OPENAI_API_KEY —
see services/ai/adapter.py) grounded in its real health_score and Vision/
Sensor/Maintenance's findings so far — not just whatever `context` string
the caller happened to pass in. Falls back to a general `answer_question`
call when there's no specific twin object (e.g. a fleet-wide question).
"""
import uuid

from digitwin.services.ai.adapter import get_ai_adapter
from digitwin.services.twin_service import get_twin_object


async def run(state: dict) -> dict:
    ai = get_ai_adapter()
    twin_object_id = state.get("twin_object_id")
    findings = ", ".join(
        filter(None, [state.get("vision_findings"), state.get("sensor_findings"), state.get("maintenance_findings")])
    ) or state.get("context", "")

    if twin_object_id:
        twin_object = await get_twin_object(state["_db"], uuid.UUID(twin_object_id))
        rul = await ai.estimate_rul(twin_object, findings)
        state["prediction"] = (
            f"Estimated remaining useful life: {rul.remaining_useful_life_days} days "
            f"(confidence {rul.confidence:.0%}). {rul.rationale}"
        )
    else:
        question = state.get("question") or "Predict any upcoming failures across the fleet."
        state["prediction"] = await ai.answer_question(question, findings)
    return state
