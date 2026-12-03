"""[ID 3] API độ ẩm đất."""
from typing import Annotated

from fastapi import APIRouter, Query

from ..db import DbSession
from ..schemas.soil import SoilLatestOut, SoilReadingOut
from ..services import soil_service

router = APIRouter(prefix="/api/soil", tags=["Độ ẩm đất"])


@router.get("/latest")
async def latest(db: DbSession) -> SoilLatestOut:
    return await soil_service.get_latest(db)


@router.get("/history")
async def history(
    db: DbSession, limit: Annotated[int, Query(ge=1, le=1000)] = 60
) -> list[SoilReadingOut]:
    """Danh sách `limit` bản ghi gần nhất, sắp xếp theo thời gian tăng dần (để vẽ biểu đồ)."""
    rows = await soil_service.get_history(db, limit)
    return [SoilReadingOut.model_validate(r) for r in rows]
