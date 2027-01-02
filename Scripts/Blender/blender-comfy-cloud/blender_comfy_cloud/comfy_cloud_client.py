"""Synchronous, standard-library client for the Comfy Cloud API.

The client intentionally has no third-party dependencies so it can be embedded in
Python environments supplied by desktop applications such as GIMP and Blender.
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path, PurePosixPath
import re
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request
import uuid


_API_ROOT = "https://cloud.comfy.org"
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_MAX_OUTPUT_BYTES = 100 * 1024 * 1024
_READ_CHUNK_BYTES = 64 * 1024
_ALLOWED_UPLOAD_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}
_EXTENSION_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

ProgressCallback = Callable[[Mapping[str, Any]], None]
CancelCallback = Callable[[], bool]


class ComfyCloudError(Exception):
    """An actionable Comfy Cloud API, validation, or local I/O failure."""


class _CredentialStrippingRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Allow HTTPS redirects without forwarding API credentials."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> Optional[urllib.request.Request]:
        if urllib.parse.urlsplit(newurl).scheme.lower() != "https":
            raise ComfyCloudError("Refused a non-HTTPS API redirect.")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            sensitive = {"x-api-key", "authorization", "cookie"}
            for header in list(redirected.headers):
                if header.lower() in sensitive:
                    redirected.headers.pop(header, None)
            for header in list(redirected.unredirected_hdrs):
                if header.lower() in sensitive:
                    redirected.unredirected_hdrs.pop(header, None)
        return redirected


class ComfyCloudClient:
    """Upload images, execute workflows, and download their outputs.

    Args:
        api_key: Non-empty Comfy Cloud API key. It is never included in errors.
        request_timeout: Timeout in seconds for each individual HTTP request.

    Raises:
        ValueError: If the API key is empty or the timeout is not positive.
    """

    def __init__(self, api_key: str, request_timeout: float = 30.0) -> None:
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("api_key must be a non-empty string.")
        if request_timeout <= 0:
            raise ValueError("request_timeout must be greater than zero.")
        self._api_key = api_key
        self._request_timeout = float(request_timeout)
        self._opener = urllib.request.build_opener(
            _CredentialStrippingRedirectHandler()
        )

    def list_saved_workflows(self) -> Tuple[List[Dict[str, Any]], bool]:
        """List up to 500 saved workflows without executing or modifying them.

        Returns:
            A tuple containing valid record mappings and whether Cloud reports
            that additional records remain beyond the bounded retrieval.

        Raises:
            ComfyCloudError: If a response or its pagination is malformed.
        """
        records: List[Dict[str, Any]] = []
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
            response = self._request_json("/api/workflows?" + query)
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

    def get_saved_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Retrieve one saved editor workflow by UUID without executing it.

        Args:
            workflow_id: Canonical saved-workflow UUID.

        Returns:
            The saved editor/save JSON object.

        Raises:
            ComfyCloudError: If the UUID or returned content is invalid.
        """
        try:
            canonical_id = str(uuid.UUID(workflow_id))
        except (ValueError, AttributeError):
            raise ComfyCloudError("Cloud returned an invalid workflow identifier.") from None
        response = self._request_json(
            "/api/workflows/{}/content".format(
                urllib.parse.quote(canonical_id, safe="")
            )
        )
        workflow = response.get("workflow_json")
        if not isinstance(workflow, dict) or not isinstance(workflow.get("nodes"), list):
            raise ComfyCloudError("Cloud returned incomplete saved-workflow content.")
        return workflow

    def upload_file(self, path: os.PathLike[str], content_type: Optional[str] = None) -> str:
        """Upload a PNG, JPEG, or WEBP image using a unique safe remote name.

        Args:
            path: Local image file to upload.
            content_type: Optional explicit MIME type. Otherwise it is inferred
                from the file extension.

        Returns:
            The server-assigned image filename for use in a workflow input.

        Raises:
            ComfyCloudError: If validation, reading, upload, or response parsing
                fails.
        """
        source = Path(path)
        suffix = source.suffix.lower()
        inferred_type = _EXTENSION_TYPES.get(suffix)
        if content_type is None:
            content_type = inferred_type
        if content_type not in _ALLOWED_UPLOAD_TYPES:
            raise ComfyCloudError(
                "Only PNG, JPEG, and WEBP uploads are supported; choose a "
                "supported file or content_type."
            )
        if inferred_type is not None and inferred_type != content_type:
            raise ComfyCloudError("The image extension and content_type disagree.")

        try:
            file_size = source.stat().st_size
            with source.open("rb") as stream:
                image_data = stream.read(_MAX_OUTPUT_BYTES + 1)
        except OSError as exc:
            raise ComfyCloudError(
                "Could not read upload file '{}': {}".format(source, exc.strerror or "I/O error")
            ) from exc
        if file_size > _MAX_OUTPUT_BYTES or len(image_data) > _MAX_OUTPUT_BYTES:
            raise ComfyCloudError("Upload files must not exceed 100 MB.")

        return self.upload_bytes(image_data, source.name, content_type)

    def upload_bytes(
        self,
        image_data: bytes,
        filename: str = "image.png",
        content_type: Optional[str] = None,
    ) -> str:
        """Upload one in-memory PNG, JPEG, or WEBP image exactly once.

        Args:
            image_data: Complete image bytes, limited to 100 MiB.
            filename: Logical filename used to derive a safe unique remote name.
            content_type: Optional MIME type; otherwise inferred from filename.

        Returns:
            The nonempty server-assigned image name.

        Raises:
            ComfyCloudError: If input validation, upload, or response parsing fails.
        """
        if not isinstance(image_data, bytes):
            raise ComfyCloudError("In-memory image upload requires bytes.")
        if len(image_data) > _MAX_OUTPUT_BYTES:
            raise ComfyCloudError("Upload files must not exceed 100 MB.")
        suffix = Path(filename).suffix.lower()
        inferred_type = _EXTENSION_TYPES.get(suffix)
        if content_type is None:
            content_type = inferred_type
        if content_type not in _ALLOWED_UPLOAD_TYPES:
            raise ComfyCloudError(
                "Only PNG, JPEG, and WEBP uploads are supported; choose a "
                "supported filename or content_type."
            )
        if inferred_type is not None and inferred_type != content_type:
            raise ComfyCloudError("The image extension and content_type disagree.")

        remote_name = self._unique_remote_name(filename, suffix)
        boundary = "----ComfyCloudClient{}".format(uuid.uuid4().hex)
        multipart = self._multipart_body(
            boundary, remote_name, content_type, image_data
        )
        response = self._request_json(
            "/api/upload/image",
            method="POST",
            body=multipart,
            content_type="multipart/form-data; boundary={}".format(boundary),
        )
        name = response.get("name") or response.get("filename")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 1024:
            raise ComfyCloudError(
                "Upload succeeded but the response did not contain an image name."
            )
        return name.strip()

    def submit(self, workflow: Mapping[str, Any]) -> str:
        """Submit one workflow without automatic retries.

        Args:
            workflow: ComfyUI workflow in API format.

        Returns:
            The prompt ID used to track the job.

        Raises:
            ComfyCloudError: If submission fails or the response is invalid.
        """
        if not isinstance(workflow, Mapping):
            raise ComfyCloudError("workflow must be a mapping in ComfyUI API format.")
        try:
            # Partner nodes require the Comfy credential in the request body as
            # well as the X-API-Key header. Keep it outside the reusable graph.
            body = json.dumps(
                {
                    "prompt": workflow,
                    "extra_data": {"api_key_comfy_org": self._api_key},
                }
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ComfyCloudError("workflow must contain JSON-serializable values.") from exc
        response = self._request_json(
            "/api/prompt", method="POST", body=body, content_type="application/json"
        )
        prompt_id = response.get("prompt_id")
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            raise ComfyCloudError(
                "Submission response did not contain a valid prompt_id; the job "
                "may or may not have been accepted. Check Comfy Cloud before retrying."
            )
        if response.get("node_errors"):
            raise ComfyCloudError(
                "Comfy Cloud rejected workflow nodes for job '{}'; inspect that "
                "owned job before retrying.".format(prompt_id)
            )
        return prompt_id

    def cancel_job(self, prompt_id: str) -> Dict[str, Any]:
        """Request job cancellation once and return Cloud's current response.

        A successful request does not prove that execution stopped; continue
        polling the owned prompt ID until Cloud reports a terminal state.
        """
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            raise ValueError("prompt_id must be a non-empty string.")
        return self._request_json(
            "/api/v2/jobs/{}/cancel".format(
                urllib.parse.quote(prompt_id, safe="")
            ),
            method="POST",
            bearer=True,
        )

    def wait_for_job(
        self,
        prompt_id: str,
        total_timeout: float = 900.0,
        poll_interval: float = 2.0,
        progress: Optional[ProgressCallback] = None,
        cancel_requested: Optional[CancelCallback] = None,
        cancel_sent: Optional[Callable[[], None]] = None,
    ) -> Dict[str, Any]:
        """Poll a job until it completes, fails, is cancelled, or times out.

        Args:
            prompt_id: Prompt ID returned by :meth:`submit`.
            total_timeout: Maximum total polling time in seconds.
            poll_interval: Delay between status requests in seconds.
            progress: Optional callback invoked with each decoded job mapping.
            cancel_requested: Optional callback. When it first returns ``True``,
                cancellation is requested once using Bearer authentication.
            cancel_sent: Optional callback invoked after Cloud accepts the
                cancellation request without an HTTP error.

        Returns:
            The completed job mapping, including its output metadata.

        Raises:
            ComfyCloudError: On failure, cancellation, timeout, or invalid data.
            ValueError: If timing arguments or callbacks are invalid.
        """
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            raise ValueError("prompt_id must be a non-empty string.")
        if total_timeout < 0 or poll_interval <= 0:
            raise ValueError("total_timeout must be nonnegative and poll_interval positive.")
        if progress is not None and not callable(progress):
            raise ValueError("progress must be callable or None.")
        if cancel_requested is not None and not callable(cancel_requested):
            raise ValueError("cancel_requested must be callable or None.")
        if cancel_sent is not None and not callable(cancel_sent):
            raise ValueError("cancel_sent must be callable or None.")

        deadline = time.monotonic() + total_timeout
        cancellation_sent = False
        while True:
            job = self._request_json(
                "/api/jobs/{}".format(urllib.parse.quote(prompt_id, safe=""))
            )
            if progress is not None:
                progress(job)
            status = self._job_status(job)
            if status == "completed":
                return dict(job)
            if status == "failed":
                raise ComfyCloudError(self._job_failure_message(job, prompt_id))
            if status in ("cancelled", "canceled"):
                raise ComfyCloudError("Comfy Cloud job {} was cancelled.".format(prompt_id))
            if status not in ("pending", "in_progress"):
                raise ComfyCloudError(
                    "Comfy Cloud returned unrecognized job status '{}'. ".format(status)
                    + "Inspect the job in Comfy Cloud before retrying."
                )

            if cancel_requested is not None and cancel_requested() and not cancellation_sent:
                self.cancel_job(prompt_id)
                cancellation_sent = True
                if cancel_sent is not None:
                    cancel_sent()

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ComfyCloudError(
                    "Timed out waiting for Comfy Cloud job {} after {:.1f} seconds; "
                    "the job may still be running.".format(prompt_id, total_timeout)
                )
            time.sleep(min(poll_interval, remaining))

    def download_outputs(
        self, job: Mapping[str, Any], destination: os.PathLike[str]
    ) -> List[Path]:
        """Download all unique image/file descriptors found in a job.

        Output schemas differ between workflows, so dictionaries containing a
        ``filename`` and optional ``subfolder``/``type`` are discovered
        recursively. Existing local files are never overwritten.

        Args:
            job: Job mapping returned by :meth:`wait_for_job`.
            destination: Directory in which output files are created.

        Returns:
            Paths to downloaded files, in output-discovery order.

        Raises:
            ComfyCloudError: If metadata is unsafe, no outputs exist, a download
                exceeds 100 MB, or a network/local I/O operation fails.
        """
        output_dir = Path(destination)
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ComfyCloudError(
                "Could not create output directory '{}': {}".format(
                    output_dir, exc.strerror or "I/O error"
                )
            ) from exc

        descriptors = self._find_output_descriptors(job)
        if not descriptors:
            raise ComfyCloudError("The completed job did not contain any downloadable outputs.")

        downloaded: List[Path] = []
        for filename, subfolder, output_type in descriptors:
            local_path = self._available_output_path(output_dir, filename)
            self._download_one(filename, subfolder, output_type, local_path)
            downloaded.append(local_path)
        return downloaded

    def run(
        self,
        workflow: Mapping[str, Any],
        destination: os.PathLike[str],
        uploads: Optional[Mapping[Tuple[str, str], os.PathLike[str]]] = None,
        total_timeout: float = 900.0,
        poll_interval: float = 2.0,
        progress: Optional[ProgressCallback] = None,
        cancel_requested: Optional[CancelCallback] = None,
    ) -> List[Path]:
        """Upload inputs, submit one workflow copy, wait, and download outputs.

        Args:
            workflow: ComfyUI workflow in API format. The caller's object is not
                modified.
            destination: Output directory.
            uploads: Mapping of ``(node_id, input_name)`` to local image paths.
            total_timeout: Maximum total polling time in seconds.
            poll_interval: Delay between status requests in seconds.
            progress: Optional job-status callback.
            cancel_requested: Optional cancellation callback.

        Returns:
            Paths to downloaded output files.

        Raises:
            ComfyCloudError: If any stage fails or an upload target is invalid.
        """
        working_copy = copy.deepcopy(workflow)
        for (node_id, input_name), path in (uploads or {}).items():
            if not isinstance(input_name, str) or not input_name:
                raise ComfyCloudError("Upload input names must be non-empty strings.")
            lookup_id = node_id if node_id in working_copy else str(node_id)
            node = working_copy.get(lookup_id)
            if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
                raise ComfyCloudError(
                    "Upload target node '{}' does not have an inputs mapping.".format(node_id)
                )
            node["inputs"][input_name] = self.upload_file(path)

        prompt_id = self.submit(working_copy)
        job = self.wait_for_job(
            prompt_id,
            total_timeout=total_timeout,
            poll_interval=poll_interval,
            progress=progress,
            cancel_requested=cancel_requested,
        )
        return self.download_outputs(job, destination)

    def _request_json(
        self,
        path: str,
        method: str = "GET",
        body: Optional[bytes] = None,
        content_type: Optional[str] = None,
        bearer: bool = False,
    ) -> Dict[str, Any]:
        data = self._request_bytes(
            path,
            method=method,
            body=body,
            content_type=content_type,
            bearer=bearer,
            max_bytes=_MAX_RESPONSE_BYTES,
        )
        try:
            decoded = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ComfyCloudError(
                "Comfy Cloud returned an invalid JSON response for {}.".format(path)
            ) from exc
        if not isinstance(decoded, dict):
            raise ComfyCloudError(
                "Comfy Cloud returned an unexpected JSON response for {}; expected "
                "an object.".format(path)
            )
        return decoded

    def _request_bytes(
        self,
        path: str,
        method: str = "GET",
        body: Optional[bytes] = None,
        content_type: Optional[str] = None,
        bearer: bool = False,
        max_bytes: int = _MAX_RESPONSE_BYTES,
    ) -> bytes:
        response = self._open_request(path, method, body, content_type, bearer)
        try:
            with response:
                length = response.headers.get("Content-Length")
                if length is not None:
                    try:
                        if int(length) > max_bytes:
                            raise ComfyCloudError(
                                "Comfy Cloud response exceeded the {} MB limit.".format(
                                    max_bytes // (1024 * 1024)
                                )
                            )
                    except ValueError:
                        pass
                data = response.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise ComfyCloudError(
                        "Comfy Cloud response exceeded the {} MB limit.".format(
                            max_bytes // (1024 * 1024)
                        )
                    )
                return data
        except ComfyCloudError:
            raise
        except OSError as exc:
            raise ComfyCloudError("Failed while reading the Comfy Cloud response.") from exc

    def _open_request(
        self,
        path: str,
        method: str,
        body: Optional[bytes],
        content_type: Optional[str],
        bearer: bool,
    ) -> Any:
        url = self._https_url(path)
        headers = {"Accept": "application/json"}
        if bearer:
            headers["Authorization"] = "Bearer {}".format(self._api_key)
        else:
            headers["X-API-Key"] = self._api_key
        if content_type is not None:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(
            url, data=body, headers=headers, method=method
        )
        try:
            return self._opener.open(request, timeout=self._request_timeout)
        except urllib.error.HTTPError as exc:
            detail = self._safe_http_error_detail(exc)
            raise ComfyCloudError(
                "Comfy Cloud {} request failed with HTTP {}{}.".format(
                    path, exc.code, detail
                )
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ComfyCloudError(
                "Could not reach Comfy Cloud for {}. Check the network connection "
                "and try again.".format(path)
            ) from exc

    def _safe_http_error_detail(self, error: urllib.error.HTTPError) -> str:
        try:
            raw = error.read(4097)[:4096]
            detail = raw.decode("utf-8", errors="replace").strip()
        except OSError:
            return ""
        if not detail:
            return ""
        detail = re.sub(r"\s+", " ", detail).replace(self._api_key, "[redacted]")
        return ": " + detail[:500]

    @staticmethod
    def _https_url(path: str) -> str:
        url = urllib.parse.urljoin(_API_ROOT + "/", path.lstrip("/"))
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme.lower() != "https" or parsed.hostname != "cloud.comfy.org":
            raise ComfyCloudError("Only HTTPS requests to cloud.comfy.org are allowed.")
        return url

    @staticmethod
    def _unique_remote_name(original_name: str, suffix: str) -> str:
        stem = Path(original_name).stem
        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
        safe_stem = safe_stem[:80] or "image"
        extension = suffix if suffix in _EXTENSION_TYPES else _ALLOWED_UPLOAD_TYPES[
            _EXTENSION_TYPES.get(suffix, "image/png")
        ]
        return "{}-{}{}".format(safe_stem, uuid.uuid4().hex, extension.lower())

    @staticmethod
    def _multipart_body(
        boundary: str, filename: str, content_type: str, image_data: bytes
    ) -> bytes:
        header = (
            "--{boundary}\r\n"
            'Content-Disposition: form-data; name="type"\r\n\r\n'
            "input\r\n"
            "--{boundary}\r\n"
            'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
            "Content-Type: {content_type}\r\n\r\n"
        ).format(boundary=boundary, filename=filename, content_type=content_type)
        return header.encode("utf-8") + image_data + (
            "\r\n--{}--\r\n".format(boundary).encode("ascii")
        )

    @staticmethod
    def _job_status(job: Mapping[str, Any]) -> str:
        status = job.get("status")
        if isinstance(status, Mapping):
            status = status.get("status") or status.get("status_str")
        if not isinstance(status, str) or not status.strip():
            raise ComfyCloudError("Job status response did not contain a valid status.")
        return status.strip().lower()

    @staticmethod
    def _job_failure_message(job: Mapping[str, Any], prompt_id: str) -> str:
        """Return bounded failure details without serializing the raw job.

        Only provider message fields and node identifiers are included. Top-level
        and nested ``execution_error`` payloads are supported without exposing
        inputs, tracebacks, or other potentially sensitive diagnostic members.
        """
        candidates = [job.get("error") or job.get("message")]

        def collect_execution_errors(value: Any) -> None:
            if isinstance(value, Mapping):
                if "execution_error" in value:
                    candidates.append(value["execution_error"])
                for child in value.values():
                    collect_execution_errors(child)
            elif isinstance(value, (list, tuple)):
                if len(value) >= 2 and value[0] == "execution_error":
                    candidates.append(value[1])
                for child in value:
                    collect_execution_errors(child)

        # Raw job responses may put execution_error beside status rather than
        # nested within it. Search the structure, but serialize only allowlisted
        # message and node fields below.
        collect_execution_errors(job)
        for candidate in candidates:
            message = candidate
            if isinstance(candidate, Mapping):
                message = candidate.get("message") or candidate.get("exception_message")
            if not isinstance(message, str) or not message.strip():
                continue
            detail = re.sub(r"\s+", " ", message).strip()[:500]
            if isinstance(candidate, Mapping):
                node_id = candidate.get("node_id")
                node_type = candidate.get("node_type")
                if isinstance(node_id, (str, int)) and isinstance(node_type, str):
                    detail += " (node {}, {})".format(
                        str(node_id)[:100], node_type[:100]
                    )
            return "Comfy Cloud job {} failed: {}".format(prompt_id, detail)
        return (
            "Comfy Cloud job {} failed. Inspect the job in Comfy Cloud "
            "for details before retrying.".format(prompt_id)
        )

    @classmethod
    def _find_output_descriptors(
        cls, value: Any
    ) -> List[Tuple[str, str, str]]:
        found: List[Tuple[str, str, str]] = []
        seen = set()

        def visit(item: Any) -> None:
            if isinstance(item, Mapping):
                filename = item.get("filename")
                if isinstance(filename, str) and filename:
                    subfolder = item.get("subfolder", "")
                    output_type = item.get("type", "output")
                    if not isinstance(subfolder, str) or not isinstance(output_type, str):
                        raise ComfyCloudError(
                            "Output subfolder and type must be strings when present."
                        )
                    cls._validate_remote_output(filename, subfolder, output_type)
                    key = (filename, subfolder, output_type)
                    if key not in seen:
                        seen.add(key)
                        found.append(key)
                for child in item.values():
                    visit(child)
            elif isinstance(item, (list, tuple)):
                for child in item:
                    visit(child)

        # Search the complete job: some schemas place files outside the
        # conventional outputs member. Descriptor identity removes duplicates.
        visit(value)
        return found

    @staticmethod
    def _validate_remote_output(filename: str, subfolder: str, output_type: str) -> None:
        names = (filename, subfolder)
        if any("\x00" in item or "\\" in item for item in names):
            raise ComfyCloudError("Refused unsafe path characters in output metadata.")
        if not filename or filename in (".", "..") or "/" in filename:
            raise ComfyCloudError("Refused an output filename that is not a plain basename.")
        if PurePosixPath(subfolder).is_absolute() or any(
            part in ("", ".", "..") for part in subfolder.split("/") if subfolder
        ):
            raise ComfyCloudError("Refused path traversal in output subfolder metadata.")
        if not output_type or "/" in output_type or "\\" in output_type or "\x00" in output_type:
            raise ComfyCloudError("Refused unsafe output type metadata.")

    @staticmethod
    def _available_output_path(directory: Path, filename: str) -> Path:
        suffix = Path(filename).suffix
        raw_stem = Path(filename).stem
        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", raw_stem).strip("._-")
        safe_stem = safe_stem[:100] or "output"
        safe_suffix = re.sub(r"[^A-Za-z0-9.]", "", suffix)[:20]
        candidate = directory / (safe_stem + safe_suffix)
        counter = 1
        while candidate.exists():
            candidate = directory / "{}-{}{}".format(safe_stem, counter, safe_suffix)
            counter += 1
        return candidate

    def download_output_bytes(
        self,
        filename: str,
        subfolder: str = "",
        output_type: str = "output",
        max_bytes: int = _MAX_OUTPUT_BYTES,
    ) -> bytes:
        """Download one validated output descriptor into bounded memory.

        Args:
            filename: Plain remote output basename.
            subfolder: Optional relative remote subfolder.
            output_type: Remote output classification, normally ``output``.
            max_bytes: Positive byte ceiling, no greater than 100 MiB.

        Returns:
            The exact downloaded bytes.

        Raises:
            ComfyCloudError: If metadata, response size, or transport is invalid.
        """
        self._validate_remote_output(filename, subfolder, output_type)
        if (
            isinstance(max_bytes, bool)
            or not isinstance(max_bytes, int)
            or not 0 < max_bytes <= _MAX_OUTPUT_BYTES
        ):
            raise ValueError(
                "max_bytes must be a positive integer no greater than 100 MiB."
            )
        query = urllib.parse.urlencode(
            {"filename": filename, "subfolder": subfolder, "type": output_type}
        )
        response = self._open_request("/api/view?" + query, "GET", None, None, False)
        try:
            with response:
                length = response.headers.get("Content-Length")
                if length is not None:
                    try:
                        if int(length) > max_bytes:
                            raise ComfyCloudError(
                                "Output exceeds the {} MB download limit.".format(
                                    max_bytes // (1024 * 1024)
                                )
                            )
                    except ValueError:
                        pass
                chunks = []
                size = 0
                while True:
                    chunk = response.read(_READ_CHUNK_BYTES)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > max_bytes:
                        raise ComfyCloudError(
                            "Output exceeds the {} MB download limit.".format(
                                max_bytes // (1024 * 1024)
                            )
                        )
                    chunks.append(chunk)
                return b"".join(chunks)
        except ComfyCloudError:
            raise
        except OSError as exc:
            raise ComfyCloudError("Failed while reading the Comfy Cloud response.") from exc

    def _download_one(
        self, filename: str, subfolder: str, output_type: str, destination: Path
    ) -> None:
        image_data = self.download_output_bytes(filename, subfolder, output_type)
        try:
            with destination.open("xb") as output:
                output.write(image_data)
        except FileExistsError as exc:
            raise ComfyCloudError(
                "Output destination '{}' appeared during download; choose "
                "an empty directory to avoid a filename race.".format(destination)
            ) from exc
        except OSError as exc:
            raise ComfyCloudError(
                "Could not write output '{}': {}".format(
                    destination, exc.strerror or "I/O error"
                )
            ) from exc


__all__ = ["ComfyCloudClient", "ComfyCloudError"]
