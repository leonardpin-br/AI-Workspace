"""Offline tests for the Comfy Cloud workflow and HTTP client."""

from __future__ import annotations

import copy
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import comfy_cloud  # noqa: E402
from comfy_cloud import (  # noqa: E402
    ComfyCloudClient,
    ComfyCloudError,
    GenerationResult,
    GenerationSettings,
    first_output_filename,
    prepare_workflow,
)

WORKFLOW = {
    "1": {"class_type": "SaveImageWebsocket", "inputs": {"images": ["5", 0]}},
    "2": {
        "class_type": "KSampler",
        "inputs": {
            "seed": 0,
            "steps": 20,
            "cfg": 7,
            "sampler_name": "euler",
            "scheduler": "normal",
            "positive": ["3", 0],
            "negative": ["4", 0],
            "latent_image": ["6", 0],
        },
    },
    "3": {"class_type": "CLIPTextEncode", "inputs": {"text": ""}},
    "4": {"class_type": "CLIPTextEncode", "inputs": {"text": ""}},
    "6": {
        "class_type": "EmptyLatentImage",
        "inputs": {"width": 1024, "height": 1024},
    },
}

IMAGE_WORKFLOW = copy.deepcopy(WORKFLOW)
IMAGE_WORKFLOW["6"] = {
    "class_type": "VAEEncode",
    "inputs": {"pixels": ["7", 0], "vae": ["8", 2]},
}
IMAGE_WORKFLOW["7"] = {
    "class_type": "LoadImage",
    "inputs": {"image": "placeholder.png"},
}
IMAGE_WORKFLOW["8"] = {
    "class_type": "CheckpointLoaderSimple",
    "inputs": {"ckpt_name": "model.safetensors"},
}

INPAINT_WORKFLOW = copy.deepcopy(IMAGE_WORKFLOW)
INPAINT_WORKFLOW["6"] = {
    "class_type": "VAEEncodeForInpaint",
    "inputs": {
        "pixels": ["7", 0],
        "vae": ["8", 2],
        "mask": ["9", 0],
        "grow_mask_by": 6,
    },
}
INPAINT_WORKFLOW["9"] = {
    "class_type": "LoadImageMask",
    "inputs": {"image": "mask-placeholder.png", "channel": "red"},
}


def settings(**changes: object) -> GenerationSettings:
    """Build valid test settings with explicit per-test overrides."""
    values: dict[str, object] = {
        "positive_prompt": "  A small lighthouse  ",
        "negative_prompt": "  fog  ",
        "width": 768,
        "height": 1024,
        "seed": 123456,
        "steps": 28,
        "cfg": 4.5,
        "sampler_name": " dpmpp_2m ",
        "scheduler": " karras ",
    }
    values.update(changes)
    return GenerationSettings(**values)


