"""STUB. Real plan: takes Prediction's output plus Vision/Sensor/Maintenance
findings and produces a plain-language explanation grounded in RAG-retrieved
manual/inspection-report excerpts, with citations. Today just forwards
Prediction's output unchanged since RAG isn't wired in yet (see
routers/rag.py).
"""


async def run(state: dict) -> dict:
    state["explanation"] = state.get("prediction", "explanation agent stub: nothing to explain yet")
    return state
