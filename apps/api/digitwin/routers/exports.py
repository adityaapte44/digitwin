import uuid

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/exports", tags=["exports"])

"""STUB. Real plan: /report renders a PDF (WeasyPrint or a headless-browser
render of a dashboard summary route) covering health trends, alerts, and
maintenance history for a date range, uploads it to S3/MinIO, and returns a
signed download URL; /cad exports the current floor plan + twin object
poses as a lightweight scene description (e.g. glTF) for use in external
CAD/BIM tools. Both are wired into the `generate_daily_report` Celery task
seam (see worker/tasks.py) so the scheduling story is real even though
rendering isn't built yet.
"""


class ExportJobResponse(BaseModel):
    job_id: uuid.UUID
    status: str


class ReportRequest(BaseModel):
    project_id: uuid.UUID


class CadExportRequest(BaseModel):
    project_id: uuid.UUID


@router.post("/report", response_model=ExportJobResponse, status_code=202)
async def request_report(payload: ReportRequest) -> ExportJobResponse:
    return ExportJobResponse(job_id=uuid.uuid4(), status="not_implemented")


@router.post("/cad", response_model=ExportJobResponse, status_code=202)
async def request_cad_export(payload: CadExportRequest) -> ExportJobResponse:
    return ExportJobResponse(job_id=uuid.uuid4(), status="not_implemented")
