<p align="center">
  <img src="./assets/banner.svg" alt="CampusMind — Async Telegram RAG Knowledge Platform" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/fawk-qp/campusmind/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/fawk-qp/campusmind/ci.yml?branch=master&style=flat-square&label=CI&labelColor=0D1117&color=161B22" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.12%2B-242933?style=flat-square&labelColor=0D1117&logo=python&logoColor=F2F4F8" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/FastAPI-asyncpg-161B22?style=flat-square&labelColor=0D1117&logo=fastapi&logoColor=F2F4F8" alt="FastAPI + asyncpg" />
  <img src="https://img.shields.io/badge/PostgreSQL-Alembic-161B22?style=flat-square&labelColor=0D1117&logo=postgresql&logoColor=F2F4F8" alt="PostgreSQL 16 + Alembic" />
  <img src="https://img.shields.io/badge/React%2019-Vite-161B22?style=flat-square&labelColor=0D1117&logo=react&logoColor=F2F4F8" alt="React 19 + Vite" />
  <img src="https://img.shields.io/badge/Offline%20CLI-58%20Pytest-242933?style=flat-square&labelColor=0D1117" alt="Offline CLI + 58 Pytest" />
  <img src="https://img.shields.io/badge/License-MIT-161B22?style=flat-square&labelColor=0D1117" alt="MIT License" />
</p>

<p align="center">
  <strong>CampusMind (<code>tg-study-rag</code>)</strong> turns saved study-group Telegram conversations into a searchable knowledge base — combining an async FastAPI backend, PostgreSQL 16 persistence, an in-memory vector store, optional OpenRouter-backed RAG answers, a React 19/Vite frontend, and a zero-dependency offline search CLI.
</p>

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## Offline Search CLI Showcase

<p align="center">
  <img src="./assets/cli-demo.svg" alt="CampusMind offline search_cli.py terminal session on bundled English corpus" width="100%" />
</p>

<p align="center">
  <em>Real captured execution of <code>scripts/search_cli.py</code> against the bundled 8-chunk English corpus (<code>examples/search_corpus.jsonl</code>) with metadata filtering and 58/58 passing tests.</em>
</p>

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## System Architecture

```mermaid
flowchart LR
    TG["Telegram Ingestion (Telethon Sync)"] --> DB["PostgreSQL 16 (asyncpg + Alembic)"]
    DB --> CHUNK["TextChunker & Hash Embeddings"]
    CHUNK --> VEC["Process-Local Vector Store (In-Memory)"]
    VEC --> RAG["RAG Service (Context + OpenRouter LLM)"]
    CORPUS["JSONL Corpus (examples/search_corpus.jsonl)"] --> CLI["Offline Lexical Retriever (scripts/search_cli.py)"]
    RAG --> API["FastAPI /api/v1 & React 19 Vite UI"]
    CLI --> TERM["Zero-Key Terminal Output & REPL"]
```

- **Backend pipeline (`app/`):** Telethon ingests chat history into PostgreSQL (`app/db/`, `alembic/`). `RAGService` chunks stored messages, embeds text via the configured provider, indexes chunks into the process-local vector store, and queries OpenRouter via the configured LLM provider.
- **Offline CLI (`scripts/search_cli.py`):** Uses Python's standard library only — zero database, Telegram session, `.env`, or LLM keys needed. Note that the offline CLI performs deterministic **lexical demonstration ranking** (unique query-token coverage + contiguous phrase bonus), distinct from the backend's vector store.

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## Deep-Dives

<details>
<summary><strong>Sample JSONL Corpus Records &amp; Ranking Rules</strong></summary>

Each nonblank line in `examples/search_corpus.jsonl` (8 demo records) is a JSON object with unique nonempty string `id` and `text`, plus arbitrary filterable metadata fields:

```json
{"id": "cs101-deadline", "text": "The final project proposal for CS 101 is due on Friday, December 12 at 23:59. Submit the PDF through the course portal and keep the repository link in the comments.", "chat_id": "study-group-cs101", "category": "deadlines", "is_useful": true, "message_ids": [101, 104]}
{"id": "cs101-office-hours", "text": "Professor Lee moved office hours to Tuesday and Thursday from 14:00 to 15:30 in Room 4B. Bring specific questions about the lab assignment.", "chat_id": "study-group-cs101", "category": "course-logistics", "is_useful": true, "message_ids": [118, 119, 124]}
{"id": "calculus-review-session", "text": "The calculus review session will cover integration by parts and improper integrals. Practice problems are posted in the shared drive, and solutions appear after the session.", "chat_id": "math-review", "category": "exam-prep", "is_useful": true, "message_ids": [55, 58]}
```

