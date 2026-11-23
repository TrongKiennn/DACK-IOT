"""[ID 4] Gửi email nhắc tưới cây khi độ ẩm đất < ngưỡng."""
import logging
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException

from .. import db
from ..config import settings
from ..mailer import MailError, send_mail
from .auth import get_registered_emails

log = logging.getLogger("email")
router = APIRouter(prefix="/api/email", tags=["Thông báo email"])

_lock = threading.Lock()
_alert_active = False               # đang trong đợt đất khô (đã gửi email)
_last_sent_at: Optional[float] = None


def get_recipients() -> List[str]:
    """Gửi tới email của người dùng đã đăng ký; chưa có ai đăng ký thì dùng ALERT_EMAIL_TO."""
    try:
        emails = get_registered_emails()
    except Exception:
        log.exception("Không đọc được danh sách người dùng")
        emails = []
    if emails:
        return emails
    return [e.strip() for e in settings.ALERT_EMAIL_TO.split(",") if e.strip()]


def _log_email(kind: str, recipients: List[str], subject: str, moisture: Optional[float],
               status: str, error: Optional[str]) -> None:
    try:
        db.execute(
            "INSERT INTO email_logs (kind, recipients, subject, moisture, status, error) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (kind, ", ".join(recipients), subject, moisture, status, error),
        )
    except Exception:
        log.exception("Không ghi được email_logs")


def send_soil_alert(moisture: Optional[float], kind: str = "alert") -> None:
    """Gửi email nhắc tưới. Raise MailError nếu thất bại (đã ghi log vào DB)."""
    recipients = get_recipients()
    now = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
    if kind == "test":
        subject = "[Chậu cây thông minh] Email thử nghiệm"
        body = (
            "Xin chào,\n\n"
            "Đây là email thử nghiệm từ hệ thống Chậu cây thông minh.\n"
            "Nếu bạn nhận được email này, cấu hình SMTP đã hoạt động.\n\n"
            f"Thời gian: {now}\n"
        )
    else:
        subject = "[Chậu cây thông minh] Đất khô - cần tưới cây"
        body = (
            "Xin chào,\n\n"
            f"Độ ẩm đất hiện tại là {moisture:.1f}%, thấp hơn ngưỡng "
            f"{settings.SOIL_MOISTURE_THRESHOLD:g}%.\n"
            "Bạn hãy tưới nước cho cây sớm nhé!\n\n"
            f"Thời gian: {now}\n\n"
            "-- Chậu cây thông minh (Nhóm 01)"
        )
    try:
        send_mail(recipients, subject, body)
    except MailError as exc:
        log.error("%s", exc)
        _log_email(kind, recipients, subject, moisture, "failed", str(exc))
        raise
    _log_email(kind, recipients, subject, moisture, "sent", None)


def _send_in_background(moisture: float) -> None:
    try:
        send_soil_alert(moisture)
    except MailError:
        pass  # đã ghi log


def on_soil_moisture(moisture: float) -> None:
    """Được gọi mỗi khi BE nhận 1 giá trị độ ẩm đất mới từ ESP32.

    - Lần đầu độ ẩm < ngưỡng: gửi email ngay.
    - Vẫn < ngưỡng: nhắc lại sau mỗi EMAIL_REMINDER_MINUTES phút (0 = không nhắc lại).
    - Độ ẩm >= ngưỡng: kết thúc đợt cảnh báo, lần khô tiếp theo sẽ gửi lại.
    """
    global _alert_active, _last_sent_at
    with _lock:
        if moisture >= settings.SOIL_MOISTURE_THRESHOLD:
            if _alert_active:
                log.info("Độ ẩm đất đã phục hồi (%.1f%%), reset cảnh báo email", moisture)
            _alert_active = False
            return
        now = time.monotonic()
        reminder_s = settings.EMAIL_REMINDER_MINUTES * 60
        if _alert_active and (reminder_s <= 0 or now - (_last_sent_at or 0) < reminder_s):
            return
        _alert_active = True
        _last_sent_at = now
    # Gửi ở thread riêng để không chặn vòng lặp MQTT
    threading.Thread(target=_send_in_background, args=(moisture,), daemon=True).start()


@router.get("/latest")
def latest_email() -> Dict[str, Any]:
    try:
        row = db.fetch_one(
            "SELECT kind, recipients, subject, moisture, status, error, sent_at "
            "FROM email_logs ORDER BY sent_at DESC LIMIT 1"
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Không truy cập được database") from exc
    return row or {"sent_at": None, "recipients": ", ".join(get_recipients())}


@router.post("/test")
def test_email() -> Dict[str, Any]:
    try:
        send_soil_alert(None, kind="test")
    except MailError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"ok": True, "message": f"Đã gửi email thử tới {', '.join(get_recipients())}"}
