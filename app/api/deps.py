from typing import AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session

# Провайдеры
from app.providers.llm.mock import DummyLLMProvider
from app.providers.llm.gemini import GeminiLLMProvider
from app.providers.telegram.client import TelegramProvider
from app.providers.embeddings.mock import DeterministicMockEmbeddingProvider
from app.providers.vector.in_memory import InMemoryVectorStore

# Репозитории
from app.repositories.chat import ChatRepository
from app.repositories.message import MessageRepository
from app.repositories.user import UserRepository
from app.repositories.category import CategoryRepository

# Сервисы
from app.services.ingestion import IngestionService
from app.services.rag import RAGService

# Глобальный singleton для in-memory вектора на время работы приложения
_global_vector_store = InMemoryVectorStore()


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


# Зависимость для репозитория категорий (папок)
async def get_category_repository(
    db: AsyncSession = Depends(get_db_session)
) -> CategoryRepository:
    return CategoryRepository(db)


# --- Зависимости для RAG ---

async def get_embedding_provider() -> DeterministicMockEmbeddingProvider:
    return DeterministicMockEmbeddingProvider()

async def get_vector_store() -> InMemoryVectorStore:
    return _global_vector_store

async def get_llm_provider() -> GeminiLLMProvider:
    return GeminiLLMProvider()

async def get_rag_service(
    message_repo: MessageRepository = Depends(get_message_repository),
    embedding_provider: DeterministicMockEmbeddingProvider = Depends(get_embedding_provider),
    vector_store: InMemoryVectorStore = Depends(get_vector_store),
    llm_provider: GeminiLLMProvider = Depends(get_llm_provider),
) -> RAGService:
    return RAGService(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        message_repo=message_repo,  # Исправлена опечатка (убрана русская ф)
        llm_provider=llm_provider,
    )


# ЕДИНАЯ функция для IngestionService с поддержкой авто-индексации
async def get_telegram_ingestion_service(
    user_repo: UserRepository = Depends(get_user_repository),
    chat_repo: ChatRepository = Depends(get_chat_repository),
    message_repo: MessageRepository = Depends(get_message_repository),
    category_repo: CategoryRepository = Depends(get_category_repository),
    rag_service: RAGService = Depends(get_rag_service),  # 👈 Добавили зависимость RAG
) -> IngestionService:
    """Создает IngestionService, внедряя TelegramProvider, репозитории и RAG для авто-индексации."""
    telegram_provider = TelegramProvider()
    return IngestionService(
        provider=telegram_provider,
        user_repo=user_repo,
        chat_repo=chat_repo,
        message_repo=message_repo,
        category_repo=category_repo,
        rag_service=rag_service,  # 👈 Передаем в сервис
        source_name="telegram",
    )