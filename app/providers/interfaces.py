import abc
from dataclasses import dataclass
from typing import Any, List, Optional

@dataclass
class ProviderMessage:
    source_id: str
    chat_source_id: str
    sender_source_id: str
    content: str
    created_at: Any


class MessageProvider(abc.ABC):
    """Интерфейс для источников данных (Telegram, Slack, Discord)"""

    @abc.abstractmethod
    async def connect(self) -> None:
        pass

    @abc.abstractmethod
    async def disconnect(self) -> None:
        pass

    @abc.abstractmethod
    async def fetch_history(self, chat_id: str, limit: Optional[int] = 100) -> List[ProviderMessage]:
        pass


class LLMProvider(abc.ABC):
    """Интерфейс для языковых моделей (OpenAI, Claude, Llama)"""

    @abc.abstractmethod
    async def generate_response(self, prompt: str, context: Optional[str] = None) -> str:
        pass


class EmbeddingProvider(abc.ABC):
    """Интерфейс для векторизации текста"""

    @abc.abstractmethod
    async def embed_text(self, text: str) -> List[float]:
        pass

    @abc.abstractmethod
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        pass


class VectorStore(abc.ABC):
    """Интерфейс для векторных баз данных (Qdrant, pgvector, Milvus)"""

    @abc.abstractmethod
    async def upsert(self, id: str, vector: List[float], payload: dict[str, Any]) -> None:
        pass

    @abc.abstractmethod
    async def search(self, vector: List[float], limit: int = 5) -> List[dict[str, Any]]:
        pass