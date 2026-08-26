import pytest

from digitwin.db.models.org import Organization, Project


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
async def test_create_and_list_twin_objects(db, client):
    project = await _seed_project(db)

    create_resp = await client.post(
        f"/api/v1/projects/{project.id}/twins",
        json={"type": "robot", "name": "Robot-A", "pose": {"x": 1, "y": 2, "z": 0, "yaw": 0}},
    )
    assert create_resp.status_code == 201
    twin_id = create_resp.json()["id"]
    assert create_resp.json()["health_score"] == 100.0

    list_resp = await client.get(f"/api/v1/projects/{project.id}/twins")
    assert list_resp.status_code == 200
    names = [t["name"] for t in list_resp.json()]
    assert "Robot-A" in names

    patch_resp = await client.patch(f"/api/v1/twins/{twin_id}", json={"health_score": 42.0})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["health_score"] == 42.0


@pytest.mark.asyncio
async def test_get_missing_twin_returns_404(client):
    resp = await client.get("/api/v1/twins/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
