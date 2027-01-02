"""Standard-library client for a loopback ComfyUI server.

This module intentionally does not share Comfy Cloud authentication, saved-workflow,
or cancellation assumptions. It supports local preflight, API-graph submission,
history polling, and non-overwriting output retrieval.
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


MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_OUTPUT_BYTES = 100 * 1024 * 1024
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
_READ_CHUNK_BYTES = 64 * 1024
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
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


class LocalComfyUIError(RuntimeError):
    """Report a safe, actionable local ComfyUI failure."""


def validate_loopback_url(base_url: str) -> str:
    """Validate and normalize an unauthenticated loopback server URL.

    Args:
        base_url: HTTP or HTTPS URL without credentials, query, or fragment.

    Returns:
        The normalized URL without a trailing slash.

    Raises:
        ValueError: If the URL is malformed or not explicitly loopback.
    """
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("base_url must be a non-empty loopback URL.")
    parsed = urllib.parse.urlsplit(base_url.strip())
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Local ComfyUI URL must use HTTP or HTTPS.")
    if parsed.hostname not in _LOOPBACK_HOSTS:
        raise ValueError("Local ComfyUI URL must explicitly name a loopback host.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Local ComfyUI URL cannot contain credentials, query, or fragment.")
    try:
        parsed.port
    except ValueError as exc:
        raise ValueError("Local ComfyUI URL contains an invalid port.") from exc
    path = parsed.path.rstrip("/")
    return urllib.parse.urlunsplit(
        (parsed.scheme.lower(), parsed.netloc, path, "", "")
    )


class _LoopbackRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirects away from an explicitly loopback HTTP(S) URL."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> Optional[urllib.request.Request]:
        parsed = urllib.parse.urlsplit(newurl)
        origin = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, parsed.path, "", "")
        )
        validate_loopback_url(origin)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class LocalComfyUIClient:
    """Execute controlled API graphs on one explicitly local ComfyUI server.

    Submission is never automatically retried. This first backend does not expose
    cancellation because ComfyUI's running-job interrupt endpoint is server-wide;
    callers must not mistake it for job-scoped cancellation.

    Args:
        base_url: Loopback ComfyUI origin, defaulting to ``127.0.0.1:8188``.
        request_timeout: Timeout for each individual HTTP request in seconds.

    Raises:
        ValueError: If the URL or timeout is invalid.
    """

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8188",
        request_timeout: float = 30.0,
    ) -> None:
        self.base_url = validate_loopback_url(base_url)
        if request_timeout <= 0:
            raise ValueError("request_timeout must be greater than zero.")
        self._request_timeout = float(request_timeout)
        self._opener = urllib.request.build_opener(_LoopbackRedirectHandler())

    def server_report(self) -> Dict[str, Any]:
        """Read server, node, and model inventory without submitting work.

        Returns:
            A JSON-serializable report containing server statistics, counts of
            available node classes and model folders, and model filenames by folder.

        Raises:
            LocalComfyUIError: If any endpoint fails or returns invalid content.
        """
        stats = self._request_json("/system_stats")
        object_info = self._request_json(
            "/object_info", max_bytes=32 * 1024 * 1024
        )
        models = self._request_json("/models")
        if not isinstance(models, list) or not all(
            isinstance(folder, str) and folder for folder in models
        ):
            raise LocalComfyUIError("ComfyUI returned an invalid model-folder listing.")

        model_files: Dict[str, List[str]] = {}
        for folder in models:
            files = self._request_json(
                "/models/" + urllib.parse.quote(folder, safe="")
            )
            if not isinstance(files, list) or not all(
                isinstance(filename, str) for filename in files
            ):
                raise LocalComfyUIError(
                    "ComfyUI returned an invalid listing for model folder '{}'.".format(
                        folder
                    )
                )
            model_files[folder] = files

        return {
            "base_url": self.base_url,
            "comfyui_version": stats.get("system", {}).get("comfyui_version")
            if isinstance(stats.get("system"), Mapping)
            else None,
            "python_version": stats.get("system", {}).get("python_version")
            if isinstance(stats.get("system"), Mapping)
            else None,
            "devices": stats.get("devices", []),
            "node_class_count": len(object_info),
            "model_folder_count": len(models),
            "model_file_count": sum(len(files) for files in model_files.values()),
            "models": model_files,
        }

    @staticmethod
    def validate_workflow(workflow: Mapping[str, Any]) -> None:
        """Validate the API-graph subset accepted by the local test runner.

        The graph must contain node mappings, valid internal links, and at least
        one ``SaveImage`` output. Editor/save JSON is deliberately rejected.

        Args:
            workflow: Candidate ComfyUI API graph.

        Raises:
            LocalComfyUIError: If the graph structure is unsupported or unsafe.
        """
        if not isinstance(workflow, Mapping) or not workflow:
            raise LocalComfyUIError("Workflow must be a non-empty ComfyUI API graph.")
        if "nodes" in workflow:
            raise LocalComfyUIError(
                "Editor/save JSON is not an API graph; export or author API JSON explicitly."
            )
        has_output = False
        for node_id, node in workflow.items():
            if not isinstance(node_id, (str, int)) or not isinstance(node, Mapping):
                raise LocalComfyUIError("Every workflow node must have an ID and object value.")
            class_type = node.get("class_type")
            inputs = node.get("inputs")
            if not isinstance(class_type, str) or not class_type.strip():
                raise LocalComfyUIError(
                    "Workflow node '{}' has no valid class_type.".format(node_id)
                )
            if not isinstance(inputs, Mapping):
                raise LocalComfyUIError(
                    "Workflow node '{}' has no inputs mapping.".format(node_id)
                )
            has_output = has_output or class_type == "SaveImage"
            for input_name, value in inputs.items():
                if not isinstance(input_name, str):
                    raise LocalComfyUIError("Workflow input names must be strings.")
                if isinstance(value, list):
                    if (
                        len(value) != 2
                        or not isinstance(value[1], int)
                        or str(value[0]) not in {str(key) for key in workflow}
                    ):
                        raise LocalComfyUIError(
                            "Workflow node '{}' input '{}' has an invalid link.".format(
                                node_id, input_name
                            )
                        )
        if not has_output:
            raise LocalComfyUIError("Workflow requires a SaveImage output node.")

    def upload_bytes(
        self,
        data: bytes,
        filename: str = "image.png",
        content_type: Optional[str] = None,
    ) -> str:
        """Upload one bounded in-memory image to ComfyUI's input storage.

        Args:
            data: Complete PNG, JPEG, or WEBP bytes, no larger than 50 MiB.
            filename: Logical filename used to derive a safe unique remote name.
            content_type: Optional MIME type; otherwise inferred from ``filename``.

        Returns:
            The validated server-assigned image name.

        Raises:
            LocalComfyUIError: If validation, upload, or response parsing fails.
        """
        if not isinstance(data, bytes):
            raise LocalComfyUIError("In-memory image upload requires bytes.")
        if len(data) > MAX_UPLOAD_BYTES:
            raise LocalComfyUIError("Local image uploads must not exceed 50 MiB.")
        if not isinstance(filename, str) or not filename:
            raise LocalComfyUIError("Upload filename must be a non-empty string.")
        suffix = Path(filename).suffix.lower()
        inferred_type = _EXTENSION_TYPES.get(suffix)
        if content_type is None:
            content_type = inferred_type
        if content_type not in _ALLOWED_UPLOAD_TYPES:
            raise LocalComfyUIError(
                "Only PNG, JPEG, and WEBP uploads are supported; choose a "
                "supported filename or content_type."
            )
        if inferred_type is not None and inferred_type != content_type:
            raise LocalComfyUIError("The image extension and content_type disagree.")

        stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).stem).strip("._-")
        extension = (
            suffix if suffix in _EXTENSION_TYPES else _ALLOWED_UPLOAD_TYPES[content_type]
        )
        remote_name = "{}-{}{}".format(
            stem[:80] or "image", uuid.uuid4().hex, extension
        )
        boundary = "----LocalComfyUIClient{}".format(uuid.uuid4().hex)
        multipart = self._multipart_body(boundary, remote_name, content_type, data)
        response = self._request_json(
            "/upload/image",
            method="POST",
            body=multipart,
            content_type="multipart/form-data; boundary={}".format(boundary),
        )
        if not isinstance(response, Mapping):
            raise LocalComfyUIError("Local ComfyUI upload response must be an object.")
        name = response.get("name") or response.get("filename")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 1024:
            raise LocalComfyUIError(
                "Upload succeeded but the response did not contain an image name."
            )
        name = name.strip()
        if name in {".", ".."} or any(
            character in name for character in ("/", "\\", "\x00", "\r", "\n")
        ):
            raise LocalComfyUIError("Local ComfyUI returned an unsafe upload name.")
        return name

    @staticmethod
    def _multipart_body(
        boundary: str, filename: str, content_type: str, data: bytes
    ) -> bytes:
        header = (
            "--{boundary}\r\n"
            'Content-Disposition: form-data; name="type"\r\n\r\n'
            "input\r\n"
            "--{boundary}\r\n"
            'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
            "Content-Type: {content_type}\r\n\r\n"
        ).format(boundary=boundary, filename=filename, content_type=content_type)
        return header.encode("utf-8") + data + (
            "\r\n--{}--\r\n".format(boundary).encode("ascii")
        )

    def submit(self, workflow: Mapping[str, Any]) -> str:
        """Submit one API graph once and return its owned prompt ID.

        Args:
            workflow: Validated ComfyUI API graph. The caller's object is unchanged.

        Returns:
            The server-assigned prompt ID.

        Raises:
            LocalComfyUIError: If validation, serialization, or submission fails.
        """
        working_copy = copy.deepcopy(workflow)
        self.validate_workflow(working_copy)
        try:
            body = json.dumps({"prompt": working_copy}).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise LocalComfyUIError(
                "Workflow must contain JSON-serializable values."
            ) from exc
        response = self._request_json(
            "/prompt", method="POST", body=body, content_type="application/json"
        )
        prompt_id = response.get("prompt_id")
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            raise LocalComfyUIError(
                "Submission returned no prompt_id; inspect ComfyUI before retrying "
                "because job acceptance is unknown."
            )
        if response.get("node_errors"):
            raise LocalComfyUIError(
                "ComfyUI rejected workflow nodes for job '{}'; inspect that owned "
                "job before retrying.".format(prompt_id)
            )
        return prompt_id

    def cancel_job(self, prompt_id: str) -> Dict[str, Any]:
        """Reject cancellation because ComfyUI interruption is server-wide.

        Args:
            prompt_id: Owned job ID, validated for interface consistency.

        Raises:
            LocalComfyUIError: Always; no request, including ``/interrupt``, is sent.
            ValueError: If ``prompt_id`` is empty.
        """
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            raise ValueError("prompt_id must be a non-empty string.")
        raise LocalComfyUIError(
            "Local ComfyUI job-scoped cancellation is unsupported; no interrupt "
            "request was sent."
        )

    def get_history(self, prompt_id: str) -> Optional[Dict[str, Any]]:
        """Return one owned job's history entry, or ``None`` while unavailable."""
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            raise ValueError("prompt_id must be a non-empty string.")
        response = self._request_json(
            "/history/" + urllib.parse.quote(prompt_id, safe="")
        )
        if not response:
            return None
        entry = response.get(prompt_id)
        if not isinstance(entry, Mapping):
            raise LocalComfyUIError(
                "ComfyUI returned malformed history for job '{}'.".format(prompt_id)
            )
        return dict(entry)

    def wait_for_job(
        self,
        prompt_id: str,
        total_timeout: float = 900.0,
        poll_interval: float = 1.0,
        progress: Optional[ProgressCallback] = None,
        cancel_requested: Optional[CancelCallback] = None,
        cancel_sent: Optional[Callable[[], None]] = None,
    ) -> Dict[str, Any]:
        """Poll owned history until explicit success, failure, or timeout.

        Args:
            prompt_id: ID returned by :meth:`submit`.
            total_timeout: Maximum polling duration in seconds.
            poll_interval: Delay between history reads in seconds.
            progress: Optional callback receiving each available history entry.
            cancel_requested: Optional callback. If it returns ``True``, polling
                fails with an unsupported-cancellation error instead of issuing
                ComfyUI's server-wide interrupt.
            cancel_sent: Accepted for interface compatibility but never invoked.

        Returns:
            The successful history entry containing output descriptors.

        Raises:
            LocalComfyUIError: On execution failure, interruption, or timeout.
            ValueError: If timing or callback arguments are invalid.
        """
        if total_timeout < 0 or poll_interval <= 0:
            raise ValueError("total_timeout must be nonnegative and poll_interval positive.")
        if progress is not None and not callable(progress):
            raise ValueError("progress must be callable or None.")
        if cancel_requested is not None and not callable(cancel_requested):
            raise ValueError("cancel_requested must be callable or None.")
        if cancel_sent is not None and not callable(cancel_sent):
            raise ValueError("cancel_sent must be callable or None.")
        deadline = time.monotonic() + total_timeout
        while True:
            entry = self.get_history(prompt_id)
            if entry is not None:
                if progress is not None:
                    progress(entry)
                status = entry.get("status")
                status_name = (
                    status.get("status_str") if isinstance(status, Mapping) else None
                )
                completed = (
                    status.get("completed") is True
                    if isinstance(status, Mapping)
                    else False
                )
                if completed and status_name == "success":
                    return entry
                messages = status.get("messages", []) if isinstance(status, Mapping) else []
                event_names = {
                    item[0]
                    for item in messages
                    if isinstance(item, list) and item and isinstance(item[0], str)
                }
                if status_name == "error" or event_names.intersection(
                    {"execution_error", "execution_interrupted"}
                ):
                    raise LocalComfyUIError(
                        "Local ComfyUI job '{}' failed or was interrupted; inspect "
                        "its history before retrying.".format(prompt_id)
                    )
            if cancel_requested is not None and cancel_requested():
                self.cancel_job(prompt_id)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise LocalComfyUIError(
                    "Timed out waiting for local ComfyUI job '{}' after {:.1f} "
                    "seconds; the job may still be running.".format(
                        prompt_id, total_timeout
                    )
                )
            time.sleep(min(poll_interval, remaining))

    def download_output_bytes(
        self,
        filename: str,
        subfolder: str = "",
        output_type: str = "output",
        max_bytes: int = MAX_OUTPUT_BYTES,
    ) -> bytes:
        """Retrieve one validated output descriptor into bounded memory.

        Args:
            filename: Plain output basename.
            subfolder: Optional safe relative output subfolder.
            output_type: Output classification, normally ``output``.
            max_bytes: Positive byte ceiling, no greater than 100 MiB.

        Returns:
            The exact downloaded bytes.

        Raises:
            LocalComfyUIError: If metadata, transport, or response size is invalid.
            ValueError: If ``max_bytes`` is outside the supported range.
        """
        self._validate_output(filename, subfolder, output_type)
        if (
            isinstance(max_bytes, bool)
            or not isinstance(max_bytes, int)
            or not 0 < max_bytes <= MAX_OUTPUT_BYTES
        ):
            raise ValueError(
                "max_bytes must be a positive integer no greater than 100 MiB."
            )
        return self._download_one(
            filename, subfolder, output_type, max_bytes=max_bytes
        )

    def download_outputs(
        self, job: Mapping[str, Any], destination: os.PathLike[str]
    ) -> List[Path]:
        """Download all unique outputs without replacing existing local files.

        Args:
            job: Successful history entry from :meth:`wait_for_job`.
            destination: New or existing output directory.

        Returns:
            Nonempty downloaded paths in descriptor-discovery order.

        Raises:
            LocalComfyUIError: If metadata, downloads, or local writes are invalid.
        """
        output_dir = Path(destination)
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise LocalComfyUIError(
                "Could not create output directory '{}': {}".format(
                    output_dir, exc.strerror or "I/O error"
                )
            ) from exc
        descriptors = self._find_output_descriptors(job.get("outputs"))
        if not descriptors:
            raise LocalComfyUIError("Successful local job contains no downloadable outputs.")
        paths = []
        for filename, subfolder, output_type in descriptors:
            path = self._available_output_path(output_dir, filename)
            data = self._download_one(filename, subfolder, output_type)
            if not data:
                raise LocalComfyUIError(
                    "Downloaded output '{}' is empty.".format(filename)
                )
            try:
                with path.open("xb") as output:
                    output.write(data)
            except OSError as exc:
                raise LocalComfyUIError(
                    "Could not save output '{}': {}".format(
                        path, exc.strerror or "I/O error"
                    )
                ) from exc
            paths.append(path)
        return paths

    def run(
        self,
        workflow: Mapping[str, Any],
        destination: os.PathLike[str],
        total_timeout: float = 900.0,
        poll_interval: float = 1.0,
        progress: Optional[ProgressCallback] = None,
    ) -> Tuple[str, List[Path]]:
        """Submit one graph, wait for its owned history, and download outputs."""
        prompt_id = self.submit(workflow)
        job = self.wait_for_job(
            prompt_id,
            total_timeout=total_timeout,
            poll_interval=poll_interval,
            progress=progress,
        )
        return prompt_id, self.download_outputs(job, destination)

    def _request_json(
        self,
        path: str,
        method: str = "GET",
        body: Optional[bytes] = None,
        content_type: Optional[str] = None,
        max_bytes: int = MAX_JSON_BYTES,
    ) -> Any:
        raw = self._request_bytes(
            path,
            method=method,
            body=body,
            content_type=content_type,
            max_bytes=max_bytes,
        )
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LocalComfyUIError(
                "Local ComfyUI returned invalid JSON for '{}'.".format(path)
            ) from exc

    def _request_bytes(
        self,
        path: str,
        method: str = "GET",
        body: Optional[bytes] = None,
        content_type: Optional[str] = None,
        max_bytes: int = MAX_OUTPUT_BYTES,
    ) -> bytes:
        url = self.base_url + "/" + path.lstrip("/")
        headers = {"Accept": "application/json"}
        if content_type is not None:
            headers["Content-Type"] = content_type
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with self._opener.open(request, timeout=self._request_timeout) as response:
                length = response.headers.get("Content-Length")
                if length is not None:
                    try:
                        if int(length) > max_bytes:
                            raise LocalComfyUIError("Local ComfyUI response is too large.")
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
                        raise LocalComfyUIError("Local ComfyUI response is too large.")
                    chunks.append(chunk)
                return b"".join(chunks)
        except LocalComfyUIError:
            raise
        except urllib.error.HTTPError as exc:
            raise LocalComfyUIError(
                "Local ComfyUI '{}' request failed with HTTP {}.".format(path, exc.code)
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LocalComfyUIError(
                "Could not reach local ComfyUI at {} for '{}'.".format(
                    self.base_url, path
                )
            ) from exc

    def _download_one(
        self,
        filename: str,
        subfolder: str,
        output_type: str,
        max_bytes: int = MAX_OUTPUT_BYTES,
    ) -> bytes:
        query = urllib.parse.urlencode(
            {"filename": filename, "subfolder": subfolder, "type": output_type}
        )
        return self._request_bytes("/view?" + query, max_bytes=max_bytes)

    @classmethod
    def _find_output_descriptors(cls, value: Any) -> List[Tuple[str, str, str]]:
        found: List[Tuple[str, str, str]] = []
        seen = set()

        def visit(item: Any) -> None:
            if isinstance(item, Mapping):
                filename = item.get("filename")
                if isinstance(filename, str) and filename:
                    subfolder = item.get("subfolder", "")
                    output_type = item.get("type", "output")
                    if not isinstance(subfolder, str) or not isinstance(output_type, str):
                        raise LocalComfyUIError("Output metadata fields must be strings.")
                    cls._validate_output(filename, subfolder, output_type)
                    key = (filename, subfolder, output_type)
                    if key not in seen:
                        seen.add(key)
                        found.append(key)
                for child in item.values():
                    visit(child)
            elif isinstance(item, list):
                for child in item:
                    visit(child)

        visit(value)
        return found

    @staticmethod
    def _validate_output(filename: str, subfolder: str, output_type: str) -> None:
        if (
            not filename
            or filename in {".", ".."}
            or "/" in filename
            or "\\" in filename
            or "\x00" in filename
        ):
            raise LocalComfyUIError("Refused unsafe local output filename metadata.")
        if PurePosixPath(subfolder).is_absolute() or any(
            part in {"", ".", ".."} for part in subfolder.split("/") if subfolder
        ):
            raise LocalComfyUIError("Refused unsafe local output subfolder metadata.")
        if not output_type or any(
            character in output_type for character in ("/", "\\", "\x00")
        ):
            raise LocalComfyUIError("Refused unsafe local output type metadata.")

    @staticmethod
    def _available_output_path(directory: Path, filename: str) -> Path:
        source = Path(filename)
        stem = re.sub(r"[^A-Za-z0-9._-]+", "_", source.stem).strip("._-")[:100]
        suffix = re.sub(r"[^A-Za-z0-9.]", "", source.suffix)[:20]
        candidate = directory / ((stem or "output") + suffix)
        counter = 1
        while candidate.exists():
            candidate = directory / "{}-{}{}".format(stem or "output", counter, suffix)
            counter += 1
        return candidate


__all__ = [
    "LocalComfyUIClient",
    "LocalComfyUIError",
    "validate_loopback_url",
]
