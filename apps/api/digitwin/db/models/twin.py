import enum
import uuid
from datetime import datetime

from sqlalchemy import Enum, Float, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from digitwin.db.base import Base


class TwinObjectType(str, enum.Enum):
    robot = "robot"
    shelf = "shelf"
    conveyor = "conveyor"
    forklift = "forklift"
    dock = "dock"


class TwinObject(Base):
    """Core digital twin entity: UUID, 3D pose, state, health/risk score,
    relationships (via TwinObjectRelationship), sensor links (via SensorStream),
    maintenance history (via MaintenanceEvent), and a knowledge-graph node
    (via KnowledgeGraphNode, 1:1, currently a stub).
    """

    __tablename__ = "twin_objects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    type: Mapped[TwinObjectType] = mapped_column(Enum(TwinObjectType, name="twin_object_type"))
    name: Mapped[str] = mapped_column(String(255))
    pose: Mapped[dict] = mapped_column(JSONB, default=lambda: {"x": 0, "y": 0, "z": 0, "yaw": 0})
    state: Mapped[dict] = mapped_column(JSONB, default=dict)
    health_score: Mapped[float] = mapped_column(Float, default=100.0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

    sensor_streams: Mapped[list["SensorStream"]] = relationship(
        back_populates="twin_object", cascade="all, delete-orphan"
    )
    maintenance_events: Mapped[list["MaintenanceEvent"]] = relationship(
        back_populates="twin_object", cascade="all, delete-orphan"
    )
    kg_node: Mapped["KnowledgeGraphNode | None"] = relationship(
        back_populates="twin_object", uselist=False, cascade="all, delete-orphan"
    )


class TwinObjectRelationship(Base):
    """Directed relationship between two twin objects, e.g. robot -> docked_at -> dock."""

    __tablename__ = "twin_object_relationships"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    parent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("twin_objects.id", ondelete="CASCADE"))
    child_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("twin_objects.id", ondelete="CASCADE"))
    relationship_type: Mapped[str] = mapped_column(String(64))
