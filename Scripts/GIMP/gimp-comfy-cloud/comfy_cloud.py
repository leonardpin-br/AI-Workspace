"""Minimal, standard-library client for the Comfy Cloud API."""

from __future__ import annotations

import copy
import json
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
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
        return redirected


def prepare_workflow(workflow: dict[str, Any], prompt: str) -> dict[str, Any]:
    """Copy a workflow and apply the prompt, a random seed, and file output.

    Args:
        workflow: ComfyUI workflow in API JSON format.
        prompt: Non-empty positive prompt supplied by the user.

    Returns:
        An independent workflow ready for submission.

    Raises:
        ComfyCloudError: If the prompt or required workflow nodes are invalid.
    """
    prompt = prompt.strip()
    if not prompt:
        raise ComfyCloudError("Enter a prompt before generating.")
    if len(prompt) > 20_000:
        raise ComfyCloudError("The prompt is too long (maximum 20,000 characters).")

    prepared = copy.deepcopy(workflow)
    samplers = [
        node for node in prepared.values()
        if isinstance(node, dict) and node.get("class_type") == "KSampler"
    ]
    if len(samplers) != 1:
        raise ComfyCloudError("The workflow must contain exactly one KSampler node.")

    sampler = samplers[0]
    positive = sampler.get("inputs", {}).get("positive")
    if not isinstance(positive, list) or len(positive) != 2:
        raise ComfyCloudError("The KSampler positive input is invalid.")
    prompt_node = prepared.get(str(positive[0]))
    if not isinstance(prompt_node, dict) or prompt_node.get("class_type") != "CLIPTextEncode":
        raise ComfyCloudError("The KSampler positive input must reference CLIPTextEncode.")
    prompt_node.setdefault("inputs", {})["text"] = prompt

    sampler_inputs = sampler.setdefault("inputs", {})
    if "seed" in sampler_inputs:
        sampler_inputs["seed"] = secrets.randbelow(2**53)

    output_nodes = [
        node for node in prepared.values()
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

    def generate(
        self,
        workflow: dict[str, Any],
        total_timeout: float = 900.0,
        poll_interval: float = 2.0,
        progress: Callable[[str], None] | None = None,
    ) -> bytes:
        """Submit one workflow, poll its job, and download one PNG image.

        Submission is never automatically retried, preventing accidental duplicate
        jobs. Any polling or download failure ends this generation attempt.
        """
        if progress is not None:
            progress("Submitting generation to Comfy Cloud…")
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
        while time.monotonic() < deadline:
            job = self._request_json(f"/api/jobs/{quoted_id}")
            status = job.get("status")
            if status == "completed":
                if progress is not None:
                    progress("Downloading generated image…")
                filename = first_output_filename(job)
                return self._download_png(filename)
            if status in {"failed", "cancelled"}:
                detail = job.get("execution_error")
                message = detail.get("message") if isinstance(detail, dict) else None
                suffix = f": {message}" if isinstance(message, str) and message else ""
                raise ComfyCloudError(f"Comfy Cloud generation {status}{suffix}")
            if status not in {"pending", "in_progress"}:
                raise ComfyCloudError("Comfy Cloud returned an unknown job status.")
            if progress is not None:
                progress("Generating…" if status == "in_progress" else "Waiting in queue…")
            time.sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))

        raise ComfyCloudError(
            "Generation timed out. The cloud job may still be running; "
            "check Comfy Cloud before trying again."
        )

    def _request_json(
        self, path: str, payload: dict[str, Any] | None = None, method: str = "GET"
    ) -> dict[str, Any]:
        """Perform one bounded JSON request against the fixed Cloud origin."""
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            CLOUD_ORIGIN + path, data=data, headers=headers, method=method
        )
        request.add_header("X-API-Key", self._api_key)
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
                    detail = str(
                        parsed.get("message") or parsed.get("error") or parsed
                    )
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
            raise ComfyCloudError(f"Could not download the generated image: {reason}") from None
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