class Response:
    """Provide the context-manager, headers, and read interface used by urlopen."""

    def __init__(
        self, value: object, headers: dict[str, str] | None = None
    ) -> None:
        data = value if isinstance(value, bytes) else json.dumps(value).encode("utf-8")
        self._stream = io.BytesIO(data)
        self.headers = headers or {}

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)

    def __enter__(self) -> "Response":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class WorkflowTests(unittest.TestCase):
    def test_prepare_workflow_preserves_source_and_applies_all_controls(self) -> None:
        source = copy.deepcopy(WORKFLOW)
        prepared = prepare_workflow(source, settings())

        self.assertEqual(source, WORKFLOW)
        self.assertEqual(prepared["3"]["inputs"]["text"], "A small lighthouse")
        self.assertEqual(prepared["4"]["inputs"]["text"], "fog")
        self.assertEqual(prepared["6"]["inputs"]["width"], 768)
        self.assertEqual(prepared["6"]["inputs"]["height"], 1024)
        self.assertEqual(prepared["2"]["inputs"]["seed"], 123456)
        self.assertEqual(prepared["2"]["inputs"]["steps"], 28)
        self.assertEqual(prepared["2"]["inputs"]["cfg"], 4.5)
        self.assertEqual(prepared["2"]["inputs"]["sampler_name"], "dpmpp_2m")
        self.assertEqual(prepared["2"]["inputs"]["scheduler"], "karras")
        self.assertEqual(prepared["1"]["class_type"], "SaveImage")

    @mock.patch("comfy_cloud.secrets.randbelow", return_value=987654)
    def test_none_seed_selects_a_random_seed(self, random_seed: mock.Mock) -> None:
        prepared = prepare_workflow(WORKFLOW, settings(seed=None))
        self.assertEqual(prepared["2"]["inputs"]["seed"], 987654)
        random_seed.assert_called_once_with(2**53)

    def test_prepare_workflow_rejects_empty_positive_prompt(self) -> None:
        with self.assertRaises(ComfyCloudError):
            prepare_workflow(WORKFLOW, settings(positive_prompt="  "))

    def test_negative_prompt_is_optional(self) -> None:
        prepared = prepare_workflow(WORKFLOW, settings(negative_prompt=""))
        self.assertEqual(prepared["4"]["inputs"]["text"], "")

    def test_invalid_dimensions_are_rejected(self) -> None:
        for field, value in (
            ("width", 65),
            ("width", 63),
            ("width", 4104),
            ("height", 65),
            ("height", 0),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ComfyCloudError):
                    prepare_workflow(WORKFLOW, settings(**{field: value}))

    def test_invalid_sampler_values_are_rejected(self) -> None:
        invalid_settings = (
            settings(steps=0),
            settings(steps=151),
            settings(cfg=0),
            settings(cfg=31),
            settings(cfg=float("nan")),
            settings(denoise=0),
            settings(denoise=1.01),
            settings(denoise=float("nan")),
            settings(seed=-1),
            settings(seed=2**53),
            settings(sampler_name=""),
            settings(scheduler=""),
        )
        for value in invalid_settings:
            with self.subTest(value=value):
                with self.assertRaises(ComfyCloudError):
                    prepare_workflow(WORKFLOW, value)

    def test_image_workflow_sets_uploaded_name_and_denoise(self) -> None:
        source = copy.deepcopy(IMAGE_WORKFLOW)
        prepared = prepare_workflow(
            source, settings(input_image="cloud-image.png", denoise=0.45)
        )

        self.assertEqual(source, IMAGE_WORKFLOW)
        self.assertEqual(prepared["7"]["inputs"]["image"], "cloud-image.png")
        self.assertEqual(prepared["2"]["inputs"]["denoise"], 0.45)
        self.assertNotIn("width", prepared["6"]["inputs"])
        self.assertEqual(prepared["6"]["inputs"]["pixels"], ["7", 0])

    def test_image_workflow_requires_an_uploaded_image(self) -> None:
        with self.assertRaisesRegex(ComfyCloudError, "uploaded active-layer"):
            prepare_workflow(IMAGE_WORKFLOW, settings())

    def test_inpainting_sets_source_mask_and_preserves_mask_growth(self) -> None:
        source = copy.deepcopy(INPAINT_WORKFLOW)
        prepared = prepare_workflow(
            source,
            settings(
                input_image="source.png",
                input_mask="selection.png",
                denoise=1.0,
            ),
        )

        self.assertEqual(source, INPAINT_WORKFLOW)
        self.assertEqual(prepared["7"]["inputs"]["image"], "source.png")
        self.assertEqual(prepared["9"]["inputs"]["image"], "selection.png")
        self.assertEqual(prepared["9"]["inputs"]["channel"], "red")
        self.assertEqual(prepared["6"]["inputs"]["grow_mask_by"], 6)
        self.assertEqual(prepared["6"]["inputs"]["mask"], ["9", 0])
        self.assertEqual(prepared["2"]["inputs"]["denoise"], 1.0)

    def test_inpainting_requires_an_uploaded_mask(self) -> None:
        with self.assertRaisesRegex(ComfyCloudError, "uploaded selection mask"):
            prepare_workflow(INPAINT_WORKFLOW, settings(input_image="source.png"))

    def test_inpainting_requires_the_red_mask_channel(self) -> None:
        workflow = copy.deepcopy(INPAINT_WORKFLOW)
        workflow["9"]["inputs"]["channel"] = "alpha"
        with self.assertRaisesRegex(ComfyCloudError, "red channel"):
            prepare_workflow(
                workflow,
                settings(input_image="source.png", input_mask="selection.png"),
            )

    def test_missing_required_linked_node_is_rejected(self) -> None:
        workflow = copy.deepcopy(WORKFLOW)
        del workflow["6"]
        with self.assertRaisesRegex(ComfyCloudError, "latent_image"):
            prepare_workflow(workflow, settings())

    def test_first_output_filename(self) -> None:
        job = {"outputs": {"1": {"images": [{"filename": "result.png"}]}}}
        self.assertEqual(first_output_filename(job), "result.png")

    def test_missing_output_is_an_error(self) -> None:
        with self.assertRaises(ComfyCloudError):
            first_output_filename({"outputs": {}})


