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

    def topic(self, suffix: str) -> str:
        return f"{self.MQTT_TOPIC_PREFIX}/{suffix}"


settings = Settings()
