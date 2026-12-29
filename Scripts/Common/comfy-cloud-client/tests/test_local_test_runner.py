"""Offline tests for declarative local suite execution."""

import json
from pathlib import Path
import tempfile
import unittest

from local_comfyui_client import LocalComfyUIError
from local_test_runner import load_suite, run_suite


GRAPH = {
    "1": {
        "class_type": "EmptyImage",
        "inputs": {"width": 8, "height": 8, "batch_size": 1, "color": 0},
    },
    "2": {
        "class_type": "SaveImage",
        "inputs": {"images": ["1", 0], "filename_prefix": "test"},
    },
}


class FakeClient:
    """Implement the local-client contract without network access."""

    base_url = "http://127.0.0.1:8188"

    def __init__(self, fail_on=None):
        self.fail_on = fail_on
        self.submissions = []

    def submit(self, workflow):
        self.submissions.append(workflow)
        job_id = "job-{}".format(len(self.submissions))
        if self.fail_on == len(self.submissions):
            raise LocalComfyUIError("Synthetic failure for '{}'".format(job_id))
        return job_id

    def wait_for_job(self, job_id, total_timeout, poll_interval):
        return {"outputs": {}}

    def download_outputs(self, job, destination):
        destination.mkdir()
        path = destination / "result.png"
        path.write_bytes(b"PNG-data")
        return [path]


class SuiteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "graph.json").write_text(json.dumps(GRAPH), encoding="utf-8")
        self.suite_path = self.root / "suite.json"
        self.suite_path.write_text(
            json.dumps(
                {
                    "id": "offline-suite",
                    "tests": [
                        {"test_id": "one", "workflow": "graph.json"},
                        {"test_id": "two", "workflow": "graph.json"},
                    ],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.temporary.cleanup()

    def test_load_rejects_duplicate_ids_escape_and_editor_graph(self):
        suite = json.loads(self.suite_path.read_text(encoding="utf-8"))
        suite["tests"][1]["test_id"] = "one"
        self.suite_path.write_text(json.dumps(suite), encoding="utf-8")
        with self.assertRaisesRegex(LocalComfyUIError, "duplicate"):
            load_suite(self.suite_path)

        suite["tests"][1]["test_id"] = "two"
        suite["tests"][1]["workflow"] = "../outside.json"
        self.suite_path.write_text(json.dumps(suite), encoding="utf-8")
        with self.assertRaisesRegex(LocalComfyUIError, "remain"):
            load_suite(self.suite_path)

        (self.root / "editor.json").write_text('{"nodes": []}', encoding="utf-8")
        suite["tests"][1]["workflow"] = "editor.json"
        self.suite_path.write_text(json.dumps(suite), encoding="utf-8")
        with self.assertRaisesRegex(LocalComfyUIError, "Editor/save"):
            load_suite(self.suite_path)

    def test_run_records_hashes_owned_ids_and_independent_failure(self):
        results_dir = self.root / "results"
        client = FakeClient(fail_on=1)
        summary = run_suite(self.suite_path, results_dir, client)

        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["succeeded"], 1)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["visual_review"], "not-performed")
        first = json.loads((results_dir / "one" / "run.json").read_text())
        second = json.loads((results_dir / "two" / "run.json").read_text())
        self.assertEqual(first["status"], "failed")
        self.assertEqual(second["status"], "succeeded")
        self.assertEqual(second["job_id"], "job-2")
        self.assertEqual(second["outputs"][0]["bytes"], 8)
        self.assertEqual(len(second["workflow_sha256"]), 64)
        self.assertTrue((results_dir / "summary.json").is_file())

    def test_existing_results_directory_is_never_reused(self):
        results_dir = self.root / "results"
        results_dir.mkdir()
        with self.assertRaises(FileExistsError):
            run_suite(self.suite_path, results_dir, FakeClient())


if __name__ == "__main__":
    unittest.main()
