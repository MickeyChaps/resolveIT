from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.internal.shared.schemas import Category, Priority, Status


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)
    category: Category
    priority: Priority = Priority.MEDIUM


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=5)
    category: Category | None = None
    priority: Priority | None = None
    status: Status | None = None
    assigned_agent_id: int | None = None


class TicketStatusUpdate(BaseModel):
    status: Status


class TicketAssign(BaseModel):
    assigned_agent_id: int


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    category: Category
    priority: Priority
    status: Status
    requester_id: int
    assigned_agent_id: int | None = None
    assigned_agent_name: str | None = None
    date_created: datetime
    date_updated: datetime | None = None
    resolved_date: datetime | None = None
