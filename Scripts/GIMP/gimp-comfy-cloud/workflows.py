"""Load and validate bundled and workspace ComfyUI workflow catalogs."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
import json
import os
from pathlib import Path
import re
from typing import Any

from comfy_cloud import ComfyCloudError, GenerationSettings, prepare_workflow


def prepare_catalog_workflow(
    workflow: dict[str, Any], settings: GenerationSettings
) -> dict[str, Any]:
    """Prepare either a legacy graph or a recognized modern adapter graph.

    Exact adapted modern signatures select the modern preparer because those graphs
    deliberately use FLUX-specific nodes that the legacy checkpoint-only preparer
    rejects. Legacy preparation remains unchanged for bundled and existing workflows.
    """
    from modern_workflows import is_modern_workflow, prepare_modern_workflow

    if is_modern_workflow(workflow):
        return prepare_modern_workflow(workflow, settings)
    return prepare_workflow(workflow, settings)


_IDENTIFIER = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
_EDITOR_WIDGETS = {
    "CheckpointLoaderSimple": ("ckpt_name",),
    "KSampler": (
        "seed",
        "control_after_generate",
        "steps",
        "cfg",
        "sampler_name",
        "scheduler",
        "denoise",
    ),
    "CLIPTextEncode": ("text",),
    "EmptyLatentImage": ("width", "height", "batch_size"),
    "LoadImage": ("image", "upload"),
    "LoadImageMask": ("image", "channel", "upload"),
    "VAEEncode": (),
    "VAEEncodeForInpaint": ("grow_mask_by",),
    "VAEDecode": (),
    "SaveImage": ("filename_prefix",),
    "SaveImageWebsocket": (),
}
_EXECUTABLE_NODES = frozenset(_EDITOR_WIDGETS)
_EDITOR_INPUTS = {
    "CheckpointLoaderSimple": (),
    "KSampler": ("model", "positive", "negative", "latent_image"),
    "CLIPTextEncode": ("clip",),
    "EmptyLatentImage": (),
    "LoadImage": (),
    "LoadImageMask": (),
    "VAEEncode": ("pixels", "vae"),
    "VAEEncodeForInpaint": ("pixels", "vae", "mask"),
    "VAEDecode": ("samples", "vae"),
    "SaveImage": ("images",),
    "SaveImageWebsocket": ("images",),
}


@dataclass(frozen=True)
class WorkflowDefaults:
    """Contain generation-control defaults associated with one workflow."""

    width: int = 1024
    height: int = 1024
    seed: int = 0
    random_seed: bool = True
    steps: int = 20
    cfg: float = 7.0
    sampler_name: str = "euler"
    scheduler: str = "normal"
    denoise: float = 1.0


@dataclass(frozen=True)
class WorkflowDefinition:
    """Describe one validated workflow, its provenance, and interface defaults."""

    identifier: str
    name: str
    description: str
    defaults: WorkflowDefaults
    workflow: dict[str, Any] = field(repr=False, compare=False)
    image_to_image: bool = False
    inpainting: bool = False
    source_label: str = "Bundled workflows"
    version: str = "1"


def _read_json(path: Path, description: str) -> Any:
    """Read one UTF-8 JSON file with a safe, contextual error message."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ComfyCloudError(f"Could not load {description}: {error}") from None


def _text(value: Any, label: str, maximum: int) -> str:
    """Validate a nonempty catalog string and return its trimmed value."""
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ComfyCloudError(f"The workflow catalog {label} is invalid.")
    return value.strip()


def _latent_encoder_type(workflow: dict[str, Any]) -> str | None:
    """Return the sampler's supported VAE encoder type, if present."""
    sampler = next(
        (
            node
            for node in workflow.values()
            if isinstance(node, dict) and node.get("class_type") == "KSampler"
        ),
        None,
    )
    if not isinstance(sampler, dict) or not isinstance(sampler.get("inputs"), dict):
        return None
    reference = sampler["inputs"].get("latent_image")
    if not isinstance(reference, list) or len(reference) != 2:
        return None
    latent = workflow.get(str(reference[0]), {})
    if not isinstance(latent, dict):
        return None
    encoder_type = latent.get("class_type")
    return (
        encoder_type if encoder_type in {"VAEEncode", "VAEEncodeForInpaint"} else None
    )


