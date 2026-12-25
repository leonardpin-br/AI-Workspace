"""Minimal, standard-library client for the Comfy Cloud API."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
import hashlib
import json
import math
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable

CLOUD_ORIGIN = "https://cloud.comfy.org"
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_IMAGE_BYTES = 50 * 1024 * 1024


class ComfyCloudError(RuntimeError):
    """Report a safe, actionable Comfy Cloud failure."""


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Permit HTTPS redirects without forwarding the Cloud API key."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        """Create a redirect request only for an HTTPS destination."""
        if urllib.parse.urlsplit(newurl).scheme.lower() != "https":
            raise ComfyCloudError("Comfy Cloud attempted an insecure redirect.")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            redirected.remove_header("X-api-key")
            redirected.remove_header("Authorization")
        return redirected


@dataclass(frozen=True)
class GenerationSettings:
    """Contain the supported text-to-image, image-to-image, and inpainting controls."""

    positive_prompt: str
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024
    seed: int | None = None
    steps: int = 20
    cfg: float = 7.0
    sampler_name: str = "euler"
    scheduler: str = "normal"
    denoise: float = 1.0
    input_image: str | None = None
    input_mask: str | None = None


@dataclass(frozen=True)
class GenerationResult:
    """Contain one downloaded PNG and its non-secret job/source provenance."""

    image_png: bytes = field(repr=False)
    job_id: str
    output_filename: str
    workflow_sha256: str
    source_png_sha256: str | None = None
    mask_png_sha256: str | None = None

    @property
    def output_png_sha256(self) -> str:
        """Return the digest of the exact downloaded PNG bytes."""
        return hashlib.sha256(self.image_png).hexdigest()


def _linked_input_node(
    workflow: dict[str, Any],
    sampler_inputs: dict[str, Any],
    input_name: str,
    expected_type: str,
    owner: str = "KSampler",
) -> dict[str, Any]:
    """Return an input's linked node after validating its type."""
    reference = sampler_inputs.get(input_name)
    if not isinstance(reference, list) or len(reference) != 2:
        raise ComfyCloudError(f"The {owner} {input_name} input is invalid.")
    node = workflow.get(str(reference[0]))
    if not isinstance(node, dict) or node.get("class_type") != expected_type:
        raise ComfyCloudError(
            f"The {owner} {input_name} input must reference {expected_type}."
        )
    if not isinstance(node.get("inputs"), dict):
        raise ComfyCloudError(f"The linked {expected_type} node has invalid inputs.")
    return node


def _validate_settings(settings: GenerationSettings) -> None:
    """Reject invalid generation controls before any network operation."""
    if not settings.positive_prompt.strip():
        raise ComfyCloudError("Enter a positive prompt before generating.")
    for label, prompt in (
        ("Positive prompt", settings.positive_prompt),
        ("Negative prompt", settings.negative_prompt),
    ):
        if len(prompt) > 20_000:
            raise ComfyCloudError(f"{label} exceeds 20,000 characters.")
    for label, value in (("Width", settings.width), ("Height", settings.height)):
        if type(value) is not int or not 64 <= value <= 4096 or value % 8:
            raise ComfyCloudError(
                f"{label} must be a multiple of 8 between 64 and 4096 pixels."
            )
    if type(settings.steps) is not int or not 1 <= settings.steps <= 150:
        raise ComfyCloudError("Steps must be an integer between 1 and 150.")
    if (
        isinstance(settings.cfg, bool)
        or not isinstance(settings.cfg, (int, float))
        or not math.isfinite(settings.cfg)
        or not 1 <= settings.cfg <= 30
    ):
        raise ComfyCloudError("CFG must be between 1 and 30.")
    if settings.seed is not None and (
        type(settings.seed) is not int or not 0 <= settings.seed < 2**53
    ):
        raise ComfyCloudError("Seed must be between 0 and 2^53 - 1.")
    if (
        isinstance(settings.denoise, bool)
        or not isinstance(settings.denoise, (int, float))
        or not math.isfinite(settings.denoise)
        or not 0.01 <= settings.denoise <= 1
    ):
        raise ComfyCloudError("Denoise must be between 0.01 and 1.0.")
    for label, value in (
        ("Sampler", settings.sampler_name),
        ("Scheduler", settings.scheduler),
    ):
        if not value.strip() or len(value) > 100:
            raise ComfyCloudError(f"{label} must contain 1 to 100 characters.")


