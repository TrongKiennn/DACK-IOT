"""[ID 1] Nghiệp vụ độ ẩm không khí: nhận từ ESP32 qua MQTT, lưu DB, cung cấp dữ liệu cho FE."""

import logging # logging dùng để ghi log ra terminal
from typing import Any # Any là kiểu bất kỳ, vì payload MQTT có thể là dict, số hoặc chuỗi
from pydantic import ValidationError # Lỗi mà Pydantic ném ra khi dữ liệu không đúng schema
from sqlalchemy.ext.asyncio import AsyncSession # Kiểu phiên DB, dùng cho các hàm mà API gọi
from ..config import settings # Lấy cấu hình: prefix topic và ngưỡng AIR_HUMIDITY_THRESHOLD
from ..db import AsyncSessionLocal # Phiên DB, dùng cho các hàm chạy nền
from ..models import AirHumidity 
from ..mqtt_client import mqtt_service
from ..repositories.air_repository import AirRepository 
from ..schemas.air import AirReadingIn, AirLatestOut 
# Import model, MQTT client dùng chung, repo air_repository và hai schema

log = logging.getLogger("air") # Tạo logger tên air. Log sẽ hiện dạng [air] INFO ....
TOPIC_AIR = settings.topic("air/humidity") # Ghép prefix với đuôi topic, ra smartpot/g01/air/humidity

def air_status(humidity: float | None) -> str:
    """Hàm đổi giá trị độ ẩm thành chữ để hiển thị"""
    if humidity is None:
        return "Chưa có dữ liệu" # DB còn trống
    elif humidity < settings.AIR_HUMIDITY_THRESHOLD:
        return "Không khí khô" # Dưới 40% (cùng ngưỡng mà ESP32 dùng để bật đèn LED ở ID 2)
    return "Độ ẩm ổn định"

async def handle_mqtt_message(payload: Any) -> None:
    """Hàm được gọi mỗi khi có message đến topic air/humidity. Hàm là async vì phải ghi DB. 
    mqtt_client.py tự nhận ra hàm async và chạy nó trên event loop của FastAPI"""
   
    if isinstance(payload, (int, float)):
        payload = {"humidity": payload}
        # Nếu ESP32 chỉ gửi một con số như 55.2, gói nó thành dict để kiểm tra theo schema
    
    try:
        reading = AirReadingIn.model_validate(payload) # Kiểm tra payload phải có humidity và giá trị nằm trong 0–100.  
    except ValidationError:
        log.warning("Bỏ qua dữ liệu độ ẩm không khí không hợp lệ: %r", payload)
        return # Dữ liệu sai thì ghi cảnh báo rồi bỏ qua, không để backend bị crash         
    
    humidity = round(reading.humidity, 1) # Làm tròn còn 1 chữ số thập phân
   
    async with AsyncSessionLocal() as db:
        await AirRepository(db).create(humidity) # Mở một phiên DB mới, lưu bản ghi bằng repository. 
        # Ra khỏi khối async with thì phiên tự đóng       
    log.info("Lưu độ ẩm không khí %.1f%%", humidity) # In log để biết đã lưu thành công. 
    # %% là cách viết ký tự % trong chuỗi format  

def register_mqtt() -> None:
    """Đăng ký: "có message đến topic này thì gọi handle_mqtt_message". main.py sẽ gọi hàm này lúc backend khởi động"""
    mqtt_service.on(TOPIC_AIR, handle_mqtt_message)

async def get_latest(db: AsyncSession) -> AirLatestOut:
    """Hàm cho API giá trị mới nhất"""
    row = await AirRepository(db).latest() # Lấy dòng mới nhất, có thể là None
    return AirLatestOut(
        humidity=row.humidity if row else None,
        created_at=row.created_at if row else None,
        status=air_status(row.humidity if row else None),
        threshold=settings.AIR_HUMIDITY_THRESHOLD,
    ) # Đóng gói kết quả theo schema. row.humidity if row else None nghĩa là có dữ liệu 
      # thì lấy giá trị, không có thì trả None, để tránh lỗi khi bảng trống

async def get_history(db: AsyncSession, limit: int) -> list[AirHumidity]:
    """Hàm cho API lịch sử, chỉ chuyển tiếp sang repository"""
    return await AirRepository(db).history(limit)

