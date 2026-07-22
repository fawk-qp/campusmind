import logging
from typing import List

from app.db.models.domain import Chat, Message, User
from app.providers.interfaces import MessageProvider
from app.repositories.chat import ChatRepository
from app.repositories.message import MessageRepository
from app.repositories.user import UserRepository

logger = logging.getLogger(__name__)


class IngestionService:
    """Сервис для импорта сообщений из любого источника в базу данных."""

    def __init__(
        self,
        provider: MessageProvider,
        user_repo: UserRepository,
        chat_repo: ChatRepository,
        message_repo: MessageRepository,
        source_name: str = "telegram",
    ) -> None:
        self.provider = provider
        self.user_repo = user_repo
        self.chat_repo = chat_repo
        self.message_repo = message_repo
        self.source_name = source_name

    async def sync_chat_history(self, chat_id: str, limit: int = 100) -> int:
        """Скачивает историю из источника и сохраняет в БД. Возвращает количество сохраненных сообщений."""
        logger.info(f"Starting sync for chat {chat_id} via {self.source_name} (limit={limit})")

        # 1. Получаем сообщения от провайдера
        provider_messages = await self.provider.fetch_history(chat_id, limit=limit)
        if not provider_messages:
            return 0

        # 2. Находим или создаем чат
        chat = await self.chat_repo.get_by_source(self.source_name, str(chat_id))
        if not chat:
            chat = await self.chat_repo.create(
                source=self.source_name,
                source_id=str(chat_id),
                title=f"Chat {chat_id}",
            )

        saved_count = 0
        for p_msg in provider_messages:
            # 3. Находим или создаем отправителя
            user = await self.user_repo.get_by_source(self.source_name, p_msg.sender_source_id)
            if not user:
                user = await self.user_repo.create(
                    source=self.source_name,
                    source_id=p_msg.sender_source_id,
                    username=f"user_{p_msg.sender_source_id}",
                )

            # 4. Сохраняем сообщение, если его еще нет (дедупликация)
            # В реальном продакшене используем bulk_insert, здесь проверяем существующие
            existing_messages = await self.message_repo.get_by_chat(chat.id, limit=1000)
            existing_ids = {m.source_id for m in existing_messages}

            if p_msg.source_id not in existing_ids:
                await self.message_repo.create(
                    source_id=p_msg.source_id,
                    chat_id=chat.id,
                    sender_id=user.id,
                    content=p_msg.content,
                    source_created_at=p_msg.created_at,
                )
                saved_count += 1

        logger.info(f"Successfully synced {saved_count} new messages for chat {chat_id}")
        return saved_count