class ClientTests(unittest.TestCase):
    def setUp(self) -> None:
        """Fail immediately if a test accidentally bypasses its HTTP mocks."""
        opener_patch = mock.patch(
            "urllib.request.OpenerDirector.open",
            side_effect=AssertionError("Unexpected live Cloud request in offline tests"),
        )
        self.unexpected_network = opener_patch.start()
        self.addCleanup(opener_patch.stop)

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

    def test_image_upload_uses_multipart_png_and_api_key(self) -> None:
        client = ComfyCloudClient("secret")
        opener = mock.Mock()
        opener.open.return_value = Response({"name": "hash.png", "type": "input"})
        client._opener = opener
        png = b"\x89PNG\r\n\x1a\n" + b"test-payload"

        self.assertEqual(client.upload_image(png), "hash.png")

        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://cloud.comfy.org/api/upload/image")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("X-api-key"), "secret")
        self.assertIn(
            "multipart/form-data; boundary=", request.get_header("Content-type")
        )
        self.assertIn(png, request.data)
        self.assertIn(b'name="type"\r\n\r\ninput\r\n', request.data)
        self.assertNotIn(b"secret", request.data)

    def test_invalid_or_oversized_upload_is_rejected_without_network(self) -> None:
        client = ComfyCloudClient("secret")
        client._opener = mock.Mock()
        for value in (b"not-a-png", b"\x89PNG\r\n\x1a\n" + b"x" * (50 * 1024 * 1024)):
            with self.subTest(size=len(value)):
                with self.assertRaises(ComfyCloudError):
                    client.upload_image(value)
        client._opener.open.assert_not_called()

    def test_generation_uploads_before_one_submission(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock(return_value="hash.png")
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-id", "node_errors": {}},
                {
                    "status": "completed",
                    "outputs": {"1": {"images": [{"filename": "result.png"}]}},
                },
            ]
        )
        client._download_png = mock.Mock(return_value=b"png")
        workflow = copy.deepcopy(IMAGE_WORKFLOW)
        png = b"\x89PNG\r\n\x1a\nimage"

        self.assertEqual(client.generate(workflow, input_image_png=png), b"png")

        client.upload_image.assert_called_once_with(png)
        self.assertEqual(workflow["7"]["inputs"]["image"], "hash.png")
        self.assertEqual(client._shared._request_json.call_count, 2)

    def test_inpainting_uploads_source_then_mask_before_one_submission(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock(
            side_effect=["source-hash.png", "mask-hash.png"]
        )
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-id", "node_errors": {}},
                {
                    "status": "completed",
                    "outputs": {"1": {"images": [{"filename": "result.png"}]}},
                },
            ]
        )
        client._download_png = mock.Mock(return_value=b"png")
        workflow = copy.deepcopy(INPAINT_WORKFLOW)
        source_png = b"\x89PNG\r\n\x1a\nsource"
        mask_png = b"\x89PNG\r\n\x1a\nmask"
        progress = []

        self.assertEqual(
            client.generate(
                workflow,
                input_image_png=source_png,
                mask_image_png=mask_png,
                progress=progress.append,
            ),
            b"png",
        )

        self.assertEqual(
            client.upload_image.call_args_list,
            [mock.call(source_png), mock.call(mask_png)],
        )
        self.assertEqual(workflow["7"]["inputs"]["image"], "source-hash.png")
        self.assertEqual(workflow["9"]["inputs"]["image"], "mask-hash.png")
        self.assertEqual(client._shared._request_json.call_count, 2)
        self.assertEqual(
            progress[:2],
            [
                "Uploading the active layer to Comfy Cloud…",
                "Uploading the selection mask to Comfy Cloud…",
            ],
        )

    def test_failed_mask_upload_does_not_submit_a_generation(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock(
            side_effect=["source-hash.png", ComfyCloudError("Mask upload failed")]
        )
        client._shared._request_json = mock.Mock()

        with self.assertRaisesRegex(ComfyCloudError, "Mask upload failed"):
            client.generate(
                copy.deepcopy(INPAINT_WORKFLOW),
                input_image_png=b"\x89PNG\r\n\x1a\nsource",
                mask_image_png=b"\x89PNG\r\n\x1a\nmask",
            )

        self.assertEqual(client.upload_image.call_count, 2)
        client._shared._request_json.assert_not_called()

    def test_missing_mask_is_rejected_before_source_upload(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock()
        client._shared._request_json = mock.Mock()

        with self.assertRaisesRegex(ComfyCloudError, "requires a selection mask"):
            client.generate(
                copy.deepcopy(INPAINT_WORKFLOW),
                input_image_png=b"\x89PNG\r\n\x1a\nsource",
            )

        client.upload_image.assert_not_called()
        client._shared._request_json.assert_not_called()

    def test_failed_upload_does_not_submit_a_generation(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock(side_effect=ComfyCloudError("Upload failed"))
        client._shared._request_json = mock.Mock()
        png = b"\x89PNG\r\n\x1a\nimage"

        with self.assertRaisesRegex(ComfyCloudError, "Upload failed"):
            client.generate(copy.deepcopy(IMAGE_WORKFLOW), input_image_png=png)

        client.upload_image.assert_called_once_with(png)
        client._shared._request_json.assert_not_called()

    def test_cancellation_before_upload_prevents_upload_and_submission(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock()
        client._shared._request_json = mock.Mock()

        with self.assertRaisesRegex(ComfyCloudError, "before image upload"):
            client.generate(
                copy.deepcopy(IMAGE_WORKFLOW),
                input_image_png=b"\x89PNG\r\n\x1a\nimage",
                cancel_requested=lambda: True,
            )

        client.upload_image.assert_not_called()
        client._shared._request_json.assert_not_called()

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

    @mock.patch("comfy_cloud._shared.time.sleep")
    def test_generation_reports_queue_running_and_download_stages(
        self, sleep: mock.Mock
    ) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-id", "node_errors": {}},
                {"status": "pending"},
                {"status": "in_progress"},
                {
                    "status": "completed",
                    "outputs": {"1": {"images": [{"filename": "result.png"}]}},
                },
            ]
        )
        client._download_png = mock.Mock(return_value=b"png")
        progress = []

        result = client.generate({}, progress=progress.append)

        self.assertEqual(result, b"png")
        self.assertEqual(
            progress,
            [
                "Submitting generation to Comfy Cloud…",
                "Waiting in the Cloud queue…",
                "Cloud is generating the image…",
                "Downloading generated PNG…",
            ],
        )
        self.assertEqual(sleep.call_count, 2)

    def test_generate_result_links_job_workflow_source_mask_and_output(self) -> None:
        client = ComfyCloudClient("secret")
        client.upload_image = mock.Mock(
            side_effect=["source-upload.png", "mask-upload.png"]
        )
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-linked", "node_errors": {}},
                {
                    "status": "completed",
                    "outputs": {"1": {"images": [{"filename": "result.png"}]}},
                },
            ]
        )
        client._download_png = mock.Mock(return_value=b"png-bytes")
        source = b"source-png"
        mask = b"mask-png"
        workflow = copy.deepcopy(INPAINT_WORKFLOW)

        result = client.generate_result(
            workflow, input_image_png=source, mask_image_png=mask
        )

        self.assertIsInstance(result, GenerationResult)
        self.assertEqual(result.image_png, b"png-bytes")
        self.assertEqual(result.job_id, "job-linked")
        self.assertEqual(result.output_filename, "result.png")
        self.assertEqual(result.source_png_sha256, hashlib.sha256(source).hexdigest())
        self.assertEqual(result.mask_png_sha256, hashlib.sha256(mask).hexdigest())
        self.assertEqual(
            result.output_png_sha256, hashlib.sha256(b"png-bytes").hexdigest()
        )
        submission_body = (
            client._shared._request_json.call_args_list[0].kwargs["body"]
        )
        submitted = json.loads(submission_body)["prompt"]
        canonical = json.dumps(
            submitted, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        self.assertEqual(result.workflow_sha256, hashlib.sha256(canonical).hexdigest())
        self.assertEqual(submitted["7"]["inputs"]["image"], "source-upload.png")
        self.assertEqual(submitted["9"]["inputs"]["image"], "mask-upload.png")

    @mock.patch("comfy_cloud._shared.time.sleep")
    def test_cancellation_is_sent_once_and_requires_remote_confirmation(
        self, sleep: mock.Mock
    ) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-id", "node_errors": {}},
                {"status": "in_progress"},
                {"status": "cancelled"},
            ]
        )
        client._shared.cancel_job = mock.Mock(return_value={"status": "canceling"})
        progress = []

        with self.assertRaisesRegex(ComfyCloudError, "confirmed job cancellation"):
            client.generate(
                {},
                progress=progress.append,
                cancel_requested=lambda: True,
            )

        client._shared.cancel_job.assert_called_once_with("job-id")
        self.assertIn("Sending cancellation request to Comfy Cloud…", progress)
        self.assertIn("Cancellation sent; waiting for Cloud confirmation…", progress)
        sleep.assert_called_once()

    def test_node_errors_retain_owned_id_without_polling_or_downloading(self) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(
            return_value={"prompt_id": "owned-job", "node_errors": {"7": {}}}
        )
        client._download_png = mock.Mock()

        with self.assertRaisesRegex(ComfyCloudError, "owned-job"):
            client.generate({})

        self.assertEqual(client._shared._request_json.call_count, 1)
        client._download_png.assert_not_called()

    def test_complete_output_descriptor_is_preserved(self) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-id", "node_errors": {}},
                {
                    "status": "completed",
                    "outputs": {
                        "1": {
                            "images": [
                                {
                                    "filename": "result.png",
                                    "subfolder": "nested/results",
                                    "type": "output",
                                }
                            ]
                        }
                    },
                },
            ]
        )
        client._download_png = mock.Mock(return_value=b"\x89PNG\r\n\x1a\nresult")

        result = client.generate_result({})

        client._download_png.assert_called_once_with(
            "result.png", "nested/results", "output"
        )
        self.assertEqual(result.output_filename, "result.png")

    def test_shared_errors_translate_to_the_gimp_exception(self) -> None:
        client = ComfyCloudClient("secret")
        shared_error = comfy_cloud._shared.ComfyCloudError("Safe shared failure")
        client._shared.list_saved_workflows = mock.Mock(side_effect=shared_error)
        client._shared.upload_bytes = mock.Mock(side_effect=shared_error)

        with self.assertRaisesRegex(ComfyCloudError, "Safe shared failure"):
            client.list_saved_workflows()
        with self.assertRaisesRegex(ComfyCloudError, "Safe shared failure"):
            client.upload_image(b"\x89PNG\r\n\x1a\ninput")

    def test_png_download_enforces_signature_and_50_mib_limit(self) -> None:
        client = ComfyCloudClient("secret")
        client._shared.download_output_bytes = mock.Mock(
            return_value=b"\x89PNG\r\n\x1a\nresult"
        )
        self.assertEqual(
            client._download_png("result.png", "nested", "output"),
            b"\x89PNG\r\n\x1a\nresult",
        )
        client._shared.download_output_bytes.assert_called_once_with(
            "result.png", "nested", "output", 50 * 1024 * 1024
        )

        client._shared.download_output_bytes.return_value = b"not-a-png"
        with self.assertRaisesRegex(ComfyCloudError, "not a PNG"):
            client._download_png("result.txt")

        oversized_client = ComfyCloudClient("secret")
        oversized_client._opener = mock.Mock()
        oversized_client._opener.open.return_value = Response(
            b"not read", {"Content-Length": str(50 * 1024 * 1024 + 1)}
        )
        with self.assertRaisesRegex(ComfyCloudError, "50 MB download limit"):
            oversized_client._download_png("large.png")

    def test_saved_workflow_listing_is_paginated_and_read_only(self) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(
            side_effect=[
                {
                    "data": [{"id": "first"}] * 100,
                    "pagination": {"has_more": True},
                },
                {
                    "data": [{"id": "last"}],
                    "pagination": {"has_more": False},
                },
            ]
        )

        records, truncated = client.list_saved_workflows()

        self.assertEqual(len(records), 101)
        self.assertFalse(truncated)
        paths = [call.args[0] for call in client._shared._request_json.call_args_list]
        self.assertIn("offset=100", paths[1])
        self.assertTrue(all(path.startswith("/api/workflows?") for path in paths))

    def test_saved_workflow_listing_rejects_malformed_data(self) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(return_value={"data": "not-a-list"})
        with self.assertRaisesRegex(ComfyCloudError, "listing is malformed"):
            client.list_saved_workflows()

    def test_saved_workflow_content_validates_uuid_and_uses_api_key(self) -> None:
        client = ComfyCloudClient("secret")
        opener = mock.Mock()
        opener.open.return_value = Response({"workflow_json": {"nodes": []}})
        client._opener = opener
        workflow_id = "123e4567-e89b-42d3-a456-426614174000"

        document = client.get_saved_workflow(workflow_id)

        self.assertEqual(document, {"nodes": []})
        request = opener.open.call_args.args[0]
        self.assertEqual(
            request.full_url,
            f"https://cloud.comfy.org/api/workflows/{workflow_id}/content",
        )
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.get_header("X-api-key"), "secret")
        with self.assertRaisesRegex(ComfyCloudError, "identifier"):
            client.get_saved_workflow("../other")

    def test_remote_loading_skips_bad_content_without_submitting(self) -> None:
        client = ComfyCloudClient("secret")
        definition = object()
        client.list_saved_workflows = mock.Mock(
            return_value=(
                [
                    {"id": "good", "name": "Good"},
                    {"id": "bad", "name": "Bad"},
                    {"name": "Missing ID"},
                ],
                False,
            )
        )
        client.get_saved_workflow = mock.Mock(
            side_effect=[{"graph": 1}, ComfyCloudError("Unreadable")]
        )
        with mock.patch(
            "workflows.workflow_from_cloud_document", return_value=definition
        ) as convert:
            definitions, skipped, truncated = client.load_saved_workflows()

        self.assertEqual(definitions, (definition,))
        self.assertEqual(skipped, 2)
        self.assertFalse(truncated)
        convert.assert_called_once_with("Good", {"graph": 1})

    def test_cancellation_uses_v2_bearer_authentication(self) -> None:
        client = ComfyCloudClient("secret")
        opener = mock.Mock()
        opener.open.return_value = Response({"id": "job/id", "status": "canceling"})
        client._opener = opener

        response = client.cancel_job("job/id")

        self.assertEqual(response["status"], "canceling")
        request = opener.open.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://cloud.comfy.org/api/v2/jobs/job%2Fid/cancel",
        )
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer secret")
        self.assertIsNone(request.get_header("X-api-key"))

    def test_failed_cancellation_warns_that_job_may_continue(self) -> None:
        client = ComfyCloudClient("secret")
        client._shared._request_json = mock.Mock(
            side_effect=[
                {"prompt_id": "job-id", "node_errors": {}},
                {"status": "in_progress"},
            ]
        )
        client._shared.cancel_job = mock.Mock(
            side_effect=comfy_cloud._shared.ComfyCloudError(
                "Could not contact Comfy Cloud."
            )
        )

        with self.assertRaises(ComfyCloudError) as caught:
            client.generate({}, cancel_requested=lambda: True)

        self.assertIn("may still be running", str(caught.exception))
        client._shared.cancel_job.assert_called_once_with("job-id")


if __name__ == "__main__":
    unittest.main()
