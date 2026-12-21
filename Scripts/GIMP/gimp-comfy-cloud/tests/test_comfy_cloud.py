"""Offline tests for the Comfy Cloud workflow and HTTP client."""

from __future__ import annotations

import copy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comfy_cloud import (  # noqa: E402
    ComfyCloudClient,
    ComfyCloudError,
    first_output_filename,
    prepare_workflow,
)


WORKFLOW = {
    "1": {"class_type": "SaveImageWebsocket", "inputs": {"images": ["5", 0]}},
    "2": {
        "class_type": "KSampler",
        "inputs": {"seed": 0, "positive": ["3", 0]},
    },
    "3": {"class_type": "CLIPTextEncode", "inputs": {"text": ""}},
}


class Response:
    """Provide the context-manager and read interface used by urlopen."""

    def __init__(self, value: dict) -> None:
        self._stream = io.BytesIO(json.dumps(value).encode("utf-8"))

    def read(self, size: int) -> bytes:
        return self._stream.read(size)

    def __enter__(self) -> "Response":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class WorkflowTests(unittest.TestCase):
    def test_prepare_workflow_preserves_source_and_sets_inputs(self) -> None:
        source = copy.deepcopy(WORKFLOW)
        prepared = prepare_workflow(source, "  A small lighthouse  ")

        self.assertEqual(source, WORKFLOW)
        self.assertEqual(prepared["3"]["inputs"]["text"], "A small lighthouse")
        self.assertEqual(prepared["1"]["class_type"], "SaveImage")
        self.assertNotEqual(prepared["2"]["inputs"]["seed"], 0)

    def test_prepare_workflow_rejects_empty_prompt(self) -> None:
        with self.assertRaises(ComfyCloudError):
            prepare_workflow(WORKFLOW, "  ")

    def test_first_output_filename(self) -> None:
        job = {"outputs": {"1": {"images": [{"filename": "result.png"}]}}}
        self.assertEqual(first_output_filename(job), "result.png")

    def test_missing_output_is_an_error(self) -> None:
        with self.assertRaises(ComfyCloudError):
            first_output_filename({"outputs": {}})


class ClientTests(unittest.TestCase):
    def test_submission_uses_https_header_authentication(self) -> None:
        client = ComfyCloudClient("secret")
        opener = mock.Mock()
        opener.open.return_value = Response({"prompt_id": "job-id", "node_errors": {}})
        client._opener = opener

        response = client._request_json("/api/prompt", {"prompt": {}}, method="POST")

        self.assertEqual(response["prompt_id"], "job-id")
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://cloud.comfy.org/api/prompt")
        self.assertEqual(request.get_header("X-api-key"), "secret")

    def test_http_error_does_not_include_api_key(self) -> None:
        client = ComfyCloudClient("secret")
        error = urllib.error.HTTPError(
            "https://cloud.comfy.org/api/prompt",
            401,
            "Unauthorized",
            {},
            io.BytesIO(b'{"message": "Invalid key"}'),
        )
        client._opener = mock.Mock()
        client._opener.open.side_effect = error

        with self.assertRaises(ComfyCloudError) as caught:
            client._request_json("/api/prompt", {"prompt": {}}, method="POST")
        self.assertIn("Invalid key", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
