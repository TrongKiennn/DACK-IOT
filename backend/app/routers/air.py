"""[ID 1] API độ ẩm không khí."""
from typing import Annotated # Annotated dùng để gắn thêm điều kiện vào kiểu dữ liệu, ở đây là giới hạn cho limit
from fastapi import APIRouter, Query # APIRouter gom các API cùng nhóm. Query khai báo tham số sau dấu ? trên URL
from ..db import DbSession # DbSession: FastAPI tự mở một phiên DB cho mỗi request và tự đóng khi xong
from ..schemas.air import AirLatestOut, AirReadingOut # Hai schema quy định dạng JSON trả về
from ..services import air_service 

router = APIRouter(prefix="/api/air", tags=["Độ ẩm không khí"])
# prefix được ghép vào trước mọi đường dẫn trong file. tags là tên nhóm trên Swagger

@router.get("/latest")
async def latest(db: DbSession) -> AirLatestOut:
    return await air_service.get_latest(db)
# Đường dẫn đầy đủ là GET /api/air/latest, dùng cho gauge.
# -> AirLatestOut để FastAPI kiểm tra dữ liệu trả về và tạo tài liệu Swagger.

@router.get("/history")
async def history(
    db: DbSession, limit: Annotated[int, Query(ge=1, le=1000)] = 60
) -> list[AirReadingOut]:
    # limit mặc định là 60. ESP32 gửi 5 giây/lần nên 60 bản ghi tương đương 5 phút gần nhất.
    # ge=1, le=1000: ngoài khoảng 1–1000 thì FastAPI tự trả lỗi 422
    rows = await air_service.get_history(db, limit) # lấy danh sách object từ DB
    return [AirReadingOut.model_validate(r) for r in rows] # đổi từng object sang schema, nhờ from_attributes=True
