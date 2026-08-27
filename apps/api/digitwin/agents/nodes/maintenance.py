"""Reads real MaintenanceEvent history for the twin object in scope. Real
plan for the rest: cross-reference this history against Prediction's RUL
estimate to recommend whether maintenance should be scheduled now or
deferred — today it just reports what's on file, since that
cross-referencing depends on Prediction having already run (this node
executes before Prediction in the current linear graph — see graph.py's
"real plan" note on conditional routing).
"""
import uuid

from sqlalchemy import select

from digitwin.db.models.maintenance import MaintenanceEvent


async def run(state: dict) -> dict:
    twin_object_id = state.get("twin_object_id")
    if not twin_object_id:
        state["maintenance_findings"] = "no twin object in scope"
        return state

    db = state["_db"]
    result = await db.execute(
        select(MaintenanceEvent)
        .where(MaintenanceEvent.twin_object_id == uuid.UUID(twin_object_id))
        .order_by(MaintenanceEvent.performed_at.desc())
        .limit(3)
    )
    events = result.scalars().all()
    if not events:
        state["maintenance_findings"] = "no maintenance history on file"
    else:
        latest = events[0]
        state["maintenance_findings"] = (
            f"last maintenance: {latest.event_type} on {latest.performed_at.date()}"
            f" ({len(events)} event(s) on file)"
        )
    return state
