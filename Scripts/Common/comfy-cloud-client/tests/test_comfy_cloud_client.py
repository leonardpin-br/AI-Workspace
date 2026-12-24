"""Unit tests for comfy_cloud_client using a mocked URL opener."""

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error
import urllib.parse


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comfy_cloud_client import ComfyCloudClient, ComfyCloudError  # noqa: E402


class FakeResponse:
    """In-memory HTTP response supporting urllib's context-manager pattern."""

    def __init__(self, body, headers=None):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode("utf-8")
        self._stream = io.BytesIO(body)
        self.headers = headers or {}

    def read(self, size=-1):
        return self._stream.read(size)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._stream.close()


class FakeOpener:
    """Return queued responses and record submitted urllib requests."""

    def __init__(self, *items):
        self.items = list(items)
        self.calls = []

    def open(self, request, timeout):
        self.calls.append((request, timeout))
        item = self.items.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


class ClientTestCase(unittest.TestCase):
    def make_client(self, *responses):
        client = ComfyCloudClient("secret-key", request_timeout=12.5)
        opener = FakeOpener(*responses)
        client._opener = opener
        return client, opener


class SubmissionTests(ClientTestCase):
    def test_submit_body_authentication_and_response(self):
        client, opener = self.make_client(FakeResponse({"prompt_id": "abc"}))
        workflow = {"1": {"class_type": "Test", "inputs": {}}}

        self.assertEqual(client.submit(workflow), "abc")

        request, timeout = opener.calls[0]
        self.assertEqual(request.full_url, "https://cloud.comfy.org/api/prompt")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("X-api-key"), "secret-key")
        self.assertEqual(json.loads(request.data), {"prompt": workflow})
        self.assertEqual(timeout, 12.5)
        self.assertEqual(len(opener.calls), 1)

    def test_submit_rejects_missing_prompt_id(self):
        client, opener = self.make_client(FakeResponse({"id": "wrong"}))
        with self.assertRaisesRegex(ComfyCloudError, "prompt_id"):
            client.submit({})
        self.assertEqual(len(opener.calls), 1)

    def test_http_error_is_actionable(self):
        error = urllib.error.HTTPError(
            "https://cloud.comfy.org/api/prompt",
            401,
            "Unauthorized",
            {},
            io.BytesIO(b'{"error":"bad key"}'),
        )
        client, _ = self.make_client(error)
        with self.assertRaisesRegex(ComfyCloudError, "HTTP 401.*bad key"):
            client.submit({})

    def test_non_object_json_is_rejected(self):
        client, _ = self.make_client(FakeResponse(b"[]"))
        with self.assertRaisesRegex(ComfyCloudError, "expected an object"):
            client.submit({})


class UploadTests(ClientTestCase):
    def test_upload_uses_multipart_safe_unique_name(self):
        client, opener = self.make_client(FakeResponse({"name": "remote.png"}))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "my unsafe image.png"
            source.write_bytes(b"png-data")
            self.assertEqual(client.upload_file(source), "remote.png")

        request = opener.calls[0][0]
        self.assertEqual(request.full_url, "https://cloud.comfy.org/api/upload/image")
        self.assertIn("multipart/form-data; boundary=", request.get_header("Content-type"))
        self.assertIn(b'name="image"', request.data)
        self.assertIn(b"Content-Type: image/png", request.data)
        self.assertIn(b"\r\n\r\npng-data\r\n--", request.data)
        self.assertTrue(request.data.endswith(b"--\r\n"))
        disposition = next(
            line for line in request.data.split(b"\r\n") if b"Content-Disposition" in line
        )
        self.assertNotIn(b"my unsafe image.png", disposition)
        self.assertRegex(disposition, rb'my_unsafe_image-[0-9a-f]{32}\.png')

    def test_upload_rejects_unsupported_type_before_network(self):
        client, opener = self.make_client()
        with tempfile.NamedTemporaryFile(suffix=".gif") as source:
            with self.assertRaisesRegex(ComfyCloudError, "PNG, JPEG, and WEBP"):
                client.upload_file(source.name)
        self.assertEqual(opener.calls, [])

    def test_upload_rejects_extension_mime_mismatch(self):
        client, _ = self.make_client()
        with tempfile.NamedTemporaryFile(suffix=".png") as source:
            with self.assertRaisesRegex(ComfyCloudError, "disagree"):
                client.upload_file(source.name, "image/jpeg")


