"""Offline tests for structural SVG benchmark records."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1]
WORKSPACE = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PLUGIN))

import svg_benchmark  # noqa: E402


class SvgBenchmarkTests(unittest.TestCase):
    """Verify deterministic measurements and conservative run provenance."""

    def test_measures_geometry_palette_text_and_features(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "sample.svg"
            source.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" '
                'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
                'width="10" height="20" viewBox="0 0 10 20">'
                '<g inkscape:groupmode="layer" id="layer">'
                '<path id="p" fill="#fb6452" d="M0 0L2 2Z"/>'
                '<text fill="rgb(3, 182, 177)">Label</text>'
                '<linearGradient id="g"/>'
                '</g></svg>',
                encoding="utf-8",
            )
            result = svg_benchmark.analyze_svg(source)
        self.assertEqual(result["structure"]["path_count"], 1)
        self.assertEqual(result["structure"]["path_command_count"], 3)
        self.assertEqual(result["structure"]["closed_subpath_count"], 1)
        self.assertEqual(result["structure"]["inkscape_layer_count"], 1)
        self.assertEqual(result["structure"]["text_element_count"], 1)
        self.assertEqual(result["structure"]["embedded_raster_count"], 0)
        self.assertEqual(
            result["palette"]["literal_colors"], ["#03B6B1", "#FB6452"]
        )
        self.assertEqual(result["palette"]["gradient_count"], 1)

    def test_rejects_non_svg_and_empty_documents(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.svg"
            source.write_text("<html/>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "root"):
                svg_benchmark.analyze_svg(source)
            source.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "nonempty"):
                svg_benchmark.analyze_svg(source)

    def test_real_baselines_keep_expected_metrics(self) -> None:
        exports = WORKSPACE / "Exports/Inkscape"
        quiver = svg_benchmark.analyze_svg(
            exports / "29707d749556bbd68c3381ef15eee9aa1680a18eb41da5fb82047bafb8ceb628.svg"
        )
        recraft = svg_benchmark.analyze_svg(
            exports / "f6549ce05b3c761869173af2d4f867bf897b36f787b2215ae79d908be174cf1f.svg"
        )
        self.assertEqual(quiver["structure"]["path_count"], 4)
        self.assertEqual(quiver["structure"]["embedded_raster_count"], 0)
        self.assertEqual(quiver["palette"]["gradient_count"], 0)
        self.assertEqual(
            quiver["source_sha256"],
            "85fe1f12f769a2f681cce05ee484fc1ef4d6c4f845d29c865b40e8ecd57cead9",
        )
        self.assertEqual(recraft["structure"]["path_count"], 7)
        self.assertEqual(recraft["palette"]["gradient_count"], 1)
        self.assertEqual(
            recraft["source_sha256"],
            "9f186864e3cf022ecad0674e4fa925e583587573373b20dfe0f2f84a6a7e517b",
        )

    def test_run_record_preserves_exact_workflow_and_job(self) -> None:
        record = svg_benchmark.build_run_record(
            WORKSPACE
            / "Exports/Inkscape/29707d749556bbd68c3381ef15eee9aa1680a18eb41da5fb82047bafb8ceb628.svg",
            WORKSPACE
            / "Workflows/Comfy-Cloud/Inkscape/quiver-arrow2-text-to-svg.api.v1.json",
            "f41adc39-4440-4383-9965-b7ef3053cbb8",
            "svg-icon-sailboat-001",
        )
        self.assertEqual(record["evaluation_status"], "preliminary-single-brief")
        self.assertIsNone(record["subjective_scores"])
        self.assertEqual(
            record["workflow_sha256"],
            "9c09433bd38641ecf7383a02e79eeeecabf5c17dbe9eaf13e07139e482cfc1e5",
        )

    def test_output_never_overwrites_existing_record(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "record.json"
            svg_benchmark.write_new_json(output, {"value": 1})
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {"value": 1})
            with self.assertRaises(FileExistsError):
                svg_benchmark.write_new_json(output, {"value": 2})
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {"value": 1})


if __name__ == "__main__":
    unittest.main()
