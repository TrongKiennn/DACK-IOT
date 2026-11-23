"""[ID 3] Độ ẩm đất: nhận từ ESP32 qua MQTT, lưu PostgreSQL, cung cấp API cho FE."""
import logging
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from .. import db
from ..config import settings
from ..mqtt_client import mqtt_service

log = logging.getLogger("soil")
router = APIRouter(prefix="/api/soil", tags=["Độ ẩm đất"])

TOPIC_SOIL = settings.topic("soil/moisture")

# Các hàm được gọi sau khi lưu 1 bản ghi mới (vd: kiểm tra gửi email)
_listeners: List[Callable[[float], None]] = []


def add_listener(fn: Callable[[float], None]) -> None:
    _listeners.append(fn)


def soil_status(moisture: Optional[float]) -> str:
    if moisture is None:
        return "Chưa có dữ liệu"
    if moisture < settings.SOIL_MOISTURE_THRESHOLD:
        return "Đất khô, cần tưới"
    return "Độ ẩm ổn định"


def _parse(payload: Any) -> Optional[Dict[str, Any]]:
    if isinstance(payload, (int, float)):
        payload = {"moisture": payload}
    if not isinstance(payload, dict):
        return None
    try:
        moisture = float(payload["moisture"])
    except (KeyError, TypeError, ValueError):
        return None
    if not 0 <= moisture <= 100:
        return None
    adc = payload.get("adc")
    return {"moisture": round(moisture, 1), "adc": int(adc) if isinstance(adc, (int, float)) else None}


def handle_soil_message(payload: Any) -> None:
    data = _parse(payload)
    if data is None:
        log.warning("Bỏ qua dữ liệu độ ẩm đất không hợp lệ: %r", payload)
        return
    db.execute(
        "INSERT INTO soil_moisture (moisture, adc) VALUES (%s, %s)",
        (data["moisture"], data["adc"]),
    )
    log.info("Lưu độ ẩm đất %.1f%% (adc=%s)", data["moisture"], data["adc"])
    for fn in _listeners:
        try:
            fn(data["moisture"])
        except Exception:
            log.exception("Lỗi listener độ ẩm đất")


def register_mqtt() -> None:
    mqtt_service.on(TOPIC_SOIL, handle_soil_message)


def _db_call(fn, *args):
    try:
        return fn(*args)
    except Exception as exc:
        log.exception("Lỗi truy vấn database")
        raise HTTPException(status_code=503, detail="Không truy cập được database") from exc


@router.get("/latest")
def latest() -> Dict[str, Any]:
    row = _db_call(
        db.fetch_one,
        "SELECT moisture, adc, created_at FROM soil_moisture ORDER BY created_at DESC LIMIT 1",
    )
    if row is None:
        return {"moisture": None, "adc": None, "created_at": None, "status": soil_status(None),
                "threshold": settings.SOIL_MOISTURE_THRESHOLD}
    return {**row, "status": soil_status(row["moisture"]), "threshold": settings.SOIL_MOISTURE_THRESHOLD}


@router.get("/history")
def history(limit: int = Query(60, ge=1, le=1000)) -> List[Dict[str, Any]]:
    """Danh sách `limit` bản ghi gần nhất, sắp xếp theo thời gian tăng dần (để vẽ biểu đồ)."""
    rows = _db_call(
        db.fetch_all,
        "SELECT moisture, adc, created_at FROM ("
        "  SELECT * FROM soil_moisture ORDER BY created_at DESC LIMIT %s"
        ") t ORDER BY created_at ASC",
        (limit,),
    )
    return rows
