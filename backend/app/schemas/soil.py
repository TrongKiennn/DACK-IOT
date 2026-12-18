"""[ID 3] Schema độ ẩm đất."""
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

Moisture = Annotated[float, AfterValidator(lambda v: round(v, 1))]


class SoilReadingIn(BaseModel):
    """Payload ESP32 gửi qua MQTT: {"moisture": 35.2, "adc": 2650}."""

    moisture: Moisture = Field(ge=0, le=100)
    adc: int | None = None


class SoilReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    moisture: Moisture
    adc: int | None
    created_at: datetime


class SoilLatestOut(BaseModel):
    moisture: Moisture | None = None
    adc: int | None = None
    created_at: datetime | None = None
    status: str
    threshold: float
