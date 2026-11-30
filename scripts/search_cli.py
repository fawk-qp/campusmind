"""Offline chunk search CLI for CampusMind.

The module depends only on the standard library so it can run without the
application settings, database, Telegram, or LLM dependencies.

Ranking is deliberately lexical and deterministic: query-token coverage plus a
contiguous-phrase bonus. It is an offline demo aid, not production semantic
retrieval and not a substitute for the application's embedding pipeline.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

DEFAULT_CORPUS = Path(__file__).resolve().parent.parent / "examples" / "search_corpus.jsonl"

_TEXT_PREVIEW_LENGTH = 120
_HIDDEN_PAYLOAD_FIELDS = frozenset(
    {
        "dense_vector",
        "embedding",
        "embedding_model",
        "embeddings",
        "score",
        "sparse_vector",
        "vector",
        "vector_id",
        "vectors",
    }
)


def load_corpus(path: Path | None = None) -> list[dict[str, Any]]:
    """Load and validate a JSONL chunk corpus.

    Each nonblank line must be a JSON object with a unique, nonempty string
    ``id`` and a nonempty string ``text``. All other keys are preserved as
    metadata.

    Args:
        path: Corpus file to load. When omitted, ``DEFAULT_CORPUS`` is used.

    Returns:
        The corpus rows in file order.

    Raises:
        ValueError: If the file is missing, contains invalid JSON, or has a
            row that violates the required schema.
    """
    corpus_path = DEFAULT_CORPUS if path is None else Path(path)
    if not corpus_path.exists():
        raise ValueError(f"Corpus file not found: {corpus_path}")
    if not corpus_path.is_file():
        raise ValueError(f"Corpus path is not a file: {corpus_path}")

    rows: list[dict[str, Any]] = []
    seen_ids: dict[str, int] = {}

    for line_number, raw_line in enumerate(
        corpus_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line:
            continue

        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Invalid JSON on line {line_number} of {corpus_path}: {exc.msg}"
            ) from exc

        if not isinstance(row, dict):
            raise ValueError(
                f"Corpus row on line {line_number} of {corpus_path} must be a JSON object"
            )

        for field in ("id", "text"):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Corpus row on line {line_number} of {corpus_path} "
                    f"requires a nonempty string {field!r}"
                )

        chunk_id: str = row["id"]
        if chunk_id in seen_ids:
            raise ValueError(
                f"Duplicate corpus id {chunk_id!r} on line {line_number} of {corpus_path} "
                f"(first seen on line {seen_ids[chunk_id]})"
            )
        seen_ids[chunk_id] = line_number
        rows.append(row)

    return rows


def parse_filters(values: list[str]) -> dict[str, str]:
    """Parse repeatable ``KEY=VALUE`` filter arguments.

    Keys and values are trimmed. Only the first ``=`` separates the pair, so a
    value may contain additional equals signs. Duplicate keys are rejected
    because their AND semantics would be ambiguous.

    Args:
        values: Raw ``KEY=VALUE`` strings, usually from ``--filter``.

    Returns:
        A mapping of metadata key to expected value, in first-seen order.

    Raises:
        ValueError: If an entry is not a string, lacks ``=``, has an empty key
            or value, or repeats an earlier key.
    """
    filters: dict[str, str] = {}

    for raw in values:
        if not isinstance(raw, str):
            raise ValueError(f"Filter must be a string in KEY=VALUE form: {raw!r}")

        key, separator, value = raw.partition("=")
        key = key.strip()
        value = value.strip()

        if not separator or not key or not value:
            raise ValueError(
                f"Invalid filter {raw!r}; expected KEY=VALUE with nonempty key and value"
            )
        if key in filters:
            raise ValueError(f"Duplicate filter key {key!r}")

        filters[key] = value

    return filters


def row_matches(row: dict[str, Any], filters: dict[str, str]) -> bool:
    """Return whether a corpus row satisfies every metadata filter.

    Filters are combined with AND semantics. Scalar values and list members are
    compared case-insensitively through their text form, so ``is_useful=true``
    and ``message_ids=104`` work as expected. Missing keys, ``None``, and
    container values do not match.
    """
    for key, expected in filters.items():
        if key not in row:
            return False
        if not _matches_filter_value(row[key], expected.strip().casefold()):
            return False
    return True


def rank_chunks(
    rows: list[dict[str, Any]],
    query: str,
    limit: int = 3,
    min_score: float = 0.0,
) -> list[dict[str, Any]]:
    """Rank rows by deterministic lexical relevance to ``query``.

    Each row is scored by the fraction of unique query tokens it contains, plus
    a ``0.25`` bonus when the full query token sequence appears contiguously
    (for multi-token queries). Rows without any matching token are omitted.
    Ties break on ascending chunk ``id``. Scores are capped at ``1.25``.

    ``min_score`` is inclusive. The query is tokenized case-insensitively on
    Unicode word characters, so punctuation and hyphens separate tokens.

    Args:
        rows: Validated corpus rows with string ``id`` and ``text``.
        query: User query text. Blank queries produce no hits.
        limit: Maximum number of hits, applied after sorting.
        min_score: Minimum inclusive score, from ``0.0`` upward.

    Returns:
        Hits shaped as ``{"id": str, "score": float, "payload": row}``, highest
        score first.

    Raises:
        ValueError: If the query, limit, score, or row schema is invalid.

    Note:
        This is lexical demo ranking, not production semantic retrieval.
    """
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")
    if isinstance(min_score, bool) or not isinstance(min_score, (int, float)):
        raise ValueError("min_score must be a finite number")
    threshold = float(min_score)
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("min_score must be a finite number greater than or equal to 0")

    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    unique_query_tokens = list(dict.fromkeys(query_tokens))
    token_count = len(unique_query_tokens)
    hits: list[dict[str, Any]] = []

    for row in rows:
        chunk_id = row.get("id")
        text = row.get("text")
        if not isinstance(chunk_id, str) or not chunk_id.strip():
            raise ValueError("Corpus row requires a nonempty string 'id'")
        if not isinstance(text, str):
            raise ValueError(f"Corpus row {chunk_id!r} requires a string 'text'")

        row_tokens = _tokenize(text)
        row_token_set = set(row_tokens)
        matched = sum(1 for token in unique_query_tokens if token in row_token_set)
        if matched == 0:
            continue

        coverage = matched / token_count
        bonus = 0.25 if len(query_tokens) > 1 and _contains_phrase(
            row_tokens, query_tokens
        ) else 0.0
        score = round(coverage + bonus, 6)
        if score < threshold:
            continue

        hits.append({"id": chunk_id, "score": score, "payload": row})

    hits.sort(key=lambda hit: (-float(hit["score"]), str(hit["id"])))
    return hits[:limit]


def format_hit(hit: dict[str, Any], rank: int, full: bool = False) -> str:
    """Format one ranked hit for terminal display.

    The header shows rank, chunk ID, and score. The text is truncated to
    ``_TEXT_PREVIEW_LENGTH`` characters with a trailing ``...`` unless
    ``full`` is true. Public metadata is shown one key per line in sorted
    order; private keys (leading underscore) and vector/embedding fields are
    excluded.
    """
    if isinstance(rank, bool) or not isinstance(rank, int) or rank < 1:
        raise ValueError("rank must be a positive integer")

    chunk_id = hit.get("id")
    if not isinstance(chunk_id, str) or not chunk_id.strip():
        raise ValueError("hit requires a nonempty string 'id'")

    score_value = hit.get("score")
    if isinstance(score_value, bool) or not isinstance(score_value, (int, float)):
        raise ValueError("hit requires a numeric 'score'")

    payload = hit.get("payload")
    if not isinstance(payload, dict):
        raise ValueError("hit requires a dictionary 'payload'")

    text = payload.get("text")
    if not isinstance(text, str):
        raise ValueError("hit payload requires a string 'text'")

    preview = text if full else _truncate_text(text)
    lines = [
        f"[{rank}] {chunk_id} (score: {float(score_value):.4f})",
        f"    {preview}",
    ]

    for key in sorted(payload):
        if not isinstance(key, str) or key in {"id", "text"}:
            continue
        if key.startswith("_") or key.casefold() in _HIDDEN_PAYLOAD_FIELDS:
            continue
        lines.append(f"    {key}: {_format_metadata_value(payload[key])}")

    return "\n".join(lines)


def _tokenize(text: str) -> list[str]:
    """Return lowercased Unicode word tokens without underscores."""
    return re.findall(r"[^\W_]+", text.casefold())


def _contains_phrase(haystack: list[str], needle: list[str]) -> bool:
    """Return whether ``needle`` appears contiguously inside ``haystack``."""
    size = len(needle)
    if size == 0 or size > len(haystack):
        return False
    return any(
        haystack[index : index + size] == needle
        for index in range(len(haystack) - size + 1)
    )


def _matches_filter_value(value: Any, expected: str) -> bool:
    """Match a row metadata value against an already-normalized filter value."""
    if isinstance(value, (list, tuple)):
        return any(_scalar_matches(item, expected) for item in value)
    return _scalar_matches(value, expected)


def _scalar_matches(value: Any, expected: str) -> bool:
    """Compare a scalar value's text form case-insensitively."""
    if value is None or isinstance(value, (dict, list, tuple, set)):
        return False
    return str(value).strip().casefold() == expected


def _truncate_text(text: str, limit: int = _TEXT_PREVIEW_LENGTH) -> str:
    """Shorten text to ``limit`` characters and append an ASCII ellipsis."""
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "..."


def _format_metadata_value(value: Any) -> str:
    """Render a metadata value deterministically for human-readable output."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, (list, tuple)):
        return ", ".join(_format_metadata_value(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)
