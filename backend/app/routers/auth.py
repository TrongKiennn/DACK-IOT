"""[ID 5] API đăng ký / đăng nhập (không dùng JWT)."""
from fastapi import APIRouter, status

from ..db import DbSession
from ..schemas.auth import AuthOut, LoginIn, RegisterIn, UserOut
from ..services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Tài khoản"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterIn, db: DbSession) -> AuthOut:
    user = await auth_service.register(db, body)
    return AuthOut(message="Đăng ký thành công", user=UserOut.model_validate(user))


@router.post("/login")
async def login(body: LoginIn, db: DbSession) -> AuthOut:
    user = await auth_service.login(db, body)
    return AuthOut(message="Đăng nhập thành công", user=UserOut.model_validate(user))
