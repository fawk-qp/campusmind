"""Offline chunk search CLI for CampusMind.

The module depends only on the standard library so it can run without the
application settings, database, Telegram, or LLM dependencies.

Ranking is deliberately lexical and deterministic: query-token coverage plus a
contiguous-phrase bonus. It is an offline demo aid, not production semantic
retrieval and not a substitute for the application's embedding pipeline.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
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


def main(argv: list[str] | None = None) -> int:
    """Run the offline CLI and return a process-compatible exit status."""
    _configure_utf8_output()
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)

    try:
        if args.query is not None and any(not _tokenize(query) for query in args.query):
            raise ValueError("query must contain at least one word character")
        filters = parse_filters(args.filters)
        rows = load_corpus(args.corpus)
        filtered_rows = [row for row in rows if row_matches(row, filters)]
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(f"Corpus: {args.corpus or DEFAULT_CORPUS}")
        print(f"Corpus rows: {len(rows)}")
        print(f"Rows after filters: {len(filtered_rows)}")
        print(f"Filters: {_format_filters(filters)}")
        print(f"Limit: {args.limit}")
        print(f"Minimum score: {args.min_score:.4f}")
        print(f"Full chunk text: {'enabled' if args.full else 'disabled'}")
        print("Dry run complete; no search performed.")
        return 0

    if not filtered_rows:
        print("Error: No corpus rows match the active filters.", file=sys.stderr)
        return 2

    if args.interactive:
        return _run_interactive(rows, filters, args.limit, args.min_score, args.full)

    for index, query in enumerate(args.query):
        if index:
            print()
        _run_query(query, rows, filters, args.limit, args.min_score, args.full)
    return 0


def _build_parser() -> argparse.ArgumentParser:
    """Create the argument parser without reading configuration or credentials."""
    parser = argparse.ArgumentParser(
        description="Search a local JSONL chunk corpus with deterministic lexical ranking."
    )
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument(
        "--query",
        action="append",
        metavar="TEXT",
        help="run one non-interactive search; repeat for multiple queries",
    )
    modes.add_argument(
        "--interactive",
        action="store_true",
        help="start a local REPL; enter a query or 'help' for commands",
    )
    modes.add_argument(
        "--dry-run",
        action="store_true",
        help="load and filter the corpus, print its configuration, and exit",
    )
    parser.add_argument(
        "--filter",
        dest="filters",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="require case-insensitive metadata equality; repeat for AND semantics",
    )
    parser.add_argument("--corpus", type=Path, help=f"JSONL corpus (default: {DEFAULT_CORPUS})")
    parser.add_argument("--limit", type=_positive_int, default=3, help="maximum hits (default: 3)")
    parser.add_argument(
        "--min-score",
        type=_nonnegative_score,
        default=0.0,
        help="inclusive minimum lexical score (default: 0)",
    )
    parser.add_argument("--full", action="store_true", help="show complete chunk text")
    return parser


def _positive_int(value: str) -> int:
    """Parse a strictly positive command-line integer."""
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def _nonnegative_score(value: str) -> float:
    """Parse a finite, nonnegative lexical score threshold."""
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a finite number greater than or equal to 0") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than or equal to 0")
    return parsed


def _run_interactive(
    rows: list[dict[str, Any]],
    filters: dict[str, str],
    limit: int,
    min_score: float,
    full: bool,
) -> int:
    """Run a deterministic, EOF-safe local search REPL."""
    print("CampusMind offline lexical search. Enter 'help' for commands.")
    while True:
        try:
            print("campusmind> ", end="", flush=True)
            line = sys.stdin.readline()
        except KeyboardInterrupt:
            print("\nGoodbye.")
            return 0
        if line == "":
            print("\nGoodbye.")
            return 0

        command = line.strip()
        if not command:
            continue
        name, _, arguments = command.partition(" ")
        name = name.casefold()
        arguments = arguments.strip()

        if name in {"quit", "exit"}:
            print("Goodbye.")
            return 0
        if name == "help":
            _print_interactive_help()
            continue
        if name == "full":
            full = not full
            print(f"Full chunk text {'enabled' if full else 'disabled'}.")
            continue
        if name == "limit":
            try:
                limit = _parse_interactive_limit(arguments)
            except ValueError as exc:
                print(f"Error: {exc}")
            else:
                print(f"Result limit set to {limit}.")
            continue
        if name == "filter":
            _update_interactive_filters(filters, arguments)
            continue

        _run_query(command, rows, filters, limit, min_score, full)


def _parse_interactive_limit(value: str) -> int:
    """Validate a REPL limit without terminating the active session."""
    try:
        limit = int(value)
    except ValueError as exc:
        raise ValueError("limit must be a positive integer.") from exc
    if limit < 1:
        raise ValueError("limit must be a positive integer.")
    return limit


def _update_interactive_filters(filters: dict[str, str], arguments: str) -> None:
    """Show, add, replace, or clear metadata filters in the active REPL."""
    if not arguments:
        if len(filters) == 1:
            key, value = next(iter(filters.items()))
            print(f"Active filter: {key}={value}")
        else:
            print(f"Active filters: {_format_filters(filters)}")
        return
    if arguments.casefold() == "clear":
        filters.clear()
        print("All filters cleared.")
        return
    try:
        updated = parse_filters([arguments])
    except ValueError as exc:
        print(f"Error: {exc}")
        return
    key, value = next(iter(updated.items()))
    filters[key] = value
    print(f"Active filter: {key}={value}")


def _print_interactive_help() -> None:
    """Display the complete, stable REPL command reference."""
    print("Commands:")
    print("  TEXT                 search the filtered local corpus")
    print("  filter KEY=VALUE     add or replace a metadata filter")
    print("  filter               show active filters")
    print("  filter clear         remove all filters")
    print("  limit N              set the maximum number of hits")
    print("  full                 toggle complete chunk text")
    print("  help                 show this command reference")
    print("  quit | exit          leave interactive mode; EOF also exits")


def _run_query(
    query: str,
    rows: list[dict[str, Any]],
    filters: dict[str, str],
    limit: int,
    min_score: float,
    full: bool,
) -> None:
    """Filter and rank one query, then print a readable result section."""
    print(f"Query: {query}")
    print(f"Filters: {_format_filters(filters)}")
    filtered_rows = [row for row in rows if row_matches(row, filters)]
    if not filtered_rows:
        print("No corpus rows match the active filters.")
        return
    hits = rank_chunks(filtered_rows, query, limit=limit, min_score=min_score)
    if not hits:
        print("No matching chunks.")
        return
    print(f"Hits: {len(hits)}")
    for rank, hit in enumerate(hits, start=1):
        print()
        print(format_hit(hit, rank=rank, full=full))


def _format_filters(filters: dict[str, str]) -> str:
    """Format active filters in insertion order without exposing corpus payloads."""
    if not filters:
        return "none"
    return ", ".join(f"{key}={value}" for key, value in filters.items())


def _configure_utf8_output() -> None:
    """Use UTF-8 on configurable terminal streams; test captures need no changes."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
