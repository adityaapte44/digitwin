"""init schema

Revision ID: 0001
Revises:
Create Date: 2026-08-26

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "vector"')

    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("domain", sa.String(64), server_default="warehouse"),
        sa.Column("floor_plan_meta", postgresql.JSONB, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    # create_type=False: the type is created explicitly below via
    # .create(checkfirst=True); leaving create_type at its default (True)
    # makes op.create_table's own DDL try to CREATE TYPE a second time and
    # fail with DuplicateObjectError, since checkfirst isn't honored on
    # that second, implicit creation.
    membership_role = postgresql.ENUM(
        "admin", "engineer", "operator", "viewer", name="membership_role", create_type=False
    )
    membership_role.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE")),
        sa.Column("role", membership_role, server_default="viewer"),
        sa.UniqueConstraint("user_id", "project_id", name="uq_membership_user_project"),
    )

    twin_object_type = postgresql.ENUM(
        "robot", "shelf", "conveyor", "forklift", "dock", name="twin_object_type", create_type=False
    )
    twin_object_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "twin_objects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE")),
        sa.Column("type", twin_object_type, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("pose", postgresql.JSONB, server_default='{"x": 0, "y": 0, "z": 0, "yaw": 0}'),
        sa.Column("state", postgresql.JSONB, server_default="{}"),
        sa.Column("health_score", sa.Float, server_default="100"),
        sa.Column("risk_score", sa.Float, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_twin_objects_project_id", "twin_objects", ["project_id"])

    op.create_table(
        "twin_object_relationships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("twin_objects.id", ondelete="CASCADE")),
        sa.Column("child_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("twin_objects.id", ondelete="CASCADE")),
        sa.Column("relationship_type", sa.String(64), nullable=False),
    )

    sensor_type = postgresql.ENUM(
        "camera", "lidar", "encoder", "battery", "motor_current", "temperature", "imu", "gps",
        name="sensor_type", create_type=False,
    )
    sensor_type.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "sensor_streams",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "twin_object_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("twin_objects.id", ondelete="CASCADE")
        ),
        sa.Column("sensor_type", sensor_type, nullable=False),
        sa.Column("unit", sa.String(32)),
        sa.Column("stream_metadata", postgresql.JSONB, server_default="{}"),
    )
    op.create_index("ix_sensor_streams_twin_object_id", "sensor_streams", ["twin_object_id"])

    op.create_table(
        "sensor_readings",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("stream_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sensor_streams.id", ondelete="CASCADE")),
        sa.Column("ts", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("value_json", postgresql.JSONB, nullable=True),
    )
    op.create_index("ix_sensor_readings_stream_ts", "sensor_readings", ["stream_id", "ts"])

    alert_severity = postgresql.ENUM("info", "warning", "critical", name="alert_severity", create_type=False)
    alert_severity.create(op.get_bind(), checkfirst=True)
    alert_status = postgresql.ENUM("open", "ack", "resolved", name="alert_status", create_type=False)
    alert_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE")),
        sa.Column(
            "twin_object_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("twin_objects.id", ondelete="CASCADE")
        ),
        sa.Column("severity", alert_severity, nullable=False),
        sa.Column("category", sa.String(64)),
        sa.Column("title", sa.String(255)),
        sa.Column("description", sa.Text),
        sa.Column("ai_explanation", sa.Text, nullable=True),
        sa.Column("status", alert_status, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_alerts_project_id", "alerts", ["project_id"])

    op.create_table(
        "maintenance_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "twin_object_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("twin_objects.id", ondelete="CASCADE")
        ),
        sa.Column("event_type", sa.String(64)),
        sa.Column("notes", sa.Text, server_default=""),
        sa.Column("performed_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_maintenance_events_twin_object_id", "maintenance_events", ["twin_object_id"])

    op.create_table(
        "knowledge_graph_nodes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "twin_object_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("twin_objects.id", ondelete="CASCADE"),
            unique=True,
        ),
        sa.Column("node_type", sa.String(64), server_default="twin_object"),
        sa.Column("embedding", Vector(1536), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("knowledge_graph_nodes")
    op.drop_table("maintenance_events")
    op.drop_table("alerts")
    op.drop_table("sensor_readings")
    op.drop_table("sensor_streams")
    op.drop_table("twin_object_relationships")
    op.drop_table("twin_objects")
    op.drop_table("memberships")
    op.drop_table("users")
    op.drop_table("projects")
    op.drop_table("organizations")

    postgresql.ENUM(name="alert_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="alert_severity").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="sensor_type").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="twin_object_type").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="membership_role").drop(op.get_bind(), checkfirst=True)
