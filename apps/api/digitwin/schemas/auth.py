import uuid

from pydantic import BaseModel, EmailStr

from digitwin.db.models.org import Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CurrentUser(BaseModel):
    id: uuid.UUID
    email: str
    memberships: list["MembershipRead"] = []


class MembershipRead(BaseModel):
    project_id: uuid.UUID
    role: Role
