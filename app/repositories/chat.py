from sqlalchemy import select
from app.db.models.domain import Chat
from app.repositories.base import BaseRepository


class ChatRepository(BaseRepository[Chat]):

    def __init__(self, session):
        super().__init__(Chat, session)

    async def get_by_source(self, source: str, source_id: str) -> Chat | None:
        stmt = select(Chat).where(Chat.source == source, Chat.source_id == source_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()