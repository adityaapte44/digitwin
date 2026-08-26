"""STUB. Real plan: inspects the incoming question/event and decides which
of Vision/Sensor/Maintenance should run (and in what order) before handing
off to Coordinator, via LangGraph conditional edges. Today it's a pass-
through so the graph shape is correct without real routing logic.
"""


async def run(state: dict) -> dict:
    state["plan"] = "run vision, sensor, and maintenance agents, then predict and explain"
    return state
