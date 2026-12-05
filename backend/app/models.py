"""Model SQLAlchemy (tương ứng các bảng PostgreSQL)."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class User(Base):
    """[ID 5] Tài khoản người dùng (mật khẩu lưu dạng hash bcrypt)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SoilMoisture(Base):
    """[ID 3] Độ ẩm đất do ESP32 gửi lên mỗi phút."""

    __tablename__ = "soil_moisture"
    __table_args__ = (
        CheckConstraint(
            "moisture BETWEEN 0 AND 100", name="soil_moisture_moisture_check"
        ),
        Index("idx_soil_moisture_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    moisture: Mapped[float] = mapped_column(Float(precision=24))  # REAL
    adc: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
