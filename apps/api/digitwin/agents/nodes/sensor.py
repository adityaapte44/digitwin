"""STUB. Real plan: queries recent SensorReading rows across all streams for
the twin object(s) in scope and produces a structured `sensor_findings`
summary (trends, out-of-band values) for Prediction/Explanation to consume.
The real logic already exists as digitwin/services/health_score.py and the
ai.py router's `_readings_summary_for_twin` helper — this node's job is to
call into that shared logic rather than duplicate it.
"""


async def run(state: dict) -> dict:
    state["sensor_findings"] = state.get("context", "sensor agent stub: no live context provided")
    return state
