import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.session import get_db
from digitwin.schemas.project import ProjectRead
from digitwin.schemas.twin import TwinObjectCreate, TwinObjectRead
from digitwin.services import twin_service

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.get("", response_model=list[ProjectRead])
async def list_projects(db: AsyncSession = Depends(get_db)) -> list[ProjectRead]:
    return await twin_service.list_projects(db)


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ProjectRead:
    return await twin_service.get_project(db, project_id)


@router.get("/{project_id}/twins", response_model=list[TwinObjectRead])
async def list_twins(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> list[TwinObjectRead]:
    return await twin_service.list_twin_objects(db, project_id)


@router.post("/{project_id}/twins", response_model=TwinObjectRead, status_code=201)
async def create_twin(
    project_id: uuid.UUID, payload: TwinObjectCreate, db: AsyncSession = Depends(get_db)
) -> TwinObjectRead:
    return await twin_service.create_twin_object(db, project_id, payload)
