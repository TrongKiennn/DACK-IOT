from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import SoilMoisture


class SoilRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, moisture: float, adc: int | None) -> SoilMoisture:
        row = SoilMoisture(moisture=moisture, adc=adc)
        self.db.add(row)
        await self.db.commit()
        return row

    async def latest(self) -> SoilMoisture | None:
        return await self.db.scalar(
            select(SoilMoisture).order_by(SoilMoisture.created_at.desc()).limit(1)
        )

    async def history(self, limit: int) -> list[SoilMoisture]:
        """`limit` bản ghi gần nhất, sắp xếp theo thời gian tăng dần."""
        rows = (await self.db.scalars(
            select(SoilMoisture).order_by(SoilMoisture.created_at.desc()).limit(limit)
        )).all()
        return list(reversed(rows))
