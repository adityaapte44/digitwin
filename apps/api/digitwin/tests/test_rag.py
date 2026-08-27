import pytest

from digitwin.db.models.org import Organization, Project

BATTERY_PARAGRAPH = (
    "Battery maintenance procedure: inspect the battery pack every 90 days for "
    "swelling or corrosion. Replace the battery if voltage drops below 20 percent "
    "under load."
)
LIDAR_PARAGRAPH = (
    "LiDAR calibration steps: mount the calibration target 2 meters from the "
    "sensor, run the calibration utility, and verify point cloud alignment "
    "against the reference grid."
)
FIXTURE_DOC = f"{BATTERY_PARAGRAPH}\n\n{LIDAR_PARAGRAPH}"


async def _seed_project(db):
    org = Organization(name="Test Org")
    db.add(org)
    await db.flush()
    project = Project(org_id=org.id, name="Test Project", domain="warehouse")
    db.add(project)
    await db.flush()
    await db.commit()
    return project


@pytest.mark.asyncio
async def test_upload_document_chunks_and_stores(db, client):
    project = await _seed_project(db)

    resp = await client.post(
        "/api/v1/rag/documents",
        data={"project_id": str(project.id)},
        files={"file": ("maintenance_manual.txt", FIXTURE_DOC.encode("utf-8"), "text/plain")},
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["filename"] == "maintenance_manual.txt"
    assert body["chunk_count"] == 2  # one chunk per paragraph


@pytest.mark.asyncio
async def test_upload_rejects_non_utf8_binary_content(db, client):
    project = await _seed_project(db)

    resp = await client.post(
        "/api/v1/rag/documents",
        data={"project_id": str(project.id)},
        files={"file": ("scan.bin", b"\xff\xfe\x00\x01binary", "application/octet-stream")},
    )

    assert resp.status_code == 415


@pytest.mark.asyncio
async def test_query_retrieves_the_relevant_chunk_not_the_unrelated_one(db, client):
    project = await _seed_project(db)
    await client.post(
        "/api/v1/rag/documents",
        data={"project_id": str(project.id)},
        files={"file": ("maintenance_manual.txt", FIXTURE_DOC.encode("utf-8"), "text/plain")},
    )

    resp = await client.post(
        "/api/v1/rag/query",
        json={"project_id": str(project.id), "question": "How do I calibrate the lidar sensor alignment?"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "mock"
    assert body["sources"] == ["maintenance_manual.txt"]
    assert "calibration" in body["chunks"][0]["text"].lower()
    assert "battery" not in body["chunks"][0]["text"].lower()


@pytest.mark.asyncio
async def test_query_with_no_documents_returns_honest_empty_result(db, client):
    project = await _seed_project(db)

    resp = await client.post(
        "/api/v1/rag/query", json={"project_id": str(project.id), "question": "Anything on file?"}
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["chunks"] == []
    assert body["sources"] == []
    assert "no documents" in body["answer"].lower()
