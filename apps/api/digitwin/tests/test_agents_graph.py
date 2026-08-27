import pytest

from digitwin.agents.graph import run_agent_graph
from digitwin.db.models.maintenance import MaintenanceEvent
from digitwin.db.models.org import Organization, Project
from digitwin.db.models.sensor import SensorReading, SensorStream, SensorType
from digitwin.db.models.twin import TwinObject, TwinObjectType


async def _seed_robot_with_data(db, health_score: float = 42.0):
    org = Organization(name="Test Org")
    db.add(org)
    await db.flush()

    project = Project(org_id=org.id, name="Test Project", domain="warehouse")
    db.add(project)
    await db.flush()

    robot = TwinObject(
        project_id=project.id,
        type=TwinObjectType.robot,
        name="Robot-Graph-Test",
        pose={"x": 0, "y": 0, "z": 0, "yaw": 0},
        health_score=health_score,
    )
    db.add(robot)
    await db.flush()

    battery_stream = SensorStream(twin_object_id=robot.id, sensor_type=SensorType.battery, unit="%")
    db.add(battery_stream)
    await db.flush()
    db.add(SensorReading(stream_id=battery_stream.id, value=17.5))

    db.add(
        MaintenanceEvent(
            twin_object_id=robot.id,
            event_type="wheel_replacement",
            notes="Replaced front-left wheel bearing",
        )
    )
    await db.commit()

    return project, robot


@pytest.mark.asyncio
async def test_run_agent_graph_grounds_prediction_in_real_health_score(db):
    project, robot = await _seed_robot_with_data(db, health_score=42.0)

    result = await run_agent_graph(
        db, str(project.id), "Predict upcoming failures.", str(robot.id), context=""
    )

    assert "42" in result["prediction"]
    assert result["final_answer"] == result["prediction"]


@pytest.mark.asyncio
async def test_run_agent_graph_surfaces_real_maintenance_history(db):
    project, robot = await _seed_robot_with_data(db)

    result = await run_agent_graph(db, str(project.id), "Any recent maintenance?", str(robot.id))

    assert "wheel_replacement" in result["maintenance_findings"]


@pytest.mark.asyncio
async def test_run_agent_graph_reads_real_sensor_readings(db):
    project, robot = await _seed_robot_with_data(db)

    result = await run_agent_graph(db, str(project.id), "What is the battery level?", str(robot.id))

    assert "battery" in result["sensor_findings"]
    assert "17.5" in result["sensor_findings"]


@pytest.mark.asyncio
async def test_run_agent_graph_handles_no_twin_object_in_scope(db):
    project, _robot = await _seed_robot_with_data(db)

    result = await run_agent_graph(db, str(project.id), "How is the fleet doing overall?", twin_object_id=None)

    assert result["final_answer"]
    assert result["vision_findings"] == "no twin object in scope"
    assert result["maintenance_findings"] == "no twin object in scope"


@pytest.mark.asyncio
async def test_agents_ask_endpoint_returns_grounded_answer(db, client):
    project, robot = await _seed_robot_with_data(db, health_score=77.0)

    resp = await client.post(
        "/api/v1/ai/agents/ask",
        json={"project_id": str(project.id), "question": "Predict failures.", "twin_object_id": str(robot.id)},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "mock"
    assert "77" in body["answer"]
