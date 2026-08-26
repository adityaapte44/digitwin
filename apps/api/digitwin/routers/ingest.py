from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.session import get_db
from digitwin.schemas.sensor import IngestBatch
from digitwin.services import twin_service

router = APIRouter(prefix="/api/v1/ingest", tags=["ingest"])


@router.post("/readings")
async def ingest_readings(batch: IngestBatch, db: AsyncSession = Depends(get_db)) -> dict:
    """Entry point for pushed telemetry. Today the simulator POSTs batches
    here directly; the same `twin_service.ingest_readings` call is what an
    MQTT subscriber bridging real robot topics would invoke later — this
    router is just today's transport.
    """
    written = await twin_service.ingest_readings(db, batch)
    return {"written": written}
