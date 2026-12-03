"""[ID 2] Schema LED cảnh báo độ ẩm không khí."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class LedStateIn(BaseModel):
    """Payload ESP32 gửi qua MQTT: {"led": "on", "muted": false, "humidity": 35.2, "threshold": 40}."""

    led: Literal["on", "off"] | None = None
    muted: bool = False
    humidity: float | None = None
    threshold: float | None = None


class LedStatusOut(BaseModel):
    led: Literal["on", "off", "unknown"]
    muted: bool
    humidity: float | None
    threshold: float
    updated_at: datetime | None
    label: str
