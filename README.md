# CampusMind

> **Что это:** RAG-платформа поверх истории Telegram-чатов — ИИ отвечает на вопросы по сохранённым сообщениям.
> **Зачем:** превращает «мёртвую» историю переписки в базу знаний: сообщения фильтруются от флуда, чанкуются, индексируются в векторном хранилище и используются как контекст для LLM.
> **Как запустить:** `docker compose up -d` (PostgreSQL) → `cp .env.example .env` → `alembic upgrade head` → `uvicorn app.main:app` + `cd frontend && npm run dev`.

## Архитектура

```mermaid
flowchart LR
    subgraph Sources
        TG[Telegram userbot<br/>Telethon client]
        API[Ingest API<br/>/api/v1/ingest]
    end

    subgraph Backend["FastAPI backend (app/)"]
        CHAT[MessageAIProcessor<br/>фильтр флуда + категоризация<br/>Gemini LLM]
        RAG[RAGService<br/>chunking → embed → search → ask]
        CHUNK[TextChunker]
    end

    subgraph Providers
        EMB[EmbeddingProvider<br/>mock / prod]
        VEC[VectorStore<br/>in-memory cosine]
        LLM[LLMProvider<br/>Gemini / mock]
    end

    subgraph Storage
        PG[(PostgreSQL<br/>messages, categories)]
    end

    TG -->|история чатов| PG
    API --> PG
    PG --> CHAT
    CHAT --> LLM
    PG --> RAG
    RAG --> CHUNK --> EMB --> VEC
    RAG --> LLM

    subgraph Frontend
        UI[React + Vite SPA<br/>frontend/]
    end
    UI -->|REST /api/v1| Backend
```

## Структура

| Каталог | Назначение |
| :--- | :--- |
| `app/api/v1/` | REST-эндпоинты: `ingest`, `search` (`index`, `search`, `ask`), `chat`, `categories` |
| `app/services/` | `MessageAIProcessor` (фильтрация/категоризация), `TextChunker`, `RAGService` |
| `app/providers/` | Интерфейсы + реализации: `llm` (Gemini/mock), `embeddings` (mock), `vector` (in-memory), `telegram` (Telethon) |
| `app/db/` | SQLAlchemy-модели, Alembic-миграции, asyncpg-сессии |
| `frontend/` | React + Vite SPA |

## Запуск

### 1. Зависимости

```bash
cp .env.example .env   # заполнить значения (GEMini/Telegram опциональны)
docker compose up -d   # PostgreSQL на :5432
pip install -e ".[dev]"
alembic upgrade head
```

### 2. Backend и Frontend

```bash
uvicorn app.main:app --reload          # API → http://localhost:8000/docs
cd frontend && npm install && npm run dev   # SPA → http://localhost:5173
```

## Оценка качества поиска (retrieval eval)

Мини-скрипт `scripts/eval_retrieval.py` считает recall@k / precision@k / MRR
на корпусе и запросах из `eval/` (без файлов работает на встроенном демо-наборе):

```bash
python scripts/eval_retrieval.py
```

Форматы данных — в docstring скрипта. Для честной оценки подставьте prod-эмбеддер
и разметку `relevant_ids` на реальных данных.

## Переменные окружения

См. `.env.example`: `DATABASE_URL`, `GEMINI_API_KEY`, `TELEGRAM_API_ID`,
`TELEGRAM_API_HASH`, `TELEGRAM_SESSION_NAME`. `.env` и `*.session*` в `.gitignore`.

## Варианты нового названия

Текущее имя `campusmind` рабочее, но при ребрендинге кандидаты:

1. **ChatterMind** — акцент на «мыслящем» поиске по чатам.
2. **ChatArchive AI** — прямое описание: архив чатов + ИИ.
3. **MindVault** — «хранилище знаний» из переписки.
4. **TelegramBrain** — нейронная метафора поверх Telegram-истории.
5. **Recall** — коротко, отсылка к поиску/припоминанию.

> Репозиторий пока не переименован — это только предложения.

## Статус

MVP: ingest → категоризация → чанкинг → векторный поиск → RAG-ответы.
В планах: prod-провайдер эмбеддингов (сейчас mock), персистентное векторное
хранилище (сейчас in-memory), полноценная eval-методология.
