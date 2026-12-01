"""Tests for the offline corpus loader and search helpers used by the CLI."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import search_cli
from scripts.search_cli import (
    DEFAULT_CORPUS,
    format_hit,
    load_corpus,
    parse_filters,
    rank_chunks,
    row_matches,
)


class LoadCorpusTests(unittest.TestCase):
    """Behavior of ``load_corpus`` and the bundled demo corpus."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.tmp_path = Path(self._tmpdir.name)

    def _write(self, text: str, name: str = "corpus.jsonl") -> Path:
        path = self.tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_omitted_path_falls_back_to_default_corpus(self) -> None:
        rows = load_corpus()

        self.assertIsInstance(rows, list)
        self.assertGreaterEqual(len(rows), 6)
        self.assertEqual(rows, load_corpus(DEFAULT_CORPUS))

        ids = [row["id"] for row in rows]
        self.assertEqual(len(ids), len(set(ids)))
        for row in rows:
            self.assertIsInstance(row["id"], str)
            self.assertTrue(row["id"].strip())
            self.assertIsInstance(row["text"], str)
            self.assertTrue(row["text"].strip())

        # The demo data must exercise varied metadata.
        self.assertGreaterEqual(len({row["chat_id"] for row in rows}), 2)
        self.assertGreaterEqual(len({row["category"] for row in rows}), 2)
        self.assertEqual({row["is_useful"] for row in rows}, {True, False})
        self.assertGreaterEqual(len({tuple(row["message_ids"]) for row in rows}), 2)

    def test_explicit_existing_jsonl_is_loaded_with_metadata(self) -> None:
        path = self._write(
            json.dumps({"id": "c1", "text": "First chunk", "chat_id": "study", "is_useful": True})
            + "\n"
            + json.dumps({"id": "c2", "text": "Second chunk", "message_ids": [4, 5]})
            + "\n"
        )

        rows = load_corpus(path)

        self.assertEqual(
            rows,
            [
                {"id": "c1", "text": "First chunk", "chat_id": "study", "is_useful": True},
                {"id": "c2", "text": "Second chunk", "message_ids": [4, 5]},
            ],
        )

    def test_blank_and_whitespace_lines_are_ignored(self) -> None:
        path = self._write(
            "\n"
            + json.dumps({"id": "a", "text": "Alpha"})
            + "\n\n   \n"
            + json.dumps({"id": "b", "text": "Beta"})
            + "\n\n"
        )

        rows = load_corpus(path)

        self.assertEqual([row["id"] for row in rows], ["a", "b"])

    def test_unicode_text_and_metadata_are_preserved(self) -> None:
        original = {
            "id": "unicode-1",
            "text": "Café notes — 机器学习 🤖",
            "chat_id": "международный",
        }
        path = self._write(json.dumps(original, ensure_ascii=False) + "\n")

        self.assertEqual(load_corpus(path), [original])

    def test_missing_explicit_path_raises_value_error(self) -> None:
        missing = self.tmp_path / "does-not-exist.jsonl"

        with self.assertRaises(ValueError) as caught:
            load_corpus(missing)

        message = str(caught.exception)
        self.assertIn("does-not-exist.jsonl", message)
        self.assertIn("not found", message.lower())

    def test_malformed_json_reports_line_number(self) -> None:
        path = self._write(
            json.dumps({"id": "ok", "text": "valid"})
            + "\n"
            + "\n"
            + '{"id": "broken", "text": '
            + "\n"
        )

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        message = str(caught.exception)
        self.assertIn("line 3", message)
        self.assertIn("corpus.jsonl", message)

    def test_row_that_is_not_an_object_is_rejected(self) -> None:
        path = self._write('["not", "an", "object"]\n')

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        self.assertIn("line 1", str(caught.exception))

    def test_missing_id_is_rejected(self) -> None:
        path = self._write(json.dumps({"text": "No id here"}) + "\n")

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        message = str(caught.exception)
        self.assertIn("id", message)
        self.assertIn("line 1", message)

    def test_empty_id_is_rejected(self) -> None:
        path = self._write(json.dumps({"id": "   ", "text": "Blank id"}) + "\n")

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        self.assertIn("id", str(caught.exception))

    def test_non_string_id_is_rejected(self) -> None:
        path = self._write(json.dumps({"id": 7, "text": "Numeric id"}) + "\n")

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        self.assertIn("id", str(caught.exception))

    def test_missing_text_is_rejected(self) -> None:
        path = self._write(json.dumps({"id": "no-text"}) + "\n")

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        message = str(caught.exception)
        self.assertIn("text", message)
        self.assertIn("line 1", message)

    def test_empty_text_is_rejected(self) -> None:
        path = self._write(json.dumps({"id": "blank-text", "text": "  "}) + "\n")

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        self.assertIn("text", str(caught.exception))

    def test_duplicate_ids_are_rejected(self) -> None:
        path = self._write(
            json.dumps({"id": "dup", "text": "First"})
            + "\n"
            + json.dumps({"id": "unique", "text": "Second"})
            + "\n"
            + json.dumps({"id": "dup", "text": "Third"})
            + "\n"
        )

        with self.assertRaises(ValueError) as caught:
            load_corpus(path)

        message = str(caught.exception)
        self.assertIn("duplicate", message.lower())
        self.assertIn("dup", message)
        self.assertIn("line 3", message)


