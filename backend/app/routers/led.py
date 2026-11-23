"""[ID 2] Đèn LED cảnh báo độ ẩm không khí."""
import threading
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from ..config import settings
from ..mqtt_client import mqtt_service

router = APIRouter(prefix="/api/led", tags=["LED cảnh báo"])

TOPIC_LED_STATE = settings.topic("led/state")
TOPIC_LED_CMD = settings.topic("led/cmd")

_lock = threading.Lock()
_state: Dict[str, Any] = {
    "led": "unknown",
    "muted": False,
    "humidity": None,
    "threshold": settings.AIR_HUMIDITY_THRESHOLD,
    "updated_at": None,
}


def handle_led_state(payload: Any) -> None:
    """ESP32 publish trạng thái LED -> lưu vào bộ nhớ để FE hỏi qua API."""
    if not isinstance(payload, dict):
        return
    with _lock:
        if payload.get("led") in ("on", "off"):
            _state["led"] = payload["led"]
        _state["muted"] = bool(payload.get("muted", False))
        if "humidity" in payload:
            _state["humidity"] = payload["humidity"]
        if "threshold" in payload:
            _state["threshold"] = payload["threshold"]
        _state["updated_at"] = datetime.now(timezone.utc).isoformat()


def register_mqtt() -> None:
    mqtt_service.on(TOPIC_LED_STATE, handle_led_state)


@router.get("/status")
def get_led_status() -> Dict[str, Any]:
    with _lock:
        data = dict(_state)
    if data["led"] == "on":
        data["label"] = f"Sáng (độ ẩm < {data['threshold']:g}%)"
    elif data["led"] == "off":
        data["label"] = "Đã tắt (người dùng tắt)" if data["muted"] else "Tắt"
    else:
        data["label"] = "Chưa có dữ liệu từ ESP32"
    return data


@router.post("/off")
def turn_off_led() -> Dict[str, Any]:
    """FE bấm nút "Tắt cảnh báo" -> publish lệnh xuống ESP32."""
    if not mqtt_service.connected:
        raise HTTPException(status_code=503, detail="Backend chưa kết nối được MQTT broker")
    ok = mqtt_service.publish(TOPIC_LED_CMD, {"action": "off"})
    if not ok:
        raise HTTPException(status_code=502, detail="Gửi lệnh MQTT thất bại")
    return {"ok": True, "message": "Đã gửi lệnh tắt cảnh báo xuống thiết bị"}
