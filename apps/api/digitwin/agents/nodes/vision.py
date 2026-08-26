"""STUB. Real plan: pulls the latest camera SensorReading for the twin
object in scope, runs it through digitwin/cv/pipeline.py (YOLOv11 + SAM),
and summarizes detected objects/anomalies into `vision_findings` for
downstream nodes to reason over.
"""


async def run(state: dict) -> dict:
    state["vision_findings"] = "vision agent stub: no CV pipeline wired yet"
    return state
