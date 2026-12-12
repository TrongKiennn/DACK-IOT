"""[ID 1] Schema độ ẩm không khí."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
# BaseModel là lớp gốc của mọi schema. ConfigDict dùng để cấu hình schema. Field dùng để đặt giới hạn cho giá trị

class AirReadingIn(BaseModel): # Schema cho dữ liệu ESP32 gửi lên qua MQTT
  """Payload ESP32 gửi qua MQTT. Ví dụ: {"humidity": 55.2, "samples": 5}."""
  humidity: float = Field(ge = 0, le = 100) # ge = 0: >= 0, le = 100: <= 100


class AirReadingOut(BaseModel):
  model_config = ConfigDict(from_attributes = True) # Tạo schema trực tiếp từ object AirHumidity của SQLAlchemy
  
