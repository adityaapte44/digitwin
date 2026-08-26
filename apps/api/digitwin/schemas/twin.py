import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from digitwin.db.models.twin import TwinObjectType


class Pose(BaseModel):
    x: float = 0
    y: float = 0
    z: float = 0
    yaw: float = 0


class TwinObjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    type: TwinObjectType
    name: str
    pose: dict
    state: dict
    health_score: float
    risk_score: float
    created_at: datetime
    updated_at: datetime


class TwinObjectCreate(BaseModel):
    type: TwinObjectType
    name: str
    pose: Pose = Pose()
    state: dict = {}


class TwinObjectUpdate(BaseModel):
    name: str | None = None
    pose: Pose | None = None
    state: dict | None = None
    health_score: float | None = None
    risk_score: float | None = None


class TimelinePoint(BaseModel):
    """One historical pose sample, reconstructed from the encoder sensor
    stream's odometry readings (value_json carries {x, y, z, yaw})."""

    ts: datetime
    pose: dict
