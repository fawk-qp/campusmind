from typing import Sequence
from sqlalchemy import select
from app.db.models.domain import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):

    def __init__(self, session):
        super().__init__(User, session)

    async def get_by_source(self, source: str, source_id: str) -> User | None:
        stmt = select(User).where(User.source == source, User.source_id == source_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()