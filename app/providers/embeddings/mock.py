import hashlib
from typing import List
from app.providers.interfaces import EmbeddingProvider


class DeterministicMockEmbeddingProvider(EmbeddingProvider):
    """
    Детерминированный эмбеддер для тестов и локальной разработки.
    Генерирует воспроизводимый вектор фиксированной размерности (dimension=128) на основе хэша текста.
    """

    def __init__(self, dimension: int = 128) -> None:
        self.dimension = dimension

    async def embed_text(self, text: str) -> List[float]:
        # Создаем воспроизводимый хэш от входной строки
        hash_digest = hashlib.sha256(text.encode("utf-8")).digest()
        
        # Разворачиваем хэш в вектор нужной размерности
        vector: List[float] = []
        for i in range(self.dimension):
            byte_val = hash_digest[i % len(hash_digest)]
            # Нормализуем значение в диапазон [-1.0, 1.0]
            norm_val = (byte_val / 127.5) - 1.0
            vector.append(norm_val)

        return vector

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [await self.embed_text(t) for t in texts]