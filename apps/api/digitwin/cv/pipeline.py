"""STUB. Real plan: three real pipeline stages, each swappable behind these
same function signatures once dependencies (torch, ultralytics, segment-
anything) are added to pyproject.toml:

    detect(frame: np.ndarray) -> list[Detection]       # YOLOv11 object detection
    segment(frame: np.ndarray, boxes) -> list[Mask]     # SAM instance segmentation
    estimate_depth(frame: np.ndarray) -> np.ndarray     # monocular depth map

These would run in the Celery worker (frame arrives via S3/MinIO upload or
an RTSP/WebRTC grab), writing results back as `value_json` on a `camera`
SensorReading so they flow through the same live/historical data path as
every other sensor. Today only a mock generator exists, used by
routers/cv.py to give the frontend overlay a real contract to render.
"""
import random

LABELS = ["pallet", "shelf_gap", "person", "forklift", "box_stack"]


def mock_detect() -> list[dict]:
    count = random.randint(1, 4)
    boxes = []
    for _ in range(count):
        w, h = random.uniform(0.05, 0.2), random.uniform(0.05, 0.2)
        boxes.append(
            {
                "label": random.choice(LABELS),
                "confidence": round(random.uniform(0.55, 0.98), 2),
                "x": round(random.uniform(0, 1 - w), 3),
                "y": round(random.uniform(0, 1 - h), 3),
                "width": round(w, 3),
                "height": round(h, 3),
            }
        )
    return boxes
