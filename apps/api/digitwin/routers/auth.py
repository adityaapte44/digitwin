from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.models.org import Membership, User
from digitwin.db.session import get_db
from digitwin.deps import get_current_user
from digitwin.schemas.auth import CurrentUser, LoginRequest, LoginResponse, MembershipRead
from digitwin.security import create_access_token, verify_password

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)) -> LoginResponse:
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalars().first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(str(user.id))
    response.set_cookie("session_token", token, httponly=True, samesite="lax", max_age=60 * 60 * 24)
    return LoginResponse(access_token=token)


@router.post("/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie("session_token")
    return {"ok": True}


@router.get("/me", response_model=CurrentUser)
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> CurrentUser:
    result = await db.execute(select(Membership).where(Membership.user_id == user.id))
    memberships = result.scalars().all()
    return CurrentUser(
        id=user.id,
        email=user.email,
        memberships=[MembershipRead(project_id=m.project_id, role=m.role) for m in memberships],
    )
