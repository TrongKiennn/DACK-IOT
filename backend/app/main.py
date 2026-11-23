"""Backend FastAPI - Chậu cây thông minh."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from . import db
from .mqtt_client import mqtt_service
from .routers import auth, email_alert, led, soil

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s %(message)s")
log = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        db.init_db()
    except Exception as exc:  # vẫn chạy được các API không cần DB
        log.error("Không kết nối được PostgreSQL (%s): %s", settings.DATABASE_URL.split("@")[-1], exc)
    led.register_mqtt()
    soil.register_mqtt()
    soil.add_listener(email_alert.on_soil_moisture)
    mqtt_service.start()
    yield
    mqtt_service.stop()


app = FastAPI(title="Smart Pot Backend", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router)
app.include_router(led.router)
app.include_router(soil.router)
app.include_router(email_alert.router)


@app.get("/api/health", tags=["Hệ thống"])
def health():
    return {"ok": True, "mqtt_connected": mqtt_service.connected, "topic_prefix": settings.MQTT_TOPIC_PREFIX}
