"""Offline tests for deterministic, non-destructive Inkscape SVG handoffs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN))

import native_handoff  # noqa: E402

JOB_ID = "f41adc39-4440-4383-9965-b7ef3053cbb8"
TARGET_XML = """<svg xmlns="http://www.w3.org/2000/svg"
    xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
    xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
    sodipodi:docname="target.svg" id="root">
  <defs id="target-defs"/>
  <sodipodi:namedview id="view" inkscape:zoom="1"/>
  <g id="layer" inkscape:groupmode="layer" inkscape:label="Original">
    <rect id="existing" width="20" height="20" fill="#123456"/>
  </g>
</svg>"""
SOURCE_XML = """<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512">
  <metadata>provider metadata retained in the source file</metadata>
  <defs><linearGradient id="gradient"><stop offset="0" stop-color="#fff"/></linearGradient></defs>
  <path id="sail" d="M0 0L10 0L10 10Z" fill="url(#gradient)"/>
  <use href="#sail" x="20"/>
</svg>"""


class HandoffPreparationTests(unittest.TestCase):
    """Verify deterministic fragments, provenance, and collision protection."""

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.source = self.root / "generated.svg"
        self.source.write_text(SOURCE_XML, encoding="utf-8")

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_prepare_assigns_stable_ids_and_remaps_references(self) -> None:
        original = self.source.read_bytes()
        plan = native_handoff.prepare_handoff(
            self.source, TARGET_XML, "Quiver Arrow 2 — sailboat", JOB_ID
        )
        repeated = native_handoff.prepare_handoff(
            self.source, TARGET_XML, "Quiver Arrow 2 — sailboat", JOB_ID
        )
        self.assertEqual(plan.fragment, repeated.fragment)
        self.assertEqual(plan.source_sha256, hashlib.sha256(original).hexdigest())
        self.assertEqual(plan.target_document, "target.svg")
        self.assertEqual(self.source.read_bytes(), original)
        self.assertNotIn("provider metadata", plan.fragment)
        self.assertNotIn('id="sail"', plan.fragment)
        self.assertNotIn('id="gradient"', plan.fragment)
        self.assertIn("url(#comfy-cloud-", plan.fragment)
        self.assertIn('href="#comfy-cloud-', plan.fragment)
        self.assertIn("Quiver Arrow 2 — sailboat", plan.fragment)
        self.assertIn(JOB_ID, plan.fragment)
        self.assertEqual(plan.element_count, 6)
        self.assertTrue(
            all(element.attrib.get("id") for element in ET.fromstring(plan.fragment).iter())
        )

    def test_generated_ids_never_collide_with_target_ids(self) -> None:
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        group_id = f"comfy-cloud-{digest[:16]}"
        target = TARGET_XML.replace(
            '<defs id="target-defs"/>',
            f'<defs id="target-defs"/><g id="{group_id}"/>',
        )
        with self.assertRaisesRegex(native_handoff.HandoffError, "duplicate"):
            native_handoff.prepare_handoff(self.source, target)

    def test_duplicate_source_ids_are_rejected(self) -> None:
        self.source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<path id="same" d="M0 0"/><path id="same" d="M1 1"/></svg>',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(native_handoff.HandoffError, "duplicate source"):
            native_handoff.prepare_handoff(self.source, TARGET_XML)

    def test_unresolved_internal_reference_is_rejected(self) -> None:
        samples = (
            '<path d="M0 0" fill="url(#missing)"/>',
            '<path id="known" d="M0 0" aria-labelledby="missing"/>',
        )
        for fragment in samples:
            with self.subTest(fragment=fragment):
                self.source.write_text(
                    f'<svg xmlns="http://www.w3.org/2000/svg">{fragment}</svg>',
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(native_handoff.HandoffError, "Unresolved"):
                    native_handoff.prepare_handoff(self.source, TARGET_XML)

    def test_href_whitespace_and_aria_references_are_remapped(self) -> None:
        self.source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<path id="sail" d="M0 0"/>'
            '<use href="  #sail  " aria-labelledby="sail"/></svg>',
            encoding="utf-8",
        )
        plan = native_handoff.prepare_handoff(self.source, TARGET_XML)
        group = ET.fromstring(plan.fragment)
        path_id = next(
            element.attrib["id"] for element in group.iter()
            if native_handoff._local_name(element.tag) == "path"
        )
        use = next(
            element for element in group.iter()
            if native_handoff._local_name(element.tag) == "use"
        )
        self.assertEqual(use.attrib["href"], f"#{path_id}")
        self.assertEqual(use.attrib["aria-labelledby"], path_id)

    def test_raster_active_content_and_target_wide_styles_are_rejected(self) -> None:
        samples = (
            '<svg xmlns="http://www.w3.org/2000/svg"><image/></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"><animate/></path></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><style>path{fill:red}</style><path d="M0 0"/></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>',
        )
        for sample in samples:
            with self.subTest(sample=sample):
                self.source.write_text(sample, encoding="utf-8")
                with self.assertRaises(native_handoff.HandoffError):
                    native_handoff.prepare_handoff(self.source, TARGET_XML)

    def test_target_identity_and_vector_content_are_required(self) -> None:
        with self.assertRaisesRegex(native_handoff.HandoffError, "identity"):
            native_handoff.prepare_handoff(
                self.source, '<svg xmlns="http://www.w3.org/2000/svg"/>'
            )
        self.source.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><metadata/></svg>',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(native_handoff.HandoffError, "no editable vector"):
            native_handoff.prepare_handoff(self.source, TARGET_XML)

    def test_invalid_job_id_and_label_are_rejected(self) -> None:
        with self.assertRaisesRegex(native_handoff.HandoffError, "UUID"):
            native_handoff.prepare_handoff(self.source, TARGET_XML, job_id="job")
        with self.assertRaisesRegex(native_handoff.HandoffError, "label"):
            native_handoff.prepare_handoff(self.source, TARGET_XML, label=" ")


class HandoffVerificationTests(unittest.TestCase):
    """Verify inserted structure and preservation of all unrelated content."""

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.source = Path(self.temporary_directory.name) / "generated.svg"
        self.source.write_text(SOURCE_XML, encoding="utf-8")
        self.plan = native_handoff.prepare_handoff(
            self.source, TARGET_XML, "Quiver Arrow 2 — sailboat", JOB_ID
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def inserted_document(self) -> str:
        root = ET.fromstring(TARGET_XML)
        layer = next(element for element in root.iter() if element.attrib.get("id") == "layer")
        layer.append(ET.fromstring(self.plan.fragment))
        view = next(
            element for element in root.iter()
            if native_handoff._local_name(element.tag) == "namedview"
        )
        view.set("{http://www.inkscape.org/namespaces/inkscape}zoom", "2")
        return ET.tostring(root, encoding="unicode")

    def test_verify_accepts_insertion_and_ignores_view_only_changes(self) -> None:
        result = native_handoff.verify_handoff(
            self.source,
            TARGET_XML,
            self.inserted_document(),
            "Quiver Arrow 2 — sailboat",
            JOB_ID,
        )
        self.assertTrue(result["verified"])
        self.assertTrue(result["unrelated_content_preserved"])
        self.assertEqual(result["group_id"], self.plan.group_id)
        self.assertIn("rasterize", result["visual_verification"])

    def test_verify_rejects_changed_group_provenance(self) -> None:
        root = ET.fromstring(self.inserted_document())
        group = next(
            element for element in root.iter()
            if element.attrib.get("id") == self.plan.group_id
        )
        group.set("data-comfy-cloud-job-id", "00000000-0000-0000-0000-000000000000")
        with self.assertRaisesRegex(native_handoff.HandoffError, "provenance"):
            native_handoff.verify_handoff(
                self.source,
                TARGET_XML,
                ET.tostring(root, encoding="unicode"),
                "Quiver Arrow 2 — sailboat",
                JOB_ID,
            )

    def test_verify_rejects_changes_to_existing_artwork(self) -> None:
        root = ET.fromstring(self.inserted_document())
        existing = next(element for element in root.iter() if element.attrib.get("id") == "existing")
        existing.set("fill", "#ff0000")
        with self.assertRaisesRegex(native_handoff.HandoffError, "outside"):
            native_handoff.verify_handoff(
                self.source,
                TARGET_XML,
                ET.tostring(root, encoding="unicode"),
                "Quiver Arrow 2 — sailboat",
                JOB_ID,
            )

    def test_verify_rejects_missing_group_or_changed_document(self) -> None:
        with self.assertRaisesRegex(native_handoff.HandoffError, "found 0"):
            native_handoff.verify_handoff(
                self.source, TARGET_XML, TARGET_XML, "Quiver Arrow 2 — sailboat", JOB_ID
            )
        changed = self.inserted_document().replace("target.svg", "other.svg")
        with self.assertRaisesRegex(native_handoff.HandoffError, "Active document changed"):
            native_handoff.verify_handoff(
                self.source, TARGET_XML, changed, "Quiver Arrow 2 — sailboat", JOB_ID
            )

    def test_cli_prepare_and_verify_use_only_supplied_snapshots(self) -> None:
        before = self.source.parent / "before.svg"
        after = self.source.parent / "after.svg"
        before.write_text(TARGET_XML, encoding="utf-8")
        after.write_text(self.inserted_document(), encoding="utf-8")
        common = [
            sys.executable,
            str(PLUGIN / "native_handoff.py"),
            "--source", str(self.source),
            "--before-xml", str(before),
            "--label", "Quiver Arrow 2 — sailboat",
            "--job-id", JOB_ID,
        ]
        prepared = subprocess.run(
            ["python3", *common[1:2], "prepare", *common[2:]],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(prepared.stdout)["group_id"], self.plan.group_id)
        verified = subprocess.run(
            ["python3", *common[1:2], "verify", *common[2:], "--after-xml", str(after)],
            capture_output=True, text=True, check=True,
        )
        self.assertTrue(json.loads(verified.stdout)["verified"])


if __name__ == "__main__":
    unittest.main()
