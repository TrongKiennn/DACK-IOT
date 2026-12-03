"""[ID 2] Nghiệp vụ đèn LED cảnh báo độ ẩm không khí (trạng thái giữ trong bộ nhớ)."""
import threading
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from ..config import settings
from ..exceptions import AppError
from ..mqtt_client import mqtt_service
from ..schemas.led import LedStateIn, LedStatusOut

TOPIC_LED_STATE = settings.topic("led/state")
TOPIC_LED_CMD = settings.topic("led/cmd")

# handle_state chạy trên thread của paho, API chạy trên event loop -> cần lock
_lock = threading.Lock()
_state: dict[str, Any] = {
    "led": "unknown",
    "muted": False,
    "humidity": None,
    "threshold": settings.AIR_HUMIDITY_THRESHOLD,
    "updated_at": None,
}


def handle_state(payload: Any) -> None:
    """ESP32 publish trạng thái LED -> lưu vào bộ nhớ để FE hỏi qua API."""
    try:
        data = LedStateIn.model_validate(payload)
    except ValidationError:
        return
    with _lock:
        if data.led is not None:
            _state["led"] = data.led
        _state["muted"] = data.muted
        if "humidity" in data.model_fields_set:
            _state["humidity"] = data.humidity
        if data.threshold is not None:
            _state["threshold"] = data.threshold
        _state["updated_at"] = datetime.now(timezone.utc)


def register_mqtt() -> None:
    mqtt_service.on(TOPIC_LED_STATE, handle_state)


def get_status() -> LedStatusOut:
    with _lock:
        data = dict(_state)
    if data["led"] == "on":
        label = f"Sáng (độ ẩm < {data['threshold']:g}%)"
    elif data["led"] == "off":
        label = "Đã tắt (người dùng tắt)" if data["muted"] else "Tắt"
    else:
        label = "Chưa có dữ liệu từ ESP32"
    return LedStatusOut(**data, label=label)


def turn_off() -> None:
    """FE bấm nút "Tắt cảnh báo" -> publish lệnh xuống ESP32."""
    if not mqtt_service.connected:
        raise AppError("Backend chưa kết nối được MQTT broker", status_code=503)
    if not mqtt_service.publish(TOPIC_LED_CMD, {"action": "off"}):
        raise AppError("Gửi lệnh MQTT thất bại", status_code=502)
