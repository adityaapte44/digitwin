"""Wired for real. Unlike the other stub nodes in this package, Prediction
calls the shared AIAdapter (mock or OpenAI, depending on OPENAI_API_KEY —
see services/ai/adapter.py) so the graph produces a genuine end-to-end
answer today, even though Vision/Sensor/Maintenance haven't been built out
to feed it richer findings yet. Once they are, this node's prompt should
fold in `vision_findings`/`sensor_findings`/`maintenance_findings` instead
of just `context`.
"""

from digitwin.services.ai.adapter import get_ai_adapter


async def run(state: dict) -> dict:
    ai = get_ai_adapter()
    question = state.get("question") or "Predict any upcoming failures for this twin object."
    context = state.get("sensor_findings") or state.get("context", "")
    state["prediction"] = await ai.answer_question(question, context)
    return state
