from pydantic import BaseModel, EmailStr

from app.internal.users.schemas import UserResponse

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class Session(BaseModel):
    access_token: str
    token_type: str
    user_email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    confirm_password: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ChangePasswordAfterCreateAccount(BaseModel):
    new_password: str
    confirm_password: str
    