from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import Priority, Role, Status


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- Users ----
class UserOut(ORM):
    id: int
    email: EmailStr
    full_name: str
    role: Role
    department: str | None
    is_active: bool
    created_at: datetime


class UserBrief(ORM):
    id: int
    full_name: str
    email: EmailStr
    role: Role


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=6, max_length=128)
    role: Role = Role.employee
    department: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    password: str | None = Field(default=None, min_length=6, max_length=128)
    role: Role | None = None
    department: str | None = None
    is_active: bool | None = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---- Tickets ----
class CommentOut(ORM):
    id: int
    body: str
    is_internal: bool
    created_at: datetime
    author: UserBrief


class CommentCreate(BaseModel):
    body: str = Field(min_length=1)
    is_internal: bool = False


class TicketCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1)
    category: str = "General"
    priority: Priority = Priority.medium


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    category: str | None = None
    status: Status | None = None
    priority: Priority | None = None
    assignee_id: int | None = None
    unassign: bool = False


class TicketOut(ORM):
    id: int
    title: str
    description: str
    category: str
    status: Status
    priority: Priority
    created_at: datetime
    updated_at: datetime
    first_response_due: datetime
    resolution_due: datetime
    first_responded_at: datetime | None
    resolved_at: datetime | None
    requester: UserBrief
    assignee: UserBrief | None
    response_breached: bool = False
    resolution_breached: bool = False


class TicketDetail(TicketOut):
    comments: list[CommentOut] = []


class TicketPage(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int


# ---- Audit ----
class AuditOut(ORM):
    id: int
    action: str
    entity_type: str
    entity_id: int | None
    details: str | None
    created_at: datetime
    user: UserBrief | None


class AuditPage(BaseModel):
    items: list[AuditOut]
    total: int
    page: int
    page_size: int