def _uses_image_input(workflow: dict[str, Any]) -> bool:
    """Return whether a legacy or modern graph receives a source-layer image."""
    if _latent_encoder_type(workflow) is not None:
        return True
    modern_inputs = {"ReferenceMultiLatent", "InpaintModelConditioning"}
    return any(
        isinstance(node, dict) and node.get("class_type") in modern_inputs
        for node in workflow.values()
    )


def _uses_inpainting(workflow: dict[str, Any]) -> bool:
    """Return whether a legacy or modern graph receives a selection mask."""
    if _latent_encoder_type(workflow) == "VAEEncodeForInpaint":
        return True
    return any(
        isinstance(node, dict)
        and node.get("class_type") == "InpaintModelConditioning"
        for node in workflow.values()
    )


def _api_workflow_defaults(workflow: dict[str, Any]) -> WorkflowDefaults:
    """Derive exposed controls from an API graph's current node inputs."""
    return WorkflowDefaults(
        width=_node_widget_default(workflow, "EmptyLatentImage", "width", 1024),
        height=_node_widget_default(workflow, "EmptyLatentImage", "height", 1024),
        steps=_node_widget_default(workflow, "KSampler", "steps", 20),
        cfg=_node_widget_default(workflow, "KSampler", "cfg", 7.0),
        sampler_name=_node_widget_default(
            workflow, "KSampler", "sampler_name", "euler"
        ),
        scheduler=_node_widget_default(workflow, "KSampler", "scheduler", "normal"),
        denoise=_node_widget_default(workflow, "KSampler", "denoise", 1.0),
    )


def _load_definition(entry: Any, plugin_dir: Path) -> WorkflowDefinition:
    """Validate and load one bundled catalog entry from a safe local path."""
    if not isinstance(entry, dict):
        raise ComfyCloudError("Each workflow catalog entry must be an object.")

    identifier = _text(entry.get("id"), "identifier", 64)
    if not _IDENTIFIER.fullmatch(identifier):
        raise ComfyCloudError(f"The workflow identifier '{identifier}' is invalid.")
    name = _text(entry.get("name"), "name", 100)
    description = _text(entry.get("description"), "description", 500)
    version = _text(entry.get("version", "1"), "version", 64)
    filename = _text(entry.get("file"), "filename", 255)
    if Path(filename).name != filename or not filename.endswith(".json"):
        raise ComfyCloudError(
            f"The workflow '{name}' must reference a JSON file in the plugin directory."
        )

    raw_defaults = entry.get("defaults", {})
    if not isinstance(raw_defaults, dict):
        raise ComfyCloudError(f"The workflow '{name}' has invalid defaults.")
    allowed_defaults = set(WorkflowDefaults.__dataclass_fields__)
    if set(raw_defaults) - allowed_defaults:
        raise ComfyCloudError(f"The workflow '{name}' has unknown default settings.")
    try:
        defaults = WorkflowDefaults(**raw_defaults)
    except TypeError:
        raise ComfyCloudError(f"The workflow '{name}' has invalid defaults.") from None
    if type(defaults.random_seed) is not bool:
        raise ComfyCloudError(
            f"The workflow '{name}' has an invalid random-seed default."
        )

    workflow = _read_json(plugin_dir / filename, f"the workflow '{name}'")
    if not isinstance(workflow, dict):
        raise ComfyCloudError(f"The workflow '{name}' must contain a JSON object.")

    validation_settings = GenerationSettings(
        positive_prompt="Workflow validation",
        width=defaults.width,
        height=defaults.height,
        seed=defaults.seed,
        steps=defaults.steps,
        cfg=defaults.cfg,
        sampler_name=defaults.sampler_name,
        scheduler=defaults.scheduler,
        denoise=defaults.denoise,
        input_image=(
            "workflow-validation.png" if _uses_image_input(workflow) else None
        ),
        input_mask=("mask-validation.png" if _uses_inpainting(workflow) else None),
    )
    try:
        prepare_workflow(workflow, validation_settings)
    except ComfyCloudError as error:
        raise ComfyCloudError(f"The workflow '{name}' is invalid: {error}") from None

    return WorkflowDefinition(
        identifier,
        name,
        description,
        defaults,
        workflow,
        _uses_image_input(workflow),
        _uses_inpainting(workflow),
        version=version,
    )