- **Lexical scoring:** `matched_unique_tokens / total_unique_query_tokens`, plus `+0.25` when the full multi-token sequence appears contiguously (`1.2500` maximum). Ties break on ascending `id`.
- **Vector / hidden keys:** Payload fields such as `embedding`, `dense_vector`, `sparse_vector`, `vector_id`, and `score` are hidden from terminal previews automatically.

</details>

<details>
<summary><strong>Filter Combinations &amp; Interactive REPL Commands</strong></summary>

Repeatable `--filter KEY=VALUE` flags combine with **AND** semantics and compare case-insensitively against scalar values and list elements (`is_useful=true`, `message_ids=104`):

```bash
# Single metadata filter + top hit
python scripts/search_cli.py --query "project proposal" --filter category=deadlines --limit 1

# Multi-filter AND query (chat_id + boolean metadata + list membership)
python scripts/search_cli.py --query "office hours" --filter chat_id=study-group-cs101 --filter is_useful=true --filter message_ids=119 --full

# Score threshold + corpus validation dry-run
python scripts/search_cli.py --query "scholarship" --min-score 0.5
python scripts/search_cli.py --dry-run
```

### Interactive REPL (`python scripts/search_cli.py --interactive`)

| Command | Behavior |
| :--- | :--- |
| `filter KEY=VALUE` | Add or replace a metadata filter. |
| `filter` | Display active metadata filters. |
| `filter clear` | Clear all active filters. |
| `limit N` | Update the maximum number of hits returned. |
| `full` | Toggle complete chunk text vs 120-char preview truncation. |
| `help` | Print REPL command help. |
| `quit` / `exit` | Exit cleanly (`EOF` and `Ctrl+C` also exit with code `0`). |

</details>

<details>
<summary><strong>Full CLI Option Reference</strong></summary>

| Option | Behavior |
| :--- | :--- |
| `--query TEXT` | Run a non-interactive lexical query (repeatable for multiple query sections). |
| `--interactive` | Launch the offline interactive REPL. |
| `--filter KEY=VALUE` | Case-insensitive metadata equality (list values match any element). Repeatable for AND semantics; duplicate keys rejected. |
| `--corpus PATH` | Load a custom JSONL corpus instead of `examples/search_corpus.jsonl`. |
| `--limit N` | Return at most `N` hits (positive integer, default `3`). |
| `--min-score SCORE` | Inclusive finite nonnegative score threshold (default `0.0`). |
| `--full` | Print complete chunk text without truncation. |
| `--dry-run` | Validate schema and apply filters, print counts/configuration, and exit without reading stdin. |

Exactly one mode (`--query`, `--interactive`, or `--dry-run`) is required. Invalid arguments, bad corpus rows, or filters matching zero rows exit with code `2`. A valid query with zero lexical hits prints `No matching chunks.` and exits with code `0`.

</details>

<details>
<summary><strong>Backend API, Configuration &amp; Verification Suite</strong></summary>

### FastAPI Endpoints (`app/api/v1/`)

| Route | Purpose |
| :--- | :--- |
| `GET /api/v1/health` | Verify API and PostgreSQL database connectivity. |
| `POST /api/v1/ingest/telegram/sync?chat_id=...` | Synchronize Telegram chat history into PostgreSQL. |
| `POST /api/v1/search/index/{chat_id}` | Chunk stored messages and upsert embeddings into the in-memory vector store. |
| `GET /api/v1/search/query?q=...&limit=3` | Retrieve top matching chunks (`limit` `1–10`). |
| `POST /api/v1/ask?question=...` | Generate grounded answers from retrieved context via OpenRouter (`GEMINI_API_KEY` config field). |

### Environment Variables (`.env`)

- `DATABASE_URL` (required for backend API/Alembic)
- `GEMINI_API_KEY` (OpenRouter API key setting used by the RAG dependency)
- `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_SESSION_NAME` (Telegram ingestion)

*Never commit `.env`, `*.session*`, or token files.*

### Verification Commands

```bash
python -m pytest -q                              # 58 passed, 26 subtests passed
python -m compileall -q app scripts alembic
python scripts/eval_retrieval.py                  # requires DATABASE_URL in env
python scripts/search_cli.py --dry-run
cd frontend && npm ci && npm run build
```

</details>

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## Quick Start

```bash
# 1. Zero-key offline CLI demo (no PostgreSQL or API keys required)
python scripts/search_cli.py --query "project proposal" --filter category=deadlines --limit 1

# 2. Full backend + PostgreSQL + React UI
python -m venv .venv && .venv\Scripts\activate   # or source .venv/bin/activate
pip install -e ".[dev]"
docker compose up -d && cp .env.example .env
alembic upgrade head && uvicorn app.main:app --reload
cd frontend && npm ci && npm run dev
```

MIT License · See [`LICENSE`](LICENSE) · Author: **Radim** ([`@fawk-qp`](https://github.com/fawk-qp))
