from fastapi import APIRouter

from ..schemas.buzzer import BuzzerStatusOut
from ..schemas.common import MessageOut
from ..services import buzzer_service

router = APIRouter(prefix="/api/buzzer", tags=["Còi nhắc tưới"]) 
# Mọi đường dẫn trong file bắt đầu bằng /api/buzzer

@router.get("/status")
def get_buzzer_status() -> BuzzerStatusOut:
    return buzzer_service.get_status()
    # GET /api/buzzer/status: Node-RED gọi để lấy trạng thái còi. 
    # Dùng def thường, không cần async hay db, vì không truy cập DB

@router.post("/mute")
def mute_buzzer() -> MessageOut:
    buzzer_service.mute()
    return MessageOut(message="Đã gửi lệnh tạm tắt còi xuống thiết bị")
    # POST /api/buzzer/mute: chạy khi bấm nút "Tắt còi". 
    # Dùng POST vì đây là hành động điều khiển thiết bị, không phải lấy dữ liệu

