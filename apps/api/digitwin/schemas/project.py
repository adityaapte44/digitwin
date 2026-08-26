import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    org_id: uuid.UUID
    name: str
    domain: str
    floor_plan_meta: dict
    created_at: datetime
