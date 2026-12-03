from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.internal.shared.schemas import Role, Status


class AgentCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    department_id: int | None = None
    role: Role = Role.JUNIOR_AGENT


class AgentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=255)
    last_name: str | None = Field(default=None, min_length=1, max_length=255)
    department_id: int | None = None
    role: Role | None = None


class AgentPasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    department_id: int | None
    role: Role
    is_active: bool
    date_created: datetime
    date_updated: datetime | None


class AgentLoginRequest(BaseModel):
    email: EmailStr
    password: str


class AgentLoginResponse(BaseModel):
    access_token: str
    token_type: str
    agent: AgentResponse


class AgentCommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=255)


class AgentTicketAssign(BaseModel):
    assigned_agent_id: int


class AgentTicketStatusUpdate(BaseModel):
    status: Status


class AgentCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    agent_comments_id: int
    content: str
    date_created: datetime
