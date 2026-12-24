"""Generate one Comfy Cloud raster and place it in the open Scribus document.

Run this file with Scribus 1.6/1.7's legacy Scripter console. Network access is
provided by the workspace's shared comfy-cloud-client/comfy_cloud_client.py module. This
script never saves the SLA document and never modifies text or vector content.
"""

from __future__ import annotations

import copy
import datetime as _datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct


MAX_WORKFLOW_BYTES = 10 * 1024 * 1024
MAX_SOURCE_IMAGE_BYTES = 50 * 1024 * 1024
MAX_PROMPT_LENGTH = 20_000
MAX_SEED = 2**53 - 1
MODEL_INPUT_NAMES = (
    "ckpt_name",
    "unet_name",
    "diffusion_model",
    "model_name",
    "vae_name",
    "clip_name",
    "clip_name1",
    "clip_name2",
    "control_net_name",
    "lora_name",
    "model",
)


class ConfigurationError(ValueError):
    """Report an invalid local workflow, mapping, or user value."""


def _read_json_file(path: Path, maximum_bytes: int = MAX_WORKFLOW_BYTES) -> tuple:
    """Read a bounded JSON object without modifying the source file."""
    if not path.is_file():
        raise ConfigurationError("JSON file does not exist: %s" % path)
    if path.stat().st_size > maximum_bytes:
        raise ConfigurationError("JSON file is too large: %s" % path)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ConfigurationError("Could not read JSON %s: %s" % (path, error)) from error
    if not isinstance(value, dict):
        raise ConfigurationError("JSON root must be an object: %s" % path)
    return value, path.read_bytes()


def validate_api_workflow(workflow):
    """Validate and copy an API-format Comfy workflow.

    Args:
        workflow: Mapping keyed by exact node ID. Each node must have a class_type
            and an inputs object. Editor-format graphs are deliberately rejected.

    Returns:
        A deep copy safe for prompt, seed, and uploaded-image substitutions.

    Raises:
        ConfigurationError: If the graph is not API-format workflow JSON.
    """
    if not isinstance(workflow, dict) or not workflow:
        raise ConfigurationError("The workflow must be a non-empty node object.")
    if "nodes" in workflow:
        raise ConfigurationError(
            "Editor/save-format JSON is not supported. Export API-format JSON or "
            "convert it manually in Comfy Cloud first."
        )
    for node_id, node in workflow.items():
        if not isinstance(node_id, str) or not node_id:
            raise ConfigurationError("Every workflow node needs a non-empty string ID.")
        if not isinstance(node, dict) or not isinstance(node.get("class_type"), str):
            raise ConfigurationError("Workflow node %s has no valid class_type." % node_id)
        if not isinstance(node.get("inputs"), dict):
            raise ConfigurationError("Workflow node %s has no inputs object." % node_id)
    return copy.deepcopy(workflow)


def companion_options_path(workflow_path):
    """Return the adapter-standard options companion for an API workflow path.

    ``name.api.v1.json`` maps to ``name.api.options.v1.json``. An ordinary
    ``name.json`` continues to map to ``name.options.json``.
    """
    workflow_path = Path(workflow_path)
    api_v1_suffix = ".api.v1.json"
    if workflow_path.name.endswith(api_v1_suffix):
        companion_name = workflow_path.name[: -len(api_v1_suffix)] + ".api.options.v1.json"
        return workflow_path.with_name(companion_name)
    return workflow_path.with_suffix(".options.json")


def load_configuration(workflow_path):
    """Load an API workflow and its optional versioned options companion.

    Supported mapping keys are ``prompt``, ``source_image``, and ``seed``; each is
    an object containing exact ``node`` and ``input`` strings.
    """
    workflow_path = Path(workflow_path).expanduser().resolve()
    workflow, workflow_bytes = _read_json_file(workflow_path)
    validate_api_workflow(workflow)
    options_path = companion_options_path(workflow_path)
    if options_path.is_file():
        options, options_bytes = _read_json_file(options_path)
    else:
        options, options_bytes = {}, None
    unknown = sorted(set(options) - {"prompt", "source_image", "seed", "metadata"})
    if unknown:
        raise ConfigurationError("Unknown options keys: %s" % ", ".join(unknown))
    for name in ("prompt", "source_image", "seed"):
        mapping = options.get(name)
        if mapping is None:
            continue
        if not isinstance(mapping, dict):
            raise ConfigurationError("Option %s must be an object." % name)
        if set(mapping) != {"node", "input"}:
            raise ConfigurationError("Option %s requires only node and input." % name)
        node_id = mapping.get("node")
        input_name = mapping.get("input")
        if not isinstance(node_id, str) or not isinstance(input_name, str) or not input_name:
            raise ConfigurationError("Option %s needs exact node/input strings." % name)
        node = workflow.get(node_id)
        if not isinstance(node, dict) or input_name not in node["inputs"]:
            raise ConfigurationError(
                "Option %s targets missing input %s on node %s."
                % (name, input_name, node_id)
            )
    return {
        "workflow": workflow,
        "workflow_path": workflow_path,
        "workflow_bytes": workflow_bytes,
        "options": options,
        "options_path": options_path if options_bytes is not None else None,
        "options_bytes": options_bytes,
    }


