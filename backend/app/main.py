"""Backend FastAPI - Chậu cây thông minh."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from . import db
from .config import settings
from .exceptions import AppError
from .mqtt_client import mqtt_service
from .routers import air, auth, buzzer, led, soil
from .services import air_service, buzzer_service, led_service, soil_service

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s %(message)s"
)
log = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await db.init_db()
    except Exception as exc:  # vẫn chạy được các API không cần DB
        log.error(
            "Không kết nối được PostgreSQL (%s): %s",
            settings.DATABASE_URL.split("@")[-1],
            exc,
        )
    air_service.register_mqtt()
    buzzer_service.register_mqtt()
    led_service.register_mqtt()
    soil_service.register_mqtt()
    mqtt_service.start()
    yield
    mqtt_service.stop()
    await db.engine.dispose()


app = FastAPI(title="Smart Pot Backend", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)



@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


# Lỗi DB (mất kết nối, Postgres chưa chạy, ...) -> 503 cho mọi API
@app.exception_handler(SQLAlchemyError)
@app.exception_handler(ConnectionError)
@app.exception_handler(TimeoutError)
async def db_error_handler(request: Request, exc: Exception) -> JSONResponse:
    log.error("Lỗi database tại %s: %r", request.url.path, exc)
    return JSONResponse(status_code=503, content={"detail": "Không truy cập được database"})


app.include_router(air.router) # Thiếu dòng này thì API trả 404
app.include_router(auth.router)
app.include_router(buzzer.router) # Thiếu dòng này thì API trả 404
app.include_router(led.router)
app.include_router(soil.router)

@app.get("/api/health", tags=["Hệ thống"])
def health():
    return {
        "ok": True,
        "mqtt_connected": mqtt_service.connected,
        "topic_prefix": settings.MQTT_TOPIC_PREFIX,
    }
