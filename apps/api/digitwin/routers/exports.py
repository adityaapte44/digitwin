import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from digitwin.db.models.alert import Alert
from digitwin.db.session import get_db
from digitwin.services.exports.pdf import generate_report_pdf
from digitwin.services.exports.storage import upload_bytes
from digitwin.services.twin_service import get_project, list_twin_objects

router = APIRouter(prefix="/api/v1/exports", tags=["exports"])

"""/report is real: pulls twin/health/alert data, renders a PDF (reportlab
— see services/exports/pdf.py), uploads it to S3/MinIO, and returns a real
presigned download URL. /cad remains an explicit stub (status field says
so) — exporting the floor plan + twin poses as a lightweight scene
description (e.g. glTF) for external CAD/BIM tools is real work with no
"lowest effort" version worth faking. Slack/email/voice alerting from the
original spec's bonus list have no endpoint here at all — not even a
stub — since nothing in this slice sends outbound notifications yet; see
docs/ARCHITECTURE.md for the honest accounting.
"""


class ExportJobResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    download_url: str | None = None


class ReportRequest(BaseModel):
    project_id: uuid.UUID


class CadExportRequest(BaseModel):
    project_id: uuid.UUID


@router.post("/report", response_model=ExportJobResponse, status_code=201)
async def request_report(payload: ReportRequest, db: AsyncSession = Depends(get_db)) -> ExportJobResponse:
    project = await get_project(db, payload.project_id)
    twins = await list_twin_objects(db, payload.project_id)

    since = datetime.now(timezone.utc) - timedelta(hours=24)
    alerts = (
        await db.execute(
            select(Alert)
            .where(Alert.project_id == payload.project_id, Alert.created_at >= since)
            .order_by(Alert.created_at.desc())
        )
    ).scalars().all()

    pdf_bytes = await run_in_threadpool(generate_report_pdf, project, twins, list(alerts))

    job_id = uuid.uuid4()
    key = f"reports/{payload.project_id}/{job_id}.pdf"
    download_url = await run_in_threadpool(upload_bytes, key, pdf_bytes, "application/pdf")

    return ExportJobResponse(job_id=job_id, status="completed", download_url=download_url)


@router.post("/cad", response_model=ExportJobResponse, status_code=202)
async def request_cad_export(payload: CadExportRequest) -> ExportJobResponse:
    return ExportJobResponse(job_id=uuid.uuid4(), status="not_implemented")
