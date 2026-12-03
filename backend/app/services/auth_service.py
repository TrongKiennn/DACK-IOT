"""[ID 5] Nghiệp vụ đăng ký / đăng nhập."""
import asyncio
import logging
import re

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..exceptions import AppError
from ..models import User
from ..repositories.user_repository import UserRepository
from ..schemas.auth import LoginIn, RegisterIn
from ..security import get_password_hash, verify_password

log = logging.getLogger("auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 6


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


async def register(db: AsyncSession, data: RegisterIn) -> User:
    email = normalize_email(data.email)
    if not EMAIL_RE.match(email) or len(email) > 255:
        raise AppError("Email không hợp lệ")
    if len(data.password) < MIN_PASSWORD_LEN:
        raise AppError(f"Mật khẩu phải có ít nhất {MIN_PASSWORD_LEN} ký tự")
    if data.password != data.confirm_password:
        raise AppError("Mật khẩu nhập lại không khớp")

    # bcrypt tốn CPU (~0.2s) -> chạy ở thread riêng để không chặn event loop
    password_hash = await asyncio.to_thread(get_password_hash, data.password)
    try:
        user = await UserRepository(db).create(email, password_hash)
    except IntegrityError:
        raise AppError("Email đã được đăng ký", status_code=409) from None
    log.info("Đăng ký tài khoản mới: %s", email)
    return user


async def login(db: AsyncSession, data: LoginIn) -> User:
    email = normalize_email(data.email)
    user = await UserRepository(db).get_by_email(email)
    if user is None or not await asyncio.to_thread(verify_password, data.password, user.password_hash):
        raise AppError("Email hoặc mật khẩu không đúng", status_code=401)
    log.info("Đăng nhập: %s", email)
    return user
