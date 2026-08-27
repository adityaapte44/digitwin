import pytest

from digitwin.config import get_settings
from digitwin.db.models.alert import Alert, AlertSeverity, AlertStatus
from digitwin.db.models.org import Organization, Project
from digitwin.db.models.twin import TwinObject, TwinObjectType
from digitwin.services.exports.storage import _client


async def _seed_project_with_alert(db):
    org = Organization(name="Test Org")
    db.add(org)
    await db.flush()
    project = Project(org_id=org.id, name="Export Test Project", domain="warehouse")
    db.add(project)
    await db.flush()

    robot = TwinObject(
        project_id=project.id, type=TwinObjectType.robot, name="Robot-Export-Test", health_score=55.0, risk_score=20.0
    )
    db.add(robot)
    await db.flush()

    db.add(
        Alert(
            project_id=project.id,
            twin_object_id=robot.id,
            severity=AlertSeverity.warning,
            category="battery",
            title="Battery anomaly on Robot-Export-Test",
            description="battery=7.0% (danger threshold 8.0)",
            status=AlertStatus.open,
        )
    )
    await db.commit()
    return project


@pytest.mark.asyncio
async def test_request_report_generates_and_stores_a_real_pdf(db, client):
    project = await _seed_project_with_alert(db)

    resp = await client.post("/api/v1/exports/report", json={"project_id": str(project.id)})

    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "completed"
    assert body["download_url"] is not None
    assert "digitwin-uploads" in body["download_url"]
    assert f"reports/{project.id}" in body["download_url"]

    # Presigned URLs are signed for a host browser (S3_PUBLIC_URL), not
    # reachable from inside this container — fetch the object directly via
    # the internal client to confirm real PDF bytes actually landed in
    # MinIO, not just that upload_bytes() returned a plausible-looking URL.
    settings = get_settings()
    key = f"reports/{project.id}/{body['job_id']}.pdf"
    obj = _client().get_object(Bucket=settings.s3_bucket, Key=key)
    pdf_bytes = obj["Body"].read()
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 500


@pytest.mark.asyncio
async def test_request_cad_export_is_an_explicit_stub(db, client):
    project = await _seed_project_with_alert(db)

    resp = await client.post("/api/v1/exports/cad", json={"project_id": str(project.id)})

    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "not_implemented"
    assert body["download_url"] is None
