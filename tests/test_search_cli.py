"""Tests for the offline chunk corpus loader used by the search CLI."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.search_cli import DEFAULT_CORPUS, load_corpus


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


if __name__ == "__main__":
    unittest.main()
