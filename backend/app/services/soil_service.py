"""[ID 3] Nghiệp vụ độ ẩm đất: nhận từ ESP32 qua MQTT, lưu DB, cung cấp dữ liệu cho FE."""
import logging
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import AsyncSessionLocal
from ..models import SoilMoisture
from ..mqtt_client import mqtt_service
from ..repositories.soil_repository import SoilRepository
from ..schemas.soil import SoilLatestOut, SoilReadingIn

log = logging.getLogger("soil")

TOPIC_SOIL = settings.topic("soil/moisture")

# Các hàm được gọi sau khi lưu 1 bản ghi mới (vd: kiểm tra gửi email)
_listeners: list[Callable[[float], None]] = []


def add_listener(fn: Callable[[float], None]) -> None:
    _listeners.append(fn)


def soil_status(moisture: float | None) -> str:
    if moisture is None:
        return "Chưa có dữ liệu"
    if moisture < settings.SOIL_MOISTURE_THRESHOLD:
        return "Đất khô, cần tưới"
    return "Độ ẩm ổn định"


async def handle_mqtt_message(payload: Any) -> None:
    if isinstance(payload, (int, float)):
        payload = {"moisture": payload}
    try:
        reading = SoilReadingIn.model_validate(payload)
    except ValidationError:
        log.warning("Bỏ qua dữ liệu độ ẩm đất không hợp lệ: %r", payload)
        return
    moisture = round(reading.moisture, 1)

    async with AsyncSessionLocal() as db:
        await SoilRepository(db).create(moisture, reading.adc)
    log.info("Lưu độ ẩm đất %.1f%% (adc=%s)", moisture, reading.adc)

    for fn in _listeners:
        try:
            fn(moisture)
        except Exception:
            log.exception("Lỗi listener độ ẩm đất")


def register_mqtt() -> None:
    mqtt_service.on(TOPIC_SOIL, handle_mqtt_message)


async def get_latest(db: AsyncSession) -> SoilLatestOut:
    row = await SoilRepository(db).latest()
    return SoilLatestOut(
        moisture=row.moisture if row else None,
        adc=row.adc if row else None,
        created_at=row.created_at if row else None,
        status=soil_status(row.moisture if row else None),
        threshold=settings.SOIL_MOISTURE_THRESHOLD,
    )


async def get_history(db: AsyncSession, limit: int) -> list[SoilMoisture]:
    return await SoilRepository(db).history(limit)
