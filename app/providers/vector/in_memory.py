import math
from typing import Any, List, Dict
from app.providers.interfaces import VectorStore


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Вычисляет косинусное сходство между двумя векторами."""
    dot_product = sum(a * b for a, b in zip(v1, v2))
    magnitude_v1 = math.sqrt(sum(a * a for a in v1))
    magnitude_v2 = math.sqrt(sum(b * b for b in v2))

    if magnitude_v1 == 0 or magnitude_v2 == 0:
        return 0.0

    return dot_product / (magnitude_v1 * magnitude_v2)


class InMemoryVectorStore(VectorStore):
    """Векторное хранилище в памяти для быстрых тестов и отладки."""

    def __init__(self) -> None:
        self._store: Dict[str, Dict[str, Any]] = {}

    async def upsert(self, id: str, vector: List[float], payload: Dict[str, Any]) -> None:
        self._store[id] = {
            "vector": vector,
            "payload": payload,
        }

    async def search(self, vector: List[float], limit: int = 5) -> List[Dict[str, Any]]:
        results = []

        for item_id, data in self._store.items():
            score = cosine_similarity(vector, data["vector"])
            results.append({
                "id": item_id,
                "score": score,
                "payload": data["payload"],
            })

        # Сортируем по убыванию сходства
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]