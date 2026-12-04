from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.internal.agents.schemas import AgentResponse
from app.internal.users.schemas import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class AgentAuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    agent: AgentResponse


class AgentSignupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserSignupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class CurrentPrincipalResponse(BaseModel):
    actor_type: Literal["user", "agent"]
    user: UserResponse | None = None
    agent: AgentResponse | None = None


class Session(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    account_type: Literal["user", "agent"] = "user"


class ChangePasswordAfterCreateAccount(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self) -> "ChangePasswordAfterCreateAccount":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self
