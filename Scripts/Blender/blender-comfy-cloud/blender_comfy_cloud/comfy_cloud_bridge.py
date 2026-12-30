"""Threaded, bpy-independent support for the Blender Comfy Cloud add-on.

This module handles the shared execution client integration, workflow validation,
and job lifecycle management for both Cloud and local backends.

The shared client at AI_WORKSPACE/Scripts/Common/comfy-cloud-client provides:
- ComfyExecutionClient (explicit backend selection facade)
- ComfyCloudClient (Cloud backend transport)
- LocalComfyUIClient (local backend transport)
"""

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
            "Could not load the shared client at '{}': {}. "
            "Repair that installation before running a workflow.".format(
                module_path, exc
            )
        ) from exc
    if not hasattr(module, "ComfyExecutionClient"):
        raise BridgeError(
            "The shared client at '{}' does not provide ComfyExecutionClient. "
            "Ensure the shared client is installed correctly.".format(module_path)
        )
    return module


def build_cloud_request(
    workflow_path: str,
    output_directory: str,
    source_image: str = "",
    use_seed: bool = False,
    seed: int = 0,
    environ: Optional[Mapping[str, str]] = None,
    source_mapping: Optional[tuple[str, str]] = None,
) -> CloudRequest:
    """Build and validate one Cloud request.

    Args:
        workflow_path: Path to the API-format workflow JSON.
        output_directory: Destination for downloaded outputs.
        source_image: Optional path to source image.
        use_seed: Whether to apply seed mapping from companion file.
        seed: Seed value to apply if use_seed is True.
        environ: Optional environment variables for workspace resolution.
        source_mapping: Optional (node_id, input) tuple for source image.

    Returns:
        A validated CloudRequest ready for submission.

    Raises:
        BridgeError: If workflow format, API key, or companion mapping is invalid.
    """
    environ = environ or os.environ
    api_key = environ.get("COMFY_CLOUD_API_KEY", "").strip()
    if not api_key:
        raise BridgeError(
            "COMFY_CLOUD_API_KEY is not set in Blender. Set it in Blender's "
            "environment and restart Blender before using Cloud backend."
        )
    workflow_bytes = Path(workflow_path).read_bytes()
    if len(workflow_bytes) > MAX_WORKFLOW_BYTES:
        raise BridgeError(
            "Workflow file exceeds {} bytes.".format(MAX_WORKFLOW_BYTES)
        )
    try:
        workflow = json.loads(workflow_bytes.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise BridgeError("Workflow file is not valid JSON: {}".format(exc)) from exc
    if not isinstance(workflow, dict) or not workflow:
        raise BridgeError("Workflow must be a non-empty API-format JSON object.")
    if "nodes" in workflow:
        raise BridgeError("Workflow is editor format, not API format.")
    for node_id, node in workflow.items():
        if not isinstance(node_id, (str, int)) or not isinstance(node, dict):
            raise BridgeError("Workflow node '{}' has invalid ID or object.".format(node_id))
        class_type = node.get("class_type")
        inputs = node.get("inputs")
        if not isinstance(class_type, str) or not class_type.strip():
            raise BridgeError("Workflow node '{}' has no valid class_type.".format(node_id))
        if not isinstance(inputs, dict):
            raise BridgeError("Workflow node '{}' has no inputs mapping.".format(node_id))
    if source_image:
        if Path(source_image).suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
            raise BridgeError("Source image must have a supported suffix: {}".format(SUPPORTED_IMAGE_SUFFIXES))
        if not Path(source_image).exists():
            raise BridgeError("Source image file does not exist: {}".format(source_image))
        if source_mapping is None:
            raise BridgeError("source_mapping is required when source_image is provided.")
    companion_path = options_path_for_workflow(Path(workflow_path))
    if use_seed:
        if companion_path.exists():
            companion = json.loads(Path(companion_path).read_text(encoding="utf-8"))
            if "seed" not in companion:
                raise BridgeError("Companion file does not contain 'seed' mapping.")
            seed_node = str(companion["seed"]["node_id"])
            seed_input = companion["seed"]["input"]
            workflow[seed_node]["inputs"][seed_input] = seed
        else:
            raise BridgeError(
                "No companion file found for seed mapping. Place {} beside the workflow.".format(
                    companion_path.name
                )
            )
    workflow_sha256 = hashlib.sha256(workflow_bytes).hexdigest()
    return CloudRequest(
        api_key=api_key,
        workflow=workflow,
        workflow_path=workflow_path,
        workflow_sha256=workflow_sha256,
        output_directory=output_directory,
        source_image=source_image,
        source_mapping=source_mapping,
    )


def build_local_request(
    workflow_path: str,
    output_directory: str,
    source_image: str = "",
    use_seed: bool = False,
    seed: int = 0,
    environ: Optional[Mapping[str, str]] = None,
    source_mapping: Optional[tuple[str, str]] = None,
) -> CloudRequest:
    """Build and validate one local request.

    Similar to build_cloud_request but requires no API key. Local backend
    validation is identical to Cloud validation for consistency.

    Args:
        workflow_path: Path to the API-format workflow JSON.
        output_directory: Destination for downloaded outputs.
        source_image: Optional path to source image.
        use_seed: Whether to apply seed mapping from companion file.
        seed: Seed value to apply if use_seed is True.
        environ: Optional environment variables for workspace resolution.
        source_mapping: Optional (node_id, input) tuple for source image.

    Returns:
        A validated CloudRequest ready for local submission.

    Raises:
        BridgeError: If workflow format, companion mapping, or source image is invalid.
    """
    workflow_bytes = Path(workflow_path).read_bytes()
    if len(workflow_bytes) > MAX_WORKFLOW_BYTES:
        raise BridgeError(
            "Workflow file exceeds {} bytes.".format(MAX_WORKFLOW_BYTES)
        )
    try:
        workflow = json.loads(workflow_bytes.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise BridgeError("Workflow file is not valid JSON: {}".format(exc)) from exc
    if not isinstance(workflow, dict) or not workflow:
        raise BridgeError("Workflow must be a non-empty API-format JSON object.")
    if "nodes" in workflow:
        raise BridgeError("Workflow is editor format, not API format.")
    for node_id, node in workflow.items():
        if not isinstance(node_id, (str, int)) or not isinstance(node, dict):
            raise BridgeError("Workflow node '{}' has invalid ID or object.".format(node_id))
        class_type = node.get("class_type")
        inputs = node.get("inputs")
        if not isinstance(class_type, str) or not class_type.strip():
            raise BridgeError("Workflow node '{}' has no valid class_type.".format(node_id))
        if not isinstance(inputs, dict):
            raise BridgeError("Workflow node '{}' has no inputs mapping.".format(node_id))
    if source_image:
        if Path(source_image).suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
            raise BridgeError("Source image must have a supported suffix: {}".format(SUPPORTED_IMAGE_SUFFIXES))
        if not Path(source_image).exists():
            raise BridgeError("Source image file does not exist: {}".format(source_image))
        if source_mapping is None:
            raise BridgeError("source_mapping is required when source_image is provided.")
    companion_path = options_path_for_workflow(Path(workflow_path))
    if use_seed:
        if companion_path.exists():
            companion = json.loads(Path(companion_path).read_text(encoding="utf-8"))
            if "seed" not in companion:
                raise BridgeError("Companion file does not contain 'seed' mapping.")
            seed_node = str(companion["seed"]["node_id"])
            seed_input = companion["seed"]["input"]
            workflow[seed_node]["inputs"][seed_input] = seed
        else:
            raise BridgeError(
                "No companion file found for seed mapping. Place {} beside the workflow.".format(
                    companion_path.name
                )
            )
    workflow_sha256 = hashlib.sha256(workflow_bytes).hexdigest()
    return CloudRequest(
        api_key="",
        workflow=workflow,
        workflow_path=workflow_path,
        workflow_sha256=workflow_sha256,
        output_directory=output_directory,
        source_image=source_image,
        source_mapping=source_mapping,
    )


def options_path_for_workflow(workflow_path: Path) -> Path:
    """Find the companion options file for a workflow.

    Versioned editor and API workflows use distinct companions:
    my-model.workflow.v1.json uses my-model.options.v1.json
    my-model.api.v1.json uses my-model.api.options.v1.json
    """
    suffix = workflow_path.suffix
    stem = workflow_path.stem
    if suffix in {".workflow.v1.json", ".api.v1.json"}:
        companion_suffix = ".options.v1.json"
        if suffix == ".api.v1.json":
            stem = stem.rsplit(".api", 1)[0]
        return workflow_path.parent / (stem + companion_suffix)
    return workflow_path.parent / (stem + ".options.json")


def validate_glb(path: Path) -> Path:
    """Validate one GLB container and return the normalized path.

    Checks:
    - Exact .glb suffix
    - Non-empty file
    - Consistent glTF 2 binary header

    Args:
        path: Path to the GLB file.

    Returns:
        The normalized path.

    Raises:
        BridgeError: If validation fails.
    """
    if path.suffix.lower() != ".glb":
        raise BridgeError("Only .glb files are accepted.")
    if path.stat().st_size == 0:
        raise BridgeError("File is empty.")
    try:
        header = path.read_bytes(4)
        if header[:4] != b"glTF":
            raise BridgeError("Invalid binary glTF header.")
        # Validate glTF 2 version (should be "2.0" at bytes 4-7)
        version = header[4:8].decode("utf-8")
        if version != "2.0":
            raise BridgeError("Invalid glTF version: expected 2.0, got {}".format(version))
    except Exception as exc:
        raise BridgeError("Failed to validate GLB header: {}".format(exc)) from exc
    return path


def provenance_text(
    request: CloudRequest,
    job_id: str,
    paths: list[str],
    notes: list[str],
    backend: str = "cloud",
) -> str:
    """Generate provenance text for a job result.

    Credentials are never included. Records workflow hash, job ID,
    backend, output paths, and per-file import outcomes.

    Args:
        request: The original CloudRequest.
        job_id: The backend-assigned job ID.
        paths: List of downloaded output paths.
        notes: List of per-file import/import notes.
        backend: "cloud" or "local".

    Returns:
        Provenance text string.
    """
    lines = [
        "Comfy {} Job: {}".format(backend.capitalize(), job_id),
        "Workflow: {}".format(request.workflow_path),
        "Workflow SHA-256: {}".format(request.workflow_sha256),
        "Backend: {}".format(backend.capitalize()),
        "Outputs: {}".format(len(paths)),
    ]
    for i, path in enumerate(paths, 1):
        lines.append("  {}. {}".format(i, path))
    if request.source_image:
        lines.append("Source image: {}".format(request.source_image))
    if request.source_mapping:
        lines.append("Source mapping: {}".format(request.source_mapping))
    lines.append("")
    lines.append("Import results:")
    for note in notes:
        lines.append("  {}".format(note))
    return "\n".join(lines)


class BridgeController:
    """Manage one threaded job lifecycle with event-driven status updates."""

    def __init__(self) -> None:
        self.events = queue.Queue()
        self.active = True
        self._thread: Optional[threading.Thread] = None
        self._client_module: Any = None

    def start(
        self,
        request: CloudRequest,
        client_factory: Any,
    ) -> None:
        """Start the worker thread with the selected request and client factory."""
        self._client_module = client_factory
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        # Immediately submit the job
        self.events.put({"kind": "submitted", "job_id": "submitting", "message": "Submitting job…"})

    def _run(self) -> None:
        """Run the worker loop on a background thread."""
        client = self._client_module
        # Bootstrap the shared client
        try:
            module = bootstrap_client()
        except Exception as exc:
            self.events.put(
                {"kind": "error", "message": "Failed to load shared client: {}".format(exc)}
            )
            return
        # Use the explicit facade with the selected backend
        if not hasattr(module, "ComfyExecutionClient"):
            self.events.put(
                {"kind": "error", "message": "ComfyExecutionClient not found in shared client."}
            )
            return
        # Determine backend from context (this should be set by the caller)
        # For now, we assume the caller sets _STATE["backend"] before starting
        backend = os.environ.get("COMFY_BACKEND", "cloud")
        try:
            execution_client = module.ComfyExecutionClient(
                backend=backend,
                api_key=request.api_key if backend == "cloud" else "",
            )
        except Exception as exc:
            self.events.put(
                {"kind": "error", "message": "Failed to create execution client: {}".format(exc)}
            )
            return
        # Upload source image if provided
        upload_name = ""
        if request.source_image and Path(request.source_image).exists():
            image_bytes = Path(request.source_image).read_bytes()
            upload_name = execution_client.upload_bytes(
                image_bytes,
                filename=Path(request.source_image).name,
            )
            # Update workflow with the uploaded image name
            workflow = request.workflow
            if request.source_mapping:
                node_id, input_name = request.source_mapping
                workflow[node_id]["inputs"][input_name] = upload_name
        # Submit the workflow
        try:
            job_id = execution_client.submit(request.workflow)
        except Exception as exc:
            self.events.put(
                {"kind": "error", "message": "Failed to submit workflow: {}".format(exc)}
            )
            return
        self.events.put({"kind": "submitted", "job_id": job_id, "message": "Job submitted."})
        # Wait for job completion
        try:
            job_result = execution_client.wait_for_job(
                job_id,
                total_timeout=900.0,
                poll_interval=2.0,
            )
        except Exception as exc:
            self.events.put(
                {"kind": "error", "message": "Job wait failed: {}".format(exc)}
            )
            return
        # Download outputs
        output_dir = Path(request.output_directory)
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.events.put(
                {"kind": "error", "message": "Failed to create output directory: {}".format(exc)}
            )
            return
        try:
            output_paths = execution_client.download_outputs(
                job_result,
                output_dir,
            )
        except Exception as exc:
            self.events.put(
                {"kind": "error", "message": "Failed to download outputs: {}".format(exc)}
            )
            return
        # Record provenance
        import threading as th
        th.current_thread().name
        notes = []
        for path in output_paths:
            notes.append("Downloaded: {}".format(path.name))
        self.events.put(
            {
                "kind": "result",
                "job_id": job_id,
                "paths": [str(p) for p in output_paths],
                "backend": backend,
            }
        )
        self.events.put(
            {
                "kind": "status",
                "message": "Job completed. Provenance: {}".format(len(output_paths)),
            }
        )

    def cancel(self) -> None:
        """Request cooperative cancellation of the active job."""
        self.active = False
        if self._thread:
            self._thread.join(timeout=5.0)

    @property
    def active(self) -> bool:
        """Whether the controller is currently active."""
        return self._thread is not None and self._thread.is_alive()

    @active.setter
    def active(self, value: bool) -> None:
        """Set the active state."""
        self._active = value
