import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.agents.graph import run_agent_graph
from digitwin.db.models.alert import Alert, AlertStatus
from digitwin.db.models.twin import TwinObject
from digitwin.db.session import get_db
from digitwin.schemas.ai import AskRequest, AskResponse, DailySummaryResponse, RULEstimate
from digitwin.services.ai.adapter import get_ai_adapter
from digitwin.services.twin_service import get_project, get_readings_summary, list_twin_objects

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


@router.post("/ask", response_model=AskResponse)
async def ask(payload: AskRequest, db: AsyncSession = Depends(get_db)) -> AskResponse:
    ai = get_ai_adapter()
    if payload.twin_object_id is not None:
        context = await get_readings_summary(db, payload.twin_object_id)
    else:
        twins = await list_twin_objects(db, payload.project_id)
        context = "; ".join(f"{t.name}: health={t.health_score:.0f}, risk={t.risk_score:.0f}" for t in twins)

    answer = await ai.answer_question(payload.question, context)
    return AskResponse(answer=answer, mode=ai.mode, sources=[])


@router.post("/agents/ask", response_model=AskResponse)
async def agents_ask(payload: AskRequest, db: AsyncSession = Depends(get_db)) -> AskResponse:
    """Same question-answering contract as /ai/ask, but routed through the
    full 8-node agent graph (agents/graph.py) instead of a single adapter
    call — exercises Vision/Sensor/Maintenance/Prediction's real DB
    queries and Coordinator's synthesis. Prefer /ai/ask for the simple
    case; this exists so the graph is reachable through the running app,
    not just a standalone script.
    """
    ai = get_ai_adapter()
    context = ""
    if payload.twin_object_id is None:
        twins = await list_twin_objects(db, payload.project_id)
        context = "; ".join(f"{t.name}: health={t.health_score:.0f}, risk={t.risk_score:.0f}" for t in twins)

    result = await run_agent_graph(
        db,
        str(payload.project_id),
        payload.question,
        str(payload.twin_object_id) if payload.twin_object_id else None,
        context,
    )
    return AskResponse(answer=result.get("final_answer", ""), mode=ai.mode, sources=[])


@router.get("/insights/{twin_id}", response_model=RULEstimate)
async def get_insights(twin_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> RULEstimate:
    twin_object = await db.get(TwinObject, twin_id)
    if twin_object is None:
        raise HTTPException(status_code=404, detail="Twin object not found")

    ai = get_ai_adapter()
    readings_summary = await get_readings_summary(db, twin_id)
    return await ai.estimate_rul(twin_object, readings_summary)


@router.post("/summary", response_model=DailySummaryResponse)
async def daily_summary(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> DailySummaryResponse:
    project = await get_project(db, project_id)
    twins = await list_twin_objects(db, project_id)
    fleet_summary = "; ".join(f"{t.name}: health={t.health_score:.0f}" for t in twins) or "no twin objects"

    since = datetime.now(timezone.utc) - timedelta(hours=24)
    alerts = (
        await db.execute(
            select(Alert).where(Alert.project_id == project_id, Alert.created_at >= since)
        )
    ).scalars().all()
    open_count = sum(1 for a in alerts if a.status != AlertStatus.resolved)
    alerts_summary = f"{len(alerts)} alerts total, {open_count} still open" if alerts else "no alerts"

    ai = get_ai_adapter()
    summary = await ai.daily_summary(project, fleet_summary, alerts_summary)
    return DailySummaryResponse(project_id=project_id, summary=summary, mode=ai.mode)
