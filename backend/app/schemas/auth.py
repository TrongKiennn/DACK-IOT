"""[ID 5] Schema đăng ký / đăng nhập."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RegisterIn(BaseModel):
    email: str
    password: str
    confirm_password: str


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: datetime


class AuthOut(BaseModel):
    ok: bool = True
    message: str
    user: UserOut
