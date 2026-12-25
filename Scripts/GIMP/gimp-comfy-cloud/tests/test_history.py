"""Offline tests for bounded, credential-free generated-result history."""

from __future__ import annotations

from dataclasses import fields
import unittest

from history import HistoryEntry, SessionHistory

PNG = b"\x89PNG\r\n\x1a\n"


def add_result(history: SessionHistory, marker: bytes, **overrides) -> HistoryEntry:
    """Add a small synthetic PNG-shaped value with display metadata."""
    values = {
        "image_png": PNG + marker,
        "workflow_name": "Test workflow",
        "positive_prompt": "A test result",
        "result_offset": (12, 34),
    }
    values.update(overrides)
    return history.add(**values)


class SessionHistoryTests(unittest.TestCase):
    def test_newest_result_is_first_with_image_and_offset(self) -> None:
        history = SessionHistory()
        add_result(history, b"old")
        newest = add_result(history, b"new", positive_prompt="New prompt")

        self.assertEqual(history.entries, (newest, history.entries[1]))
        self.assertEqual(newest.image_png, PNG + b"new")
        self.assertEqual(newest.result_offset, (12, 34))
        self.assertEqual(newest.positive_prompt, "New prompt")
        self.assertEqual(history.total_bytes, len(PNG) * 2 + 6)

    def test_count_limit_evicts_oldest_and_updates_bytes(self) -> None:
        history = SessionHistory(max_entries=2)
        first = add_result(history, b"1")
        second = add_result(history, b"2")
        third = add_result(history, b"3")

        self.assertEqual(history.entries, (third, second))
        self.assertNotIn(first, history.entries)
        self.assertEqual(history.total_bytes, 2 * (len(PNG) + 1))

    def test_byte_limit_evicts_oldest_before_count_limit(self) -> None:
        size = len(PNG) + 4
        history = SessionHistory(max_entries=8, max_bytes=size * 2)
        add_result(history, b"1111")
        second = add_result(history, b"2222")
        third = add_result(history, b"3333")

        self.assertEqual(history.entries, (third, second))
        self.assertEqual(history.total_bytes, size * 2)

    def test_oversized_or_invalid_result_does_not_change_history(self) -> None:
        history = SessionHistory(max_bytes=len(PNG) + 2)
        existing = add_result(history, b"ok")

        with self.assertRaisesRegex(ValueError, "PNG"):
            add_result(history, b"bad", image_png=b"not-a-png")
        with self.assertRaisesRegex(ValueError, "exceeds"):
            add_result(history, b"large")
        self.assertEqual(history.entries, (existing,))

    def test_clear_releases_entries_and_resets_byte_count(self) -> None:
        history = SessionHistory()
        add_result(history, b"one")
        history.clear()
        add_result(history, b"two")

        self.assertEqual(len(history.entries), 1)
        self.assertEqual(history.entries[0].image_png, PNG + b"two")
        self.assertEqual(history.total_bytes, len(PNG) + 3)

    def test_label_is_single_line_and_bounded(self) -> None:
        history = SessionHistory()
        entry = add_result(
            history,
            b"label",
            positive_prompt="A prompt\nwith lines " + "x" * 100,
        )

        self.assertNotIn("\n", entry.label)
        self.assertIn("Test workflow", entry.label)
        self.assertTrue(entry.label.endswith("..."))
        self.assertLessEqual(len(entry.label), 120)

    def test_entry_has_no_credential_or_client_fields(self) -> None:
        names = {field.name for field in fields(HistoryEntry)}
        self.assertEqual(
            names,
            {
                "image_png",
                "workflow_name",
                "positive_prompt",
                "result_offset",
                "created_at",
                "job_id",
                "output_filename",
                "workflow_id",
                "workflow_version",
                "workflow_sha256",
                "source_png_sha256",
                "mask_png_sha256",
                "output_png_sha256",
            },
        )

    def test_job_workflow_source_and_output_provenance_are_retained(self) -> None:
        history = SessionHistory()
        entry = add_result(
            history,
            b"linked",
            job_id="job-123",
            output_filename="result.png",
            workflow_id="cloud-workflow-id",
            workflow_version="Latest saved content",
            workflow_sha256="a" * 64,
            source_png_sha256="b" * 64,
            mask_png_sha256=None,
            output_png_sha256="c" * 64,
        )

        self.assertEqual(entry.job_id, "job-123")
        self.assertEqual(entry.workflow_sha256, "a" * 64)
        self.assertEqual(entry.source_png_sha256, "b" * 64)
        self.assertIsNone(entry.mask_png_sha256)
        self.assertEqual(entry.output_png_sha256, "c" * 64)

    def test_invalid_retention_limits_are_rejected(self) -> None:
        for kwargs in (
            {"max_entries": 0},
            {"max_entries": True},
            {"max_bytes": 0},
            {"max_bytes": False},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                SessionHistory(**kwargs)


if __name__ == "__main__":
    unittest.main()
