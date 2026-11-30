"""Мини-скрипт оценки качества поиска (retrieval eval) для CampusMind.

Запуск из корня репозитория:
    python scripts/eval_retrieval.py

Что делает:
  1. Индексирует eval-корпус (eval/corpus.jsonl, если есть, иначе встроенный демо-набор)
     в InMemoryVectorStore через выбранный EmbeddingProvider.
  2. Прогоняет eval-запросы (eval/queries.jsonl или встроенный набор).
  3. Считает recall@k, precision@k и MRR и печатает сводную таблицу.

Формат eval/corpus.jsonl (по строке на чанк):
    {"id": "chunk-1", "text": "Текст сообщения...", "chat_id": "demo"}

Формат eval/queries.jsonl:
    {"query": "Когда дедлайн по курсовой?", "relevant_ids": ["chunk-3"], "k": 3}
"""

import asyncio
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.providers.embeddings.mock import DeterministicMockEmbeddingProvider
from app.providers.vector.in_memory import InMemoryVectorStore

CORPUS_PATH = Path("eval/corpus.jsonl")
QUERIES_PATH = Path("eval/queries.jsonl")
DEFAULT_K = 3

# Встроенный демо-набор, чтобы скрипт работал без eval/-файлов.
DEMO_CORPUS = [
    {"id": "c1", "text": "Дедлайн по курсовой работе — 15 декабря. Сдавать на кафедре ИТМО.", "chat_id": "demo"},
    {"id": "c2", "text": "Собрание старост уже прошло, следующая встреча в пятницу в 18:00.", "chat_id": "demo"},
    {"id": "c3", "text": "В столовой новый меню на неделю, есть веганские позиции.", "chat_id": "demo"},
    {"id": "c4", "text": "Лабораторная №3 по сетям: настроить VLAN и сдать отчёт до конца месяца.", "chat_id": "demo"},
]

DEMO_QUERIES = [
    {"query": "когда сдавать курсовую", "relevant_ids": ["c1"], "k": 3},
    {"query": "расписание собраний", "relevant_ids": ["c2"], "k": 3},
    {"query": "меню в столовой", "relevant_ids": ["c3"], "k": 3},
    {"query": "лабораторная по сетям", "relevant_ids": ["c4"], "k": 3},
]


def _load_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _recall_at_k(ranked_ids: List[str], relevant: set, k: int) -> float:
    top = ranked_ids[:k]
    hits = len(set(top) & relevant)
    return hits / len(relevant) if relevant else 0.0


def _precision_at_k(ranked_ids: List[str], relevant: set, k: int) -> float:
    top = ranked_ids[:k]
    return len(set(top) & relevant) / k if k else 0.0


def _mrr(ranked_ids: List[str], relevant: set) -> float:
    for rank, item_id in enumerate(ranked_ids, start=1):
        if item_id in relevant:
            return 1.0 / rank
    return 0.0


async def main() -> int:
    corpus = _load_jsonl(CORPUS_PATH) or DEMO_CORPUS
    queries = _load_jsonl(QUERIES_PATH) or DEMO_QUERIES

    if not corpus or not queries:
        print("Ошибка: пустой корпус или набор запросов.")
        return 1

    embedder = DeterministicMockEmbeddingProvider()
    store = InMemoryVectorStore()

    for chunk in corpus:
        vector = await embedder.embed_text(chunk["text"])
        await store.upsert(
            id=chunk["id"],
            vector=vector,
            payload={"text": chunk["text"], "chat_id": chunk.get("chat_id", "demo")},
        )

    print(f"Корпус: {len(corpus)} чанков | Запросов: {len(queries)}\n")
    print(f"{'query':<42} {'R@k':>6} {'P@k':>6} {'MRR':>6}")
    print("-" * 66)

    recalls, precisions, mrrs = [], [], []
    for q in queries:
        k = int(q.get("k", DEFAULT_K))
        relevant = set(q["relevant_ids"])
        qvec = await embedder.embed_text(q["query"])
        results = await store.search(vector=qvec, limit=max(k, len(corpus)))
        ranked_ids = [r["id"] for r in results]

        r, p, m = _recall_at_k(ranked_ids, relevant, k), _precision_at_k(ranked_ids, relevant, k), _mrr(ranked_ids, relevant)
        recalls.append(r)
        precisions.append(p)
        mrrs.append(m)
        print(f"{q['query'][:40]:<42} {r:>6.2f} {p:>6.2f} {m:>6.2f}")

    n = len(queries)
    print("-" * 66)
    print(f"{'MEAN':<42} {sum(recalls)/n:>6.2f} {sum(precisions)/n:>6.2f} {sum(mrrs)/n:>6.2f}")
    print("\nПримечание: метрики посчитаны на детерминированном mock-эмбеддере —")
    print("для оценки реального качества подставьте prod-провайдер и eval/-файлы.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
