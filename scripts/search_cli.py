"""Offline chunk search CLI for CampusMind.

The module depends only on the standard library so it can run without the
application settings, database, Telegram, or LLM dependencies.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_CORPUS = Path(__file__).resolve().parent.parent / "examples" / "search_corpus.jsonl"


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
