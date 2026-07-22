import uuid
from typing import Any, Dict, List

from app.providers.interfaces import EmbeddingProvider, LLMProvider, VectorStore
from app.repositories.message import MessageRepository
from app.services.chunking import TextChunker


class RAGService:
    """Ядро RAG-системы: индексация сообщений и генерация ответов."""

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
        message_repo: MessageRepository,
        llm_provider: LLMProvider,
        chunker: TextChunker | None = None,
    ) -> None:
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store
        self.message_repo = message_repo
        self.llm_provider = llm_provider
        self.chunker = chunker or TextChunker()

    async def index_chat_history(self, chat_id: uuid.UUID) -> int:
        messages = list(await self.message_repo.get_by_chat(chat_id, limit=500))
        if not messages:
            return 0

        chunks = self.chunker.chunk_messages(messages)
        indexed_count = 0

        for chunk in chunks:
            vector = await self.embedding_provider.embed_text(chunk.text)
            payload = {
                "text": chunk.text,
                "chat_id": chunk.chat_id,
                "message_ids": chunk.message_ids,
            }
            await self.vector_store.upsert(id=chunk.chunk_id, vector=vector, payload=payload)
            indexed_count += 1

        return indexed_count

    async def search_relevant_context(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        query_vector = await self.embedding_provider.embed_text(query)
        return await self.vector_store.search(vector=query_vector, limit=limit)

    async def ask_question(self, question: str) -> str:
        """
        Главный метод системы:
        1. Ищет контекст по вопросу.
        2. Формирует системный промпт.
        3. Запрашивает ответ у LLM.
        """
        # 1. Поиск релевантной информации (Retrieval)
        search_results = await self.search_relevant_context(question, limit=3)
        
        if not search_results or search_results[0]["score"] == 0.0:
            return "К сожалению, я не нашел информации по вашему вопросу в истории чатов."

        # 2. Сборка контекста (Augmentation)
        context_texts = [res["payload"]["text"] for res in search_results]
        context_str = "\n\n---\n\n".join(context_texts)

        # 3. Формирование промпта
        prompt = (
            f"Ты — умный AI-ассистент CampusMind. Твоя задача — отвечать на вопросы "
            f"пользователей, опираясь ТОЛЬКО на предоставленный ниже контекст из чатов.\n\n"
            f"КОНТЕКСТ:\n{context_str}\n\n"
            f"ВОПРОС ПОЛЬЗОВАТЕЛЯ:\n{question}\n\n"
            f"ОТВЕТ:"
        )

        # 4. Генерация ответа (Generation)
        answer = await self.llm_provider.generate_response(prompt=prompt)
        return answer