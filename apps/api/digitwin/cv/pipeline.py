"""STUB — deliberately, not for lack of effort. Read this before wiring in
a real model.

WHY THERE IS NO REAL DETECTOR HERE: a real YOLOv11/SAM integration needs a
real image to run against, and this vertical slice has no image data
anywhere in it. services/simulator/simulator/client.py's camera reading is
`{"value_json": {"frame_available": True}}` — a boolean flag, not frame
bytes; nothing captures, uploads, or stores an actual camera frame (no
RTSP/WebRTC grab, no S3 upload). Loading a real detector and running it
against a synthetic or absent image would produce inference on noise —
that's not a real capability, it's a real model doing fake work, which is
worse than an honestly-labeled mock. So: mock_detect() stays the only
implementation, and every response through routers/cv.py is labeled
mode="mock" — never silently upgraded to look more real than it is.

REAL PLAN, when there's an actual image to detect on: three pipeline
stages, each swappable behind these same function signatures once
dependencies (torch, ultralytics, segment-anything) are added to
pyproject.toml:

    detect(frame: np.ndarray) -> list[Detection]       # YOLOv11 object detection
    segment(frame: np.ndarray, boxes) -> list[Mask]     # SAM instance segmentation
    estimate_depth(frame: np.ndarray) -> np.ndarray     # monocular depth map

These would run in the Celery worker (frame arrives via a real S3/MinIO
upload or an RTSP/WebRTC grab — that capture pipeline is the actual
prerequisite, not the model), writing results back as `value_json` on a
`camera` SensorReading so they flow through the same live/historical data
path as every other sensor.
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
