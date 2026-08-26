import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from digitwin.db.models.sensor import SensorType


class SensorStreamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    twin_object_id: uuid.UUID
    sensor_type: SensorType
    unit: str
    stream_metadata: dict


class SensorStreamCreate(BaseModel):
    twin_object_id: uuid.UUID
    sensor_type: SensorType
    unit: str
    stream_metadata: dict = {}


class ReadingIn(BaseModel):
    """A single reading, keyed by stream_id, as pushed by the simulator (or,
    later, an MQTT bridge / edge gateway)."""

    stream_id: uuid.UUID
    ts: datetime | None = None
    value: float
    value_json: dict | None = None


class IngestBatch(BaseModel):
    project_id: uuid.UUID
    readings: list[ReadingIn]


class SensorReadingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    stream_id: uuid.UUID
    ts: datetime
    value: float
    value_json: dict | None = None
