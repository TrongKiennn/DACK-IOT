"""MQTT client dùng chung cho backend (paho-mqtt 2.x)."""

import asyncio
import inspect
import json
import logging
import uuid
from collections.abc import Awaitable, Callable
from concurrent.futures import Future
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from .config import settings

log = logging.getLogger("mqtt")

# Handler là hàm thường hoặc hàm async (hàm async chạy trên event loop của FastAPI)
Handler = Callable[[Any], None | Awaitable[None]]


class MqttService:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}
        self._connected = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self.client = mqtt.Client(
            CallbackAPIVersion.VERSION2,
            client_id=f"smartpot-backend-{uuid.uuid4().hex[:8]}",
        )
        if settings.MQTT_USERNAME:
            self.client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)

    # ------------------------------------------------------------------
    def on(self, topic: str, handler: Handler) -> None:
        """Đăng ký handler cho 1 topic (subscribe khi kết nối)."""
        self._handlers[topic] = handler
        if self._connected:
            self.client.subscribe(topic, qos=1)

    def start(self) -> None:
        """Gọi trong lifespan của FastAPI (lúc đang có event loop chạy)."""
        self._loop = asyncio.get_running_loop()
        self.client.connect_async(settings.MQTT_HOST, settings.MQTT_PORT, keepalive=30)
        self.client.loop_start()

    def stop(self) -> None:
        self.client.disconnect()
        self.client.loop_stop()

    @property
    def connected(self) -> bool:
        return self._connected

    def publish(
        self, topic: str, payload: Any, qos: int = 1, retain: bool = False
    ) -> bool:
        data = payload if isinstance(payload, str) else json.dumps(payload)
        info = self.client.publish(topic, data, qos=qos, retain=retain)
        ok = info.rc == mqtt.MQTT_ERR_SUCCESS
        log.info("PUBLISH %s %s (%s)", topic, data, "ok" if ok else f"rc={info.rc}")
        return ok

    # ------------------------------------------------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code.is_failure:
            log.error("Kết nối MQTT thất bại: %s", reason_code)
            return
        self._connected = True
        log.info("Đã kết nối MQTT %s:%s", settings.MQTT_HOST, settings.MQTT_PORT)
        for topic in self._handlers:
            client.subscribe(topic, qos=1)
            log.info("SUBSCRIBE %s", topic)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties) -> None:
        self._connected = False
        log.warning("Mất kết nối MQTT: %s", reason_code)

    def _on_message(self, client, userdata, msg: mqtt.MQTTMessage) -> None:
        handler = self._handlers.get(msg.topic)
        if handler is None:
            return
        raw = msg.payload.decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        if inspect.iscoroutinefunction(handler):
            # Callback này chạy trên thread của paho -> đẩy coroutine sang event loop
            if self._loop is None:
                log.error("Chưa có event loop, bỏ qua message topic %s", msg.topic)
                return
            future = asyncio.run_coroutine_threadsafe(handler(payload), self._loop)
            future.add_done_callback(lambda f: self._log_error(f, msg.topic, raw))
            return
        try:
            handler(payload)
        except Exception:
            log.exception("Lỗi xử lý message topic %s: %s", msg.topic, raw)

    @staticmethod
    def _log_error(future: Future, topic: str, raw: str) -> None:
        exc = future.exception()
        if exc is not None:
            log.error("Lỗi xử lý message topic %s: %s", topic, raw, exc_info=exc)


mqtt_service = MqttService()
