from typing import AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db_session
from app.repositories.user import UserRepository
from app.repositories.chat import ChatRepository
from app.repositories.message import MessageRepository


async def get_user_repository(
    db: AsyncSession = Depends(get_db_session),
) -> UserRepository:
    return UserRepository(db)


async def get_chat_repository(
    db: AsyncSession = Depends(get_db_session),
) -> ChatRepository:
    return ChatRepository(db)


async def get_message_repository(
    db: AsyncSession = Depends(get_db_session),
) -> MessageRepository:
    return MessageRepository(db)