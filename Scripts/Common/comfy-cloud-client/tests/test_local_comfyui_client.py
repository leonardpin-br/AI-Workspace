"""Offline tests for the loopback ComfyUI client."""

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import urllib.error

from local_comfyui_client import (
    LocalComfyUIClient,
    LocalComfyUIError,
    validate_loopback_url,
)


class Response:
    """Provide an in-memory urllib-style response."""

    def __init__(self, value, content_length=True):
        self.data = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.headers = {"Content-Length": str(len(self.data))} if content_length else {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        if size < 0:
            size = len(self.data)
        chunk, self.data = self.data[:size], self.data[size:]
        return chunk


class Opener:
    """Return queued responses and capture requests."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def workflow():
    """Return a minimal model-free SaveImage graph."""
    return {
        "1": {
            "class_type": "EmptyImage",
            "inputs": {"width": 8, "height": 8, "batch_size": 1, "color": 0},
        },
        "2": {
            "class_type": "SaveImage",
            "inputs": {"images": ["1", 0], "filename_prefix": "test"},
        },
    }


class ConfigurationTests(unittest.TestCase):
    def test_only_explicit_loopback_origins_are_accepted(self):
        self.assertEqual(
            validate_loopback_url("http://127.0.0.1:8188/"),
            "http://127.0.0.1:8188",
        )
        for value in (
            "https://example.com",
            "http://localhost.evil.test",
            "file:///tmp/comfy",
            "http://user@localhost:8188",
            "http://localhost:8188/?key=value",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_loopback_url(value)


class WorkflowTests(unittest.TestCase):
    def test_valid_model_free_graph_and_source_independence(self):
        graph = workflow()
        LocalComfyUIClient.validate_workflow(graph)
        client = LocalComfyUIClient()
        client._opener = Opener(Response({"prompt_id": "owned-id", "node_errors": {}}))
        self.assertEqual(client.submit(graph), "owned-id")
        request = client._opener.requests[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8188/prompt")
        self.assertNotIn("X-api-key", request.headers)
        self.assertEqual(json.loads(request.data)["prompt"], graph)

    def test_editor_missing_output_and_broken_link_are_rejected(self):
        for graph in ({"nodes": []}, {"1": {"class_type": "EmptyImage", "inputs": {}}}):
            with self.subTest(graph=graph), self.assertRaises(LocalComfyUIError):
                LocalComfyUIClient.validate_workflow(graph)
        graph = workflow()
        graph["2"]["inputs"]["images"] = ["missing", 0]
        with self.assertRaises(LocalComfyUIError):
            LocalComfyUIClient.validate_workflow(graph)

    def test_node_errors_retain_owned_id(self):
        client = LocalComfyUIClient()
        client._opener = Opener(
            Response({"prompt_id": "owned-id", "node_errors": {"2": "invalid"}})
        )
        with self.assertRaisesRegex(LocalComfyUIError, "owned-id"):
            client.submit(workflow())


class MemoryUploadTests(unittest.TestCase):
    def test_upload_uses_input_multipart_and_returns_validated_name(self):
        client = LocalComfyUIClient()
        opener = Opener(Response({"name": " remote.png "}))
        client._opener = opener
        self.assertEqual(
            client.upload_bytes(b"PNG-data", "my image.png", "image/png"),
            "remote.png",
        )
        request = opener.requests[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:8188/upload/image")
        self.assertEqual(request.get_method(), "POST")
        self.assertIn(b'name="type"\r\n\r\ninput\r\n', request.data)
        self.assertIn(b"Content-Type: image/png", request.data)
        self.assertIn(b"PNG-data", request.data)
        self.assertNotIn(b"my image.png", request.data)
        self.assertNotIn("X-api-key", request.headers)

    def test_upload_rejects_invalid_input_and_unsafe_response(self):
        client = LocalComfyUIClient()
        opener = Opener(Response({"name": "../escape.png"}))
        client._opener = opener
        with self.assertRaisesRegex(LocalComfyUIError, "supported"):
            client.upload_bytes(b"GIF", "input.gif")
        with self.assertRaisesRegex(LocalComfyUIError, "unsafe"):
            client.upload_bytes(b"PNG", "input.png")
        self.assertEqual(len(opener.requests), 1)

    def test_upload_enforces_50_mib_cap_before_network(self):
        client = LocalComfyUIClient()
        opener = Opener()
        client._opener = opener
        with mock.patch(
            "local_comfyui_client.MAX_UPLOAD_BYTES", 4
        ), self.assertRaisesRegex(LocalComfyUIError, "50 MiB"):
            client.upload_bytes(b"12345", "input.png")
        self.assertEqual(opener.requests, [])


class HistoryTests(unittest.TestCase):
    def test_wait_returns_only_explicit_success(self):
        entry = {
            "status": {"status_str": "success", "completed": True, "messages": []},
            "outputs": {},
        }
        client = LocalComfyUIClient()
        client._opener = Opener(Response({}), Response({"job-id": entry}))
        with mock.patch("time.sleep"):
            result = client.wait_for_job("job-id", poll_interval=0.01)
        self.assertEqual(result, entry)

    def test_failure_and_timeout_retain_owned_id(self):
        failure = {"status": {"status_str": "error", "completed": False}}
        client = LocalComfyUIClient()
        client._opener = Opener(Response({"job-id": failure}))
        with self.assertRaisesRegex(LocalComfyUIError, "job-id"):
            client.wait_for_job("job-id")

        client._opener = Opener(Response({}))
        with mock.patch("time.monotonic", side_effect=[0.0, 2.0]):
            with self.assertRaisesRegex(LocalComfyUIError, "may still be running"):
                client.wait_for_job("job-id", total_timeout=1.0)


class CancellationTests(unittest.TestCase):
    def test_direct_cancellation_is_unsupported_without_interrupt(self):
        client = LocalComfyUIClient()
        opener = Opener()
        client._opener = opener
        with self.assertRaisesRegex(LocalComfyUIError, "unsupported"):
            client.cancel_job("job-id")
        self.assertEqual(opener.requests, [])

    def test_requested_wait_cancellation_is_unsupported_and_not_acknowledged(self):
        client = LocalComfyUIClient()
        opener = Opener(Response({}))
        client._opener = opener
        cancel_sent = mock.Mock()
        with self.assertRaisesRegex(LocalComfyUIError, "unsupported"):
            client.wait_for_job(
                "job-id",
                cancel_requested=lambda: True,
                cancel_sent=cancel_sent,
            )
        cancel_sent.assert_not_called()
        self.assertEqual(len(opener.requests), 1)
        self.assertNotIn("/interrupt", opener.requests[0].full_url)


class OutputTests(unittest.TestCase):
    def test_download_uses_view_and_never_overwrites(self):
        job = {
            "outputs": {
                "2": {
                    "images": [
                        {"filename": "result.png", "subfolder": "", "type": "output"}
                    ]
                }
            }
        }
        client = LocalComfyUIClient()
        client._opener = Opener(Response(b"PNG-data"))
        with tempfile.TemporaryDirectory() as directory:
            paths = client.download_outputs(job, directory)
            self.assertEqual(paths[0].read_bytes(), b"PNG-data")
            client._opener = Opener(Response(b"new-data"))
            second = client.download_outputs(job, directory)
            self.assertEqual(second[0].name, "result-1.png")
            self.assertEqual(paths[0].read_bytes(), b"PNG-data")
        query = client._opener.requests[0].full_url.split("?", 1)[1]
        self.assertIn("filename=result.png", query)

    def test_bounded_byte_download_uses_safe_validated_view_request(self):
        client = LocalComfyUIClient()
        opener = Opener(Response(b"12345"))
        client._opener = opener
        with self.assertRaisesRegex(LocalComfyUIError, "too large"):
            client.download_output_bytes("image.png", max_bytes=4)
        self.assertEqual(len(opener.requests), 1)

        opener = Opener(Response(b"PNG-data"))
        client._opener = opener
        self.assertEqual(
            client.download_output_bytes("image.png", "nested", "output"),
            b"PNG-data",
        )
        request = opener.requests[0]
        self.assertIn("filename=image.png", request.full_url)
        self.assertIn("subfolder=nested", request.full_url)

        with self.assertRaisesRegex(LocalComfyUIError, "unsafe"):
            client.download_output_bytes("../image.png")
        self.assertEqual(len(opener.requests), 1)

    def test_empty_and_traversal_outputs_are_rejected(self):
        client = LocalComfyUIClient()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(LocalComfyUIError):
                client.download_outputs(
                    {"outputs": {"2": {"images": [{"filename": "../bad.png"}]}}},
                    directory,
                )
            client._opener = Opener(Response(b""))
            with self.assertRaisesRegex(LocalComfyUIError, "empty"):
                client.download_outputs(
                    {"outputs": {"2": {"images": [{"filename": "empty.png"}]}}},
                    directory,
                )


class PreflightTests(unittest.TestCase):
    def test_server_report_reads_inventory_without_post(self):
        responses = [
            Response({"system": {"comfyui_version": "0.50.0"}, "devices": []}),
            Response({"EmptyImage": {}, "SaveImage": {}}),
            Response(["checkpoints"]),
            Response([]),
        ]
        client = LocalComfyUIClient()
        client._opener = Opener(*responses)
        report = client.server_report()
        self.assertEqual(report["node_class_count"], 2)
        self.assertEqual(report["model_file_count"], 0)
        self.assertTrue(all(request.get_method() == "GET" for request in client._opener.requests))

    def test_http_failure_is_actionable(self):
        client = LocalComfyUIClient()
        client._opener = Opener(
            urllib.error.HTTPError("http://localhost", 503, "unavailable", {}, io.BytesIO())
        )
        with self.assertRaisesRegex(LocalComfyUIError, "HTTP 503"):
            client.server_report()


if __name__ == "__main__":
    unittest.main()