def _editor_widgets(node: dict[str, Any], node_type: str) -> dict[str, Any]:
    """Return the fixed widget mapping for one supported editor node."""
    values = node.get("widgets_values")
    names = _EDITOR_WIDGETS[node_type]
    if values is None and not names:
        return {}
    if not isinstance(values, list) or len(values) != len(names):
        raise ComfyCloudError(f"The {node_type} widgets are not supported.")
    return dict(zip(names, values))


def convert_editor_workflow(
    document: dict[str, Any],
) -> tuple[dict[str, Any], WorkflowDefaults]:
    """Convert the supported text, image-to-image, and inpainting editor subsets.

    Only the node types understood by this plugin are converted. Both SaveImage
    and SaveImageWebsocket outputs are accepted, and unlinked widget descriptors
    in current editor documents are validated and ignored. Unconnected MarkdownNote
    annotations are ignored; unknown or bypassed executable nodes, unexpected
    widgets, and inconsistent links are rejected. This deliberately narrow converter
    avoids pretending to support arbitrary custom-node graphs.

    Args:
        document: A saved ComfyUI editor-format workflow.

    Returns:
        The API-format graph and defaults derived from its widgets. Random seed
        remains enabled so selecting a saved graph cannot reuse a stale seed.

    Raises:
        ComfyCloudError: If the document is outside the supported subset.
    """
    raw_nodes = document.get("nodes")
    raw_links = document.get("links")
    if not isinstance(raw_nodes, list) or not isinstance(raw_links, list):
        raise ComfyCloudError("The editor workflow has invalid nodes or links.")

    nodes: dict[int, dict[str, Any]] = {}
    for node in raw_nodes:
        if not isinstance(node, dict):
            raise ComfyCloudError("The editor workflow contains an invalid node.")
        node_id = node.get("id")
        if type(node_id) is not int or node_id < 0 or node_id in nodes:
            raise ComfyCloudError("The editor workflow has invalid node identifiers.")
        node_type = node.get("type")
        if node_type == "MarkdownNote":
            if node.get("inputs") or node.get("outputs"):
                raise ComfyCloudError("Connected annotation nodes are not supported.")
            continue
        if node_type not in _EXECUTABLE_NODES or node.get("mode", 0) != 0:
            raise ComfyCloudError(
                "The workflow contains unknown or bypassed executable nodes."
            )
        nodes[node_id] = node

    expected_counts = {
        "CheckpointLoaderSimple": 1,
        "KSampler": 1,
        "CLIPTextEncode": 2,
        "VAEDecode": 1,
    }
    for node_type, expected in expected_counts.items():
        actual = sum(node.get("type") == node_type for node in nodes.values())
        if actual != expected:
            raise ComfyCloudError(
                f"The workflow must contain {expected} {node_type} node(s)."
            )
    latent_types = (
        "EmptyLatentImage",
        "LoadImage",
        "LoadImageMask",
        "VAEEncode",
        "VAEEncodeForInpaint",
    )
    type_counts = {
        node_type: sum(node.get("type") == node_type for node in nodes.values())
        for node_type in latent_types
    }
    expected_modes = {
        "text": (1, 0, 0, 0, 0),
        "image": (0, 1, 0, 1, 0),
        "inpaint": (0, 1, 1, 0, 1),
    }
    counts = tuple(type_counts[node_type] for node_type in latent_types)
    mode = next(
        (name for name, expected in expected_modes.items() if counts == expected),
        None,
    )
    if mode is None:
        raise ComfyCloudError(
            "The workflow must use EmptyLatentImage, LoadImage with VAEEncode, "
            "or LoadImage plus LoadImageMask with VAEEncodeForInpaint."
        )
    output_count = sum(
        node.get("type") in {"SaveImage", "SaveImageWebsocket"}
        for node in nodes.values()
    )
    if output_count != 1:
        raise ComfyCloudError(
            "The workflow must contain one SaveImage or SaveImageWebsocket node."
        )

    links: dict[int, tuple[int, int, int]] = {}
    for link in raw_links:
        if not isinstance(link, list) or len(link) != 6:
            raise ComfyCloudError("The editor workflow contains an invalid link.")
        link_id, origin, origin_slot, target = link[:4]
        if any(type(value) is not int or value < 0 for value in link[:5]):
            raise ComfyCloudError("The editor workflow has invalid link identifiers.")
        if link_id in links or origin not in nodes or target not in nodes:
            raise ComfyCloudError("The editor workflow has inconsistent links.")
        links[link_id] = (origin, origin_slot, target)

    graph: dict[str, Any] = {}
    by_type: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for node_id, node in nodes.items():
        node_type = node["type"]
        by_type.setdefault(node_type, []).append((node_id, node))
        raw_inputs = node.get("inputs")
        expected_inputs = _EDITOR_INPUTS[node_type]
        if not isinstance(raw_inputs, list):
            raise ComfyCloudError(f"The {node_type} inputs are not supported.")
        socket_inputs = []
        names = set()
        for item in raw_inputs:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                raise ComfyCloudError(f"The {node_type} inputs are not supported.")
            name = item["name"]
            if name in names:
                raise ComfyCloudError(f"The {node_type} inputs are not supported.")
            names.add(name)
            if "widget" in item:
                widget = item["widget"]
                if (
                    name not in _EDITOR_WIDGETS[node_type]
                    or item.get("link") is not None
                    or not isinstance(widget, dict)
                    or widget.get("name") != name
                ):
                    raise ComfyCloudError(f"The {node_type} inputs are not supported.")
            elif name in expected_inputs:
                socket_inputs.append(item)
            else:
                raise ComfyCloudError(f"The {node_type} inputs are not supported.")
        if {item["name"] for item in socket_inputs} != set(expected_inputs):
            raise ComfyCloudError(f"The {node_type} inputs are not supported.")
        inputs = _editor_widgets(node, node_type)
        if node_type in {"LoadImage", "LoadImageMask"}:
            inputs.pop("upload")
        for item in socket_inputs:
            link_id = item.get("link")
            if type(link_id) is not int or link_id not in links:
                raise ComfyCloudError(f"The {node_type} inputs must all be linked.")
            origin, origin_slot, target = links[link_id]
            if target != node_id:
                raise ComfyCloudError("An editor link points to the wrong input.")
            inputs[item["name"]] = [str(origin), origin_slot]
        graph[str(node_id)] = {"class_type": node_type, "inputs": inputs}

    if len(links) != sum(len(_EDITOR_INPUTS[node["type"]]) for node in nodes.values()):
        raise ComfyCloudError("The workflow has unsupported additional links.")

    def only(node_type: str) -> tuple[int, dict[str, Any]]:
        return by_type[node_type][0]

    checkpoint_id, _ = only("CheckpointLoaderSimple")
    sampler_id, sampler = only("KSampler")
    decode_id, _ = only("VAEDecode")
    latent_type = {
        "text": "EmptyLatentImage",
        "image": "VAEEncode",
        "inpaint": "VAEEncodeForInpaint",
    }[mode]
    latent_id, latent = only(latent_type)
    output_type = "SaveImage" if "SaveImage" in by_type else "SaveImageWebsocket"
    save = graph[str(only(output_type)[0])]
    decode = graph[str(decode_id)]
    sampler_inputs = graph[str(sampler_id)]["inputs"]
    expected_links = (
        (sampler_inputs["model"], checkpoint_id, 0),
        (sampler_inputs["latent_image"], latent_id, 0),
        (decode["inputs"]["samples"], sampler_id, 0),
        (decode["inputs"]["vae"], checkpoint_id, 2),
        (save["inputs"]["images"], decode_id, 0),
    )
    if mode != "text":
        load_id, _ = only("LoadImage")
        expected_links += (
            (graph[str(latent_id)]["inputs"]["pixels"], load_id, 0),
            (graph[str(latent_id)]["inputs"]["vae"], checkpoint_id, 2),
        )
    if mode == "inpaint":
        mask_id, _ = only("LoadImageMask")
        expected_links += ((graph[str(latent_id)]["inputs"]["mask"], mask_id, 0),)
    if any(
        reference != [str(node_id), slot] for reference, node_id, slot in expected_links
    ):
        raise ComfyCloudError("The workflow nodes have unsupported connections.")

    prompt_nodes = []
    for input_name in ("positive", "negative"):
        reference = sampler_inputs[input_name]
        prompt_id = int(reference[0])
        prompt_node = nodes[prompt_id]
        if prompt_node["type"] != "CLIPTextEncode":
            raise ComfyCloudError(f"The KSampler {input_name} input is unsupported.")
        if graph[str(prompt_id)]["inputs"]["clip"] != [str(checkpoint_id), 1]:
            raise ComfyCloudError("A prompt is not connected to the checkpoint CLIP.")
        prompt_nodes.append(prompt_id)
    if len(set(prompt_nodes)) != 2:
        raise ComfyCloudError("Positive and negative prompts must use separate nodes.")

    sampler_values = sampler["widgets_values"]
    latent_values = [] if mode != "text" else latent["widgets_values"]
    defaults = WorkflowDefaults(
        width=1024 if mode != "text" else latent_values[0],
        height=1024 if mode != "text" else latent_values[1],
        seed=sampler_values[0],
        random_seed=True,
        steps=sampler_values[2],
        cfg=sampler_values[3],
        sampler_name=sampler_values[4],
        scheduler=sampler_values[5],
        denoise=sampler_values[6],
    )
    validation = GenerationSettings(
        positive_prompt="Workflow validation",
        width=defaults.width,
        height=defaults.height,
        seed=defaults.seed,
        steps=defaults.steps,
        cfg=defaults.cfg,
        sampler_name=defaults.sampler_name,
        scheduler=defaults.scheduler,
        denoise=defaults.denoise,
        input_image="workflow-validation.png" if mode != "text" else None,
        input_mask="mask-validation.png" if mode == "inpaint" else None,
    )
    prepare_workflow(graph, validation)
    return graph, defaults


