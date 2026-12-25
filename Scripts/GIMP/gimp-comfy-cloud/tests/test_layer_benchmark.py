"""Offline tests for bounded PNG analysis and benchmark-run aggregation."""

from __future__ import annotations

import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from layer_benchmark import (  # noqa: E402
    RUBRIC_CATEGORIES,
    aggregate_runs,
    analyze_png,
    canonical_json_bytes,
    sha256_hex,
    write_new_json,
)


def chunk(kind: bytes, data: bytes) -> bytes:
    """Build a PNG chunk with its correct CRC."""
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def make_png(
    rows: list[list[tuple[int, ...]]],
    *,
    color_type: int = 6,
    extra_chunks: list[tuple[bytes, bytes]] | None = None,
    filters: list[int] | None = None,
) -> bytes:
    """Build a tiny non-interlaced 8-bit PNG, exercising real scanline filters."""
    height = len(rows)
    width = len(rows[0])
    channels = {0: 1, 2: 3, 4: 2, 6: 4}[color_type]
    filters = filters or [0] * height
    raw = bytearray()
    previous = bytearray(width * channels)
    for row_values, filter_type in zip(rows, filters):
        row = bytearray(channel for pixel in row_values for channel in pixel)
        raw.append(filter_type)
        for index, value in enumerate(row):
            left = row[index - channels] if index >= channels else 0
            above = previous[index]
            upper_left = previous[index - channels] if index >= channels else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = above
            elif filter_type == 3:
                predictor = (left + above) // 2
            elif filter_type == 4:
                estimate = left + above - upper_left
                distances = [
                    abs(estimate - left),
                    abs(estimate - above),
                    abs(estimate - upper_left),
                ]
                predictor = [left, above, upper_left][distances.index(min(distances))]
            else:
                raise ValueError("Unknown fixture filter")
            raw.append((value - predictor) & 0xFF)
        previous = row
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    chunks = [(b"IHDR", ihdr)]
    chunks.extend(extra_chunks or [])
    chunks.extend([(b"IDAT", zlib.compress(bytes(raw))), (b"IEND", b"")])
    return b"\x89PNG\r\n\x1a\n" + b"".join(chunk(kind, data) for kind, data in chunks)


def run_record(**overrides) -> dict:
    """Build a valid run record with explicit per-test overrides."""
    scores = {category: 4 for category in RUBRIC_CATEGORIES}
    record = {
        "candidate": "candidate-a",
        "brief_id": "brief-1",
        "replicate": 1,
        "status": "succeeded",
        "latency_seconds": 10.0,
        "credits": 2.0,
        "accepted": True,
        "hard_gate_failures": [],
        "reviewer_scores": {"reviewer-a": scores},
        "structural_metrics": {"layers": 3},
    }
    record.update(overrides)
    return record