class ParseFiltersTests(unittest.TestCase):
    """Behavior of ``parse_filters`` for repeatable ``KEY=VALUE`` arguments."""

    def test_empty_values_produce_empty_mapping(self) -> None:
        self.assertEqual(parse_filters([]), {})

    def test_repeatable_pairs_are_parsed_in_order(self) -> None:
        filters = parse_filters(["category=deadlines", "chat_id=study-group-cs101"])

        self.assertEqual(
            filters,
            {"category": "deadlines", "chat_id": "study-group-cs101"},
        )
        self.assertEqual(list(filters), ["category", "chat_id"])

    def test_surrounding_whitespace_is_trimmed(self) -> None:
        self.assertEqual(
            parse_filters([" category = deadlines "]),
            {"category": "deadlines"},
        )

    def test_only_the_first_equals_sign_splits(self) -> None:
        self.assertEqual(parse_filters(["note=a=b=c"]), {"note": "a=b=c"})

    def test_invalid_filters_are_rejected(self) -> None:
        for raw in ["category", "=deadlines", "category=", "  =  ", ""]:
            with self.subTest(raw=raw), self.assertRaises(ValueError) as caught:
                parse_filters([raw])
            self.assertIn("KEY=VALUE", str(caught.exception))

    def test_duplicate_filter_keys_are_rejected(self) -> None:
        with self.assertRaises(ValueError) as caught:
            parse_filters(["category=deadlines", "category=social"])

        self.assertIn("category", str(caught.exception))


class RowMatchesTests(unittest.TestCase):
    """Behavior of ``row_matches`` for metadata filtering."""

    def setUp(self) -> None:
        self.row = {
            "id": "cs101-deadline",
            "text": "The final project proposal is due on Friday.",
            "chat_id": "study-group-cs101",
            "category": "deadlines",
            "is_useful": True,
            "message_ids": [101, 104],
        }

    def test_no_filters_match_every_row(self) -> None:
        self.assertTrue(row_matches(self.row, {}))

    def test_filters_are_combined_with_and_semantics(self) -> None:
        filters = {"category": "deadlines", "chat_id": "study-group-cs101"}
        self.assertTrue(row_matches(self.row, filters))

        filters["category"] = "social"
        self.assertFalse(row_matches(self.row, filters))

    def test_scalar_matching_is_case_insensitive(self) -> None:
        self.assertTrue(row_matches(self.row, {"category": "DEADLINES"}))
        self.assertTrue(row_matches(self.row, {"chat_id": "Study-Group-CS101"}))
        self.assertFalse(row_matches(self.row, {"category": "social"}))

    def test_boolean_and_numeric_scalars_match_by_text(self) -> None:
        self.assertTrue(row_matches(self.row, {"is_useful": "TRUE"}))
        self.assertFalse(row_matches(self.row, {"is_useful": "false"}))

        numeric = {"id": "n-1", "text": "Numeric metadata", "attempt": 3}
        self.assertTrue(row_matches(numeric, {"attempt": "3"}))

    def test_list_filters_use_membership(self) -> None:
        self.assertTrue(row_matches(self.row, {"message_ids": "104"}))
        self.assertTrue(row_matches(self.row, {"message_ids": "101"}))
        self.assertFalse(row_matches(self.row, {"message_ids": "999"}))

    def test_missing_keys_do_not_match(self) -> None:
        self.assertFalse(row_matches(self.row, {"missing_key": "anything"}))

    def test_none_and_container_values_do_not_match(self) -> None:
        row = {"id": "x", "text": "x", "category": None, "meta": {"a": 1}}

        self.assertFalse(row_matches(row, {"category": "none"}))
        self.assertFalse(row_matches(row, {"meta": "{'a': 1}"}))