def _cloud_description(workflow: dict[str, Any], source_format: str) -> str:
    """Describe the privacy-relevant input mode of a Cloud graph."""
    if _uses_inpainting(workflow):
        return (
            f"Saved in Comfy Cloud; inpainting {source_format} workflow. The active "
            "layer and selection mask are uploaded when you generate."
        )
    if _uses_image_input(workflow):
        return (
            f"Saved in Comfy Cloud; image-to-image {source_format} workflow. The "
            "active layer is uploaded when you generate."
        )
    return f"Saved in Comfy Cloud; compatible text-to-image {source_format} workflow."


def workflow_from_cloud_document(name: str, document: Any) -> WorkflowDefinition:
    """Validate one Cloud document and return a remote workflow definition.

    API-format documents are accepted directly. Editor-format documents must fit
    the deliberately supported text/image-to-image subsets. Neither submits a job.

    Args:
        name: Display name supplied by the Cloud workflow record.
        document: Decoded ``workflow_json`` content.

    Raises:
        ComfyCloudError: If the name, document, graph, or defaults are unsupported.
    """
    display_name = _text(name, "name", 100)
    if not isinstance(document, dict):
        raise ComfyCloudError("The saved workflow content must be a JSON object.")
    if "nodes" in document or "links" in document:
        from modern_workflows import modern_workflow_definition

        try:
            definition = modern_workflow_definition(display_name, document)
        except ComfyCloudError:
            graph, defaults = convert_editor_workflow(document)
        else:
            return replace(definition, version="Latest saved content")
        description = _cloud_description(graph, "editor")
    else:
        graph = document
        defaults = _api_workflow_defaults(document)
        description = _cloud_description(document, "API")
        validation = GenerationSettings(
            positive_prompt="Workflow validation",
            width=defaults.width,
            height=defaults.height,
            seed=defaults.seed,
            steps=defaults.steps,
            cfg=defaults.cfg,
            sampler_name=defaults.sampler_name,
            scheduler=defaults.scheduler,
            denoise=defaults.denoise,
            input_image=(
                "workflow-validation.png" if _uses_image_input(graph) else None
            ),
            input_mask=("mask-validation.png" if _uses_inpainting(graph) else None),
        )
        prepare_catalog_workflow(graph, validation)
    return WorkflowDefinition(
        display_name,
        display_name,
        description,
        defaults,
        graph,
        _uses_image_input(graph),
        _uses_inpainting(graph),
        source_label="Comfy Cloud",
        version="Latest saved content",
    )


