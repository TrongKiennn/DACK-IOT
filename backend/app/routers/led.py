"""[ID 2] API đèn LED cảnh báo độ ẩm không khí."""
from fastapi import APIRouter

from ..schemas.common import MessageOut
from ..schemas.led import LedStatusOut
from ..services import led_service

router = APIRouter(prefix="/api/led", tags=["LED cảnh báo"])


@router.get("/status")
def get_led_status() -> LedStatusOut:
    return led_service.get_status()


@router.post("/off")
def turn_off_led() -> MessageOut:
    """FE bấm nút "Tắt cảnh báo" -> publish lệnh xuống ESP32."""
    led_service.turn_off()
    return MessageOut(message="Đã gửi lệnh tắt cảnh báo xuống thiết bị")