def apply_prompt_and_seed(workflow, options, prompt=None, seed_text=None):
    """Apply only explicitly mapped prompt and seed values to a workflow copy."""
    prepared = copy.deepcopy(workflow)
    prompt_mapping = options.get("prompt")
    if prompt_mapping is not None:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ConfigurationError("Enter a non-empty prompt.")
        if len(prompt) > MAX_PROMPT_LENGTH:
            raise ConfigurationError("The prompt exceeds 20,000 characters.")
        _set_mapped_input(prepared, prompt_mapping, prompt.strip())
    seed_mapping = options.get("seed")
    if seed_mapping is not None:
        try:
            seed = int(seed_text)
        except (TypeError, ValueError) as error:
            raise ConfigurationError("Seed must be an integer.") from error
        if str(seed_text).strip() != str(seed) or not 0 <= seed <= MAX_SEED:
            raise ConfigurationError("Seed must be an integer from 0 to 2^53 - 1.")
        _set_mapped_input(prepared, seed_mapping, seed)
    return prepared


def _set_mapped_input(workflow, mapping, value):
    """Set an input already validated by :func:`load_configuration`."""
    workflow[mapping["node"]]["inputs"][mapping["input"]] = value


def extract_model_metadata(workflow, options_metadata=None):
    """Return credential-free loader/model fields and optional user metadata."""
    models = []
    for node_id, node in workflow.items():
        values = {
            key: node["inputs"][key]
            for key in MODEL_INPUT_NAMES
            if key in node["inputs"]
            and isinstance(node["inputs"][key], (str, int, float))
            and not isinstance(node["inputs"][key], bool)
        }
        if values:
            models.append(
                {"node": node_id, "class_type": node["class_type"], "inputs": values}
            )
    metadata = options_metadata if isinstance(options_metadata, dict) else {}
    # JSON round-tripping bounds metadata to deterministic, non-executable values.
    try:
        metadata = json.loads(json.dumps(metadata, ensure_ascii=False))
    except (TypeError, ValueError) as error:
        raise ConfigurationError("options.metadata must contain JSON values.") from error
    return {"models": models, "options_metadata": metadata}


def select_downloaded_png(downloaded_paths):
    """Select exactly one downloaded PNG and validate its readable raster data.

    Args:
        downloaded_paths: Paths returned by ``ComfyCloudClient.download_outputs``.

    Returns:
        The selected ``Path`` and its complete PNG bytes.

    Raises:
        RuntimeError: If zero or multiple PNGs were downloaded, or the selected
            file cannot be read as a nonempty PNG.
    """
    paths = [Path(path) for path in downloaded_paths]
    png_paths = [path for path in paths if path.suffix.lower() == ".png"]
    if len(png_paths) != 1:
        raise RuntimeError(
            "Expected exactly one downloaded PNG; Cloud returned %d PNG output(s). "
            "No document placement was attempted." % len(png_paths)
        )
    image_path = png_paths[0]
    image_bytes = image_path.read_bytes()
    if not image_bytes or not image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("The downloaded PNG is empty or has an invalid signature.")
    png_pixel_size(image_bytes)
    return image_path, image_bytes


def png_pixel_size(png_bytes):
    """Read PNG IHDR dimensions without importing an imaging toolkit."""
    if len(png_bytes) < 24 or png_bytes[12:16] != b"IHDR":
        raise ValueError("PNG has no readable IHDR dimensions.")
    width, height = struct.unpack(">II", png_bytes[16:24])
    if not width or not height:
        raise ValueError("PNG dimensions must be positive.")
    return width, height


def selected_image_frame(scribus_api):
    """Return only an explicitly selected legacy Scripter image-frame name."""
    selected = scribus_api.getSelectedObject()
    if not selected:
        return None
    if scribus_api.getObjectType(selected) == "ImageFrame":
        return selected
    return None


