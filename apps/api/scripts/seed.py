"""Idempotent demo seed: one org, one project ("Acme Distribution Center"),
one admin user, a warehouse floor plan (shelves/conveyors/dock), and 4 AMR
robots each with a full sensor stream set. The simulator only pushes
readings against streams created here — it never creates twin objects on
the fly, which keeps ingest.py's validation simple.

Run inside the api container: `python scripts/seed.py` (also invoked by
`make seed`).
"""
import asyncio

from sqlalchemy import select

from digitwin.db.models.org import Membership, Organization, Project, Role, User
from digitwin.db.models.kg import KnowledgeGraphNode
from digitwin.db.models.sensor import SensorStream, SensorType
from digitwin.db.models.twin import TwinObject, TwinObjectType
from digitwin.db.session import async_session_factory
from digitwin.security import hash_password

DEMO_EMAIL = "demo@digitwin.dev"
DEMO_PASSWORD = "digitwin-demo"

ROBOT_SENSOR_SET: list[tuple[SensorType, str]] = [
    (SensorType.camera, "frame"),
    (SensorType.lidar, "m"),
    (SensorType.encoder, "m"),
    (SensorType.battery, "%"),
    (SensorType.motor_current, "A"),
    (SensorType.temperature, "C"),
]

FLOOR_PLAN = {
    "width": 40,
    "depth": 24,
    "shelves": [
        {"x": x, "y": y, "w": 6, "d": 1.2} for x in (-14, -6, 2, 10) for y in (-8, 8)
    ],
    "conveyors": [
        {"x": -16, "y": 0, "w": 2, "d": 16},
        {"x": 16, "y": 0, "w": 2, "d": 16},
    ],
    "dock": {"x": 0, "y": 10, "w": 4, "d": 4},
}

ROBOT_NAMES = ["Robot-1", "Robot-2", "Robot-3", "Robot-4"]


async def seed() -> None:
    async with async_session_factory() as db:
        result = await db.execute(select(Project).where(Project.name == "Acme Distribution Center"))
        existing = result.scalars().first()
        if existing is not None:
            print(f"Already seeded: project {existing.id}")
            return

        org = Organization(name="Acme Robotics")
        db.add(org)
        await db.flush()

        project = Project(org_id=org.id, name="Acme Distribution Center", domain="warehouse", floor_plan_meta=FLOOR_PLAN)
        db.add(project)
        await db.flush()

        user = User(email=DEMO_EMAIL, hashed_password=hash_password(DEMO_PASSWORD))
        db.add(user)
        await db.flush()

        db.add(Membership(user_id=user.id, project_id=project.id, role=Role.admin))

        db.add(TwinObject(project_id=project.id, type=TwinObjectType.dock, name="Charging Dock", pose=FLOOR_PLAN["dock"] | {"z": 0, "yaw": 0}))
        for i, shelf in enumerate(FLOOR_PLAN["shelves"]):
            db.add(
                TwinObject(
                    project_id=project.id,
                    type=TwinObjectType.shelf,
                    name=f"Shelf-{i + 1}",
                    pose={"x": shelf["x"], "y": shelf["y"], "z": 0, "yaw": 0},
                )
            )
        for i, conv in enumerate(FLOOR_PLAN["conveyors"]):
            db.add(
                TwinObject(
                    project_id=project.id,
                    type=TwinObjectType.conveyor,
                    name=f"Conveyor-{i + 1}",
                    pose={"x": conv["x"], "y": conv["y"], "z": 0, "yaw": 0},
                )
            )

        for name in ROBOT_NAMES:
            robot = TwinObject(
                project_id=project.id,
                type=TwinObjectType.robot,
                name=name,
                pose={"x": 0, "y": 0, "z": 0, "yaw": 0},
                state={"status": "idle"},
                health_score=100.0,
                risk_score=0.0,
            )
            db.add(robot)
            await db.flush()
            db.add(KnowledgeGraphNode(twin_object_id=robot.id, node_type="robot"))
            for sensor_type, unit in ROBOT_SENSOR_SET:
                db.add(SensorStream(twin_object_id=robot.id, sensor_type=sensor_type, unit=unit))

        await db.commit()
        print(f"Seeded org={org.id} project={project.id} user={DEMO_EMAIL}/{DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
