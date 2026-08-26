import uuid

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.models.org import Membership, Role, User
from digitwin.db.session import get_db
from digitwin.security import decode_access_token

ROLE_RANK = {Role.viewer: 0, Role.operator: 1, Role.engineer: 2, Role.admin: 3}


async def get_current_user(
    session_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if session_token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user_id = decode_access_token(session_token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    user = await db.get(User, uuid.UUID(user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_role(min_role: Role):
    async def _check(
        project_id: uuid.UUID,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        result = await db.execute(
            select(Membership).where(Membership.user_id == user.id, Membership.project_id == project_id)
        )
        membership = result.scalars().first()
        if membership is None or ROLE_RANK[membership.role] < ROLE_RANK[min_role]:
            raise HTTPException(status_code=403, detail=f"Requires role >= {min_role.value}")
        return user

    return _check
