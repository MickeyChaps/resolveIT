from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    ConfigDict,
    field_serializer,
)

class UserBase(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    department: str

    @field_serializer("first_name")
    def serialize_first_name(self, first_name: str) -> str:
        if not first_name:
            return first_name
        return first_name.capitalize()

    @field_serializer("last_name")
    def serialize_last_name(self, last_name: str) -> str:
        if not last_name:
            return last_name
        return last_name.capitalize()


class UserSignUpRequest(UserBase):
    password: str

class UserSignUpResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    is_active: bool

class UpdateUser(BaseModel):
    first_name: str
    last_name: str

class ChangePassword(BaseModel):
    old_password: str
    new_password: str

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserLoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserSignUpResponse

