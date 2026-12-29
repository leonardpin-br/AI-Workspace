"""Minimal, standard-library client for the Comfy Cloud API."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import secrets
import sys
from typing import Any, Callable

try:
    import comfy_cloud_shared as _shared
except ModuleNotFoundError as error:
    if error.name != "comfy_cloud_shared":
        raise
    _shared_path = (
        Path(__file__).resolve().parents[2]
        / "Common"
        / "comfy-cloud-client"
        / "comfy_cloud_client.py"
    )
    _spec = importlib.util.spec_from_file_location("comfy_cloud_shared", _shared_path)
    if _spec is None or _spec.loader is None:
        raise ImportError("Cannot load the canonical shared Comfy Cloud client.") from error
    _shared = importlib.util.module_from_spec(_spec)
    # Register the fallback before the facade imports its package-local name.
    sys.modules["comfy_cloud_shared"] = _shared
    _spec.loader.exec_module(_shared)

from comfy_execution_client import ComfyExecutionClient, ComfyExecutionError

CLOUD_ORIGIN = "https://cloud.comfy.org"
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_IMAGE_BYTES = 50 * 1024 * 1024


class ComfyCloudError(RuntimeError):
    """Report a safe, actionable Comfy Cloud failure."""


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


def _first_output_descriptor(
    job: dict[str, Any], backend: str = "cloud"
) -> tuple[str, str, str]:
    """Return the first image's complete backend download descriptor."""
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
                        subfolder = image.get("subfolder", "")
                        output_type = image.get("type", "output")
                        if isinstance(subfolder, str) and isinstance(output_type, str):
                            return filename, subfolder, output_type
    source = "Local ComfyUI" if backend == "local" else "Comfy Cloud"
    raise ComfyCloudError(f"{source} completed the job without an image output.")


def first_output_filename(job: dict[str, Any]) -> str:
    """Extract the first generated image filename from a completed job."""
    return _first_output_descriptor(job)[0]


