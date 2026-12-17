from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import AirHumidity # .. là đi lên thư mục app

class AirRepository: # Các thao tác với bảng air_humidity
    def __init__(self, db: AsyncSession) -> None:
        self.db = db 
        # Khi tạo repository thì truyền phiên DB vào và lưu lại để các hàm bên dưới dùng
       
    async def create(self, humidity: float) -> AirHumidity:
        """Hàm thêm một bản ghi mới, áync vì thao tác với DB phải await"""
        row = AirHumidity(humidity = humidity) # Tạo 1 object tương ứng với 1 dòng. Không truyền id và created_at vì DB tự điền
        self.db.add(row) # Đưa dòng vào phiên làm việc, lúc này dữ liệu chưa được ghi xuống DB
        await self.db.commit() # Ghi dòng này vào PostgreSQL
        return row # Trả object vừa lưu về cho nơi gọi

    async def latest(self) -> AirHumidity | None:
        """Hàm lấy bản ghi mới nhất, trả về None nếu bảng còn trống"""
        return await self.db.scalar(
            select(AirHumidity).order_by(AirHumidity.created_at.desc()).limit(1)
        ) # Câu truy vấn tương đương SELECT * FROM air_humidity ORDER BY created_at DESC LIMIT 1. desc() sắp từ mới đến cũ, 
            # limit(1) lấy 1 dòng. scalar trả về đúng một object, hoặc None.
        
    async def history(self, limit: int) -> list[AirHumidity]:
        """Hàm lấy lịch sử để vẽ biểu đồ"""
        rows = (await self.db.scalars(
            select(AirHumidity).order_by(AirHumidity.created_at.desc()).limit(limit)
        )).all()
        # Lấy limit dòng mới nhất (sắp từ mới đến cũ). scalars(...).all() trả về danh sách object.
        return list(reversed(rows)) # Đảo ngược thành thứ tự cũ đến mới, để biểu đồ vẽ từ trái sang phải theo thời gian.
    