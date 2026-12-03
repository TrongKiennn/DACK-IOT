from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import User


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_email(self, email: str) -> User | None:
        return await self.db.scalar(select(User).where(User.email == email))

    async def list_emails(self) -> list[str]:
        return list((await self.db.scalars(select(User.email).order_by(User.id))).all())

    async def create(self, email: str, password_hash: str) -> User:
        """Raise IntegrityError nếu email đã tồn tại."""
        user = User(email=email, password_hash=password_hash)
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user
