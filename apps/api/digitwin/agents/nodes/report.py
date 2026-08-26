"""STUB. Real plan: formats the graph's accumulated findings into a
structured report payload consumed by routers/exports.py's PDF generation
(see worker/tasks.py's `generate_daily_report`). Today just passes the
explanation through as-is.
"""


async def run(state: dict) -> dict:
    state["report"] = state.get("explanation", "")
    return state
