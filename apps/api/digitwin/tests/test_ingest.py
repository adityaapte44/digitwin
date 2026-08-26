import pytest

from digitwin.db.models.org import Organization, Project
from digitwin.db.models.sensor import SensorStream, SensorType
from digitwin.db.models.twin import TwinObject, TwinObjectType


async def _seed_robot_with_encoder(db):
    org = Organization(name="Test Org")
    db.add(org)
    await db.flush()

    project = Project(org_id=org.id, name="Test Project", domain="warehouse")
    db.add(project)
    await db.flush()

    robot = TwinObject(project_id=project.id, type=TwinObjectType.robot, name="Robot-Test", pose={"x": 0, "y": 0, "z": 0, "yaw": 0})
    db.add(robot)
    await db.flush()

    stream = SensorStream(twin_object_id=robot.id, sensor_type=SensorType.encoder, unit="m")
    db.add(stream)
    await db.flush()
    await db.commit()

    return project, robot, stream


@pytest.mark.asyncio
async def test_ingest_encoder_reading_updates_twin_pose(db, client):
    project, robot, stream = await _seed_robot_with_encoder(db)

    resp = await client.post(
        "/api/v1/ingest/readings",
        json={
            "project_id": str(project.id),
            "readings": [
                {
                    "stream_id": str(stream.id),
                    "value": 1.0,
                    "value_json": {"x": 5.0, "y": 3.0, "z": 0, "yaw": 1.57},
                }
            ],
        },
    )

    assert resp.status_code == 200
    assert resp.json()["written"] == 1

    twin_resp = await client.get(f"/api/v1/twins/{robot.id}")
    assert twin_resp.status_code == 200
    assert twin_resp.json()["pose"]["x"] == 5.0
    assert twin_resp.json()["pose"]["y"] == 3.0


@pytest.mark.asyncio
async def test_ingest_unknown_stream_returns_404(db, client):
    project, robot, _stream = await _seed_robot_with_encoder(db)

    resp = await client.post(
        "/api/v1/ingest/readings",
        json={
            "project_id": str(project.id),
            "readings": [{"stream_id": "00000000-0000-0000-0000-000000000000", "value": 1.0}],
        },
    )

    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_twin_timeline_returns_pose_history(db, client):
    project, robot, stream = await _seed_robot_with_encoder(db)

    for i in range(3):
        await client.post(
            "/api/v1/ingest/readings",
            json={
                "project_id": str(project.id),
                "readings": [
                    {"stream_id": str(stream.id), "value": float(i), "value_json": {"x": float(i), "y": 0, "z": 0, "yaw": 0}}
                ],
            },
        )

    resp = await client.get(f"/api/v1/twins/{robot.id}/timeline")
    assert resp.status_code == 200
    points = resp.json()
    assert len(points) == 3
    assert [p["pose"]["x"] for p in points] == [0.0, 1.0, 2.0]