def _node_widget_default(
    workflow: dict[str, Any], class_type: str, name: str, fallback: Any
) -> Any:
    """Read one scalar API-graph input used for remote generation defaults."""
    nodes = [
        node
        for node in workflow.values()
        if isinstance(node, dict) and node.get("class_type") == class_type
    ]
    if len(nodes) != 1 or not isinstance(nodes[0].get("inputs"), dict):
        return fallback
    return nodes[0]["inputs"].get(name, fallback)


def load_workflow_catalog(plugin_dir: Path) -> tuple[WorkflowDefinition, ...]:
    """Load all packaged workflows and reject malformed or duplicate entries.

    Args:
        plugin_dir: Directory containing ``workflows.json`` and its JSON files.

    Returns:
        A nonempty tuple in the display order defined by the catalog.

    Raises:
        ComfyCloudError: If the catalog, defaults, paths, or workflows are invalid.
    """
    catalog = _read_json(plugin_dir / "workflows.json", "the workflow catalog")
    if not isinstance(catalog, dict) or set(catalog) != {"workflows"}:
        raise ComfyCloudError("The workflow catalog must contain only 'workflows'.")
    entries = catalog["workflows"]
    if not isinstance(entries, list) or not entries:
        raise ComfyCloudError(
            "The workflow catalog must contain at least one workflow."
        )

    definitions = tuple(_load_definition(entry, plugin_dir) for entry in entries)
    identifiers = [definition.identifier for definition in definitions]
    names = [definition.name for definition in definitions]
    if len(set(identifiers)) != len(identifiers) or len(set(names)) != len(names):
        raise ComfyCloudError("Workflow identifiers and names must be unique.")
    return definitions


