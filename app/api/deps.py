from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.providers.telegram.client import TelegramProvider
from app.repositories.chat import ChatRepository
from app.repositories.message import MessageRepository
from app.repositories.user import UserRepository
from app.services.ingestion import IngestionService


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


async def get_telegram_ingestion_service(
    user_repo: UserRepository = Depends(get_user_repository),
    chat_repo: ChatRepository = Depends(get_chat_repository),
    message_repo: MessageRepository = Depends(get_message_repository),
) -> IngestionService:
    """Создает IngestionService, внедряя TelegramProvider и репозитории БД."""
    telegram_provider = TelegramProvider()
    return IngestionService(
        provider=telegram_provider,
        user_repo=user_repo,
        chat_repo=chat_repo,
        message_repo=message_repo,
        source_name="telegram",
    )