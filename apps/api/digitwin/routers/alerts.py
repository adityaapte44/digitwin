import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.models.alert import Alert, AlertStatus
from digitwin.db.session import get_db
from digitwin.schemas.alert import AlertRead, AlertStatusUpdate

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRead])
async def list_alerts(
    project_id: uuid.UUID,
    status: AlertStatus | None = Query(default=None),
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
) -> list[AlertRead]:
    query = select(Alert).where(Alert.project_id == project_id).order_by(Alert.created_at.desc()).limit(limit)
    if status is not None:
        query = query.where(Alert.status == status)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.patch("/{alert_id}", response_model=AlertRead)
async def update_alert_status(
    alert_id: uuid.UUID, payload: AlertStatusUpdate, db: AsyncSession = Depends(get_db)
) -> AlertRead:
    alert = await db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = payload.status
    if payload.status == AlertStatus.resolved:
        alert.resolved_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(alert)
    return alert
