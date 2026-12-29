"""Offline tests for optional workspace-local workflow catalogs."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comfy_cloud import ComfyCloudError  # noqa: E402
from test_workflows import PLUGIN_DIR, WORKFLOW, editor_workflow  # noqa: E402
from workflows import (  # noqa: E402
    load_workflow_catalog,
    load_workspace_workflow_catalog,
    workflow_from_cloud_document,
)


def workspace_entry(**changes: object) -> dict:
    """Build a valid versioned workspace manifest entry."""
    entry = {
        "id": "local-graph",
        "name": "Local graph",
        "description": "A reusable local graph.",
        "file": "local.json",
        "version": "2.1.0",
        "defaults": {"steps": 8, "cfg": 2.0},
    }
    entry.update(changes)
    return entry


class WorkspaceCatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.workspace = Path(self._temporary_directory.name)

    def tearDown(self) -> None:
        self._temporary_directory.cleanup()

    def write_catalog(self, application: str, entries: list[dict]) -> Path:
        """Write one manifest and a matching valid API graph."""
        directory = self.workspace / "Workflows" / "Comfy-Cloud" / application
        directory.mkdir(parents=True)
        (directory / "local.json").write_text(json.dumps(WORKFLOW), encoding="utf-8")
        manifest = {"schema_version": 1, "workflows": entries}
        (directory / "workflows.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        return directory

    def test_loads_gimp_and_shared_api_graphs_with_provenance(self) -> None:
        self.write_catalog("GIMP", [workspace_entry()])
        shared = workspace_entry(
            id="shared-graph", name="Shared graph", version="7", defaults={}
        )
        self.write_catalog("Shared", [shared])

        definitions = load_workspace_workflow_catalog(self.workspace)

        self.assertEqual(
            [item.identifier for item in definitions],
            ["workspace-gimp-local-graph", "workspace-shared-shared-graph"],
        )
        self.assertEqual(
            [item.source_label for item in definitions],
            ["Workspace — GIMP", "Workspace — Shared"],
        )
        self.assertEqual([item.version for item in definitions], ["2.1.0", "7"])
        self.assertEqual(definitions[0].defaults.steps, 8)
        self.assertEqual(definitions[0].defaults.width, 512)
        self.assertEqual(definitions[1].defaults.steps, 4)
        self.assertIn("API-format", definitions[0].description)

    def test_loads_supported_editor_subset_and_derives_defaults(self) -> None:
        directory = self.write_catalog("GIMP", [workspace_entry(defaults={})])
        (directory / "local.json").write_text(
            json.dumps(editor_workflow()), encoding="utf-8"
        )

        definition = load_workspace_workflow_catalog(self.workspace)[0]

        self.assertEqual(definition.defaults.height, 768)
        self.assertEqual(definition.defaults.cfg, 1.5)
        self.assertEqual(
            definition.workflow["4"]["class_type"], "CheckpointLoaderSimple"
        )
        self.assertIn("editor-format", definition.description)

    def test_missing_environment_or_directories_is_empty(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(load_workspace_workflow_catalog(), ())
        self.assertEqual(load_workspace_workflow_catalog(self.workspace), ())
        (self.workspace / "Workflows" / "Comfy-Cloud" / "GIMP").mkdir(parents=True)
        self.assertEqual(load_workspace_workflow_catalog(self.workspace), ())

    def test_invalid_manifest_and_entries_are_rejected(self) -> None:
        directory = self.write_catalog("GIMP", [workspace_entry()])
        manifest_path = directory / "workflows.json"
        invalid_manifests = (
            {"workflows": []},
            {"schema_version": 2, "workflows": []},
            {"schema_version": True, "workflows": []},
            {"schema_version": 1, "workflows": {}},
        )
        for manifest in invalid_manifests:
            with self.subTest(manifest=manifest):
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(ComfyCloudError, "schema_version 1"):
                    load_workspace_workflow_catalog(self.workspace)

        invalid_entries = (
            [],
            workspace_entry(version=""),
            workspace_entry(file="../outside.json"),
            workspace_entry(file="/absolute.json"),
            workspace_entry(defaults={"unknown": 1}),
            workspace_entry(extra="not-supported"),
        )
        for entry in invalid_entries:
            with self.subTest(entry=entry):
                manifest_path.write_text(
                    json.dumps({"schema_version": 1, "workflows": [entry]}),
                    encoding="utf-8",
                )
                with self.assertRaises(ComfyCloudError):
                    load_workspace_workflow_catalog(self.workspace)

    def test_malformed_and_unsupported_graphs_are_rejected(self) -> None:
        directory = self.write_catalog("GIMP", [workspace_entry()])
        graph_path = directory / "local.json"
        graph_path.write_text("not json", encoding="utf-8")
        with self.assertRaisesRegex(ComfyCloudError, "Could not load"):
            load_workspace_workflow_catalog(self.workspace)

        unsupported = copy.deepcopy(WORKFLOW)
        del unsupported["2"]
        graph_path.write_text(json.dumps(unsupported), encoding="utf-8")
        with self.assertRaisesRegex(ComfyCloudError, "exactly one KSampler"):
            load_workspace_workflow_catalog(self.workspace)

    def test_duplicate_identifiers_are_rejected(self) -> None:
        self.write_catalog("GIMP", [workspace_entry(), workspace_entry()])
        with self.assertRaisesRegex(ComfyCloudError, "identifiers must be unique"):
            load_workspace_workflow_catalog(self.workspace)

    def test_bundled_and_cloud_behavior_remains_independent(self) -> None:
        bundled = load_workflow_catalog(PLUGIN_DIR)
        cloud = workflow_from_cloud_document("Cloud graph", copy.deepcopy(WORKFLOW))

        self.assertEqual(len(bundled), 2)
        self.assertEqual([item.version for item in bundled], ["1", "1"])
        self.assertTrue(
            all(item.source_label == "Bundled workflows" for item in bundled)
        )
        self.assertEqual(cloud.source_label, "Comfy Cloud")
        self.assertEqual(cloud.version, "Latest saved content")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(load_workspace_workflow_catalog(), ())


if __name__ == "__main__":
    unittest.main()
