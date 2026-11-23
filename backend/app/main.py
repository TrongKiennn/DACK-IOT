"""Backend FastAPI - Chậu cây thông minh."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .mqtt_client import mqtt_service
from .routers import led

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    led.register_mqtt()
    mqtt_service.start()
    yield
    mqtt_service.stop()


app = FastAPI(title="Smart Pot Backend", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(led.router)


@app.get("/api/health", tags=["Hệ thống"])
def health():
    return {"ok": True, "mqtt_connected": mqtt_service.connected, "topic_prefix": settings.MQTT_TOPIC_PREFIX}
