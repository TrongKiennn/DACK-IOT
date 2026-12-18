"""Cấu hình đọc từ biến môi trường (.env)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


class Settings:
    # MQTT
    MQTT_HOST: str = os.getenv("MQTT_HOST", "broker.hivemq.com")
    MQTT_PORT: int = int(os.getenv("MQTT_PORT", "1883"))
    MQTT_USERNAME: str = os.getenv("MQTT_USERNAME", "")
    MQTT_PASSWORD: str = os.getenv("MQTT_PASSWORD", "")
    MQTT_TOPIC_PREFIX: str = os.getenv("MQTT_TOPIC_PREFIX", "smartpot/g01").rstrip("/")

    # PostgreSQL
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://smartpot:smartpot@localhost:5432/smartpot")

    # Ngưỡng
    AIR_HUMIDITY_THRESHOLD: float = _get_float("AIR_HUMIDITY_THRESHOLD", 40.0)
    SOIL_MOISTURE_THRESHOLD: float = _get_float("SOIL_MOISTURE_THRESHOLD", 40.0)
    BUZZER_MUTE_SECONDS: int = int(os.getenv("BUZZER_MUTE_SECONDS", "10"))
    
    # SMTP (gửi email nhắc tưới)
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_STARTTLS: bool = os.getenv("SMTP_STARTTLS", "true").lower() in ("1", "true", "yes")
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "")
    ALERT_EMAIL_TO: str = os.getenv("ALERT_EMAIL_TO", "")  # nhiều email cách nhau bởi dấu phẩy
    EMAIL_REMINDER_MINUTES: float = _get_float("EMAIL_REMINDER_MINUTES", 60)

    @property
    def database_url(self) -> str:
        """DATABASE_URL dạng postgresql://... -> đổi sang driver async asyncpg."""
        url = self.DATABASE_URL
        for prefix in ("postgresql+psycopg://", "postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+asyncpg://" + url[len(prefix):]
        return url

    def topic(self, suffix: str) -> str:
        return f"{self.MQTT_TOPIC_PREFIX}/{suffix}"


settings = Settings()
