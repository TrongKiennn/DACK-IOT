"""Gửi email đơn giản qua SMTP bằng smtplib (Gmail: dùng App Password)."""

import logging
import smtplib
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("mailer")


class MailError(Exception):
    pass


def send_mail(recipients: list[str], subject: str, body: str) -> None:
    if not settings.SMTP_HOST:
        raise MailError("Chưa cấu hình SMTP_HOST trong .env")
    if not recipients:
        raise MailError("Không có địa chỉ email người nhận")

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        if settings.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(
                settings.SMTP_HOST, settings.SMTP_PORT, timeout=15
            )
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15)
        with server:
            if settings.SMTP_PORT != 465 and settings.SMTP_STARTTLS:
                server.starttls()
            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise MailError(f"Gửi email thất bại: {exc}") from exc

    log.info("Đã gửi email '%s' tới %s", subject, ", ".join(recipients))
