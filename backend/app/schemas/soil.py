"""[ID 3] Schema độ ẩm đất."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SoilReadingIn(BaseModel):
    """Payload ESP32 gửi qua MQTT: {"moisture": 35.2, "adc": 2650, "samples": 6}."""

    moisture: float = Field(ge=0, le=100)
    adc: int | None = None


class SoilReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    moisture: float
    adc: int | None
    created_at: datetime


class SoilLatestOut(BaseModel):
    moisture: float | None = None
    adc: int | None = None
    created_at: datetime | None = None
    status: str
    threshold: float
