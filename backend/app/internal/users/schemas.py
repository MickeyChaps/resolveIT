from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    department_id: int | None = None


class UserUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=255)
    last_name: str | None = Field(default=None, min_length=1, max_length=255)
    department_id: int | None = None


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    department_id: int | None
    is_active: bool
    date_created: datetime
    date_updated: datetime | None


class UserSignUpRequest(UserCreate):
    pass


class UserSignUpResponse(UserResponse):
    pass


class UpdateUser(UserUpdate):
    pass


class ChangePassword(PasswordChange):
    pass


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str