def place_raster(scribus_api, image_path, confirm_create):
    """Load a raster into the selected image frame or a confirmed new frame.

    No text, vector geometry, page dimensions, scaling modes, or SLA save state
    are changed. The caller must have checked ``haveDoc()`` first.
    """
    frame_name = selected_image_frame(scribus_api)
    if frame_name is not None:
        scribus_api.loadImage(str(image_path), frame_name)
        return {"action": "loaded_selected_frame", "frame": frame_name}

    if not confirm_create():
        return {"action": "not_inserted", "frame": None}
    page_width, page_height = scribus_api.getPageSize()
    top, left, right, bottom = scribus_api.getPageMargins()
    available_width = max(1.0, page_width - left - right)
    available_height = max(1.0, page_height - top - bottom)
    pixel_width, pixel_height = png_pixel_size(Path(image_path).read_bytes())
    frame_width = available_width * 0.75
    frame_height = frame_width * pixel_height / pixel_width
    if frame_height > available_height * 0.75:
        frame_height = available_height * 0.75
        frame_width = frame_height * pixel_width / pixel_height
    x = left + (available_width - frame_width) / 2.0
    y = top + (available_height - frame_height) / 2.0
    requested_name = "Comfy Cloud %s" % _timestamp_for_name()
    frame_name = scribus_api.createImage(x, y, frame_width, frame_height, requested_name)
    if not frame_name:
        raise RuntimeError("Scribus did not create the confirmed image frame.")
    scribus_api.loadImage(str(image_path), frame_name)
    return {"action": "created_and_loaded_frame", "frame": frame_name}


def _timestamp_for_name():
    """Return a filesystem-safe local timestamp."""
    return _datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def build_provenance(configuration, prompt_id, job_metadata, image_bytes):
    """Build sidecar content without API keys, prompt text, or source pixels."""
    return {
        "schema_version": 1,
        "created_at": _datetime.datetime.now(_datetime.timezone.utc).isoformat(),
        "workflow_path": str(configuration["workflow_path"]),
        "workflow_sha256": hashlib.sha256(configuration["workflow_bytes"]).hexdigest(),
        "options_path": (
            str(configuration["options_path"]) if configuration["options_path"] else None
        ),
        "options_sha256": (
            hashlib.sha256(configuration["options_bytes"]).hexdigest()
            if configuration["options_bytes"] is not None
            else None
        ),
        "prompt_id": prompt_id,
        "job_id": prompt_id,
        "model_metadata": extract_model_metadata(
            configuration["workflow"], configuration["options"].get("metadata")
        ),
        "job_metadata": job_metadata,
        "output": {
            "format": "PNG",
            "bytes": len(image_bytes),
            "pixel_size": list(png_pixel_size(image_bytes)),
        },
        "sla_saved_by_script": False,
    }


