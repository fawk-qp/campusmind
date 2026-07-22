import logging
from typing import List, Optional
import asyncio

from app.db.models.domain import Chat, Message, User
from app.providers.interfaces import MessageProvider
from app.repositories.chat import ChatRepository
from app.repositories.message import MessageRepository
from app.repositories.user import UserRepository
from app.repositories.category import CategoryRepository
from app.services.ai_processor import MessageAIProcessor
from app.services.rag import RAGService  # 👈 Импортируем RAG-сервис

logger = logging.getLogger(__name__)

class IngestionService:
    """Сервис для AI-импорта сообщений из любого источника в базу данных."""

    def __init__(
        self,
        provider: MessageProvider,
        user_repo: UserRepository,
        chat_repo: ChatRepository,
        message_repo: MessageRepository,
        category_repo: CategoryRepository,
        rag_service: RAGService,  # 👈 Принимаем RAG-сервис
        source_name: str = "telegram",
    ) -> None:
        self.provider = provider
        self.user_repo = user_repo
        self.chat_repo = chat_repo
        self.message_repo = message_repo
        self.category_repo = category_repo
        self.rag_service = rag_service  # 👈 Сохраняем в поле класса
        self.source_name = source_name
        
        # 🧠 Инициализируем наш AI-Мозг
        self.ai_processor = MessageAIProcessor()

    async def sync_chat_history(self, chat_id: str, limit: Optional[int] = None) -> int:
        logger.info(f"Starting AI sync for chat {chat_id} via {self.source_name} (limit={limit if limit else 'ALL'})")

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

        # Выгружаем ВСЕ существующие ID ДО цикла, чтобы не тратить API лимиты на дубликаты
        existing_messages = await self.message_repo.get_by_chat(chat.id, limit=None)
        existing_ids = {m.source_id for m in existing_messages}

        saved_count = 0
        for p_msg in provider_messages:
            # ОПТИМИЗАЦИЯ: Если сообщение уже есть в базе — пропускаем
            if p_msg.source_id in existing_ids:
                continue

            # 3. Находим или создаем отправителя
            user = await self.user_repo.get_by_source(self.source_name, p_msg.sender_source_id)
            if not user:
                user = await self.user_repo.create(
                    source=self.source_name,
                    source_id=p_msg.sender_source_id,
                    username=f"user_{p_msg.sender_source_id}",
                )

            # --- 🤖 4. ПРОГОНЯЕМ ЧЕРЕЗ AI-МОЗГ ---
            logger.info(f"🧠 AI анализирует сообщение от {user.username}...")
            await asyncio.sleep(1.2)
            ai_data = await self.ai_processor.process_message(p_msg.content)

            # Находим или создаем категорию по имени, которое выдала нейросеть
            category = await self.category_repo.get_or_create_by_name(ai_data["category_name"])

            # 5. Сохраняем сообщение со всеми новыми AI-полями
            await self.message_repo.create(
                source_id=p_msg.source_id,
                chat_id=chat.id,
                sender_id=user.id,
                content=p_msg.content,
                source_created_at=p_msg.created_at,
                category_id=category.id if category else None,
                summary=ai_data["summary"],
                is_useful=ai_data["is_useful"]
            )
            saved_count += 1

        logger.info(f"Successfully synced and categorized {saved_count} new messages!")

        # 🧠 6. АВТОМАТИЧЕСКАЯ ИНДЕКСАЦИЯ ДЛЯ RAG
        try:
            logger.info(f"🔄 Автоматический запуск индексации чата {chat.id} для ИИ...")
            indexed_chunks = await self.rag_service.index_chat_history(chat.id)
            logger.info(f"✨ Чат успешно проиндексирован! Создано чанков: {indexed_chunks}")
        except Exception as e:
            logger.error(f"⚠️ Ошибка при авто-индексации чата: {e}")

        return saved_count