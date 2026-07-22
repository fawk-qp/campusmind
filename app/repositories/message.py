import uuid
from typing import Sequence, Optional
from sqlalchemy import select
from app.db.models.domain import Message
from app.repositories.base import BaseRepository


class MessageRepository(BaseRepository[Message]):

    def __init__(self, session):
        super().__init__(Message, session)

    async def get_by_chat(
        self, chat_id: uuid.UUID, limit: Optional[int] = 100, offset: int = 0
    ) -> Sequence[Message]:
        stmt = (
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(Message.source_created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()