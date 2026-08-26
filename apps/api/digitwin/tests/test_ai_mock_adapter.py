import uuid

import pytest

from digitwin.db.models.alert import Alert, AlertSeverity, AlertStatus
from digitwin.db.models.org import Project
from digitwin.db.models.twin import TwinObject, TwinObjectType
from digitwin.services.ai.mock_adapter import MockAIAdapter


def _twin_object(**overrides) -> TwinObject:
    obj = TwinObject(
        id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        type=TwinObjectType.robot,
        name="Robot-1",
        pose={"x": 0, "y": 0, "z": 0, "yaw": 0},
        state={},
        health_score=72.0,
        risk_score=15.0,
    )
    for k, v in overrides.items():
        setattr(obj, k, v)
    return obj


def _alert(twin_object_id, **overrides) -> Alert:
    alert = Alert(
        id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        twin_object_id=twin_object_id,
        severity=AlertSeverity.critical,
        category="battery",
        title="Battery anomaly on Robot-1",
        description="battery=9.0% (danger threshold 8.0)",
        status=AlertStatus.open,
    )
    for k, v in overrides.items():
        setattr(alert, k, v)
    return alert


@pytest.mark.asyncio
async def test_explain_alert_references_twin_name_and_data():
    adapter = MockAIAdapter()
    twin_object = _twin_object()
    alert = _alert(twin_object.id)

    explanation = await adapter.explain_alert(alert, twin_object, "battery=9.0%")

    assert twin_object.name in explanation
    assert "battery" in explanation.lower()


@pytest.mark.asyncio
async def test_estimate_rul_is_grounded_in_health_score():
    adapter = MockAIAdapter()
    healthy = _twin_object(health_score=95.0)
    degraded = _twin_object(health_score=20.0)

    healthy_rul = await adapter.estimate_rul(healthy, "battery=90%")
    degraded_rul = await adapter.estimate_rul(degraded, "battery=15%")

    assert healthy_rul.remaining_useful_life_days > degraded_rul.remaining_useful_life_days
    assert healthy_rul.twin_object_id == healthy.id
    assert 0.0 <= healthy_rul.confidence <= 1.0


@pytest.mark.asyncio
async def test_answer_question_is_topic_aware():
    adapter = MockAIAdapter()

    battery_answer = await adapter.answer_question("Why did battery temperature spike?", "battery=95%")
    fallback_answer = await adapter.answer_question("What color is the warehouse?", "n/a")

    assert "battery" in battery_answer.lower()
    assert battery_answer != fallback_answer


@pytest.mark.asyncio
async def test_daily_summary_mentions_project_name():
    adapter = MockAIAdapter()
    project = Project(id=uuid.uuid4(), org_id=uuid.uuid4(), name="Acme Distribution Center")

    summary = await adapter.daily_summary(project, "4 robots healthy", "no alerts")

    assert "Acme Distribution Center" in summary
