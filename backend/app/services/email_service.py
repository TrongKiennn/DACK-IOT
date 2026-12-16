"""[ID 4] Gửi email nhắc tưới cây khi độ ẩm đất < ngưỡng."""
import asyncio
import logging
import time

from ..config import settings
from ..db import AsyncSessionLocal
from ..mailer import send_mail
from ..repositories.user_repository import UserRepository

log = logging.getLogger("email")

# Thời điểm gửi email gần nhất (0 = chưa gửi trong đợt khô này)
_last_sent = 0


async def check_soil_moisture(moisture: float) -> None:
    """Đất khô -> gửi email; vẫn khô thì nhắc lại sau EMAIL_REMINDER_MINUTES phút."""
    global _last_sent

    # Đất đủ ẩm -> không gửi, đặt lại để lần khô sau được gửi ngay
    if moisture >= settings.SOIL_MOISTURE_THRESHOLD:
        _last_sent = 0
        return

    # Vừa gửi gần đây -> chưa gửi lại
    now = time.time()
    if now - _last_sent < settings.EMAIL_REMINDER_MINUTES * 60:
        return

    _last_sent = now
    await send_soil_alert(moisture)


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

        # Chưa có tài khoản nào -> dùng email cấu hình trong .env
        if not emails and settings.ALERT_EMAIL_TO:
            emails = settings.ALERT_EMAIL_TO.split(",")
        if not emails:
            log.warning("Không có email người nhận")
            return

        # send_mail chạy chậm -> chạy ở thread khác để API không bị đứng
        await asyncio.to_thread(send_mail, emails, subject, body)
        log.info("Đã gửi email nhắc tưới tới %s", emails)
    except Exception as exc:
        log.error("Gửi email thất bại: %s", exc)