class RankChunksTests(unittest.TestCase):
    """Behavior of the deterministic lexical ``rank_chunks`` helper."""

    def setUp(self) -> None:
        self.rows = [
            {
                "id": "office-hours",
                "text": "Office hours moved to Tuesday.",
                "category": "course-logistics",
            },
            {
                "id": "office-supplies",
                "text": "Office supplies and late hours policy.",
                "category": "library",
            },
            {
                "id": "coffee-union",
                "text": "Coffee near the student union.",
                "category": "social",
            },
            {
                "id": "library-loans",
                "text": "Library laptop loans last seven days.",
                "category": "library",
            },
        ]

    def test_token_coverage_orders_hits_by_relevance(self) -> None:
        hits = rank_chunks(self.rows, "office hours")

        self.assertEqual([hit["id"] for hit in hits], ["office-hours", "office-supplies"])
        self.assertEqual([hit["score"] for hit in hits], [1.25, 1.0])

    def test_phrase_bonus_is_explicit(self) -> None:
        phrase_hit = rank_chunks(self.rows, "office hours")[0]
        scattered_hit = rank_chunks(self.rows, "office hours")[1]

        self.assertEqual(phrase_hit["score"], 1.25)
        self.assertEqual(scattered_hit["score"], 1.0)

    def test_partial_coverage_produces_equal_scores(self) -> None:
        hits = rank_chunks(self.rows, "office coffee")

        self.assertEqual(
            [hit["id"] for hit in hits],
            ["coffee-union", "office-hours", "office-supplies"],
        )
        self.assertEqual([hit["score"] for hit in hits], [0.5, 0.5, 0.5])

    def test_chunk_id_is_the_deterministic_tie_breaker(self) -> None:
        rows = [
            {"id": "z-last", "text": "Shared keyword appears here."},
            {"id": "a-first", "text": "Shared keyword appears here."},
            {"id": "m-middle", "text": "Shared keyword appears here."},
        ]

        hits = rank_chunks(rows, "shared")

        self.assertEqual([hit["id"] for hit in hits], ["a-first", "m-middle", "z-last"])

    def test_default_limit_is_three(self) -> None:
        rows = [{"id": f"r{i}", "text": "office"} for i in range(5)]

        hits = rank_chunks(rows, "office")

        self.assertEqual(len(hits), 3)
        self.assertEqual([hit["id"] for hit in hits], ["r0", "r1", "r2"])

    def test_limit_is_applied_after_ranking(self) -> None:
        hits = rank_chunks(self.rows, "office hours", limit=1)

        self.assertEqual([hit["id"] for hit in hits], ["office-hours"])

    def test_invalid_limits_are_rejected(self) -> None:
        for limit in (0, -1, 1.5, "2", True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                rank_chunks(self.rows, "office", limit=limit)  # type: ignore[arg-type]

    def test_min_score_is_inclusive_and_filters_lower_scores(self) -> None:
        hits = rank_chunks(self.rows, "office hours", min_score=1.25)
        self.assertEqual([hit["id"] for hit in hits], ["office-hours"])

        hits = rank_chunks(self.rows, "office hours", min_score=1.26)
        self.assertEqual(hits, [])

        hits = rank_chunks(self.rows, "office hours", min_score=0.25)
        self.assertEqual(
            [hit["id"] for hit in hits],
            ["office-hours", "office-supplies"],
        )

    def test_non_finite_or_negative_min_score_is_rejected(self) -> None:
        for min_score in (float("nan"), float("inf"), float("-inf"), -0.1):
            with self.subTest(min_score=min_score), self.assertRaises(ValueError):
                rank_chunks(self.rows, "office", min_score=min_score)

    def test_blank_queries_return_no_hits(self) -> None:
        for query in ("", "   ", "\t\n"):
            with self.subTest(query=query):
                self.assertEqual(rank_chunks(self.rows, query), [])

    def test_query_matching_is_case_insensitive_and_tokenized(self) -> None:
        hits = rank_chunks(self.rows, "OFFICE-HOURS")

        self.assertEqual(hits[0]["id"], "office-hours")
        self.assertEqual(hits[0]["score"], 1.25)

    def test_rows_without_lexical_matches_are_excluded(self) -> None:
        self.assertEqual(rank_chunks(self.rows, "zebra"), [])

    def test_hit_shape_and_payload_identity(self) -> None:
        hits = rank_chunks(self.rows, "library")

        self.assertEqual(set(hits[0]), {"id", "score", "payload"})
        self.assertIsInstance(hits[0]["score"], float)
        self.assertIs(hits[0]["payload"], self.rows[3])
        self.assertEqual(hits[0]["payload"]["id"], "library-loans")

    def test_ranking_does_not_mutate_input_rows(self) -> None:
        original = [dict(row) for row in self.rows]

        rank_chunks(self.rows, "office hours")

        self.assertEqual(self.rows, original)


class FormatHitTests(unittest.TestCase):
    """Behavior of ``format_hit`` for full and truncated terminal output."""

    def setUp(self) -> None:
        self.payload = {
            "id": "cs101-deadline",
            "text": "The final project proposal is due on Friday.",
            "chat_id": "study-group-cs101",
            "category": "deadlines",
            "is_useful": True,
            "message_ids": [101, 104],
            "_private_note": "do not display",
            "embedding": [0.1, 0.2],
            "vector": [0.3],
        }
        self.hit = {"id": "cs101-deadline", "score": 0.75, "payload": self.payload}

    def test_header_includes_rank_id_and_score(self) -> None:
        output = format_hit(self.hit, rank=2)

        self.assertTrue(output.startswith("[2] cs101-deadline"))
        self.assertIn("score: 0.7500", output)
        self.assertIn("The final project proposal is due on Friday.", output)

    def test_public_metadata_is_displayed(self) -> None:
        output = format_hit(self.hit, rank=1)

        self.assertIn("chat_id: study-group-cs101", output)
        self.assertIn("category: deadlines", output)
        self.assertIn("is_useful: true", output)
        self.assertIn("message_ids: 101, 104", output)

    def test_private_and_vector_fields_are_hidden(self) -> None:
        output = format_hit(self.hit, rank=1)

        self.assertNotIn("_private_note", output)
        self.assertNotIn("do not display", output)
        self.assertNotIn("embedding:", output)
        self.assertNotIn("vector:", output)

    def test_long_text_is_truncated_by_default(self) -> None:
        long_text = "word " * 100
        self.payload["text"] = long_text

        output = format_hit(self.hit, rank=1)

        self.assertNotIn(long_text, output)
        self.assertIn("word word word", output)
        self.assertIn("...", output)
        self.assertIn("category: deadlines", output)

    def test_full_output_keeps_the_whole_text(self) -> None:
        long_text = "word " * 100
        self.payload["text"] = long_text

        output = format_hit(self.hit, rank=1, full=True)

        self.assertIn(long_text, output)
        self.assertNotIn("...", output)

    def test_short_text_is_not_altered(self) -> None:
        output = format_hit(self.hit, rank=1, full=True)

        self.assertIn(self.payload["text"], output)
        self.assertNotIn("...", output)

        preview = format_hit(self.hit, rank=1)
        self.assertIn(self.payload["text"], preview)
        self.assertNotIn("...", preview)


class _NoInput(io.StringIO):
    """Fail the test if a non-interactive command attempts to read stdin."""

    def readline(self, *args: object, **kwargs: object) -> str:
        raise AssertionError("stdin must not be read")


class CliTests(unittest.TestCase):
    """Observable behavior of one-shot, dry-run, and interactive CLI modes."""

    def invoke(
        self, argv: list[str], stdin: str = "", *, forbid_stdin: bool = False
    ) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        input_stream = _NoInput() if forbid_stdin else io.StringIO(stdin)
        with (
            patch("sys.stdin", input_stream),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            result = search_cli.main(argv)
        return result, stdout.getvalue(), stderr.getvalue()

    def test_query_applies_filters_and_formats_a_chunk_preview(self) -> None:
        result, stdout, stderr = self.invoke(
            [
                "--query",
                "project proposal",
                "--filter",
                "category=DEADLINES",
                "--limit",
                "1",
            ]
        )

        self.assertEqual(result, 0)
        self.assertEqual(stderr, "")
        self.assertIn("Query: project proposal", stdout)
        self.assertIn("[1] cs101-deadline (score: 1.2500)", stdout)
        self.assertIn("Submit the PDF", stdout)
        self.assertIn("...", stdout)
        self.assertIn("category: deadlines", stdout)
        self.assertNotIn("coffee-after-class", stdout)

    def test_full_query_output_does_not_truncate_chunk_text(self) -> None:
        result, stdout, _ = self.invoke(
            ["--query", "project proposal", "--limit", "1", "--full"]
        )

        self.assertEqual(result, 0)
        self.assertIn("keep the repository link in the comments.", stdout)
        self.assertNotIn("...", stdout)

    def test_repeatable_queries_have_separate_result_sections(self) -> None:
        result, stdout, _ = self.invoke(
            ["--query", "office hours", "--query", "merit scholarship"]
        )

        self.assertEqual(result, 0)
        self.assertIn("Query: office hours", stdout)
        self.assertIn("cs101-office-hours", stdout)
        self.assertIn("Query: merit scholarship", stdout)
        self.assertIn("merit-scholarship", stdout)

    def test_query_without_hits_is_a_successful_empty_search(self) -> None:
        result, stdout, stderr = self.invoke(["--query", "zebra"])

        self.assertEqual(result, 0)
        self.assertIn("No matching chunks.", stdout)
        self.assertEqual(stderr, "")

    def test_dry_run_reports_filtered_counts_without_reading_stdin(self) -> None:
        result, stdout, stderr = self.invoke(
            ["--dry-run", "--filter", "chat_id=study-group-cs101"],
            forbid_stdin=True,
        )

        self.assertEqual(result, 0)
        self.assertIn("Corpus rows: 8", stdout)
        self.assertIn("Rows after filters: 3", stdout)
        self.assertIn("chat_id=study-group-cs101", stdout)
        self.assertIn("Dry run complete; no search performed.", stdout)
        self.assertEqual(stderr, "")

    def test_filters_that_match_no_rows_return_an_error(self) -> None:
        result, _, stderr = self.invoke(
            ["--query", "project", "--filter", "category=missing"]
        )

        self.assertEqual(result, 2)
        self.assertIn("No corpus rows match the active filters.", stderr)

    def test_invalid_arguments_return_two_instead_of_raising_system_exit(self) -> None:
        cases = [
            [],
            ["--query", "office", "--interactive"],
            ["--query", "office", "--dry-run"],
            ["--query", "   "],
            ["--query", "..."],
            ["--query", "office", "--limit", "0"],
            ["--query", "office", "--min-score", "nan"],
            ["--query", "office", "--filter", "broken"],
            ["--unknown"],
        ]

        for argv in cases:
            with self.subTest(argv=argv):
                result, _, stderr = self.invoke(argv)
                self.assertEqual(result, 2)
                self.assertNotEqual(stderr, "")

    def test_missing_corpus_is_an_actionable_error(self) -> None:
        result, _, stderr = self.invoke(
            ["--query", "office", "--corpus", "missing-demo-corpus.jsonl"]
        )

        self.assertEqual(result, 2)
        self.assertIn("Corpus file not found", stderr)

    def test_interactive_help_filter_full_limit_and_quit(self) -> None:
        result, stdout, stderr = self.invoke(
            ["--interactive"],
            "help\n"
            "filter category=deadlines\n"
            "project proposal\n"
            "filter\n"
            "limit 1\n"
            "full\n"
            "project proposal\n"
            "quit\n",
        )

        self.assertEqual(result, 0)
        self.assertIn("Commands:", stdout)
        self.assertIn("filter KEY=VALUE", stdout)
        self.assertIn("Active filter: category=deadlines", stdout)
        self.assertIn("Full chunk text enabled.", stdout)
        self.assertIn("Result limit set to 1.", stdout)
        self.assertIn("keep the repository link in the comments.", stdout)
        self.assertIn("Goodbye.", stdout)
        self.assertEqual(stderr, "")

    def test_interactive_filter_clear_restores_corpus(self) -> None:
        result, stdout, _ = self.invoke(
            ["--interactive"],
            "filter category=deadlines\nfilter clear\nfilter\noffice hours\nexit\n",
        )

        self.assertEqual(result, 0)
        self.assertIn("All filters cleared.", stdout)
        self.assertIn("Active filters: none", stdout)
        self.assertIn("cs101-office-hours", stdout)

    def test_interactive_errors_do_not_terminate_the_session(self) -> None:
        result, stdout, stderr = self.invoke(
            ["--interactive"],
            "limit 0\nfilter invalid\nunknown=command\nlibrary\nquit\n",
        )

        self.assertEqual(result, 0)
        self.assertIn("Error: limit must be a positive integer.", stdout)
        self.assertIn("Error: Invalid filter", stdout)
        self.assertIn("library-laptop-loans", stdout)
        self.assertEqual(stderr, "")

    def test_immediate_eof_exits_cleanly(self) -> None:
        result, stdout, stderr = self.invoke(["--interactive"], "")

        self.assertEqual(result, 0)
        self.assertIn("Goodbye.", stdout)
        self.assertEqual(stderr, "")


if __name__ == "__main__":
    unittest.main()
