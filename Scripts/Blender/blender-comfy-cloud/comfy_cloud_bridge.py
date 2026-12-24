"""Threaded, bpy-independent support for the Blender Comfy Cloud add-on."""

from __future__ import annotations

import copy
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import queue
import threading
from typing import Any, Callable, Mapping, Optional

MAX_WORKFLOW_BYTES = 2 * 1024 * 1024
MAX_GLB_BYTES = 100 * 1024 * 1024
SUPPORTED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
CLIENT_MODULE_NAME = "comfy_cloud_client.py"


class BridgeError(RuntimeError):
    """Report an actionable local configuration or result-validation error."""


@dataclass(frozen=True)
class CloudRequest:
    """Contain one validated, immutable-by-convention generation request."""

    api_key: str
    workflow: dict[str, Any]
    workflow_path: str
    workflow_sha256: str
    output_directory: str
    source_image: str = ""
    source_mapping: Optional[tuple[str, str]] = None


def workspace_root(environ: Optional[Mapping[str, str]] = None) -> Path:
    """Resolve AI_WORKSPACE or raise an application-specific setup error."""
    values = os.environ if environ is None else environ
    value = values.get("AI_WORKSPACE", "").strip()
    if not value:
        raise BridgeError(
            "AI_WORKSPACE is not set in Blender. Set it to the AI workspace "
            "directory, restart Blender, then try again."
        )
    root = Path(value).expanduser().resolve()
    if not root.is_dir():
        raise BridgeError(
            "AI_WORKSPACE does not point to an existing directory: {}. "
            "Correct it in Blender's environment and restart Blender.".format(root)
        )
    return root


