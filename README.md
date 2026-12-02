<p align="center">
  <img src="./assets/banner.svg" alt="CampusMind — Async Telegram RAG Knowledge Platform" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/fawk-qp/campusmind/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/fawk-qp/campusmind/ci.yml?branch=master&style=flat-square&label=CI&labelColor=090B10&color=34D399" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.12%2B-090B10?style=flat-square&labelColor=00F0FF&logo=python&logoColor=090B10" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/FastAPI-asyncpg-090B10?style=flat-square&labelColor=8B5CF6&logo=fastapi&logoColor=FFFFFF" alt="FastAPI + asyncpg" />
  <img src="https://img.shields.io/badge/PostgreSQL-Alembic-090B10?style=flat-square&labelColor=8B5CF6&logo=postgresql&logoColor=FFFFFF" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/React%2019-Vite-090B10?style=flat-square&labelColor=E2E8F0&logo=react&logoColor=090B10" alt="React 19 + Vite" />
  <img src="https://img.shields.io/badge/Offline%20CLI-58%20Pytest-090B10?style=flat-square&labelColor=FF2A85" alt="Offline CLI + 58 Pytest" />
</p>

<p align="center">
  <strong>CampusMind (<code>tg-study-rag</code>)</strong> turns saved study-group Telegram conversations into a searchable knowledge base — combining a FastAPI backend, PostgreSQL persistence, an in-memory vector store, optional OpenRouter-backed answers, a React/Vite frontend, and a zero-dependency offline search CLI.
</p>

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## Offline search CLI

Run a one-shot query from the repository root:

```console
$ python scripts/search_cli.py --query "project proposal" --filter category=deadlines --limit 1
Query: project proposal
Filters: category=deadlines
Hits: 1

[1] cs101-deadline (score: 1.2500)
    The final project proposal for CS 101 is due on Friday, December 12 at 23:59. Submit the PDF through the course portal a...
    category: deadlines
    chat_id: study-group-cs101
    is_useful: true
    message_ids: 101, 104
```

This output was captured from the bundled English corpus at `examples/search_corpus.jsonl`. Preview text is truncated by default; add `--full` to print complete chunks.

### Options

| Option | Behavior |
| --- | --- |
| `--query TEXT` | Run one non-interactive search. Repeat the option for multiple result sections. |
| `--interactive` | Start the offline REPL. `quit`, `exit`, EOF, and Ctrl+C end the session cleanly. |
| `--filter KEY=VALUE` | Require case-insensitive metadata equality. Repeat for AND semantics; list metadata uses membership matching. |
| `--corpus PATH` | Read a different JSONL corpus instead of the bundled demo. |
| `--limit N` | Return at most `N` hits; `N` must be a positive integer. |
| `--min-score SCORE` | Apply an inclusive, finite, nonnegative lexical score threshold. |
| `--full` | Disable text-preview truncation. |
| `--dry-run` | Load, validate, and filter the corpus, print configuration and row counts, then exit without reading stdin. |

Exactly one of `--query`, `--interactive`, or `--dry-run` is required. Invalid arguments, corpus errors, and filters that exclude every row return exit status `2`. A valid query with no lexical hits prints `No matching chunks.` and returns `0`.

### Interactive commands

Start the REPL with `python scripts/search_cli.py --interactive`, then enter query text or a command:

| Command | Behavior |
| --- | --- |
| `filter KEY=VALUE` | Add or replace a metadata filter. |
| `filter` | Show active filters. |
| `filter clear` | Remove all filters. |
| `limit N` | Change the result limit. |
| `full` | Toggle complete chunk text. |
| `help` | Show the command reference. |
| `quit` or `exit` | Leave the REPL. |

For example, `filter category=deadlines` restricts subsequent queries to deadline chunks until the filter is replaced or cleared.

### Corpus format and ranking

Each nonblank JSONL line must be an object with a unique, nonempty string `id` and a nonempty string `text`. Additional fields become displayable, filterable metadata:

```json
{"id":"cs101-deadline","text":"The project proposal is due Friday.","category":"deadlines","message_ids":[101,104]}
```

The CLI ranks unique query-token coverage case-insensitively and adds a `0.25` bonus for an exact contiguous multi-token phrase. Ties use ascending chunk IDs. This is deterministic **lexical demonstration ranking**, not the application's vector retrieval and not a semantic-search benchmark. Dry-run mode validates and filters only; it does not call an embedding model or any external service.

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## Application architecture

- `app/api/`: FastAPI routes and dependency wiring.
- `app/services/`: ingestion, chunking, and RAG orchestration.
- `app/providers/`: Telegram, deterministic hash embeddings, in-memory vectors, and the OpenRouter-compatible LLM provider.
- `app/db/` and `alembic/`: SQLAlchemy models, sessions, and migrations.
- `frontend/`: React 19 and Vite single-page application.
- `scripts/search_cli.py`: independent standard-library offline CLI; it does not import application configuration, database, Telegram, or LLM modules.

### Backend API

| Route | Purpose |
| --- | --- |
| `GET /api/v1/health` | Check API and database connectivity. |
| `POST /api/v1/ingest/telegram/sync?chat_id=...` | Synchronize Telegram history into PostgreSQL. |
| `POST /api/v1/search/index/{chat_id}` | Chunk a stored chat and index it into the process-local vector store. |
| `GET /api/v1/search/query?q=...&limit=3` | Search indexed chunks (`limit` is `1`–`10`). |
| `POST /api/v1/ask?question=...` | Generate an answer from retrieved context through the configured LLM provider. |

The vector store is in memory: restart the backend or reindex after process state is cleared. The current embedding provider is a deterministic hash-based development implementation, not a production semantic embedding model.

## Run the application

### 1. Configure the backend

Python `3.12` or newer and PostgreSQL are required.

```bash
python -m venv .venv
# Activate .venv using your platform's standard command.
pip install -e ".[dev]"
docker compose up -d
cp .env.example .env
# Set DATABASE_URL and any provider credentials you use in .env.
alembic upgrade head
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive OpenAPI documentation is at `http://127.0.0.1:8000/docs`.

Configuration notes:

- `DATABASE_URL` is mandatory for application settings and database-backed routes.
- `GEMINI_API_KEY` is the existing setting name for the provider that calls OpenRouter. The current RAG dependency constructs this provider; there is no automatic dummy-LLM fallback.
- `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, and `TELEGRAM_SESSION_NAME` are used for Telegram synchronization.
- The offline CLI reads none of these variables and never reads `.env`.

### 2. Run the frontend

```bash
cd frontend
npm ci
npm run dev
```

Vite serves the development UI at `http://127.0.0.1:5173`. Build the production bundle with `npm run build`.

<p align="center">
  <img src="./assets/divider.svg" alt="" width="100%" />
</p>

## Verification

```bash
python -m pytest -q
python -m compileall -q app scripts alembic
python scripts/eval_retrieval.py
python scripts/search_cli.py --dry-run
cd frontend && npm ci && npm run build
```

For retrieval evaluation, run `python scripts/eval_retrieval.py` with a valid `DATABASE_URL` setting if importing application configuration requires it; the script's built-in evaluation corpus remains separate from the new offline CLI demo data.

Never commit `.env`, `.env.*` variants other than `.env.example`, `*.session*`, token files, or generated environment contents. These rules are enforced by `.gitignore`; always review staged filenames before committing.
