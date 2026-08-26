import uuid

from pydantic import BaseModel


class AskRequest(BaseModel):
    project_id: uuid.UUID
    question: str
    twin_object_id: uuid.UUID | None = None


class AskResponse(BaseModel):
    answer: str
    mode: str  # "mock" | "openai"
    sources: list[str] = []


class RULEstimate(BaseModel):
    twin_object_id: uuid.UUID
    remaining_useful_life_days: float
    confidence: float
    rationale: str


class DailySummaryResponse(BaseModel):
    project_id: uuid.UUID
    summary: str
    mode: str
