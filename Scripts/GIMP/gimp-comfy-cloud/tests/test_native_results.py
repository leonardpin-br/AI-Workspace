"""Offline tests for native-layer provenance and collision-safe result export."""

from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from native_results import (  # noqa: E402
    PROVENANCE_PARASITE,
    PROVENANCE_SCHEMA,
    canonical_json_bytes,
    export_result_png,
    inspect_png,
    make_layer_provenance,
    result_layer_name,
)


def chunk(kind: bytes, data: bytes) -> bytes:
    """Build a PNG-shaped chunk; header/chunk tests do not require pixel decoding."""
    return struct.pack(">I", len(data)) + kind + data + b"\x00\x00\x00\x00"


def png(width: int = 1920, height: int = 1080, color_type: int = 2) -> bytes:
    """Build a bounded synthetic PNG with valid dimensions and chunk boundaries."""
    header = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IEND", b"")


def provenance(**overrides) -> dict:
    """Build valid linked provenance with explicit per-test overrides."""
    values = {
        "job_id": "db293f8d-95b0-4ca8-bd61-75e5ba7d926a",
        "output_filename": "GimpComfyCloud_00001_.png",
        "workflow_id": "workspace-gimp-image-edit",
        "workflow_name": "FLUX image edit",
        "workflow_version": "1",
        "workflow_sha256": "a" * 64,
        "output_png_sha256": "b" * 64,
        "source_png_sha256": "c" * 64,
        "mask_png_sha256": None,
        "positive_prompt": "Golden jacket",
        "result_offset": (0, 0),
        "width": 1920,
        "height": 1080,
        "has_alpha": False,
        "created_at": "12:00:00",
        "document_path": "/project/source.xcf",
    }
    values.update(overrides)
    return make_layer_provenance(**values)


class NativeResultTests(unittest.TestCase):
    def test_job_label_is_stable_compact_and_bounded(self) -> None:
        self.assertEqual(result_layer_name("job-123"), "Comfy Cloud job-123")
        self.assertEqual(result_layer_name(""), "Comfy Cloud")
        self.assertLessEqual(len(result_layer_name("x" * 200)), 80)

    def test_png_inspection_reports_dimensions_and_alpha_semantics(self) -> None:
        self.assertEqual(inspect_png(png()), (1920, 1080, False))
        self.assertEqual(inspect_png(png(color_type=6)), (1920, 1080, True))
        with_transparency = (
            png()[:-12] + chunk(b"tRNS", b"\x00\x00") + chunk(b"IEND", b"")
        )
        self.assertTrue(inspect_png(with_transparency)[2])
        with self.assertRaisesRegex(ValueError, "IEND"):
            inspect_png(png()[:-12])

    def test_provenance_is_canonical_and_links_all_identities(self) -> None:
        value = provenance()
        self.assertEqual(value["schema"], PROVENANCE_SCHEMA)
        self.assertEqual(value["job_id"], "db293f8d-95b0-4ca8-bd61-75e5ba7d926a")
        self.assertEqual(value["workflow"]["sha256"], "a" * 64)
        self.assertEqual(value["source_png_sha256"], "c" * 64)
        self.assertEqual(value["output_png_sha256"], "b" * 64)
        self.assertEqual(value["result_offset"], [0, 0])
        self.assertEqual(value["reviewer_decision"], "pending-native-review")
        encoded = canonical_json_bytes(value)
        self.assertEqual(json.loads(encoded), value)
        self.assertNotIn(b"\n", encoded)
        self.assertEqual(PROVENANCE_PARASITE, "comfy-cloud-provenance")

    def test_non_ascii_provenance_is_ascii_safe_and_round_trips(self) -> None:
        value = provenance(positive_prompt="Preserve the amigurumi’s smile")
        encoded = canonical_json_bytes(value)

        self.assertTrue(all(byte < 128 for byte in encoded))
        self.assertIn(b"\\u2019", encoded)
        self.assertEqual(json.loads(encoded), value)
        self.assertNotIn(b"\n", encoded)
        self.assertEqual(encoded, canonical_json_bytes(value))

    def test_text_to_image_allows_null_source_but_rejects_bad_hashes(self) -> None:
        value = provenance(source_png_sha256=None)
        self.assertIsNone(value["source_png_sha256"])
        with self.assertRaisesRegex(ValueError, "workflow_sha256"):
            provenance(workflow_sha256="not-a-digest")
        with self.assertRaisesRegex(ValueError, "result_offset"):
            provenance(result_offset=(0, 0, 0))

    def test_export_writes_exact_png_and_sidecar_once(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "accepted.png"
            image_png = png()
            written = export_result_png(destination, image_png, provenance())

            self.assertEqual(
                written, (destination, Path(str(destination) + ".provenance.json"))
            )
            self.assertEqual(destination.read_bytes(), image_png)
            sidecar = json.loads(written[1].read_text(encoding="utf-8"))
            self.assertEqual(sidecar["job_id"], provenance()["job_id"])
            before = destination.read_bytes()
            with self.assertRaises(FileExistsError):
                export_result_png(destination, png() + b"replacement", provenance())
            self.assertEqual(destination.read_bytes(), before)

    def test_existing_sidecar_blocks_png_creation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "accepted.png"
            sidecar = Path(str(destination) + ".provenance.json")
            sidecar.write_text("preserve me", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                export_result_png(destination, png(), provenance())
            self.assertFalse(destination.exists())
            self.assertEqual(sidecar.read_text(encoding="utf-8"), "preserve me")

    def test_export_rejects_non_png_and_missing_parent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, ".png"):
                export_result_png(Path(directory) / "result.jpg", png(), provenance())
            with self.assertRaises(FileNotFoundError):
                export_result_png(
                    Path(directory) / "missing" / "result.png", png(), provenance()
                )


if __name__ == "__main__":
    unittest.main()
