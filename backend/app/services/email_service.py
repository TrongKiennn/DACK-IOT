"""[ID 4] Gửi email nhắc tưới cây khi độ ẩm đất < ngưỡng."""
import asyncio
import logging
import time

from ..config import settings
from ..db import AsyncSessionLocal
from ..mailer import send_mail
from ..repositories.user_repository import UserRepository

log = logging.getLogger("email")

_last_sent = 0.0  # thời điểm gửi email gần nhất (0 = chưa gửi trong đợt khô này)
_tasks: set[asyncio.Task] = set()  # giữ tham chiếu để task nền không bị GC thu hồi


async def send_soil_alert(moisture: float) -> None:
    subject = "[Chậu cây thông minh] Đất khô - cần tưới cây"
    body = (
        f"Độ ẩm đất hiện tại là {moisture:.1f}% "
        f"(thấp hơn {settings.SOIL_MOISTURE_THRESHOLD:g}%).\n"
        "Bạn hãy tưới nước cho cây nhé!"
    )
    try:
        async with AsyncSessionLocal() as db:
            emails = await UserRepository(db).list_emails()
        if not emails:
            emails = [e.strip() for e in settings.ALERT_EMAIL_TO.split(",") if e.strip()]
        if not emails:
            log.warning("Không có email người nhận")
            return
        # smtplib chạy blocking -> đưa sang thread để không chặn event loop
        await asyncio.to_thread(send_mail, emails, subject, body)
        log.info("Đã gửi email nhắc tưới tới %s", emails)
    except Exception as exc:
        log.error("Gửi email thất bại: %s", exc)


def on_soil_moisture(moisture: float) -> None:
    """Đất khô -> gửi email; vẫn khô thì nhắc lại sau EMAIL_REMINDER_MINUTES phút."""
    global _last_sent
    if moisture >= settings.SOIL_MOISTURE_THRESHOLD:
        _last_sent = 0.0
        return
    now = time.monotonic()
    if _last_sent and now - _last_sent < settings.EMAIL_REMINDER_MINUTES * 60:
        return
    _last_sent = now
    task = asyncio.create_task(send_soil_alert(moisture))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
