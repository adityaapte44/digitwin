"""Wired for real. Entry/exit node of the graph: seeds state and, at the
end, picks the graph's final answer. Real plan: conditional routing based
on Planner's output (parallel fan-out to Vision/Sensor/Maintenance rather
than the fixed linear sequence used today — see agents/graph.py).
"""


async def run(state: dict) -> dict:
    state["final_answer"] = state.get("report") or state.get("explanation") or state.get("prediction", "")
    return state
