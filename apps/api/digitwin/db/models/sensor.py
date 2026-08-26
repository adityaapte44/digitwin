import enum
import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Enum, Float, ForeignKey, String, DateTime, func, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from digitwin.db.base import Base


class SensorType(str, enum.Enum):
    camera = "camera"
    lidar = "lidar"
    encoder = "encoder"
    battery = "battery"
    motor_current = "motor_current"
    temperature = "temperature"
    imu = "imu"
    gps = "gps"


class SensorStream(Base):
    __tablename__ = "sensor_streams"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    twin_object_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("twin_objects.id", ondelete="CASCADE"), index=True)
    sensor_type: Mapped[SensorType] = mapped_column(Enum(SensorType, name="sensor_type"))
    unit: Mapped[str] = mapped_column(String(32))
    stream_metadata: Mapped[dict] = mapped_column(JSONB, default=dict)

    twin_object: Mapped["TwinObject"] = relationship(back_populates="sensor_streams")  # noqa: F821
    readings: Mapped[list["SensorReading"]] = relationship(back_populates="stream", cascade="all, delete-orphan")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    __table_args__ = (Index("ix_sensor_readings_stream_ts", "stream_id", "ts"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    stream_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sensor_streams.id", ondelete="CASCADE"))
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    value: Mapped[float] = mapped_column(Float)
    value_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    stream: Mapped["SensorStream"] = relationship(back_populates="readings")
