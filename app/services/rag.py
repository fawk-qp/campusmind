import uuid
from typing import Any, Dict, List

from app.providers.interfaces import EmbeddingProvider, VectorStore
from app.repositories.message import MessageRepository
from app.services.chunking import TextChunker


class RAGService:
    """Ядро RAG-системы: индексация сообщений и поиск контекста."""

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
        message_repo: MessageRepository,
        chunker: TextChunker | None = None,
    ) -> None:
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store
        self.message_repo = message_repo
        self.chunker = chunker or TextChunker()

    async def index_chat_history(self, chat_id: uuid.UUID) -> int:
        """Скачивает сообщения из БД, нарезает на чанки, векторизует и сохраняет в Vector DB."""
        messages = list(await self.message_repo.get_by_chat(chat_id, limit=500))
        if not messages:
            return 0

        chunks = self.chunker.chunk_messages(messages)
        indexed_count = 0

        for chunk in chunks:
            # 1. Генерируем вектор для текста чанка
            vector = await self.embedding_provider.embed_text(chunk.text)

            # 2. Сохраняем вектор и метаданные в Vector DB
            payload = {
                "text": chunk.text,
                "chat_id": chunk.chat_id,
                "message_ids": chunk.message_ids,
            }
            await self.vector_store.upsert(id=chunk.chunk_id, vector=vector, payload=payload)
            indexed_count += 1

        return indexed_count

    async def search_relevant_context(
        self, query: str, limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Ищет наиболее релевантные куски контекста по текстовому запросу."""
        # 1. Переводим пользовательский вопрос в вектор
        query_vector = await self.embedding_provider.embed_text(query)

        # 2. Ищем близкие векторы
        search_results = await self.vector_store.search(vector=query_vector, limit=limit)
        return search_results