def default_output_directory(
    environ: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the workspace Blender export directory, or an empty default."""
    try:
        return str(workspace_root(environ) / "Exports" / "Blender")
    except BridgeError:
        return ""


def bootstrap_client(
    environ: Optional[Mapping[str, str]] = None,
) -> Any:
    """Load the shared client without installing dependencies or networking.

    The workspace distributes this dependency as comfy_cloud_client.py.
    """
    directory = workspace_root(environ) / "Scripts" / "Common" / "comfy-cloud-client"
    module_path = directory / CLIENT_MODULE_NAME
    if not module_path.is_file():
        raise BridgeError(
            "The shared Comfy Cloud client is missing. Install {} in '{}', "
            "ensure Blender receives AI_WORKSPACE, and restart Blender.".format(
                CLIENT_MODULE_NAME, directory
            )
        )
    try:
        spec = importlib.util.spec_from_file_location(
            "_ai_workspace_comfy_cloud_client", module_path
        )
        if spec is None or spec.loader is None:
            raise ImportError("Python could not create a module loader.")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except (ImportError, OSError, SyntaxError) as exc:
        raise BridgeError(
            "Could not load the shared Comfy Cloud client at '{}': {}. "
            "Repair that installation before running a workflow.".format(
                module_path, exc
            )
        ) from exc
    if not hasattr(module, "ComfyCloudClient"):
        raise BridgeError(
            "The shared client at '{}' does not provide ComfyCloudClient. "
            "Install the workspace-compatible comfy_cloud_client.py.".format(module_path)
        )
    return module


def _read_json_file(path: Path, label: str) -> tuple[Any, bytes]:
    """Read one bounded UTF-8 JSON document and retain its original bytes."""
    try:
        size = path.stat().st_size
        if not path.is_file():
            raise BridgeError("{} is not a file: {}".format(label, path))
        if size > MAX_WORKFLOW_BYTES:
            raise BridgeError("{} exceeds the 2 MB local JSON limit.".format(label))
        raw = path.read_bytes()
    except OSError as exc:
        raise BridgeError(
            "Could not read {} '{}': {}".format(label, path, exc.strerror or "I/O error")
        ) from exc
    try:
        return json.loads(raw.decode("utf-8")), raw
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BridgeError("{} is not valid UTF-8 JSON: {}".format(label, path)) from exc


def _mapping_target(options: Mapping[str, Any], key: str) -> tuple[str, str]:
    """Validate and return one exact (node_id, input) mapping."""
    value = options.get(key)
    if not isinstance(value, dict):
        raise BridgeError("The .options.json '{}' entry must be an object.".format(key))
    node_id = value.get("node_id")
    input_name = value.get("input")
    if not isinstance(node_id, (str, int)) or isinstance(node_id, bool):
        raise BridgeError("{} node_id must be a string or integer.".format(key))
    if not str(node_id) or not isinstance(input_name, str) or not input_name:
        raise BridgeError("{} needs a non-empty node_id and input.".format(key))
    return str(node_id), input_name


def _set_node_input(
    workflow: dict[str, Any], target: tuple[str, str], value: Any, label: str
) -> None:
    """Set an input only on the explicitly mapped API-format node."""
    node_id, input_name = target
    node = workflow.get(node_id)
    if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
        raise BridgeError(
            "{} mapping points to missing node '{}' or a node without inputs.".format(
                label, node_id
            )
        )
    node["inputs"][input_name] = value


def options_path_for_workflow(workflow_path: os.PathLike[str] | str) -> Path:
    """Return the companion path without mixing editor and API metadata.

    ``model.workflow.v1.json`` uses ``model.options.v1.json`` for manual-UI
    review metadata, while ``model.api.v1.json`` uses the distinct
    ``model.api.options.v1.json`` adapter-mapping contract.
    """
    path = Path(workflow_path)
    if path.name.endswith(".api.v1.json"):
        return path.with_name(path.name[: -len(".v1.json")] + ".options.v1.json")
    if path.name.endswith(".workflow.v1.json"):
        return path.with_name(path.name[: -len(".workflow.v1.json")] + ".options.v1.json")
    return path.with_suffix(".options.json")


def build_request(
    workflow_path: os.PathLike[str] | str,
    output_directory: os.PathLike[str] | str,
    source_image: os.PathLike[str] | str = "",
    use_seed: bool = False,
    seed: int = 0,
    environ: Optional[Mapping[str, str]] = None,
) -> CloudRequest:
    """Validate UI fields and construct one local request without networking."""
    values = os.environ if environ is None else environ
    api_key = values.get("COMFY_API_KEY", "").strip()
    if not api_key:
        raise BridgeError(
            "COMFY_API_KEY is not set in Blender. Set it in Blender's environment "
            "(not in the add-on or .blend file), restart Blender, then try again."
        )
    if not str(workflow_path).strip():
        raise BridgeError("Choose a local ComfyUI API workflow JSON file.")
    workflow_file = Path(workflow_path).expanduser().resolve()
    decoded, raw = _read_json_file(workflow_file, "Workflow")
    if not isinstance(decoded, dict) or not decoded:
        raise BridgeError("Workflow must be a non-empty ComfyUI API-format JSON object.")
    workflow: dict[str, Any] = {}
    for node_id, node in decoded.items():
        if not isinstance(node_id, str) or not isinstance(node, dict):
            raise BridgeError(
                "Every workflow node must have a string ID and object value. "
                "Use ComfyUI API format, not the editor's canvas format."
            )
        if not isinstance(node.get("class_type"), str) or not isinstance(
            node.get("inputs"), dict
        ):
            raise BridgeError(
                "Workflow node '{}' needs class_type and an inputs object. "
                "Use API format, not the editor's canvas format.".format(node_id)
            )
        workflow[node_id] = node

    source = str(source_image).strip()
    options_file = options_path_for_workflow(workflow_file)
    options: dict[str, Any] = {}
    if options_file.exists():
        parsed, _ = _read_json_file(options_file, "Workflow options")
        if not isinstance(parsed, dict):
            raise BridgeError("The .options.json companion must contain an object.")
        options = parsed
    source_mapping = None
    if source:
        source_file = Path(source).expanduser().resolve()
        if not source_file.is_file() or source_file.stat().st_size <= 0:
            raise BridgeError("Source image must be an existing, non-empty file.")
        if source_file.suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
            raise BridgeError("Source image must be PNG, JPEG, or WEBP.")
        source_mapping = _mapping_target(options, "source_image")
        source = str(source_file)
    if use_seed:
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**63 - 1:
            raise BridgeError("Seed must be an integer from 0 through 2^63 - 1.")
        _set_node_input(workflow, _mapping_target(options, "seed"), seed, "Seed")

    output = str(output_directory).strip()
    if not output:
        output = default_output_directory(values)
    if not output:
        raise BridgeError(
            "Choose an output directory or configure AI_WORKSPACE in Blender."
        )
    return CloudRequest(
        api_key=api_key,
        workflow=workflow,
        workflow_path=str(workflow_file),
        workflow_sha256=hashlib.sha256(raw).hexdigest(),
        output_directory=str(Path(output).expanduser().resolve()),
        source_image=source,
        source_mapping=source_mapping,
    )


def validate_glb(path: os.PathLike[str] | str) -> Path:
    """Validate a downloaded GLB's suffix, size, and binary container header."""
    result = Path(path)
    try:
        if result.suffix.lower() != ".glb":
            raise BridgeError("Skipped '{}': only .glb outputs can be imported.".format(result))
        size = result.stat().st_size
        if not result.is_file() or size <= 0:
            raise BridgeError("Downloaded GLB is missing or empty: {}".format(result))
        if size > MAX_GLB_BYTES:
            raise BridgeError("Downloaded GLB exceeds the 100 MB import limit: {}".format(result))
        with result.open("rb") as stream:
            header = stream.read(12)
    except OSError as exc:
        raise BridgeError(
            "Could not validate downloaded GLB '{}': {}".format(
                result, exc.strerror or "I/O error"
            )
        ) from exc
    if len(header) != 12 or header[:4] != b"glTF":
        raise BridgeError("Downloaded .glb has an invalid binary glTF header: {}".format(result))
    declared_size = int.from_bytes(header[8:12], "little")
    version = int.from_bytes(header[4:8], "little")
    if version != 2 or declared_size != size:
        raise BridgeError(
            "Downloaded GLB has an unsupported version or inconsistent size: {}".format(result)
        )
    return result


def provenance_text(
    request: CloudRequest, job_id: str, downloaded: list[str], import_notes: list[str]
) -> str:
    """Create credential-free text-block content for one completed job."""
    lines = [
        "Comfy Cloud / Blender provenance",
        "Job ID: {}".format(job_id or "Unavailable"),
        "Workflow: {}".format(request.workflow_path),
        "Workflow SHA256: {}".format(request.workflow_sha256),
        "Downloaded outputs:",
    ]
    lines.extend("- {}".format(path) for path in downloaded)
    lines.append("Import results:")
    lines.extend("- {}".format(note) for note in import_notes)
    lines.append("The API key is intentionally not recorded.")
    return "\n".join(lines) + "\n"


class BridgeController:
    """Run one Cloud job in a worker and communicate only through a queue."""

    def __init__(self) -> None:
        self.events: queue.Queue[dict[str, Any]] = queue.Queue()
        self.cancel_event = threading.Event()
        self.thread: Optional[threading.Thread] = None

    @property
    def active(self) -> bool:
        """Return whether the current worker is still running."""
        return self.thread is not None and self.thread.is_alive()

    def start(self, request: CloudRequest, client_factory: Callable[[str], Any]) -> None:
        """Start exactly one worker; callers must not invoke this while active."""
        if self.active:
            raise BridgeError("A Comfy Cloud job is already running.")
        self.thread = threading.Thread(
            target=self._worker,
            args=(request, client_factory),
            name="ComfyCloudBlender",
            daemon=True,
        )
        self.thread.start()

    def cancel(self) -> None:
        """Request cooperative cancellation; never automatically resubmit."""
        self.cancel_event.set()

    def _emit(self, kind: str, **payload: Any) -> None:
        self.events.put({"kind": kind, **payload})

    def _worker(self, request: CloudRequest, client_factory: Callable[[str], Any]) -> None:
        """Upload, submit once, wait, and download outside Blender's main thread."""
        try:
            client = client_factory(request.api_key)
            workflow = copy.deepcopy(request.workflow)
            if self.cancel_event.is_set():
                raise BridgeError("Cancelled before upload or submission.")
            if request.source_image:
                self._emit("status", message="Uploading source image to Comfy Cloud…")
                if request.source_mapping is None:
                    raise BridgeError("Source-image mapping is missing.")
                remote_name = client.upload_file(request.source_image)
                _set_node_input(
                    workflow, request.source_mapping, remote_name, "Source image"
                )
            if self.cancel_event.is_set():
                raise BridgeError(
                    "Cancelled before submission; no workflow was submitted by this run."
                )
            self._emit("status", message="Submitting workflow once…")
            job_id = client.submit(workflow)
            if not isinstance(job_id, str) or not job_id:
                raise BridgeError(
                    "Cloud returned no job ID; check Cloud before another submission."
                )
            self._emit("submitted", job_id=job_id)
            job = client.wait_for_job(
                job_id,
                progress=lambda job_status: self._emit("progress", job=job_status),
                cancel_requested=self.cancel_event.is_set,
            )
            self._emit("status", message="Downloading completed outputs…")
            paths = client.download_outputs(job, request.output_directory)
            self._emit(
                "result",
                request=request,
                job_id=job_id,
                paths=[str(path) for path in paths],
            )
        except Exception as exc:
            # The shared client uses its own exception type; worker failures must
            # still reach Blender's UI without retaining or printing the API key.
            message = str(exc).replace(request.api_key, "[redacted]")
            self._emit("error", message=message[:1500] or exc.__class__.__name__)