class PngAnalysisTests(unittest.TestCase):
    def write_png(self, directory: str, data: bytes, name: str = "tiny.png") -> Path:
        """Write one generated fixture to the test's temporary directory."""
        path = Path(directory) / name
        path.write_bytes(data)
        return path

    def test_alpha_counts_bbox_source_hash_and_all_filter_types(self) -> None:
        rows = [
            [(0, 0, 0, 0), (10, 20, 30, 255), (40, 50, 60, 128)],
            [(1, 2, 3, 0), (11, 21, 31, 255), (41, 51, 61, 1)],
        ]
        data = make_png(rows, filters=[1, 4])
        with tempfile.TemporaryDirectory() as directory:
            result = analyze_png(self.write_png(directory, data))
        self.assertEqual(result["source_name"], "tiny.png")
        self.assertEqual(result["source_bytes"], len(data))
        self.assertEqual(result["source_sha256"], sha256_hex(data))
        self.assertEqual((result["width"], result["height"]), (3, 2))
        self.assertEqual(result["bit_depth"], 8)
        self.assertEqual(result["color_type"], 6)
        self.assertEqual(result["interlace"], 0)
        self.assertTrue(result["has_alpha"])
        self.assertIsNone(result["pixel_analysis_error"])
        self.assertEqual(
            result["pixel_analysis"],
            {
                "pixel_count": 6,
                "fully_transparent": 2,
                "fully_opaque": 2,
                "partial_alpha": 2,
                "alpha_min": 0,
                "alpha_max": 255,
                "nontransparent_bbox": [1, 0, 3, 2],
            },
        )

    def test_all_transparent_has_null_bbox(self) -> None:
        data = make_png([[(0, 0, 0, 0)]])
        with tempfile.TemporaryDirectory() as directory:
            result = analyze_png(self.write_png(directory, data))
        self.assertIsNone(result["pixel_analysis"]["nontransparent_bbox"])
        self.assertEqual(result["pixel_analysis"]["fully_transparent"], 1)

    def test_opaque_rgb_and_gray_are_fully_opaque(self) -> None:
        rgb = make_png([[(1, 2, 3), (4, 5, 6)]], color_type=2, filters=[3])
        gray = make_png([[(10,), (20,)]], color_type=0, filters=[2])
        with tempfile.TemporaryDirectory() as directory:
            rgb_result = analyze_png(self.write_png(directory, rgb, "rgb.png"))
            gray_result = analyze_png(self.write_png(directory, gray, "gray.png"))
        for result in (rgb_result, gray_result):
            self.assertFalse(result["has_alpha"])
            self.assertEqual(result["pixel_analysis"]["fully_opaque"], 2)
            self.assertEqual(result["pixel_analysis"]["alpha_min"], 255)
            self.assertEqual(
                result["pixel_analysis"]["nontransparent_bbox"], [0, 0, 2, 1]
            )

    def test_gray_alpha_and_transparency_key(self) -> None:
        gray_alpha = make_png([[(10, 0), (20, 64)]], color_type=4)
        keyed = make_png(
            [[(1, 2, 3), (4, 5, 6)]],
            color_type=2,
            extra_chunks=[(b"tRNS", struct.pack(">3H", 1, 2, 3))],
        )
        with tempfile.TemporaryDirectory() as directory:
            alpha_result = analyze_png(self.write_png(directory, gray_alpha, "ga.png"))
            keyed_result = analyze_png(self.write_png(directory, keyed, "key.png"))
        self.assertEqual(alpha_result["pixel_analysis"]["partial_alpha"], 1)
        self.assertTrue(keyed_result["has_alpha"])
        self.assertEqual(keyed_result["pixel_analysis"]["fully_transparent"], 1)
        self.assertEqual(
            keyed_result["pixel_analysis"]["nontransparent_bbox"], [1, 0, 2, 1]
        )

    def test_profile_and_color_metadata_are_recorded_not_applied(self) -> None:
        profile = b"not-an-icc-decoder-input"
        compressed = zlib.compress(profile)
        iccp = b"fixture profile\x00\x00" + compressed
        chromaticities = struct.pack(
            ">8I", 31270, 32900, 64000, 33000, 30000, 60000, 15000, 6000
        )
        data = make_png(
            [[(10, 20, 30, 255)]],
            extra_chunks=[
                (b"iCCP", iccp),
                (b"sRGB", b"\x00"),
                (b"gAMA", struct.pack(">I", 45455)),
                (b"cHRM", chromaticities),
            ],
        )
        with tempfile.TemporaryDirectory() as directory:
            result = analyze_png(self.write_png(directory, data))
        metadata = result["metadata"]
        self.assertEqual(metadata["icc_profile"]["name"], "fixture profile")
        self.assertEqual(metadata["icc_profile"]["byte_length"], len(profile))
        self.assertEqual(metadata["icc_profile"]["sha256"], sha256_hex(profile))
        self.assertEqual(
            metadata["icc_profile"]["compressed_byte_length"], len(compressed)
        )
        self.assertFalse(metadata["icc_profile"]["applied_to_decoded_pixels"])
        self.assertEqual(metadata["srgb"], {"rendering_intent": 0})
        self.assertEqual(metadata["gamma"], 0.45455)
        self.assertEqual(metadata["chromaticities"]["red_x"], 0.64)

    def test_bad_crc_truncation_signature_and_missing_iend_fail(self) -> None:
        data = make_png([[(1, 2, 3, 255)]])
        corrupt_crc = data[:29] + b"\x00\x00\x00\x00" + data[33:]
        with tempfile.TemporaryDirectory() as directory:
            cases = {
                "signature.png": b"not a png",
                "crc.png": corrupt_crc,
                "truncated.png": data[:-3],
                "iend.png": data[:-12],
            }
            for name, fixture in cases.items():
                with self.subTest(name=name), self.assertRaises(ValueError):
                    analyze_png(self.write_png(directory, fixture, name))

    def test_trailing_data_after_iend_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_png(directory, make_png([[(1, 2, 3, 255)]]) + b"trailing")
            with self.assertRaisesRegex(ValueError, "after IEND"):
                analyze_png(path)

    def test_unsupported_pixels_retain_metadata(self) -> None:
        data = bytearray(make_png([[(1, 2, 3, 255)]]))
        data[28] = 1  # Adam7 interlace; update the IHDR CRC below.
        header_crc = zlib.crc32(data[12:29]) & 0xFFFFFFFF
        data[29:33] = struct.pack(">I", header_crc)
        with tempfile.TemporaryDirectory() as directory:
            result = analyze_png(self.write_png(directory, bytes(data)))
        self.assertEqual(result["width"], 1)
        self.assertIsNone(result["pixel_analysis"])
        self.assertIn("non-interlaced 8-bit", result["pixel_analysis_error"])

    def test_decompressed_limit_is_enforced_before_large_allocation(self) -> None:
        data = make_png([[(1, 2, 3, 255)]])
        with tempfile.TemporaryDirectory() as directory:
            result = analyze_png(
                self.write_png(directory, data), max_decompressed_bytes=4
            )
        self.assertIsNone(result["pixel_analysis"])
        self.assertIn("above the 4-byte limit", result["pixel_analysis_error"])
        with self.assertRaises(ValueError):
            analyze_png("unused.png", max_decompressed_bytes=0)


