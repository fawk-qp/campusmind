from typing import AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.providers.llm.mock import DummyLLMProvider
from app.providers.llm.gemini import GeminiLLMProvider

from app.db.session import get_db_session
from app.providers.telegram.client import TelegramProvider
from app.repositories.chat import ChatRepository
from app.repositories.message import MessageRepository
from app.repositories.user import UserRepository
from app.services.ingestion import IngestionService

# Импорты для RAG (Коммит 4)
from app.providers.embeddings.mock import DeterministicMockEmbeddingProvider
from app.providers.vector.in_memory import InMemoryVectorStore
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


# --- Зависимости для RAG ---

# --- Зависимости для RAG ---

async def get_embedding_provider() -> DeterministicMockEmbeddingProvider:
    return DeterministicMockEmbeddingProvider()

# Вот эта функция у тебя случайно удалилась:
async def get_vector_store() -> InMemoryVectorStore:
    return _global_vector_store

async def get_llm_provider() -> GeminiLLMProvider:
    return GeminiLLMProvider()

async def get_rag_service(
    message_repo: MessageRepository = Depends(get_message_repository),
    embedding_provider: DeterministicMockEmbeddingProvider = Depends(get_embedding_provider),
    vector_store: InMemoryVectorStore = Depends(get_vector_store),
    llm_provider: DummyLLMProvider = Depends(get_llm_provider),
) -> RAGService:
    return RAGService(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        message_repo=message_repo,
        llm_provider=llm_provider,
    )