def _workspace_definition(
    entry: Any, directory: Path, application: str, backend: str = "cloud"
) -> WorkflowDefinition:
    """Load one backend-specific manifest entry without escaping its directory."""
    if not isinstance(entry, dict) or set(entry) - {
        "id",
        "name",
        "description",
        "file",
        "version",
        "defaults",
    }:
        raise ComfyCloudError(
            f"The workspace {application} catalog contains an invalid entry."
        )
    identifier = _text(entry.get("id"), "identifier", 64)
    if not _IDENTIFIER.fullmatch(identifier):
        raise ComfyCloudError(f"The workflow identifier '{identifier}' is invalid.")
    name = _text(entry.get("name"), "name", 100)
    description = _text(entry.get("description"), "description", 500)
    version = _text(entry.get("version"), "version", 64)
    filename = _text(entry.get("file"), "filename", 255)
    if Path(filename).name != filename or not filename.endswith(".json"):
        raise ComfyCloudError(
            f"The workspace workflow '{name}' must reference a JSON file beside "
            "its manifest."
        )
    root = directory.resolve()
    path = (directory / filename).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        raise ComfyCloudError(
            f"The workspace workflow '{name}' resolves outside its catalog directory."
        ) from None

    document = _read_json(path, f"the workspace workflow '{name}'")
    if not isinstance(document, dict):
        raise ComfyCloudError(
            f"The workspace workflow '{name}' must contain a JSON object."
        )
    if "nodes" in document or "links" in document:
        from modern_workflows import convert_modern_editor_workflow

        try:
            graph, defaults = convert_modern_editor_workflow(document)
            source_format = "modern editor"
        except ComfyCloudError:
            graph, defaults = convert_editor_workflow(document)
            source_format = "editor"
    else:
        graph = document
        defaults = _api_workflow_defaults(document)
        source_format = "API"

    raw_defaults = entry.get("defaults", {})
    if not isinstance(raw_defaults, dict):
        raise ComfyCloudError(f"The workspace workflow '{name}' has invalid defaults.")
    try:
        defaults = replace(defaults, **raw_defaults)
    except TypeError:
        raise ComfyCloudError(
            f"The workspace workflow '{name}' has unknown default settings."
        ) from None
    if type(defaults.random_seed) is not bool:
        raise ComfyCloudError(
            f"The workspace workflow '{name}' has an invalid random-seed default."
        )
    validation = GenerationSettings(
        positive_prompt="Workflow validation",
        width=defaults.width,
        height=defaults.height,
        seed=defaults.seed,
        steps=defaults.steps,
        cfg=defaults.cfg,
        sampler_name=defaults.sampler_name,
        scheduler=defaults.scheduler,
        denoise=defaults.denoise,
        input_image="workflow-validation.png" if _uses_image_input(graph) else None,
        input_mask="mask-validation.png" if _uses_inpainting(graph) else None,
    )
    try:
        prepare_catalog_workflow(graph, validation)
    except ComfyCloudError as error:
        raise ComfyCloudError(
            f"The workspace workflow '{name}' is invalid: {error}"
        ) from None
    if backend == "local":
        runtime_id = f"local-{application.lower()}-{identifier}"
        source_label = f"ComfyUI Local — {application}"
        catalog_note = (
            f"Local ComfyUI {source_format}-format workflow; catalog loading and "
            "generation do not contact Comfy Cloud."
        )
    else:
        runtime_id = f"workspace-{application.lower()}-{identifier}"
        source_label = f"Workspace — {application}"
        catalog_note = (
            f"Local {source_format}-format workflow; no files are uploaded to the "
            "saved Cloud library by catalog loading."
        )
    return WorkflowDefinition(
        runtime_id,
        name,
        f"{description} {catalog_note}",
        defaults,
        graph,
        _uses_image_input(graph),
        _uses_inpainting(graph),
        source_label=source_label,
        version=version,
    )


