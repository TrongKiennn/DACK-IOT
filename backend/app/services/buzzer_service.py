"""[ID 7] Nghiệp vụ còi nhắc tưới nước (trạng thái giữ trong bộ nhớ)."""

import logging
import threading
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from ..config import settings
from ..exceptions import AppError
from ..mqtt_client import mqtt_service
from ..schemas.buzzer import BuzzerStateIn, BuzzerStatusOut

log = logging.getLogger("buzzer")

TOPIC_BUZZER_STATE = settings.topic("buzzer/state") # ESP32 → BE
TOPIC_BUZZER_CMD = settings.topic("buzzer/cmd") # BE → ESP32

# handle_state chạy trên thread của paho, API chạy trên thread khác -> cần lock
_lock = threading.Lock() # MQTT và API chạy trên hai luồng khác nhau, _lock ngăn chúng đọc và ghi cùng lúc
_state: dict[str, Any] = { # _state giữ trạng thái mới nhất
    "buzzer": "unknown",
    "muted": False,
    "remaining": 0,
    "moisture": None,
    "updated_at": None,
}

def handle_state(payload: Any) -> None:
    """ESP32 publish trạng thái còi -> lưu vào bộ nhớ để FE hỏi qua API."""
    try:
        data = BuzzerStateIn.model_validate(payload)
    except ValidationError:
        log.warning("Bỏ qua trạng thái còi không hợp lệ: %r", payload)
        return # Kiểm tra dữ liệu, sai thì ghi cảnh báo rồi bỏ qua. Hàm này không cần async vì không ghi DB
    with _lock:
        _state.update(data.model_dump())
        # model_dump() đổi schema thành dict để chép vào _state, kèm thời điểm nhận
        _state["updated_at"] = datetime.now(timezone.utc)

def register_mqtt() -> None:
    mqtt_service.on(TOPIC_BUZZER_STATE, handle_state)
    # Có tin ở buzzer/state thì gọi handle_state

def buzzer_label(buzzer: str, muted: bool, remaining: int) -> str:
    """Đổi trạng thái thành câu hiển thị"""
    if buzzer == "unknown":
        return "Chưa có dữ liệu từ ESP32"
    if buzzer == "on":
        return "Đang kêu"
    if muted:
        return f"Tạm tắt, còn {remaining} giây"
    return "Tắt"

def get_status() -> BuzzerStatusOut:
    """Chép _state ra bản riêng rồi thả khóa ngay, sau đó mới đóng gói"""
    with _lock:
        data = dict(_state)
    label = buzzer_label(data["buzzer"], data["muted"], data["remaining"])
    return BuzzerStatusOut(**data, label=label)

def mute() -> None:
    """FE bấm nút "Tắt còi" -> publish lệnh tạm tắt xuống ESP32."""
    if not mqtt_service.connected:
        raise AppError("Backend chưa kết nối được MQTT broker", status_code=503)
    command = {"action": "mute", "seconds": settings.BUZZER_MUTE_SECONDS}
    if not mqtt_service.publish(TOPIC_BUZZER_CMD, command):
        raise AppError("Gửi lệnh MQTT thất bại", status_code=502)