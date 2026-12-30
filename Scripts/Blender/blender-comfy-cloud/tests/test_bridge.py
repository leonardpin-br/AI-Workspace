"""Offline tests with local temporary files and a mocked shared client."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import queue
import sys
import tempfile
import threading
import unittest

MODULE_PATH = Path(__file__).resolve().parents[1] / "comfy_cloud_bridge.py"
SPEC = importlib.util.spec_from_file_location("comfy_cloud_bridge_under_test", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
bridge = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = bridge
SPEC.loader.exec_module(bridge)


class FakeClient:
    """Record one complete workflow lifecycle without performing network I/O."""

    instances = []

    def __init__(self, api_key):
        self.api_key = api_key
        self.uploads = []
        self.submissions = []
        self.downloads = []
        self.cancel_checks = 0
        self.__class__.instances.append(self)

    def upload_bytes(self, path):
        self.uploads.append(path)
        return "remote-image.png"

    def submit(self, workflow):
        self.submissions.append(workflow)
        return "job-test-123"

    def wait_for_job(self, job_id, progress, cancel_requested):
        progress({"status": "in_progress"})
        while cancel_requested():
            self.cancel_checks += 1
            if self.cancel_checks > 1:
                return {"status": "cancelled"}
            threading.Event().wait(0.001)
        return {"status": "completed", "outputs": {}}

    def download_outputs(self, job, destination):
        self.downloads.append((job, destination))
        return [Path(destination) / "result.glb"]


class ConfigurationTests(unittest.TestCase):
    """Exercise local config and exact workflow mappings."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workflow = self.root / "model.json"
        self.workflow.write_text(
            json.dumps(
                {
                    "7": {"class_type": "KSampler", "inputs": {"seed": 1}},
                    "12": {"class_type": "LoadImage", "inputs": {"image": "old.png"}},
                }
            ),
            encoding="utf-8",
        )
        self.env = {
            "AI_WORKSPACE": str(self.root),
            "COMFY_CLOUD_API_KEY": "test-only-not-a-real-key",
            "COMFY_BACKEND": "cloud",
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_default_output_uses_workspace(self):
        self.assertEqual(
            bridge.default_output_directory(self.env),
            str(self.root / "Exports" / "Blender"),
        )
        self.assertEqual(bridge.default_output_directory({}), "")

    def test_missing_api_key_is_actionable(self):
        env = dict(self.env, COMFY_CLOUD_API_KEY="")
        with self.assertRaisesRegex(bridge.BridgeError, "COMFY_CLOUD_API_KEY.*restart Blender"):
            bridge.build_cloud_request(self.workflow, "", environ=env)

    def test_seed_and_source_require_exact_companion_targets(self):
        self.workflow.with_suffix(".options.json").write_text(
            json.dumps(
                {
                    "seed": {"node_id": 7, "input": "seed"},
                    "source_image": {"node_id": "12", "input": "image"},
                }
            ),
            encoding="utf-8",
        )
        source = self.root / "input.png"
        source.write_bytes(b"fake-local-image-for-validation")
        request = bridge.build_cloud_request(
            self.workflow, self.root / "out", source, True, 42, self.env
        )
        self.assertEqual(request.workflow["7"]["inputs"]["seed"], 42)
        self.assertEqual(request.source_mapping, ("12", "image"))
        self.assertEqual(len(request.workflow_sha256), 64)
        self.assertEqual(request.output_directory, str(self.root / "out"))

    def test_missing_seed_mapping_fails_before_network(self):
        with self.assertRaisesRegex(bridge.BridgeError, "companion file"):
            bridge.build_cloud_request(self.workflow, self.root / "out", use_seed=True, environ=self.env)

    def test_editor_format_is_rejected(self):
        self.workflow.write_text(json.dumps({"nodes": []}), encoding="utf-8")
        with self.assertRaisesRegex(bridge.BridgeError, "API format|non-empty"):
            bridge.build_cloud_request(self.workflow, self.root / "out", environ=self.env)

    def test_bootstrap_loads_actual_shared_client_filename(self):
        directory = self.root / "Scripts" / "Common" / "comfy-cloud-client"
        directory.mkdir(parents=True)
        (directory / "comfy_cloud_client.py").write_text(
            "class ComfyExecutionClient:\n    pass\n", encoding="utf-8"
        )
        module = bridge.bootstrap_client(self.env)
        self.assertTrue(hasattr(module, "ComfyExecutionClient"))

    def test_bootstrap_missing_client_names_install_location(self):
        with self.assertRaisesRegex(
            bridge.BridgeError, "comfy_cloud_client.py.*AI_WORKSPACE"
        ):
            bridge.bootstrap_client(self.env)

    def test_local_request_requires_no_api_key(self):
        env = dict(self.env, COMFY_CLOUD_API_KEY="")
        request = bridge.build_local_request(self.workflow, self.root / "out", environ=env)
        self.assertEqual(request.api_key, "")
        self.assertEqual(len(request.workflow_sha256), 64)

    def test_local_request_validates_workflow(self):
        env = dict(self.env, COMFY_CLOUD_API_KEY="")
        with self.assertRaisesRegex(bridge.BridgeError, "editor format|API format"):
            bridge.build_local_request(self.workflow, self.root / "out", environ=env)

    def test_versioned_workflows_use_distinct_options_v1_companion_names(self):
        cases = [
            (".workflow.v1.json", "model.options.v1.json"),
            (".api.v1.json", "model.api.options.v1.json"),
        ]
        for suffix, companion in cases:
            with self.subTest(suffix=suffix):
                workflow = self.root / ("model" + suffix)
                self.assertEqual(
                    bridge.options_path_for_workflow(workflow),
                    self.root / companion,
                )


class ValidationTests(unittest.TestCase):
    """Validate GLB container checks and credential-free provenance."""

    def test_valid_glb_and_bad_suffix_header_and_size(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "model.glb"
            path.write_bytes(b"glTF" + (2).to_bytes(4, "little") + (12).to_bytes(4, "little"))
            self.assertEqual(bridge.validate_glb(path), path)
            wrong = path.with_suffix(".obj")
            wrong.write_bytes(path.read_bytes())
            with self.assertRaisesRegex(bridge.BridgeError, "only .glb"):
                bridge.validate_glb(wrong)
            path.write_bytes(b"not a glb file")
            with self.assertRaisesRegex(bridge.BridgeError, "invalid binary glTF"):
                bridge.validate_glb(path)
            path.write_bytes(b"")
            with self.assertRaisesRegex(bridge.BridgeError, "empty"):
                bridge.validate_glb(path)

    def test_provenance_contains_hash_and_job_not_key(self):
        request = bridge.CloudRequest(
            api_key="never-write-this",
            workflow={},
            workflow_path="model.json",
            workflow_sha256="a" * 64,
            output_directory="out",
        )
        text = bridge.provenance_text(request, "job-1", ["model.glb"], ["Imported 1 object"], "cloud")
        self.assertIn("job-1", text)
        self.assertIn("a" * 64, text)
        self.assertNotIn("never-write-this", text)

    def test_local_provenance_omits_api_key(self):
        request = bridge.CloudRequest(
            api_key="never-write-this",
            workflow={},
            workflow_path="model.json",
            workflow_sha256="a" * 64,
            output_directory="out",
        )
        text = bridge.provenance_text(request, "job-1", ["model.glb"], ["Imported 1 object"], "local")
        self.assertIn("Local", text)
        self.assertNotIn("never-write-this", text)


class WorkerTests(unittest.TestCase):
    """Mock the client to verify queueing, upload mapping, and no resubmission."""

    def setUp(self):
        FakeClient.instances.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        # Create source image file
        source_image_path = self.root / "source.png"
        source_image_path.write_bytes(b"fake-image-data")
        self.request = bridge.CloudRequest(
            api_key="offline-key",
            workflow={"12": {"class_type": "LoadImage", "inputs": {"image": "old"}}},
            workflow_path="model.json",
            workflow_sha256="b" * 64,
            output_directory=str(self.root),
            source_image=str(source_image_path),
            source_mapping=("12", "image"),
        )

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def _drain_until_result(controller):
        events = []
        deadline = threading.Event()
        for _ in range(1000):
            try:
                event = controller.events.get(timeout=0.05)
            except queue.Empty:
                continue
            events.append(event)
            if event["kind"] in {"result", "error"}:
                return events
        deadline.set()
        raise AssertionError("Worker did not finish")

    def test_worker_retains_job_and_applies_exact_upload_mapping(self):
        # Create a mock module that provides ComfyExecutionClient
        import types
        mock_module = types.ModuleType("_test_module")
        mock_module.ComfyExecutionClient = FakeClient
        sys.modules["_test_module"] = mock_module
        
        controller = bridge.BridgeController()
        controller.start(self.request, lambda: mock_module)
        events = self._drain_until_result(controller)
        self.assertEqual(len(FakeClient.instances), 1)
        client = FakeClient.instances[0]
        self.assertEqual(len(client.submissions), 1)
        self.assertEqual(client.submissions[0]["12"]["inputs"]["image"], "remote-image.png")
        self.assertEqual(self.request.workflow["12"]["inputs"]["image"], "old")
        self.assertEqual(events[-1]["kind"], "result")
        self.assertEqual(events[-1]["job_id"], "job-test-123")
        self.assertTrue(any(event["kind"] == "submitted" for event in events))

    def test_cancel_before_submit_never_submits(self):
        controller = bridge.BridgeController()
        controller.cancel()
        controller.start(self.request, FakeClient)
        events = self._drain_until_result(controller)
        self.assertEqual(events[-1]["kind"], "error")
        self.assertIn("Cancelled", events[-1]["message"])
        self.assertEqual(len(FakeClient.instances[0].submissions), 0)


if __name__ == "__main__":
    unittest.main()