def load_workspace_workflow_catalog(
    workspace: Path | None = None, backend: str = "cloud"
) -> tuple[WorkflowDefinition, ...]:
    """Load optional GIMP/Shared manifests for Cloud or local execution.

    Missing ``AI_WORKSPACE``, workspace directories, or manifests produce an empty
    catalog. Existing manifests are strict: malformed entries, unsafe paths, duplicate
    identifiers, invalid defaults, and unsupported graphs reject the selected catalog.
    Cloud keeps its established Comfy-Cloud location and metadata; local reads only
    ComfyUI-Local and receives distinct runtime identifiers and source labels.

    Args:
        workspace: Optional workspace root, primarily for isolated tests. When omitted,
            ``AI_WORKSPACE`` identifies the root in GIMP's own process environment.
        backend: Either ``cloud`` or ``local``.

    Returns:
        Validated GIMP entries followed by Shared entries, in manifest order.

    Raises:
        ComfyCloudError: If an existing manifest or referenced workflow is invalid.
        ValueError: If the backend is unknown.
    """
    if backend not in {"cloud", "local"}:
        raise ValueError("Workflow catalog backend must be 'cloud' or 'local'.")
    if workspace is None:
        workspace_value = os.environ.get("AI_WORKSPACE")
        if not workspace_value:
            return ()
        workspace = Path(workspace_value).expanduser().resolve()
    catalog_name = "Comfy-Cloud" if backend == "cloud" else "ComfyUI-Local"
    catalog_root = workspace / "Workflows" / catalog_name
    if not catalog_root.is_dir():
        return ()

    definitions = []
    for application in ("GIMP", "Shared"):
        directory = catalog_root / application
        manifest = directory / "workflows.json"
        if not manifest.is_file():
            continue
        catalog = _read_json(manifest, f"the workspace {application} workflow catalog")
        if (
            not isinstance(catalog, dict)
            or set(catalog) != {"schema_version", "workflows"}
            or type(catalog.get("schema_version")) is not int
            or catalog["schema_version"] != 1
            or not isinstance(catalog["workflows"], list)
        ):
            raise ComfyCloudError(
                f"The workspace {application} catalog must contain schema_version 1 "
                "and a workflows list."
            )
        definitions.extend(
            _workspace_definition(entry, directory, application, backend)
            for entry in catalog["workflows"]
        )
    identifiers = [definition.identifier for definition in definitions]
    if len(set(identifiers)) != len(identifiers):
        raise ComfyCloudError("Workspace workflow identifiers must be unique.")
    return tuple(definitions)


def load_local_workflow_catalog(
    workspace: Path | None = None,
) -> tuple[WorkflowDefinition, ...]:
    """Load only the local ComfyUI GIMP and Shared workflow catalogs.

    Args:
        workspace: Optional workspace root used by isolated tests.

    Returns:
        Local workflow definitions, excluding all bundled and Cloud definitions.
    """
    return load_workspace_workflow_catalog(workspace, backend="local")
