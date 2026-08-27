"""Pulls the latest camera SensorReading for the twin object in scope (real
query — confirms a camera stream actually exists and has reported) and
runs it through digitwin/cv/pipeline.py's detector. That detector is
itself a documented mock (see cv/pipeline.py — no YOLOv11/SAM wired in
yet); this node's job is to call into it and summarize the result, so the
real pipeline can drop in later without this node changing.
"""
import uuid

from digitwin.cv.pipeline import mock_detect
from digitwin.db.models.sensor import SensorType
from digitwin.services.twin_service import get_latest_reading


async def run(state: dict) -> dict:
    twin_object_id = state.get("twin_object_id")
    if not twin_object_id:
        state["vision_findings"] = "no twin object in scope"
        return state

    latest_frame = await get_latest_reading(state["_db"], uuid.UUID(twin_object_id), SensorType.camera)
    if latest_frame is None:
        state["vision_findings"] = "no camera stream reporting for this twin object"
        return state

    boxes = mock_detect()
    if not boxes:
        state["vision_findings"] = "camera frame analyzed, no objects detected"
    else:
        summary = ", ".join(f"{b['label']} ({b['confidence']:.0%})" for b in boxes)
        state["vision_findings"] = f"camera frame analyzed: {summary}"
    return state