def write_provenance(sidecar_path, image_path, provenance):
    """Write a new sidecar while preserving an already-downloaded PNG on failure."""
    try:
        with Path(sidecar_path).open("x", encoding="utf-8") as stream:
            json.dump(provenance, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
    except Exception:
        raise RuntimeError(
            "PNG was saved to %s but its provenance sidecar could not be written."
            % image_path
        )


def load_shared_client(workspace):
    """Load the mandated shared client without copying or replacing its code."""
    client_path = (
        Path(workspace)
        / "Scripts"
        / "Common"
        / "comfy-cloud-client"
        / "comfy_cloud_client.py"
    )
    if not client_path.is_file():
        raise RuntimeError("Shared Comfy Cloud client is missing: %s" % client_path)
    spec = importlib.util.spec_from_file_location("workspace_comfy_cloud_client", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the shared Comfy Cloud client.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ComfyCloudClient


def _confirm(scribus_api, title, message):
    """Show a legacy Scripter Yes/No warning and return its explicit answer."""
    return scribus_api.messageBox(
        title,
        message,
        scribus_api.ICON_WARNING,
        scribus_api.BUTTON_YES,
        scribus_api.BUTTON_NO,
    ) == scribus_api.BUTTON_YES


def main(scribus_api=None, client_factory=None, environ=None):
    """Run the interactive Scripter workflow; optional arguments support tests."""
    if scribus_api is None:
        import scribus as scribus_api
    if environ is None:
        environ = os.environ
    try:
        if not scribus_api.haveDoc():
            scribus_api.messageBox("Comfy Cloud", "Open the intended Scribus document first.")
            return False
        workspace_value = environ.get("AI_WORKSPACE")
        if not workspace_value:
            raise ConfigurationError("AI_WORKSPACE is not configured in Scribus.")
        workspace = Path(workspace_value).expanduser().resolve()
        if not workspace.is_dir():
            raise ConfigurationError("AI_WORKSPACE is not a directory: %s" % workspace)
        workflow_name = scribus_api.fileDialog(
            "Choose a local Comfy API workflow JSON", "JSON files (*.json);;All files (*)"
        )
        if not workflow_name:
            return False
        configuration = load_configuration(workflow_name)
        options = configuration["options"]
        prompt = None
        if options.get("prompt") is not None:
            mapping = options["prompt"]
            current = configuration["workflow"][mapping["node"]]["inputs"][mapping["input"]]
            prompt = scribus_api.valueDialog(
                "Comfy Cloud prompt", "Prompt (sent to the paid Cloud service):", str(current)
            )
        seed_text = None
        if options.get("seed") is not None:
            mapping = options["seed"]
            current = configuration["workflow"][mapping["node"]]["inputs"][mapping["input"]]
            seed_text = scribus_api.valueDialog("Comfy Cloud seed", "Integer seed:", str(current))
        prepared = apply_prompt_and_seed(
            configuration["workflow"], options, prompt, seed_text
        )
        source_bytes = None
        source_sha256 = None
        if options.get("source_image") is not None:
            source_name = scribus_api.fileDialog(
                "Choose the source image to upload", "PNG images (*.png);;All files (*)"
            )
            if not source_name:
                return False
            source_path = Path(source_name).expanduser().resolve()
            if not source_path.is_file():
                raise ConfigurationError("Source image does not exist: %s" % source_path)
            if source_path.stat().st_size > MAX_SOURCE_IMAGE_BYTES:
                raise ConfigurationError("Source image exceeds 50 MB.")
            source_bytes = source_path.read_bytes()
            if not source_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ConfigurationError("The source image must be PNG for the shared client.")
            source_sha256 = hashlib.sha256(source_bytes).hexdigest()
        selected_frame = selected_image_frame(scribus_api)
        target_message = (
            "The returned PNG will replace the image in selected frame '%s'." % selected_frame
            if selected_frame
            else "No image frame is explicitly selected; a new frame requires a second confirmation."
        )
        upload_message = (
            "\nThe selected source PNG will be uploaded and retained remotely by Cloud."
            if source_bytes is not None
            else ""
        )
        if not _confirm(
            scribus_api,
            "Paid Comfy Cloud generation",
            "This submits ONE paid Comfy Cloud job. Charges and model availability "
            "depend on your account. Prompt, workflow, and settings leave this device."
            + upload_message
            + "\n"
            + target_message
            + "\nThe SLA will NOT be saved automatically. Continue?",
        ):
            return False
        api_key = environ.get("COMFY_API_KEY", "")
        if not api_key.strip():
            raise ConfigurationError("COMFY_API_KEY is not configured in Scribus.")
        if client_factory is None:
            client_factory = load_shared_client(workspace)
        client = client_factory(api_key)
        if source_bytes is not None:
            uploaded_name = client.upload_file(source_path)
            _set_mapped_input(prepared, options["source_image"], uploaded_name)
        prompt_id = client.submit(prepared)
        job = client.wait_for_job(prompt_id)
        downloaded_paths = client.download_outputs(job, workspace / "Exports" / "Scribus")
        image_path, image_bytes = select_downloaded_png(downloaded_paths)
        sidecar_path = image_path.with_suffix(".provenance.json")
        provenance = build_provenance(configuration, prompt_id, job, image_bytes)
        provenance["source_image_sha256"] = source_sha256
        provenance["placement"] = {"action": "pending", "frame": selected_frame}
        try:
            placement = place_raster(
                scribus_api,
                image_path,
                lambda: _confirm(
                    scribus_api,
                    "Create Comfy Cloud image frame?",
                    "No existing image frame was selected. Create one clearly named "
                    "new frame on the current page and load the generated PNG? "
                    "No text or other layout objects will be changed.",
                ),
            )
        except Exception as error:
            provenance["placement"] = {"action": "failed", "error": str(error)}
            write_provenance(sidecar_path, image_path, provenance)
            raise RuntimeError(
                "The PNG and provenance were saved, but Scribus placement failed: %s" % error
            ) from error
        provenance["placement"] = placement
        write_provenance(sidecar_path, image_path, provenance)
        scribus_api.messageBox(
            "Comfy Cloud complete",
            "PNG: %s\nProvenance: %s\nPlacement: %s\n\n"
            "Inspect placement, resolution, and color. Save the SLA manually if desired."
            % (image_path, sidecar_path, placement["action"]),
        )
        return True
    except Exception as error:
        scribus_api.messageBox(
            "Comfy Cloud error", str(error), getattr(scribus_api, "ICON_CRITICAL", 0)
        )
        return False


if __name__ == "__main__":
    main()