def prepare_workflow(
    workflow: dict[str, Any], settings: GenerationSettings
) -> dict[str, Any]:
    """Copy a workflow and apply validated generation settings and file output.

    Args:
        workflow: ComfyUI workflow in API JSON format.
        settings: User-selected prompts, dimensions, seed, and sampler controls.

    Returns:
        An independent workflow ready for submission.

    Raises:
        ComfyCloudError: If settings or required workflow nodes are invalid.
    """
    _validate_settings(settings)
    prepared = copy.deepcopy(workflow)
    samplers = [
        node
        for node in prepared.values()
        if isinstance(node, dict) and node.get("class_type") == "KSampler"
    ]
    if len(samplers) != 1:
        raise ComfyCloudError("The workflow must contain exactly one KSampler node.")

    sampler_inputs = samplers[0].get("inputs")
    if not isinstance(sampler_inputs, dict):
        raise ComfyCloudError("The KSampler node has invalid inputs.")
    positive = _linked_input_node(
        prepared, sampler_inputs, "positive", "CLIPTextEncode"
    )
    negative = _linked_input_node(
        prepared, sampler_inputs, "negative", "CLIPTextEncode"
    )
    latent_reference = sampler_inputs.get("latent_image")
    if not isinstance(latent_reference, list) or len(latent_reference) != 2:
        raise ComfyCloudError("The KSampler latent_image input is invalid.")
    latent = prepared.get(str(latent_reference[0]))
    if not isinstance(latent, dict) or not isinstance(latent.get("inputs"), dict):
        raise ComfyCloudError("The KSampler latent_image input is invalid.")
    positive["inputs"]["text"] = settings.positive_prompt.strip()
    negative["inputs"]["text"] = settings.negative_prompt.strip()
    if latent.get("class_type") == "EmptyLatentImage":
        latent["inputs"]["width"] = settings.width
        latent["inputs"]["height"] = settings.height
    elif latent.get("class_type") in {"VAEEncode", "VAEEncodeForInpaint"}:
        encoder_type = latent["class_type"]
        load_image = _linked_input_node(
            prepared, latent["inputs"], "pixels", "LoadImage", encoder_type
        )
        _linked_input_node(
            prepared,
            latent["inputs"],
            "vae",
            "CheckpointLoaderSimple",
            encoder_type,
        )
        if (
            not isinstance(settings.input_image, str)
            or not settings.input_image.strip()
            or len(settings.input_image) > 1024
        ):
            raise ComfyCloudError(
                "This workflow requires an uploaded active-layer image."
            )
        load_image["inputs"]["image"] = settings.input_image.strip()
        if encoder_type == "VAEEncodeForInpaint":
            load_mask = _linked_input_node(
                prepared, latent["inputs"], "mask", "LoadImageMask", encoder_type
            )
            if load_mask["inputs"].get("channel") != "red":
                raise ComfyCloudError(
                    "The inpainting LoadImageMask must use the red channel."
                )
            if (
                not isinstance(settings.input_mask, str)
                or not settings.input_mask.strip()
                or len(settings.input_mask) > 1024
            ):
                raise ComfyCloudError(
                    "This workflow requires an uploaded selection mask."
                )
            load_mask["inputs"]["image"] = settings.input_mask.strip()
    else:
        raise ComfyCloudError(
            "The KSampler latent_image input must reference EmptyLatentImage, "
            "VAEEncode, or VAEEncodeForInpaint."
        )

    sampler_inputs["seed"] = (
        secrets.randbelow(2**53) if settings.seed is None else settings.seed
    )
    sampler_inputs["steps"] = settings.steps
    sampler_inputs["cfg"] = float(settings.cfg)
    sampler_inputs["sampler_name"] = settings.sampler_name.strip()
    sampler_inputs["scheduler"] = settings.scheduler.strip()
    sampler_inputs["denoise"] = float(settings.denoise)

    output_nodes = [
        node
        for node in prepared.values()
        if isinstance(node, dict)
        and node.get("class_type") in {"SaveImage", "SaveImageWebsocket"}
    ]
    if not output_nodes:
        raise ComfyCloudError("The workflow has no SaveImage output node.")
    for node in output_nodes:
        node["class_type"] = "SaveImage"
        node.setdefault("inputs", {})["filename_prefix"] = "GimpComfyCloud"

    return prepared


