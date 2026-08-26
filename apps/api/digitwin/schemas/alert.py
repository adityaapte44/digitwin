import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from digitwin.db.models.alert import AlertSeverity, AlertStatus


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    twin_object_id: uuid.UUID
    severity: AlertSeverity
    category: str
    title: str
    description: str
    ai_explanation: str | None
    status: AlertStatus
    created_at: datetime
    resolved_at: datetime | None


class AlertCreate(BaseModel):
    project_id: uuid.UUID
    twin_object_id: uuid.UUID
    severity: AlertSeverity
    category: str
    title: str
    description: str


class AlertStatusUpdate(BaseModel):
    status: AlertStatus
