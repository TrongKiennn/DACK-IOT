"""[ID 5] Đăng ký / đăng nhập (không dùng JWT): mật khẩu hash PBKDF2, lưu PostgreSQL."""
import logging
import re
from typing import Any, Dict, List

import psycopg
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from .. import db
from ..security import hash_password, verify_password

log = logging.getLogger("auth")
router = APIRouter(prefix="/api/auth", tags=["Tài khoản"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 6


class RegisterIn(BaseModel):
    email: str
    password: str
    confirm_password: str


class LoginIn(BaseModel):
    email: str
    password: str


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def get_registered_emails() -> List[str]:
    """Email của tất cả người dùng đã đăng ký (dùng để gửi thông báo)."""
    return [r["email"] for r in db.fetch_all("SELECT email FROM users ORDER BY id")]


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn) -> Dict[str, Any]:
    email = _normalize_email(body.email)
    if not EMAIL_RE.match(email) or len(email) > 255:
        raise HTTPException(status_code=400, detail="Email không hợp lệ")
    if len(body.password) < MIN_PASSWORD_LEN:
        raise HTTPException(status_code=400, detail=f"Mật khẩu phải có ít nhất {MIN_PASSWORD_LEN} ký tự")
    if body.password != body.confirm_password:
        raise HTTPException(status_code=400, detail="Mật khẩu nhập lại không khớp")

    try:
        row = db.execute(
            "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id, email, created_at",
            (email, hash_password(body.password)),
        )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Email đã được đăng ký")
    except psycopg.Error as exc:
        log.exception("Lỗi database khi đăng ký")
        raise HTTPException(status_code=503, detail="Không truy cập được database") from exc

    log.info("Đăng ký tài khoản mới: %s", email)
    return {"ok": True, "message": "Đăng ký thành công", "user": row}


@router.post("/login")
def login(body: LoginIn) -> Dict[str, Any]:
    email = _normalize_email(body.email)
    try:
        row = db.fetch_one("SELECT id, email, password_hash, created_at FROM users WHERE email = %s", (email,))
    except psycopg.Error as exc:
        log.exception("Lỗi database khi đăng nhập")
        raise HTTPException(status_code=503, detail="Không truy cập được database") from exc

    if row is None or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Email hoặc mật khẩu không đúng")

    log.info("Đăng nhập: %s", email)
    return {"ok": True, "message": "Đăng nhập thành công",
            "user": {"id": row["id"], "email": row["email"], "created_at": row["created_at"]}}
