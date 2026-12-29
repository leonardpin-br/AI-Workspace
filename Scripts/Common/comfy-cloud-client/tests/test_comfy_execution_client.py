"""Offline tests for explicit Comfy execution-backend routing."""

from pathlib import Path
import sys
import unittest
from unittest import mock


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comfy_cloud_client import ComfyCloudError  # noqa: E402
from comfy_execution_client import (  # noqa: E402
    ComfyExecutionClient,
    ComfyExecutionError,
)


class RoutingTests(unittest.TestCase):
    def test_explicit_cloud_and_local_construction(self):
        with mock.patch("comfy_execution_client.ComfyCloudClient") as cloud:
            client = ComfyExecutionClient("cloud", api_key="secret", request_timeout=4)
        cloud.assert_called_once_with(api_key="secret", request_timeout=4)
        self.assertEqual(client.backend, "cloud")
        self.assertTrue(client.supports_uploads)
        self.assertTrue(client.supports_cancellation)

        with mock.patch("comfy_execution_client.LocalComfyUIClient") as local:
            client = ComfyExecutionClient("local")
        local.assert_called_once_with(
            base_url="http://127.0.0.1:8188", request_timeout=30.0
        )
        self.assertEqual(client.backend, "local")
        self.assertTrue(client.supports_uploads)
        self.assertFalse(client.supports_cancellation)

    def test_invalid_backend_and_constructor_failures_never_fall_back(self):
        with mock.patch("comfy_execution_client.ComfyCloudClient") as cloud, mock.patch(
            "comfy_execution_client.LocalComfyUIClient"
        ) as local:
            with self.assertRaises(ValueError):
                ComfyExecutionClient("auto")
            cloud.assert_not_called()
            local.assert_not_called()

            cloud.side_effect = ValueError("missing key")
            with self.assertRaises(ValueError):
                ComfyExecutionClient("cloud")
            local.assert_not_called()

    def test_local_requires_no_cloud_key_and_constructors_do_not_open_network(self):
        with mock.patch("urllib.request.build_opener") as build_opener:
            ComfyExecutionClient("local")
            ComfyExecutionClient("cloud", api_key="secret")
        build_opener.return_value.open.assert_not_called()


class DelegationTests(unittest.TestCase):
    def setUp(self):
        self.client = ComfyExecutionClient("cloud", api_key="secret")
        self.client._client = mock.Mock()

    def test_common_operations_delegate_with_unchanged_arguments(self):
        backend = self.client._client
        backend.upload_bytes.return_value = "remote.png"
        backend.submit.return_value = "job-id"
        backend.wait_for_job.return_value = {"status": "completed"}
        backend.download_output_bytes.return_value = b"image"
        backend.cancel_job.return_value = {"success": True}
        progress = lambda job: None
        cancel_requested = lambda: False
        cancel_sent = lambda: None

        self.assertEqual(
            self.client.upload_bytes(b"png", "input.png", "image/png"),
            "remote.png",
        )
        backend.upload_bytes.assert_called_once_with(b"png", "input.png", "image/png")
        self.assertEqual(self.client.submit({"1": {}}), "job-id")
        self.assertEqual(
            self.client.wait_for_job(
                "job-id",
                total_timeout=10,
                poll_interval=0.5,
                progress=progress,
                cancel_requested=cancel_requested,
                cancel_sent=cancel_sent,
            ),
            {"status": "completed"},
        )
        backend.wait_for_job.assert_called_once_with(
            "job-id",
            total_timeout=10,
            poll_interval=0.5,
            progress=progress,
            cancel_requested=cancel_requested,
            cancel_sent=cancel_sent,
        )
        self.assertEqual(
            self.client.download_output_bytes("out.png", "nested", "output", 1024),
            b"image",
        )
        backend.download_output_bytes.assert_called_once_with(
            "out.png", "nested", "output", max_bytes=1024
        )
        self.assertEqual(self.client.cancel_job("job-id"), {"success": True})

    def test_backend_errors_are_normalized_and_secrets_redacted(self):
        self.client._client.submit.side_effect = ComfyCloudError(
            "Cloud rejected secret"
        )
        with self.assertRaises(ComfyExecutionError) as raised:
            self.client.submit({})
        self.assertNotIn("secret", str(raised.exception))
        self.assertIn("[redacted]", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
