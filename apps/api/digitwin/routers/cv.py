import random
import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from digitwin.cv.pipeline import mock_detect

router = APIRouter(prefix="/api/v1/cv", tags=["cv"])


class BoundingBox(BaseModel):
    label: str
    confidence: float
    x: float
    y: float
    width: float
    height: float


class AnalyzeFrameRequest(BaseModel):
    twin_object_id: uuid.UUID


class AnalyzeFrameResponse(BaseModel):
    twin_object_id: uuid.UUID
    boxes: list[BoundingBox]
    mode: str


@router.post("/analyze-frame", response_model=AnalyzeFrameResponse)
async def analyze_frame(payload: AnalyzeFrameRequest) -> AnalyzeFrameResponse:
    """STUB (see digitwin/cv/pipeline.py for the real-pipeline plan). Returns
    plausible mock bounding boxes so the frontend's BoundingBoxOverlay
    component has a real contract to render against.
    """
    boxes = [BoundingBox(**b) for b in mock_detect()]
    return AnalyzeFrameResponse(twin_object_id=payload.twin_object_id, boxes=boxes, mode="mock")
