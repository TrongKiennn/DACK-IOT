from datetime import datetime
from typing import Literal
# Literal giới hạn giá trị trong một danh sách cho trước
from pydantic import BaseModel, Field

class BuzzerStateIn(BaseModel):
    """Đây là dữ liệu ESP32 gửi lên qua MQTT để báo trạng thái còi"""
    buzzer: Literal["on", "off"] # buzzer: còi đang kêu hay không, giá trị khác on/off bị từ chối.
    muted: bool = False # muted: có đang tạm tắt không.
    remaining: int = Field(default=0, ge=0) # remaining: số giây còn lại trước khi còi kêu lại.
    moisture: float | None = None # moisture: độ ẩm đất lúc đó.
    

class BuzzerStatusOut(BaseModel):
    """Đây là dữ liệu API trả cho Node-RED. unknown là khi ESP32 chưa gửi gì, 
    label là câu tiếng Việt để hiển thị"""
    buzzer: Literal["on", "off", "unknown"]
    muted: bool
    remaining: int
    moisture: float | None
    updated_at: datetime | None
    label: str