class ComfyCloudClient:
    """Submit workflows and retrieve PNG results over authenticated HTTPS."""

    def __init__(self, api_key: str, request_timeout: float = 30.0) -> None:
        """Initialize a client without retaining the key in error messages."""
        if not isinstance(api_key, str) or not api_key.strip():
            raise ComfyCloudError(
                "COMFY_CLOUD_API_KEY is not set. Configure it and restart GIMP."
            )
        try:
            self._shared = _shared.ComfyCloudClient(api_key.strip(), request_timeout)
        except (ValueError, TypeError) as error:
            raise ComfyCloudError(str(error)) from error
        # Retain private compatibility attributes used by older offline tests and
        # integrations, but make the canonical shared client own all requests.
        self._api_key = api_key.strip()
        self._request_timeout = request_timeout
        self._opener = self._shared._opener

    @property
    def _opener(self) -> Any:
        """Expose the shared opener for legacy offline test compatibility."""
        return self._shared._opener

    @_opener.setter
    def _opener(self, opener: Any) -> None:
        self._shared._opener = opener

    def list_saved_workflows(self) -> tuple[list[dict[str, Any]], bool]:
        """Read up to 500 saved workflow records without submitting jobs."""
        return self._call_shared("list_saved_workflows")

    def get_saved_workflow(self, workflow_id: str) -> Any:
        """Retrieve one saved workflow's latest content using its UUID."""
        return self._call_shared("get_saved_workflow", workflow_id)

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
        """Upload one source or mask PNG through the canonical shared client."""
        if not isinstance(png_bytes, bytes) or not png_bytes.startswith(
            b"\x89PNG\r\n\x1a\n"
        ):
            raise ComfyCloudError("The input image could not be encoded as PNG.")
        if len(png_bytes) > MAX_IMAGE_BYTES:
            raise ComfyCloudError("The input PNG exceeds Cloud's 50 MB limit.")
        return self._call_shared(
            "upload_bytes", png_bytes, "gimp-input.png", "image/png"
        )

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        """Request cancellation once; the response is not proof of stopping."""
        if not job_id:
            raise ComfyCloudError("Cannot cancel a job without an identifier.")
        return self._call_shared("cancel_job", job_id)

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
        try:
            job_id = self._shared.submit(workflow)
        except _shared.ComfyCloudError as error:
            raise ComfyCloudError(str(error)) from error

        cancellation_pending = False
        cancellation_sent = False

        def report_job(job: dict[str, Any]) -> None:
            """Translate shared job mappings into established GTK progress text."""
            if progress is None or cancellation_sent:
                return
            status = job.get("status")
            if isinstance(status, dict):
                status = status.get("status") or status.get("status_str")
            if status == "in_progress":
                progress("Cloud is generating the image…")
            elif status == "pending":
                progress("Waiting in the Cloud queue…")

        def request_cancellation() -> bool:
            nonlocal cancellation_pending
            if cancel_requested is None or not cancel_requested():
                return False
            if not cancellation_sent:
                cancellation_pending = True
                if progress is not None:
                    progress("Sending cancellation request to Comfy Cloud…")
            return True

        def cancellation_confirmed() -> None:
            nonlocal cancellation_pending, cancellation_sent
            cancellation_pending = False
            cancellation_sent = True
            if progress is not None:
                progress("Cancellation sent; waiting for Cloud confirmation…")

        try:
            job = self._shared.wait_for_job(
                job_id,
                total_timeout=total_timeout,
                poll_interval=poll_interval,
                progress=report_job if progress is not None else None,
                cancel_requested=request_cancellation,
                cancel_sent=cancellation_confirmed,
            )
        except _shared.ComfyCloudError as error:
            if cancellation_pending and not cancellation_sent:
                raise ComfyCloudError(
                    f"Cancellation request failed: {error} The Cloud job may "
                    "still be running; check Comfy Cloud before generating again."
                ) from None
            message = str(error)
            if "was cancelled" in message:
                raise ComfyCloudError("Comfy Cloud confirmed job cancellation.") from None
            raise ComfyCloudError(message) from None

        if progress is not None:
            progress("Downloading generated PNG…")
        filename, subfolder, output_type = _first_output_descriptor(job)
        image_png = self._download_png(filename, subfolder, output_type)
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

    def _call_shared(self, method: str, *args: Any) -> Any:
        """Invoke shared behavior while preserving GIMP's public exception type."""
        try:
            return getattr(self._shared, method)(*args)
        except _shared.ComfyCloudError as error:
            raise ComfyCloudError(str(error)) from error

    def _request_json(
        self,
        path: str,
        payload: dict[str, Any] | None = None,
        method: str = "GET",
        authentication: str = "api_key",
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> dict[str, Any]:
        """Delegate the legacy private request signature to the shared client."""
        if payload is not None and body is not None:
            raise ValueError("A request cannot combine JSON and multipart bodies.")
        if authentication not in {"api_key", "bearer"}:
            raise ValueError("Unsupported Cloud authentication scheme.")
        data = json.dumps(payload).encode("utf-8") if payload is not None else body
        if payload is not None:
            content_type = "application/json"
        return self._call_shared(
            "_request_json",
            path,
            method,
            data,
            content_type,
            authentication == "bearer",
        )

    def _download_png(
        self, filename: str, subfolder: str = "", output_type: str = "output"
    ) -> bytes:
        """Download one bounded result and enforce GIMP's PNG-only contract."""
        image = self._call_shared(
            "download_output_bytes", filename, subfolder, output_type, MAX_IMAGE_BYTES
        )
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ComfyCloudError("The generated output was not a PNG image.")
        return image


class ComfyExecutionAdapter:
    """Expose the established GIMP generation contract on either backend.

    Cloud delegates to :class:`ComfyCloudClient`, preserving its Refresh,
    cancellation, progress, and error behavior. Local uses only the shared execution
    facade and never exposes ComfyUI's server-wide interrupt operation.

    Args:
        backend: Exactly ``cloud`` or ``local``.
        api_key: Cloud credential; unused and not required for local execution.
        local_base_url: Explicit loopback ComfyUI URL.
        request_timeout: Timeout for each backend HTTP request.
    """

    def __init__(
        self,
        backend: str,
        api_key: str = "",
        local_base_url: str = "http://127.0.0.1:8188",
        request_timeout: float = 30.0,
    ) -> None:
        if backend not in {"cloud", "local"}:
            raise ValueError("backend must be exactly 'cloud' or 'local'.")
        self.backend = backend
        self.supports_uploads = True
        self.supports_cancellation = backend == "cloud"
        if backend == "cloud":
            self._cloud = ComfyCloudClient(api_key, request_timeout)
            self._execution = None
        else:
            try:
                self._execution = ComfyExecutionClient(
                    backend="local",
                    local_base_url=local_base_url,
                    request_timeout=request_timeout,
                )
            except (ComfyExecutionError, ValueError) as error:
                raise ComfyCloudError(str(error)) from None

    def load_saved_workflows(self) -> tuple[tuple[Any, ...], int, bool]:
        """Load the saved Cloud catalog; local has no remote saved library."""
        if self.backend != "cloud":
            raise ComfyCloudError("Local ComfyUI does not support Cloud Refresh.")
        return self._cloud.load_saved_workflows()

    def upload_image(self, png_bytes: bytes) -> str:
        """Upload one validated PNG to the selected local server."""
        if self.backend == "cloud":
            return self._cloud.upload_image(png_bytes)
        if not isinstance(png_bytes, bytes) or not png_bytes.startswith(
            b"\x89PNG\r\n\x1a\n"
        ):
            raise ComfyCloudError("The input image could not be encoded as PNG.")
        if len(png_bytes) > MAX_IMAGE_BYTES:
            raise ComfyCloudError("The input PNG exceeds the 50 MB limit.")
        return self._call_local(
            "upload_bytes", png_bytes, "gimp-input.png", "image/png"
        )

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        """Cancel Cloud jobs only; local cancellation never calls ``/interrupt``."""
        if self.backend == "cloud":
            return self._cloud.cancel_job(job_id)
        raise ComfyCloudError(
            "Local ComfyUI job cancellation is unsupported; no interrupt was sent."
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
        """Return generated PNG bytes for compatibility with the Cloud adapter."""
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
        """Generate one PNG while preserving provenance and source/mask ordering."""
        if self.backend == "cloud":
            return self._cloud.generate_result(
                workflow,
                total_timeout=total_timeout,
                poll_interval=poll_interval,
                progress=progress,
                cancel_requested=cancel_requested,
                input_image_png=input_image_png,
                mask_image_png=mask_image_png,
            )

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
                raise ComfyCloudError(
                    "Local ComfyUI cancellation is unsupported; nothing was submitted."
                )
            if progress is not None:
                progress(f"Uploading the {label} to local ComfyUI…")
            node["inputs"]["image"] = self.upload_image(png_bytes)
        if cancel_requested is not None and cancel_requested():
            raise ComfyCloudError(
                "Local ComfyUI cancellation is unsupported; nothing was submitted."
            )
        if progress is not None:
            progress("Submitting generation to local ComfyUI…")
        workflow_sha256 = hashlib.sha256(
            json.dumps(
                workflow, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        job_id = self._call_local("submit", workflow)

        def report_job(job: dict[str, Any]) -> None:
            if progress is not None:
                progress("Local ComfyUI is generating the image…")

        job = self._call_local(
            "wait_for_job",
            job_id,
            total_timeout=total_timeout,
            poll_interval=poll_interval,
            progress=report_job if progress is not None else None,
        )
        if progress is not None:
            progress("Downloading generated PNG…")
        filename, subfolder, output_type = _first_output_descriptor(job, "local")
        image_png = self._download_local_png(filename, subfolder, output_type)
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

    def _download_local_png(
        self, filename: str, subfolder: str = "", output_type: str = "output"
    ) -> bytes:
        """Download bounded local output and enforce GIMP's PNG-only contract."""
        image = self._call_local(
            "download_output_bytes",
            filename,
            subfolder,
            output_type,
            MAX_IMAGE_BYTES,
        )
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ComfyCloudError("The generated output was not a PNG image.")
        return image

    def _call_local(self, method: str, *args: Any, **kwargs: Any) -> Any:
        """Translate facade failures to GIMP's established public exception type."""
        try:
            return getattr(self._execution, method)(*args, **kwargs)
        except ComfyExecutionError as error:
            raise ComfyCloudError(str(error)) from None
