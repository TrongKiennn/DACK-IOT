"""Kết nối PostgreSQL bất đồng bộ (SQLAlchemy 2 async + asyncpg)."""
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings

engine = create_async_engine(
    settings.database_url,
    pool_size=30,
    max_overflow=30,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncIterator[AsyncSession]:
    """Dependency FastAPI: mỗi request 1 session."""
    async with AsyncSessionLocal() as session:
        yield session


# Dùng trong router: `async def endpoint(db: DbSession): ...`
DbSession = Annotated[AsyncSession, Depends(get_db)]


async def init_db() -> None:
    """Tạo bảng nếu chưa có (bảng đã tồn tại thì giữ nguyên)."""
    from . import models  # noqa: F401  (đăng ký model vào Base.metadata)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
