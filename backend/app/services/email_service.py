"""[ID 4] Nghiệp vụ gửi email nhắc tưới cây khi độ ẩm đất < ngưỡng."""
import asyncio
import logging
import time
from datetime import datetime

from ..config import settings
from ..db import AsyncSessionLocal
from ..mailer import MailError, send_mail
from ..repositories.user_repository import UserRepository

log = logging.getLogger("email")

_alert_active = False               # đang trong đợt đất khô (đã gửi email)
_last_sent_at: float | None = None
_tasks: set[asyncio.Task] = set()   # giữ tham chiếu để task chạy nền không bị GC thu hồi


async def get_recipients() -> list[str]:
    """Gửi tới email của người dùng đã đăng ký; chưa có ai đăng ký thì dùng ALERT_EMAIL_TO."""
    try:
        async with AsyncSessionLocal() as db:
            emails = await UserRepository(db).list_emails()
    except Exception:
        log.exception("Không đọc được danh sách người dùng")
        emails = []
    if emails:
        return emails
    return [e.strip() for e in settings.ALERT_EMAIL_TO.split(",") if e.strip()]


async def send_soil_alert(moisture: float) -> None:
    """Gửi email nhắc tưới tới người dùng (lỗi chỉ ghi log, không raise)."""
    recipients = await get_recipients()
    now = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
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
        # smtplib là blocking -> chạy ở thread riêng để không chặn event loop
        await asyncio.to_thread(send_mail, recipients, subject, body)
    except MailError as exc:
        log.error("%s", exc)


def on_soil_moisture(moisture: float) -> None:
    """Được gọi (trên event loop) mỗi khi BE nhận 1 giá trị độ ẩm đất mới từ ESP32.

    - Lần đầu độ ẩm < ngưỡng: gửi email ngay.
    - Vẫn < ngưỡng: nhắc lại sau mỗi EMAIL_REMINDER_MINUTES phút (0 = không nhắc lại).
    - Độ ẩm >= ngưỡng: kết thúc đợt cảnh báo, lần khô tiếp theo sẽ gửi lại.
    """
    global _alert_active, _last_sent_at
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
    # Gửi email ở task nền để không làm chậm việc xử lý message MQTT
    task = asyncio.create_task(send_soil_alert(moisture))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