class AggregationTests(unittest.TestCase):
    def test_medians_worst_costs_and_failed_cancelled_inclusion(self) -> None:
        records = [
            run_record(
                replicate=1,
                latency_seconds=10,
                credits=2,
                reviewer_scores={"a": {category: 5 for category in RUBRIC_CATEGORIES}},
            ),
            run_record(
                replicate=2,
                status="failed",
                latency_seconds=30,
                credits=3,
                accepted=False,
                hard_gate_failures=["missing layers"],
                reviewer_scores={"a": {category: 1 for category in RUBRIC_CATEGORIES}},
            ),
            run_record(
                replicate=3,
                status="cancelled",
                latency_seconds=20,
                credits=5,
                accepted=False,
                reviewer_scores={},
                structural_metrics=None,
            ),
            run_record(
                replicate=4,
                latency_seconds=40,
                credits=6,
                reviewer_scores={"a": {category: 3 for category in RUBRIC_CATEGORIES}},
            ),
        ]
        result = aggregate_runs(records)["candidate-a"]
        self.assertEqual(result["run_count"], 4)
        self.assertEqual(
            result["status_counts"], {"succeeded": 2, "failed": 1, "cancelled": 1}
        )
        self.assertEqual(result["failure_count"], 1)
        self.assertEqual(result["accepted_count"], 2)
        self.assertEqual(result["hard_gate_failed_run_count"], 1)
        self.assertEqual(result["total_credits"], 16)
        self.assertEqual(result["cost_per_accepted_result"], 8)
        self.assertEqual(result["latency_seconds"], {"median": 25, "worst": 40})
        self.assertEqual(
            result["rubric_scores"]["brief_compliance"],
            {"median": 3, "worst": 1},
        )

    def test_reviewer_disagreement_is_per_run_category_and_max(self) -> None:
        scores_a = {category: 2 for category in RUBRIC_CATEGORIES}
        scores_b = {category: 5 for category in RUBRIC_CATEGORIES}
        second_a = dict(scores_a)
        second_a["economics"] = 1
        second_b = dict(scores_b)
        second_b["economics"] = 4
        result = aggregate_runs(
            [
                run_record(reviewer_scores={"a": scores_a, "b": scores_b}),
                run_record(replicate=2, reviewer_scores={"a": second_a, "b": second_b}),
            ]
        )["candidate-a"]["reviewer_disagreement"]
        self.assertEqual(result["per_run"][0]["ranges"]["economics"], 3)
        self.assertEqual(result["per_run"][1]["ranges"]["economics"], 3)
        self.assertEqual(result["max_by_category"]["economics"], 3)
        self.assertEqual(result["max"], 3)

    def test_no_scores_or_costs_are_null_and_missing_evidence_is_counted(self) -> None:
        result = aggregate_runs(
            [
                run_record(
                    latency_seconds=None,
                    credits=None,
                    reviewer_scores={},
                    structural_metrics=None,
                )
            ]
        )["candidate-a"]
        self.assertIsNone(result["total_credits"])
        self.assertIsNone(result["cost_per_accepted_result"])
        self.assertEqual(result["latency_seconds"], {"median": None, "worst": None})
        for category in RUBRIC_CATEGORIES:
            self.assertEqual(
                result["rubric_scores"][category], {"median": None, "worst": None}
            )
            self.assertEqual(result["missing_evidence"]["rubric_scores"][category], 1)
        self.assertEqual(result["missing_evidence"]["latency_seconds"], 1)
        self.assertEqual(result["missing_evidence"]["credits"], 1)
        self.assertEqual(result["missing_evidence"]["reviewer_scores"], 1)
        self.assertEqual(result["missing_evidence"]["structural_metrics"], 1)
        self.assertIsNone(result["reviewer_disagreement"]["max"])

    def test_no_accepted_results_has_null_unit_cost(self) -> None:
        result = aggregate_runs([run_record(accepted=False, credits=4)])["candidate-a"]
        self.assertEqual(result["total_credits"], 4)
        self.assertIsNone(result["cost_per_accepted_result"])

    def test_hard_gate_acceptance_and_invalid_fields_are_rejected(self) -> None:
        invalid_records = [
            run_record(accepted=True, hard_gate_failures=["source altered"]),
            run_record(accepted=True, status="failed"),
            run_record(accepted=True, status="cancelled"),
            run_record(status="unknown"),
            run_record(latency_seconds=-1),
            run_record(credits=math.inf),
            run_record(accepted=1),
            run_record(replicate=True),
            run_record(reviewer_scores={"a": {"brief_compliance": 0}}),
            run_record(reviewer_scores={"a": {"unknown": 4}}),
            run_record(hard_gate_failures="none"),
            run_record(structural_metrics=[]),
        ]
        for record in invalid_records:
            with self.subTest(record=record), self.assertRaises(ValueError):
                aggregate_runs([record])
        with self.assertRaisesRegex(ValueError, "missing fields"):
            aggregate_runs([{"candidate": "incomplete"}])

    def test_candidates_are_grouped_and_empty_input_is_empty(self) -> None:
        result = aggregate_runs([run_record(candidate="z"), run_record(candidate="a")])
        self.assertEqual(list(result), ["a", "z"])
        self.assertEqual(aggregate_runs([]), {})


class JsonOutputTests(unittest.TestCase):
    def test_canonical_exclusive_output_and_symlink_refusal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "report.json"
            value = {"z": 1, "a": "caf\u00e9"}
            self.assertEqual(write_new_json(destination, value), destination)
            self.assertEqual(
                destination.read_bytes(), canonical_json_bytes(value) + b"\n"
            )
            self.assertEqual(json.loads(destination.read_text(encoding="utf-8")), value)
            before = destination.read_bytes()
            with self.assertRaises(FileExistsError):
                write_new_json(destination, {"replacement": True})
            self.assertEqual(destination.read_bytes(), before)

            target = Path(directory) / "target.json"
            target.write_text("preserve", encoding="utf-8")
            link = Path(directory) / "link.json"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlinks unavailable: {exc}")
            with self.assertRaises(FileExistsError):
                write_new_json(link, {"replacement": True})
            self.assertEqual(target.read_text(encoding="utf-8"), "preserve")

    def test_missing_parent_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                write_new_json(Path(directory) / "missing" / "report.json", {})


if __name__ == "__main__":
    unittest.main()
