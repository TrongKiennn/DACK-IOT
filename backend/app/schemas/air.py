"""[ID 1] Schema độ ẩm không khí."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
# BaseModel là lớp gốc của mọi schema. ConfigDict dùng để cấu hình schema. Field dùng để đặt giới hạn cho giá trị
from typing import Annotated
from pydantic import AfterValidator, BaseModel, ConfigDict, Field
# AfterValidator chạy thêm một hàm sau khi Pydantic kiểm tra kiểu xong

Humidity = Annotated[float, AfterValidator(lambda v: round(v, 1))]
"""Tạo kiểu Humidity, là float được làm tròn 1 chữ số. Sau đó đổi 2 dòng:

Trong AirReadingOut: humidity: Humidity
Trong AirLatestOut: humidity: Humidity | None = None"""

class AirReadingIn(BaseModel): # Schema cho dữ liệu ESP32 gửi lên qua MQTT
    """Payload ESP32 gửi qua MQTT. Ví dụ: {"humidity": 55.2, "samples": 5}."""
    humidity: float = Field(ge = 0, le = 100) # ge = 0: >= 0, le = 100: <= 100


class AirReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes = True) # Tạo schema trực tiếp từ object AirHumidity của SQLAlchemy
    humidity: float
    created_at: datetime # Tra về 2 giá trị độ ẩm và thời điểm đo


class AirLatestOut(BaseModel): # Schema cho API giá trị mới nhất, dùng cho gauge
    humidity: float | None = None
    created_at: datetime | None = None # Để là None khi DB chưa có dữ liệu, để API vẫn trả về bình thường chứ không lỗi.
    status: str # Chuỗi trạng thái để hiển thị, ví dụ: "Không khí khô"
    threshold: float # Ngưỡng 40%, lấy từ AIR_HUMIDITY_THRESHOLD trong .env. Gửi kèm để giao diện biết ngưỡng.