class WaitTests(ClientTestCase):
    def test_wait_polls_and_reports_progress(self):
        client, _ = self.make_client(
            FakeResponse({"status": "pending"}),
            FakeResponse({"status": "in_progress"}),
            FakeResponse({"status": "completed", "outputs": {"1": {}}}),
        )
        statuses = []
        with mock.patch("comfy_cloud_client.time.sleep") as sleep:
            job = client.wait_for_job(
                "job id", poll_interval=0.25, progress=lambda item: statuses.append(item["status"])
            )
        self.assertEqual(job["status"], "completed")
        self.assertEqual(statuses, ["pending", "in_progress", "completed"])
        self.assertEqual(sleep.call_count, 2)

    def test_failed_job_raises_server_detail(self):
        client, _ = self.make_client(FakeResponse({"status": "failed", "error": "OOM"}))
        with self.assertRaisesRegex(ComfyCloudError, "OOM"):
            client.wait_for_job("id")

    def test_cancel_uses_bearer_once(self):
        client, opener = self.make_client(
            FakeResponse({"status": "in_progress"}),
            FakeResponse({"success": True}),
            FakeResponse({"status": "cancelled"}),
        )
        with mock.patch("comfy_cloud_client.time.sleep"):
            with self.assertRaisesRegex(ComfyCloudError, "cancelled"):
                client.wait_for_job("id", cancel_requested=lambda: True)
        cancel_request = opener.calls[1][0]
        self.assertEqual(cancel_request.get_method(), "POST")
        self.assertEqual(cancel_request.get_header("Authorization"), "Bearer secret-key")
        self.assertIsNone(cancel_request.get_header("X-api-key"))
        self.assertEqual(len(opener.calls), 3)

    def test_timeout_does_not_claim_job_stopped(self):
        client, _ = self.make_client(FakeResponse({"status": "pending"}))
        with self.assertRaisesRegex(ComfyCloudError, "may still be running"):
            client.wait_for_job("id", total_timeout=0)

    def test_nested_status_is_supported(self):
        client, _ = self.make_client(
            FakeResponse({"status": {"status_str": "completed"}})
        )
        self.assertEqual(client.wait_for_job("id")["status"]["status_str"], "completed")


class DownloadTests(ClientTestCase):
    def test_recursive_output_parsing_deduplication_and_collisions(self):
        job = {
            "status": "completed",
            "outputs": {
                "1": {"images": [{"filename": "image.png", "subfolder": "a", "type": "output"}]},
                "2": {"files": [{"filename": "image.png", "subfolder": "b", "type": "output"}]},
            },
            "duplicate": {"filename": "image.png", "subfolder": "a", "type": "output"},
        }
        client, opener = self.make_client(FakeResponse(b"first"), FakeResponse(b"second"))
        with tempfile.TemporaryDirectory() as directory:
            existing = Path(directory) / "image.png"
            existing.write_bytes(b"keep")
            paths = client.download_outputs(job, directory)
            self.assertEqual([path.name for path in paths], ["image-1.png", "image-2.png"])
            self.assertEqual(existing.read_bytes(), b"keep")
            self.assertEqual([path.read_bytes() for path in paths], [b"first", b"second"])

        query_one = urllib.parse.parse_qs(
            urllib.parse.urlsplit(opener.calls[0][0].full_url).query
        )
        self.assertEqual(query_one["filename"], ["image.png"])
        self.assertEqual(query_one["subfolder"], ["a"])
        self.assertEqual(query_one["type"], ["output"])

    def test_traversal_metadata_is_rejected_before_download(self):
        client, opener = self.make_client()
        job = {"outputs": [{"filename": "../../outside.png"}]}
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ComfyCloudError, "basename"):
                client.download_outputs(job, directory)
        self.assertEqual(opener.calls, [])

    def test_subfolder_traversal_is_rejected(self):
        client, _ = self.make_client()
        job = {"outputs": [{"filename": "ok.png", "subfolder": "../escape"}]}
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ComfyCloudError, "traversal"):
                client.download_outputs(job, directory)

    def test_content_length_limit_is_enforced(self):
        client, _ = self.make_client(
            FakeResponse(b"not used", {"Content-Length": str(100 * 1024 * 1024 + 1)})
        )
        job = {"outputs": [{"filename": "large.png"}]}
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ComfyCloudError, "100 MB"):
                client.download_outputs(job, directory)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_empty_outputs_are_an_error(self):
        client, _ = self.make_client()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ComfyCloudError, "did not contain"):
                client.download_outputs({"outputs": {}}, directory)


class RunTests(ClientTestCase):
    def test_run_deepcopies_workflow_and_applies_all_uploads(self):
        workflow = {
            "1": {"inputs": {"image": "old-a.png"}},
            "2": {"inputs": {"image": "old-b.png"}},
        }
        client = ComfyCloudClient("secret")
        client.upload_file = mock.Mock(side_effect=["remote-a.png", "remote-b.png"])
        client.submit = mock.Mock(return_value="prompt")
        client.wait_for_job = mock.Mock(return_value={"status": "completed"})
        client.download_outputs = mock.Mock(return_value=[Path("result.png")])
        uploads = {("1", "image"): "a.png", ("2", "image"): "b.png"}

        result = client.run(workflow, "out", uploads=uploads)

        self.assertEqual(result, [Path("result.png")])
        self.assertEqual(workflow["1"]["inputs"]["image"], "old-a.png")
        submitted = client.submit.call_args.args[0]
        self.assertEqual(submitted["1"]["inputs"]["image"], "remote-a.png")
        self.assertEqual(submitted["2"]["inputs"]["image"], "remote-b.png")
        self.assertIsNot(submitted, workflow)
        client.submit.assert_called_once()
        client.wait_for_job.assert_called_once_with(
            "prompt",
            total_timeout=900.0,
            poll_interval=2.0,
            progress=None,
            cancel_requested=None,
        )

    def test_run_rejects_missing_upload_node_before_submit(self):
        client = ComfyCloudClient("secret")
        client.upload_file = mock.Mock(return_value="remote.png")
        client.submit = mock.Mock()
        with self.assertRaisesRegex(ComfyCloudError, "does not have"):
            client.run({}, "out", uploads={("missing", "image"): "a.png"})
        client.submit.assert_not_called()


class ConstructorTests(unittest.TestCase):
    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            ComfyCloudClient("")
        with self.assertRaises(ValueError):
            ComfyCloudClient("key", request_timeout=0)


if __name__ == "__main__":
    unittest.main()
