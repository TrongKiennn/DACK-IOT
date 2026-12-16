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


class AirHumidity(Base):
    """[ID 1] Độ ẩm không khí do ESP32 gửi lên mỗi 5 giây."""
    __tablename__ = "air_humidity" # Tên bảng của chức năng đo độ ẩm không khí trong PostgreSQL
    __table_args__ = ( # Tuple chứa các ràng buộc và index của bảng
        CheckConstraint("humidity BETWEEN 0 AND 100", name = "air_humidity_humidity_check"),
        # Độ ẩm nằm trong khoảng 0-100, nếu sai PostgreSQL sẽ từ chối, name là tên của ràng buộc
        Index("idx_air_humidity_created_at", "created_at"), # Tạo index trên cột created_at. Bảng này cứ 5s sẽ thêm 1 dòng
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key = True) # Cột khóa chính, dùng BigInteger vì số dòng trong bảng tăng nhanh
    humidity: Mapped[float] = mapped_column(Float(precision = 24)) # Cột độ ẩm, đơn vị %
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone = True), server_default = func.now()
        # Thời điểm ghi, có kèm múi giờ. server_default=func.now() để PostgreSQL tự điền giờ hiện tại
    )
