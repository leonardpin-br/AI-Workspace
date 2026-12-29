"""Offline regression tests for exact Inkscape editor-to-API adapters."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[1]
WORKSPACE = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PLUGIN))

import cloud_workflows  # noqa: E402
import workflow_browser  # noqa: E402


class AdapterTests(unittest.TestCase):
    """Verify both vendored and observed Cloud-normalized exact snapshots."""

    def variants(self, basename: str):
        local = (
            WORKSPACE
            / "Workflows/Comfy-Cloud/Inkscape"
            / (basename + ".workflow.v1.json")
        )
        cloud = PLUGIN / "tests/fixtures" / (basename + ".cloud-normalized.v1.json")
        browser_verified = PLUGIN / "tests/fixtures" / (
            basename + ".browser-verified.cloud-normalized.v1.json"
        )
        paths = [local]
        if cloud.exists():
            paths.append(cloud)
        if browser_verified.exists():
            paths.append(browser_verified)
        for path in paths:
            yield json.loads(path.read_text(encoding="utf-8"))

    def test_quiver_exact_variants(self) -> None:
        for graph in self.variants("quiver-arrow2-text-to-svg"):
            spec, api = cloud_workflows.prepare_workflow(graph)
            self.assertEqual(spec.basename, "quiver-arrow2-text-to-svg")
            self.assertEqual(set(api), {"5", "6"})
            self.assertEqual(api["5"]["inputs"]["svg"], ["6", 0])
            self.assertEqual(api["6"]["class_type"], "QuiverTextToSVGNodeV2")
            self.assertEqual(api["6"]["inputs"]["model"], "arrow-2")
            self.assertEqual(api["6"]["inputs"]["model.instructions"], "")
            self.assertIn("model.prompt", api["6"]["inputs"])

    def test_quiver_arrow25_is_a_separate_exact_candidate(self) -> None:
        for graph in self.variants("quiver-arrow25-text-to-svg"):
            spec, api = cloud_workflows.prepare_workflow(graph)
            self.assertEqual(spec.basename, "quiver-arrow25-text-to-svg")
            self.assertEqual(set(api), {"5", "6"})
            self.assertEqual(api["5"]["inputs"]["svg"], ["6", 0])
            self.assertEqual(api["6"]["class_type"], "QuiverTextToSVGNodeV2")
            self.assertEqual(api["6"]["inputs"]["model"], "arrow-2.5")
            self.assertEqual(api["6"]["inputs"]["model.seed"], 42)
            self.assertEqual(api["6"]["inputs"]["model.instructions"], "")
            self.assertEqual(
                api["5"]["inputs"]["filename_prefix"], "svg/quiver_arrow25"
            )
            self.assertIn("model.prompt", api["6"]["inputs"])

    def test_nano_banana_requires_input_and_preserves_both_outputs(self) -> None:
        for graph in self.variants("nano-banana3-svg-layering"):
            spec, api = cloud_workflows.prepare_workflow(graph)
            self.assertEqual(spec.basename, "nano-banana3-svg-layering")
            self.assertTrue(spec.requires_input)
            self.assertEqual(set(api), {"1", "2", "3", "4"})
            self.assertEqual(api["1"]["class_type"], "LoadImage")
            self.assertEqual(api["1"]["inputs"]["image"], "strelitzia.png")
            self.assertEqual(api["2"]["class_type"], "GeminiNanoBanana3SVG")
            self.assertEqual(api["2"]["inputs"]["images.image_1"], ["1", 0])
            self.assertNotIn("images", api["2"]["inputs"])
            self.assertEqual(api["3"]["inputs"]["svg"], ["2", 0])
            self.assertEqual(api["4"]["inputs"]["images"], ["2", 1])
            self.assertEqual(api["4"]["class_type"], "SaveImage")

    def test_recraft_exact_variants_omit_disabled_controls(self) -> None:
        for graph in self.variants("recraft-v4-1-text-to-vector"):
            spec, api = cloud_workflows.prepare_workflow(graph)
            self.assertEqual(spec.basename, "recraft-v4-1-text-to-vector")
            self.assertEqual(set(api), {"13", "14"})
            self.assertEqual(api["14"]["inputs"]["svg"], ["13", 0])
            self.assertEqual(api["13"]["inputs"]["model"], "recraftv4_1_vector")
            self.assertNotIn("recraft_controls", api["13"]["inputs"])
            self.assertEqual(api["13"]["inputs"]["style_match"], "precise")

    def test_browser_verified_recraft_matches_the_successful_api_graph(self) -> None:
        fixture = PLUGIN / "tests/fixtures" / (
            "recraft-v4-1-text-to-vector.browser-verified.cloud-normalized.v1.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        _spec, api = cloud_workflows.prepare_workflow(graph)
        self.assertEqual(api["13"]["inputs"]["seed"], 597515362207619)
        self.assertEqual(
            api["13"]["inputs"]["prompt"],
            "Minimal flat vector icon of a teal umbrella with a curved handle, "
            "centered, solid shapes, clean editable paths, no text, no gradients, "
            "transparent background",
        )
        self.assertEqual(api["14"]["inputs"]["filename_prefix"], "svg/Recraft_v4.1_t2v")
        self.assertEqual(len(list(self.variants("recraft-v4-1-text-to-vector"))), 3)

    def test_semantic_edit_is_rejected(self) -> None:
        graph = json.loads(
            (
                WORKSPACE
                / "Workflows/Comfy-Cloud/Inkscape/quiver-arrow2-text-to-svg.workflow.v1.json"
            ).read_text(encoding="utf-8")
        )
        graph["nodes"][1]["widgets_values"][8] += 1
        with self.assertRaisesRegex(cloud_workflows.WorkflowAdapterError, "exact"):
            cloud_workflows.prepare_workflow(graph)

    def test_unknown_document_is_rejected(self) -> None:
        with self.assertRaisesRegex(cloud_workflows.WorkflowAdapterError, "supported"):
            cloud_workflows.prepare_workflow({"id": "unknown", "nodes": []})

    def test_input_is_not_modified(self) -> None:
        graph = next(self.variants("quiver-arrow2-text-to-svg"))
        original = copy.deepcopy(graph)
        cloud_workflows.prepare_workflow(graph)
        self.assertEqual(graph, original)


class BrowserCatalogTests(unittest.TestCase):
    """Verify local catalog and explicit Cloud Refresh without network."""

    def test_browse_populates_supported_image_and_destroys_dialog(self) -> None:
        gtk = mock.Mock()
        chooser = gtk.FileChooserDialog.return_value
        chooser.run.return_value = gtk.ResponseType.OK
        chooser.get_filename.return_value = "/tmp/reference.PNG"
        image_entry = mock.Mock()
        parent = mock.Mock()

        workflow_browser._browse_for_input_image(parent, image_entry, gtk)

        gtk.FileChooserDialog.assert_called_once_with(
            title="Select input image",
            transient_for=parent,
            action=gtk.FileChooserAction.OPEN,
        )
        chooser.add_buttons.assert_called_once_with(
            "Cancel", gtk.ResponseType.CANCEL, "Open", gtk.ResponseType.OK
        )
        image_filter = gtk.FileFilter.return_value
        self.assertEqual(
            image_filter.add_mime_type.call_args_list,
            [
                mock.call("image/png"),
                mock.call("image/jpeg"),
                mock.call("image/webp"),
            ],
        )
        chooser.add_filter.assert_called_once_with(image_filter)
        image_entry.set_text.assert_called_once_with("/tmp/reference.PNG")
        chooser.destroy.assert_called_once_with()

    def test_browse_cancel_preserves_existing_path(self) -> None:
        gtk = mock.Mock()
        chooser = gtk.FileChooserDialog.return_value
        chooser.run.return_value = gtk.ResponseType.CANCEL
        image_entry = mock.Mock()

        workflow_browser._browse_for_input_image(mock.Mock(), image_entry, gtk)

        image_entry.set_text.assert_not_called()
        chooser.get_filename.assert_not_called()
        chooser.destroy.assert_called_once_with()

    def test_local_catalog_does_not_contact_client(self) -> None:
        client = mock.Mock()
        entries = workflow_browser.local_entries(WORKSPACE)
        self.assertEqual(len(entries), 4)
        self.assertEqual({entry["source"] for entry in entries}, {"local"})
        client.assert_not_called()

    def test_cloud_refresh_loads_only_supported_records(self) -> None:
        fixture = (
            PLUGIN
            / "tests/fixtures/quiver-arrow2-text-to-svg.cloud-normalized.v1.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        workflow_id = "18c8c751-adc8-490b-8b25-cbd65d309c57"
        client = mock.Mock()
        client.list_saved_workflows.return_value = (
            [
                {
                    "workflow_id": workflow_id,
                    "name": "quiver-arrow2-text-to-svg.workflow.v1",
                },
                {"workflow_id": "ignored", "name": "unrelated"},
            ],
            False,
        )
        client.get_saved_workflow.return_value = graph
        entries, skipped = workflow_browser.cloud_entries(client)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["workflow_id"], workflow_id)
        self.assertEqual(skipped, [])
        client.get_saved_workflow.assert_called_once_with(workflow_id)
        client.submit.assert_not_called()

    def test_cloud_refresh_loads_arrow25_normalized_record(self) -> None:
        fixture = (
            PLUGIN
            / "tests/fixtures/quiver-arrow25-text-to-svg.cloud-normalized.v1.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        workflow_id = "c428f8ff-47ab-4fc1-b640-cc98a08bce4b"
        client = mock.Mock()
        client.list_saved_workflows.return_value = (
            [{"workflow_id": workflow_id, "name": "quiver-arrow25-text-to-svg.workflow.v1"}],
            False,
        )
        client.get_saved_workflow.return_value = graph
        entries, skipped = workflow_browser.cloud_entries(client)
        self.assertEqual(len(entries), 1)
        self.assertEqual(skipped, [])
        self.assertEqual(entries[0]["workflow_id"], workflow_id)
        _spec, api = cloud_workflows.prepare_workflow(entries[0]["graph"])
        self.assertEqual(api["6"]["inputs"]["model"], "arrow-2.5")
        client.get_saved_workflow.assert_called_once_with(workflow_id)
        client.submit.assert_not_called()

    def test_cloud_refresh_loads_nano_normalized_record(self) -> None:
        fixture = (
            PLUGIN
            / "tests/fixtures/nano-banana3-svg-layering.cloud-normalized.v1.json"
        )
        graph = json.loads(fixture.read_text(encoding="utf-8"))
        workflow_id = "154b724a-0983-4ce0-9908-552c453a5814"
        client = mock.Mock()
        client.list_saved_workflows.return_value = (
            [{"workflow_id": workflow_id, "name": "nano-banana3-svg-layering.workflow.v1"}],
            False,
        )
        client.get_saved_workflow.return_value = graph
        entries, skipped = workflow_browser.cloud_entries(client)
        self.assertEqual(len(entries), 1)
        self.assertEqual(skipped, [])
        self.assertTrue(entries[0]["requires_input"])
        _spec, api = cloud_workflows.prepare_workflow(entries[0]["graph"])
        self.assertEqual(api["2"]["inputs"]["images.image_1"], ["1", 0])
        self.assertEqual(api["4"]["class_type"], "SaveImage")
        client.get_saved_workflow.assert_called_once_with(workflow_id)
        client.submit.assert_not_called()

    def test_cloud_refresh_distinguishes_browser_verified_recraft(self) -> None:
        fixtures = PLUGIN / "tests/fixtures"
        original = json.loads(
            (fixtures / "recraft-v4-1-text-to-vector.cloud-normalized.v1.json").read_text(
                encoding="utf-8"
            )
        )
        verified = json.loads(
            (
                fixtures
                / "recraft-v4-1-text-to-vector.browser-verified.cloud-normalized.v1.json"
            ).read_text(encoding="utf-8")
        )
        client = mock.Mock()
        client.list_saved_workflows.return_value = (
            [
                {
                    "workflow_id": "9d86e8e0-c22c-4899-98f7-e2d4190f4f41",
                    "name": "recraft-v4-1-text-to-vector.browser-verified.v1",
                },
                {
                    "workflow_id": "a5d5fa0e-5504-4cc6-9387-32b68d76b23c",
                    "name": "recraft-v4-1-text-to-vector.workflow.v1",
                },
            ],
            False,
        )
        client.get_saved_workflow.side_effect = [verified, original]
        entries, skipped = workflow_browser.cloud_entries(client)
        self.assertEqual(skipped, [])
        self.assertEqual(len(entries), 2)
        self.assertEqual(
            {entry["title"] for entry in entries},
            {
                "recraft-v4-1-text-to-vector.browser-verified.v1",
                "recraft-v4-1-text-to-vector.workflow.v1",
            },
        )
        self.assertEqual(client.get_saved_workflow.call_count, 2)
        client.submit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