def first_output_filename(job: dict[str, Any]) -> str:
    """Extract the first generated image filename from a completed job.

    Args:
        job: Job details returned by Comfy Cloud.

    Returns:
        The server-side output filename.

    Raises:
        ComfyCloudError: If the completed job has no usable image output.
    """
    outputs = job.get("outputs")
    if isinstance(outputs, dict):
        for output in outputs.values():
            if not isinstance(output, dict):
                continue
            images = output.get("images")
            if not isinstance(images, list):
                continue
            for image in images:
                if isinstance(image, dict) and isinstance(image.get("filename"), str):
                    filename = image["filename"]
                    if filename:
                        return filename
    raise ComfyCloudError("Comfy Cloud completed the job without an image output.")


class ComfyCloudClient:
    """Submit workflows and retrieve PNG results over authenticated HTTPS."""

    def __init__(self, api_key: str, request_timeout: float = 30.0) -> None:
        """Initialize a client without retaining the key in error messages."""
        if not api_key.strip():
            raise ComfyCloudError(
                "COMFY_CLOUD_API_KEY is not set. Configure it and restart GIMP."
            )
        self._api_key = api_key.strip()
        self._request_timeout = request_timeout
        self._opener = urllib.request.build_opener(_SafeRedirectHandler())

    def list_saved_workflows(self) -> tuple[list[dict[str, Any]], bool]:
        """Read up to 500 saved workflow records without submitting jobs.

        Returns:
            The valid record objects and whether Cloud reports additional pages.

        Raises:
            ComfyCloudError: If Cloud returns a malformed listing or request failure.
        """
        records: list[dict[str, Any]] = []
        offset = 0
        for _page in range(5):
            query = urllib.parse.urlencode(
                {
                    "limit": 100,
                    "offset": offset,
                    "sort": "update_time",
                    "order": "desc",
                }
            )
            response = self._request_json(f"/api/workflows?{query}")
            rows = response.get("data", [])
            if not isinstance(rows, list):
                raise ComfyCloudError("Cloud's saved-workflow listing is malformed.")
            records.extend(row for row in rows if isinstance(row, dict))
            pagination = response.get("pagination")
            has_more = (
                pagination.get("has_more") is True
                if isinstance(pagination, dict)
                else len(rows) == 100
            )
            if not has_more:
                return records, False
            if not rows:
                raise ComfyCloudError("Cloud's saved-workflow pagination is invalid.")
            offset += len(rows)
        return records, True

    def get_saved_workflow(self, workflow_id: str) -> Any:
        """Retrieve one saved workflow's latest content using its UUID.

        This is a read-only Cloud operation. No workflow is run or modified.
        """
        try:
            canonical_id = str(uuid.UUID(workflow_id))
        except (ValueError, AttributeError):
            raise ComfyCloudError(
                "Cloud returned an invalid workflow identifier."
            ) from None
        response = self._request_json(
            f"/api/workflows/{urllib.parse.quote(canonical_id, safe='')}/content"
        )
        if "workflow_json" not in response:
            raise ComfyCloudError("Cloud returned incomplete saved-workflow content.")
        return response["workflow_json"]

    def load_saved_workflows(self) -> tuple[tuple[Any, ...], int, bool]:
        """Load compatible Cloud definitions, skipping unsupported saved graphs.

        Returns:
            Validated workflow definitions, skipped count, and pagination truncation.

        Raises:
            ComfyCloudError: If the listing cannot be read. Individual content or
                conversion failures skip only the affected workflow.
        """
        from workflows import workflow_from_cloud_document

        records, truncated = self.list_saved_workflows()
        definitions = []
        identifiers = set()
        skipped = 0
        for record in records:
            workflow_id = record.get("id")
            name = record.get("name")
            if not isinstance(workflow_id, str) or not isinstance(name, str):
                skipped += 1
                continue
            try:
                if workflow_id in identifiers:
                    raise ComfyCloudError("Duplicate Cloud workflow identifier.")
                definition = workflow_from_cloud_document(
                    name, self.get_saved_workflow(workflow_id)
                )
            except ComfyCloudError:
                skipped += 1
                continue
            identifiers.add(workflow_id)
            definitions.append(definition)
        return tuple(definitions), skipped, truncated

    def upload_image(self, png_bytes: bytes) -> str:
        """Upload one source or mask PNG as a uniquely named Cloud input.

        Args:
            png_bytes: Complete PNG data exported from a temporary GIMP image.

        Returns:
            The Cloud filename to place in the LoadImage node.

        Raises:
            ComfyCloudError: If the PNG is invalid, oversized, or upload fails.
        """
        if not isinstance(png_bytes, bytes) or not png_bytes.startswith(
            b"\x89PNG\r\n\x1a\n"
        ):
            raise ComfyCloudError("The input image could not be encoded as PNG.")
        if len(png_bytes) > MAX_IMAGE_BYTES:
            raise ComfyCloudError("The input PNG exceeds Cloud's 50 MB limit.")

        boundary = f"----GimpComfyCloud{uuid.uuid4().hex}"
        filename = f"gimp-input-{uuid.uuid4().hex}.png"
        body = b"".join(
            (
                f"--{boundary}\r\n".encode("ascii"),
                b'Content-Disposition: form-data; name="type"\r\n\r\n',
                b"input\r\n",
                f"--{boundary}\r\n".encode("ascii"),
                (
                    f'Content-Disposition: form-data; name="image"; '
                    f'filename="{filename}"\r\n'
                ).encode("ascii"),
                b"Content-Type: image/png\r\n\r\n",
                png_bytes,
                b"\r\n",
                f"--{boundary}--\r\n".encode("ascii"),
            )
        )
        response = self._request_json(
            "/api/upload/image",
            method="POST",
            body=body,
            content_type=f"multipart/form-data; boundary={boundary}",
        )
        name = response.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 1024:
            raise ComfyCloudError("Comfy Cloud did not return an uploaded image name.")
        return name.strip()

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        """Request cancellation of one Cloud job through the official v2 API.

        The response reports the current remote state, not proof that execution has
        stopped. Callers must poll the original job until it reaches a terminal state.

        Args:
            job_id: Identifier returned by the workflow submission.

        Returns:
            The current job object returned by Comfy Cloud.

        Raises:
            ComfyCloudError: If the identifier or cancellation request is invalid.
        """
        if not job_id:
            raise ComfyCloudError("Cannot cancel a job without an identifier.")
        quoted_id = urllib.parse.quote(job_id, safe="")
        return self._request_json(
            f"/api/v2/jobs/{quoted_id}/cancel",
            method="POST",
            authentication="bearer",
        )

    def generate(
        self,
        workflow: dict[str, Any],
        total_timeout: float = 900.0,
        poll_interval: float = 2.0,
        progress: Callable[[str], None] | None = None,
        cancel_requested: Callable[[], bool] | None = None,
        input_image_png: bytes | None = None,
        mask_image_png: bytes | None = None,
    ) -> bytes:
        """Return only PNG bytes for compatibility with the original public API."""
        return self.generate_result(
            workflow,
            total_timeout=total_timeout,
            poll_interval=poll_interval,
            progress=progress,
            cancel_requested=cancel_requested,
            input_image_png=input_image_png,
            mask_image_png=mask_image_png,
        ).image_png

    def generate_result(
        self,
        workflow: dict[str, Any],
        total_timeout: float = 900.0,
        poll_interval: float = 2.0,
        progress: Callable[[str], None] | None = None,
        cancel_requested: Callable[[], bool] | None = None,
        input_image_png: bytes | None = None,
        mask_image_png: bytes | None = None,
    ) -> GenerationResult:
        """Submit once and return the downloaded PNG with linked provenance.

        Submission, uploads, and cancellation are never automatically retried. When
        requested, cancellation is sent once for the submitted job, then polling
        continues until Cloud confirms a terminal state. Any request failure ends
        this attempt. The workflow digest covers the exact submitted graph, including
        uploaded input filenames; source/mask digests cover only their PNG bytes.
        """
        load_images = [
            node
            for node in workflow.values()
            if isinstance(node, dict) and node.get("class_type") == "LoadImage"
        ]
        load_masks = [
            node
            for node in workflow.values()
            if isinstance(node, dict) and node.get("class_type") == "LoadImageMask"
        ]
        if mask_image_png is not None and input_image_png is None:
            raise ComfyCloudError("A selection mask requires an active-layer image.")
        if input_image_png is not None and (
            len(load_images) != 1 or not isinstance(load_images[0].get("inputs"), dict)
        ):
            raise ComfyCloudError("The image workflow has no valid LoadImage node.")
        if load_masks and mask_image_png is None:
            raise ComfyCloudError("The inpainting workflow requires a selection mask.")
        if mask_image_png is not None and (
            len(load_masks) != 1 or not isinstance(load_masks[0].get("inputs"), dict)
        ):
            raise ComfyCloudError("The inpainting workflow has no valid LoadImageMask.")

        uploads = []
        if input_image_png is not None:
            uploads.append((input_image_png, "active layer", load_images[0]))
        if mask_image_png is not None:
            uploads.append((mask_image_png, "selection mask", load_masks[0]))
        for png_bytes, label, node in uploads:
            if cancel_requested is not None and cancel_requested():
                raise ComfyCloudError("Generation cancelled before image upload.")
            if progress is not None:
                progress(f"Uploading the {label} to Comfy Cloud…")
            node["inputs"]["image"] = self.upload_image(png_bytes)
        if uploads and cancel_requested is not None and cancel_requested():
            if progress is not None:
                progress("Cancellation will be sent after submission…")
        if progress is not None:
            progress("Submitting generation to Comfy Cloud…")
        workflow_sha256 = hashlib.sha256(
            json.dumps(
                workflow, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        response = self._request_json(
            "/api/prompt", {"prompt": workflow}, method="POST"
        )
        job_id = response.get("prompt_id")
        if not isinstance(job_id, str) or not job_id:
            raise ComfyCloudError("Comfy Cloud did not return a job identifier.")
        if response.get("node_errors"):
            raise ComfyCloudError("Comfy Cloud rejected one or more workflow nodes.")

        deadline = time.monotonic() + total_timeout
        quoted_id = urllib.parse.quote(job_id, safe="")
        cancellation_sent = False
        while time.monotonic() < deadline:
            if (
                cancel_requested is not None
                and cancel_requested()
                and not cancellation_sent
            ):
                if progress is not None:
                    progress("Sending cancellation request to Comfy Cloud…")
                try:
                    self.cancel_job(job_id)
                except ComfyCloudError as error:
                    raise ComfyCloudError(
                        f"Cancellation request failed: {error} The Cloud job may "
                        "still be running; check Comfy Cloud before generating again."
                    ) from None
                cancellation_sent = True
                if progress is not None:
                    progress("Cancellation sent; waiting for Cloud confirmation…")

            job = self._request_json(f"/api/jobs/{quoted_id}")
            status = job.get("status")
            if status == "completed":
                if progress is not None:
                    progress("Downloading generated PNG…")
                filename = first_output_filename(job)
                image_png = self._download_png(filename)
                return GenerationResult(
                    image_png=image_png,
                    job_id=job_id,
                    output_filename=filename,
                    workflow_sha256=workflow_sha256,
                    source_png_sha256=(
                        hashlib.sha256(input_image_png).hexdigest()
                        if input_image_png is not None
                        else None
                    ),
                    mask_png_sha256=(
                        hashlib.sha256(mask_image_png).hexdigest()
                        if mask_image_png is not None
                        else None
                    ),
                )
            if status in {"failed", "cancelled", "canceled"}:
                detail = job.get("execution_error")
                message = detail.get("message") if isinstance(detail, dict) else None
                suffix = f": {message}" if isinstance(message, str) and message else ""
                if status in {"cancelled", "canceled"}:
                    raise ComfyCloudError("Comfy Cloud confirmed job cancellation.")
                raise ComfyCloudError(f"Comfy Cloud generation failed{suffix}")
            if status not in {"pending", "in_progress"}:
                raise ComfyCloudError("Comfy Cloud returned an unknown job status.")
            if progress is not None and not cancellation_sent:
                progress(
                    "Cloud is generating the image…"
                    if status == "in_progress"
                    else "Waiting in the Cloud queue…"
                )
            time.sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))

        raise ComfyCloudError(
            "Generation timed out. The cloud job may still be running; "
            "check Comfy Cloud before trying again."
        )

    def _request_json(
        self,
        path: str,
        payload: dict[str, Any] | None = None,
        method: str = "GET",
        authentication: str = "api_key",
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> dict[str, Any]:
        """Perform one bounded, authenticated JSON or multipart Cloud request."""
        if payload is not None and body is not None:
            raise ValueError("A request cannot combine JSON and multipart bodies.")
        data = body
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif body is not None:
            if not content_type:
                raise ValueError("A multipart request requires its content type.")
            headers["Content-Type"] = content_type
        request = urllib.request.Request(
            CLOUD_ORIGIN + path, data=data, headers=headers, method=method
        )
        if authentication == "api_key":
            request.add_header("X-API-Key", self._api_key)
        elif authentication == "bearer":
            request.add_header("Authorization", f"Bearer {self._api_key}")
        else:
            raise ValueError("Unsupported Cloud authentication scheme.")
        try:
            with self._opener.open(request, timeout=self._request_timeout) as response:
                raw = self._read_limited(response, MAX_JSON_BYTES)
        except urllib.error.HTTPError as error:
            detail = self._read_limited(error, MAX_JSON_BYTES).decode(
                "utf-8", errors="replace"
            )
            try:
                parsed = json.loads(detail)
                if isinstance(parsed, dict):
                    detail = str(parsed.get("message") or parsed.get("error") or parsed)
            except json.JSONDecodeError:
                pass
            raise ComfyCloudError(
                f"Comfy Cloud returned HTTP {error.code}: {detail[:1000]}"
            ) from None
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            reason = getattr(error, "reason", error)
            raise ComfyCloudError(f"Could not contact Comfy Cloud: {reason}") from None

        try:
            result = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ComfyCloudError("Comfy Cloud returned invalid JSON.") from None
        if not isinstance(result, dict):
            raise ComfyCloudError("Comfy Cloud returned an unexpected JSON value.")
        return result

    def _download_png(self, filename: str) -> bytes:
        """Download and validate one PNG without following insecure redirects."""
        query = urllib.parse.urlencode({"filename": filename, "type": "output"})
        request = urllib.request.Request(CLOUD_ORIGIN + "/api/view?" + query)
        request.add_header("X-API-Key", self._api_key)
        try:
            with self._opener.open(request, timeout=self._request_timeout) as response:
                image = self._read_limited(response, MAX_IMAGE_BYTES)
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            reason = getattr(error, "reason", error)
            raise ComfyCloudError(
                f"Could not download the generated image: {reason}"
            ) from None
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ComfyCloudError("The generated output was not a PNG image.")
        return image

    @staticmethod
    def _read_limited(response: Any, limit: int) -> bytes:
        """Read at most limit bytes and reject oversized responses."""
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ComfyCloudError("Comfy Cloud returned an oversized response.")
        return data
