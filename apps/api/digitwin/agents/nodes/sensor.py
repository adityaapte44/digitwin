"""Queries recent SensorReading rows for the twin object in scope via the
shared `twin_service.get_readings_summary` helper (also used by the
/ai/ask and /ai/insights routes, so both reasoning paths see identically-
derived context). Falls back to whatever `context` the caller supplied
when no twin_object_id is in scope (e.g. a fleet-wide question).
"""
import uuid

from digitwin.services.twin_service import get_readings_summary


async def run(state: dict) -> dict:
    twin_object_id = state.get("twin_object_id")
    if twin_object_id:
        state["sensor_findings"] = await get_readings_summary(state["_db"], uuid.UUID(twin_object_id))
    else:
        state["sensor_findings"] = state.get("context", "no twin object in scope")
    return state
