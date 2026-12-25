"""Adapt the three vendored modern ComfyUI editor graphs for GIMP.

This is intentionally not a general editor-to-API converter. A canonical JSON
fingerprint selects one exact official snapshot, then a template-specific adapter
flattens its executable graph. FLUX3 prompt-upsampling branches are omitted so the
user's prompt reaches ``CLIPTextEncode`` directly. No function in this module
performs network I/O or submits a Cloud job.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import secrets
from typing import Any

from comfy_cloud import ComfyCloudError, GenerationSettings
from workflows import WorkflowDefinition, WorkflowDefaults

_TEXT_TO_IMAGE = "text-to-image"
_IMAGE_TO_IMAGE = "image-to-image"
_INPAINTING = "inpainting"

# SHA-256 of canonical parsed JSON, not of formatting-sensitive source bytes.
# Cloud reorders editor nodes/links and normalizes UI metadata on save. Each exact
# Cloud-normalized representation is allowlisted separately; semantic edits and
# other resaved variants remain rejected instead of receiving fuzzy recognition.
_OFFICIAL_GRAPHS = {
    "ec3d86f05ddef8fd8959157557f75e0343b0dea30c5af373efae57195424519f": (
        _TEXT_TO_IMAGE,
        "e8f30439-267f-45de-b260-db0d114b2c85",
    ),
    "c32bfe5f20fc5c30a2643fd7502a9b29bcca55c57f403ed310237bfd98591693": (
        _TEXT_TO_IMAGE,
        "e8f30439-267f-45de-b260-db0d114b2c85",
    ),
    "68f644cf2289cfd1e2b2d3351ef50f23c5249a5baf98fa1fdfb53ce88cad1c3f": (
        _IMAGE_TO_IMAGE,
        "f741a5bb-6419-4fc2-acb7-ac98d5133cb0",
    ),
    "bf74f8a5c39b561ac0a2f7aa9a0af4b27bd3811a7bc40e64f9cfaa920b0973d0": (
        _IMAGE_TO_IMAGE,
        "f741a5bb-6419-4fc2-acb7-ac98d5133cb0",
    ),
    "c2e55161608aba2b48eb2bebea0046e256153e1bcb8469d46b354c10d0e0ada7": (
        _INPAINTING,
        "551d82b0-b1fb-483a-a5ea-564bdb813625",
    ),
    "dcd03a246949e869f8a1c80b325e76488df9f326cd3f03596a56860baab74879": (
        _INPAINTING,
        "551d82b0-b1fb-483a-a5ea-564bdb813625",
    ),
}

# These signatures also constrain preparation to graphs emitted by this module.
_ADAPTED_SIGNATURES = {
    _TEXT_TO_IMAGE: {
        "1": "UNETLoader",
        "2": "CLIPLoader",
        "3": "VAELoader",
        "4": "CLIPTextEncode",
        "5": "CLIPTextEncode",
        "6": "EmptyFlux2LatentImage",
        "7": "KSampler",
        "8": "VAEDecode",
        "9": "SaveImage",
    },
    _IMAGE_TO_IMAGE: {
        "2": "CLIPLoader",
        "3": "VAELoader",
        "4": "CLIPTextEncode",
        "7": "KSampler",
        "8": "VAEDecode",
        "9": "SaveImage",
        "17": "ReferenceMultiLatent",
        "54": "LoadImage",
        "58": "CLIPTextEncode",
        "59": "UNETLoader",
        "60": "GetImageSize",
        "61": "ImageScale",
    },
    _INPAINTING: {
        "3": "KSampler",
        "8": "VAEDecode",
        "9": "SaveImage",
        "17": "LoadImage",
        "18": "LoadImageMask",
        "23": "CLIPTextEncode",
        "26": "FluxGuidance",
        "31": "UNETLoader",
        "32": "VAELoader",
        "34": "DualCLIPLoader",
        "38": "InpaintModelConditioning",
        "39": "DifferentialDiffusion",
        "46": "ConditioningZeroOut",
    },
}

_ADAPTED_LINKS = {
    _TEXT_TO_IMAGE: {
        ("4", "clip"): ["2", 0],
        ("5", "clip"): ["2", 0],
        ("7", "model"): ["1", 0],
        ("7", "positive"): ["4", 0],
        ("7", "negative"): ["5", 0],
        ("7", "latent_image"): ["6", 0],
        ("8", "samples"): ["7", 0],
        ("8", "vae"): ["3", 0],
        ("9", "images"): ["8", 0],
    },
    _IMAGE_TO_IMAGE: {
        ("4", "clip"): ["2", 0],
        ("7", "model"): ["59", 0],
        ("7", "positive"): ["17", 0],
        ("7", "negative"): ["17", 1],
        ("7", "latent_image"): ["17", 2],
        ("8", "samples"): ["7", 0],
        ("8", "vae"): ["3", 0],
        ("9", "images"): ["61", 0],
        ("17", "positive"): ["4", 0],
        ("17", "negative"): ["58", 0],
        ("17", "vae"): ["3", 0],
        ("17", "images.image0"): ["54", 0],
        ("58", "clip"): ["2", 0],
        ("60", "image"): ["54", 0],
        ("61", "image"): ["8", 0],
        ("61", "width"): ["60", 0],
        ("61", "height"): ["60", 1],
    },
    _INPAINTING: {
        ("3", "model"): ["39", 0],
        ("3", "positive"): ["38", 0],
        ("3", "negative"): ["38", 1],
        ("3", "latent_image"): ["38", 2],
        ("8", "samples"): ["3", 0],
        ("8", "vae"): ["32", 0],
        ("9", "images"): ["8", 0],
        ("23", "clip"): ["34", 0],
        ("26", "conditioning"): ["23", 0],
        ("38", "positive"): ["26", 0],
        ("38", "negative"): ["46", 0],
        ("38", "vae"): ["32", 0],
        ("38", "pixels"): ["17", 0],
        ("38", "mask"): ["18", 0],
        ("39", "model"): ["31", 0],
        ("46", "conditioning"): ["23", 0],
    },
}

_CONTROLS = {
    _TEXT_TO_IMAGE: {"positive": "4", "negative": "5", "sampler": "7"},
    _IMAGE_TO_IMAGE: {"positive": "4", "negative": "58", "sampler": "7"},
    _INPAINTING: {"positive": "23", "sampler": "3"},
}


def _fail(message: str) -> None:
    """Raise the plugin's established safe workflow error."""
    raise ComfyCloudError(message)


def _node(document: dict[str, Any], node_id: int, node_type: str) -> dict[str, Any]:
    """Return one editor node after checking its exact id and type."""
    matches = [
        node
        for node in document.get("nodes", [])
        if isinstance(node, dict) and node.get("id") == node_id
    ]
    if len(matches) != 1 or matches[0].get("type") != node_type:
        _fail(f"The official workflow node {node_id} ({node_type}) is missing.")
    return matches[0]


def _widgets(node: dict[str, Any], count: int) -> list[Any]:
    """Return an exact-length editor widget list."""
    values = node.get("widgets_values")
    if not isinstance(values, list) or len(values) != count:
        _fail(f"The official {node.get('type')} widgets are malformed.")
    return values


def _subgraph(document: dict[str, Any], subgraph_id: str) -> dict[str, Any]:
    """Return the sole official subgraph definition used by an adapter."""
    definitions = document.get("definitions")
    subgraphs = definitions.get("subgraphs") if isinstance(definitions, dict) else None
    if not isinstance(subgraphs, list):
        _fail("The official workflow has no valid subgraph definitions.")
    matches = [
        subgraph
        for subgraph in subgraphs
        if isinstance(subgraph, dict) and subgraph.get("id") == subgraph_id
    ]
    if len(matches) != 1:
        _fail("The official workflow subgraph is missing.")
    return matches[0]


def _official_kind(document: Any) -> str:
    """Identify an exact vendored or observed Cloud-normalized editor snapshot."""
    if not isinstance(document, dict):
        _fail("The modern workflow must be a JSON object.")
    try:
        canonical = json.dumps(
            document,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError):
        _fail("The modern workflow is not canonicalizable JSON.")
    fingerprint = hashlib.sha256(canonical).hexdigest()
    selected = _OFFICIAL_GRAPHS.get(fingerprint)
    if selected is None:
        _fail("The editor workflow is not an exact supported official snapshot.")
    kind, document_id = selected
    if document.get("id") != document_id:
        _fail("The official workflow fingerprint and identifier disagree.")
    return kind


def _loader(node: dict[str, Any], names: tuple[str, ...]) -> dict[str, Any]:
    """Build API inputs for an official model loader."""
    return dict(zip(names, _widgets(node, len(names))))


def _sampler_inputs(node: dict[str, Any]) -> dict[str, Any]:
    """Read the official seven KSampler widgets in editor order."""
    seed, _control, steps, cfg, sampler, scheduler, denoise = _widgets(node, 7)
    return {
        "seed": seed,
        "steps": steps,
        "cfg": cfg,
        "sampler_name": sampler,
        "scheduler": scheduler,
        "denoise": denoise,
    }


def _defaults(
    sampler_inputs: dict[str, Any], width: int = 1024, height: int = 1024
) -> WorkflowDefaults:
    """Expose modern graph values through the existing defaults dataclass."""
    return WorkflowDefaults(
        width=width,
        height=height,
        seed=sampler_inputs["seed"],
        random_seed=True,
        steps=sampler_inputs["steps"],
        cfg=sampler_inputs["cfg"],
        sampler_name=sampler_inputs["sampler_name"],
        scheduler=sampler_inputs["scheduler"],
        denoise=sampler_inputs["denoise"],
    )


def _convert_text_to_image(
    document: dict[str, Any],
) -> tuple[dict[str, Any], WorkflowDefaults]:
    """Flatten the official FLUX3 text-to-image subgraph with direct prompts."""
    container = _node(document, 18, "3301b744-2960-415a-83b0-fe8a89d99fdb")
    save = _node(document, 9, "SaveImage")
    values = _widgets(container, 14)
    subgraph = _subgraph(document, "3301b744-2960-415a-83b0-fe8a89d99fdb")
    inner = {"nodes": subgraph.get("nodes", [])}

    unet = _node(inner, 1, "UNETLoader")
    clip = _node(inner, 2, "CLIPLoader")
    vae = _node(inner, 3, "VAELoader")
    negative = _node(inner, 5, "CLIPTextEncode")
    latent = _node(inner, 6, "EmptyFlux2LatentImage")
    sampler = _node(inner, 7, "KSampler")
    _node(inner, 4, "CLIPTextEncode")
    _node(inner, 8, "VAEDecode")
    _node(inner, 11, "TextGenerateV2")

    unet_inputs = _loader(unet, ("unet_name", "weight_dtype"))
    clip_inputs = _loader(clip, ("clip_name", "type", "device"))
    vae_inputs = _loader(vae, ("vae_name",))
    # Container widgets, rather than upsampler/demo inner widgets, are authoritative.
    unet_inputs["unet_name"] = values[10]
    clip_inputs["clip_name"] = values[11]
    vae_inputs["vae_name"] = values[12]
    sampler_inputs = _sampler_inputs(sampler)
    sampler_inputs.update(
        seed=values[5],
        cfg=values[6],
        steps=values[7],
        sampler_name=values[8],
        scheduler=values[9],
    )
    latent_values = _widgets(latent, 3)
    graph = {
        "1": {"class_type": "UNETLoader", "inputs": unet_inputs},
        "2": {"class_type": "CLIPLoader", "inputs": clip_inputs},
        "3": {"class_type": "VAELoader", "inputs": vae_inputs},
        "4": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["2", 0], "text": values[0]},
        },
        "5": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["2", 0], "text": values[2]},
        },
        "6": {
            "class_type": "EmptyFlux2LatentImage",
            "inputs": {
                "width": values[3],
                "height": values[4],
                "batch_size": latent_values[2],
            },
        },
        "7": {
            "class_type": "KSampler",
            "inputs": {
                **sampler_inputs,
                "model": ["1", 0],
                "positive": ["4", 0],
                "negative": ["5", 0],
                "latent_image": ["6", 0],
            },
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["7", 0], "vae": ["3", 0]},
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["8", 0],
                "filename_prefix": _widgets(save, 1)[0],
            },
        },
    }
    return graph, _defaults(sampler_inputs, values[3], values[4])


def _convert_image_to_image(
    document: dict[str, Any],
) -> tuple[dict[str, Any], WorkflowDefaults]:
    """Adapt official FLUX3 reference editing without layout/upsampling side paths."""
    clip = _node(document, 2, "CLIPLoader")
    vae = _node(document, 3, "VAELoader")
    _node(document, 4, "CLIPTextEncode")
    sampler = _node(document, 7, "KSampler")
    save = _node(document, 9, "SaveImage")
    reference = _node(document, 17, "ReferenceMultiLatent")
    source = _node(document, 54, "LoadImage")
    negative = _node(document, 58, "CLIPTextEncode")
    unet = _node(document, 59, "UNETLoader")
    _node(document, 47, "TextGenerateV2")

    sampler_inputs = _sampler_inputs(sampler)
    _widgets(reference, 2)
    graph = {
        "2": {
            "class_type": "CLIPLoader",
            "inputs": _loader(clip, ("clip_name", "type", "device")),
        },
        "3": {"class_type": "VAELoader", "inputs": _loader(vae, ("vae_name",))},
        "4": {
            "class_type": "CLIPTextEncode",
            "inputs": {
                "clip": ["2", 0],
                "text": _widgets(_node(document, 4, "CLIPTextEncode"), 1)[0],
            },
        },
        "7": {
            "class_type": "KSampler",
            "inputs": {
                **sampler_inputs,
                "model": ["59", 0],
                "positive": ["17", 0],
                "negative": ["17", 1],
                "latent_image": ["17", 2],
            },
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["7", 0], "vae": ["3", 0]},
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {"images": ["61", 0], "filename_prefix": _widgets(save, 1)[0]},
        },
        "17": {
            "class_type": "ReferenceMultiLatent",
            "inputs": {
                "positive": ["4", 0],
                "negative": ["58", 0],
                "vae": ["3", 0],
                # Preserve the uploaded layer instead of applying the official
                # demo's one-megapixel resize target.
                "resolution": "keep resolution",
                "images.image0": ["54", 0],
            },
        },
        "54": {
            "class_type": "LoadImage",
            "inputs": {"image": _widgets(source, 2)[0]},
        },
        "58": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["2", 0], "text": _widgets(negative, 1)[0]},
        },
        "59": {
            "class_type": "UNETLoader",
            "inputs": _loader(unet, ("unet_name", "weight_dtype")),
        },
        "60": {
            "class_type": "GetImageSize",
            "inputs": {"image": ["54", 0]},
        },
        # VAE decoding can round source edges to its latent granularity.
        # Restore the exact uploaded-layer dimensions without cropping content.
        "61": {
            "class_type": "ImageScale",
            "inputs": {
                "image": ["8", 0],
                "upscale_method": "lanczos",
                "width": ["60", 0],
                "height": ["60", 1],
                "crop": "disabled",
            },
        },
    }
    return graph, _defaults(sampler_inputs)


def _convert_inpainting(
    document: dict[str, Any],
) -> tuple[dict[str, Any], WorkflowDefaults]:
    """Flatten FLUX Fill and replace its painted mask with GIMP's separate mask."""
    source = _node(document, 17, "LoadImage")
    save = _node(document, 9, "SaveImage")
    _node(document, 47, "42bcb419-1e9f-48eb-a6d6-c22e0625db3a")
    subgraph = _subgraph(document, "42bcb419-1e9f-48eb-a6d6-c22e0625db3a")
    inner = {"nodes": subgraph.get("nodes", [])}
    positive = _node(inner, 23, "CLIPTextEncode")
    guidance = _node(inner, 26, "FluxGuidance")
    unet = _node(inner, 31, "UNETLoader")
    vae = _node(inner, 32, "VAELoader")
    dual_clip = _node(inner, 34, "DualCLIPLoader")
    conditioning = _node(inner, 38, "InpaintModelConditioning")
    sampler = _node(inner, 3, "KSampler")
    _node(inner, 8, "VAEDecode")
    _node(inner, 39, "DifferentialDiffusion")
    _node(inner, 46, "ConditioningZeroOut")

    sampler_inputs = _sampler_inputs(sampler)
    graph = {
        "3": {
            "class_type": "KSampler",
            "inputs": {
                **sampler_inputs,
                "model": ["39", 0],
                "positive": ["38", 0],
                "negative": ["38", 1],
                "latent_image": ["38", 2],
            },
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["3", 0], "vae": ["32", 0]},
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {"images": ["8", 0], "filename_prefix": _widgets(save, 1)[0]},
        },
        "17": {"class_type": "LoadImage", "inputs": {"image": _widgets(source, 2)[0]}},
        "18": {
            "class_type": "LoadImageMask",
            "inputs": {"image": "gimp-selection-mask.png", "channel": "red"},
        },
        "23": {
            "class_type": "CLIPTextEncode",
            "inputs": {"clip": ["34", 0], "text": _widgets(positive, 1)[0]},
        },
        "26": {
            "class_type": "FluxGuidance",
            "inputs": {
                "conditioning": ["23", 0],
                "guidance": _widgets(guidance, 1)[0],
            },
        },
        "31": {
            "class_type": "UNETLoader",
            "inputs": _loader(unet, ("unet_name", "weight_dtype")),
        },
        "32": {"class_type": "VAELoader", "inputs": _loader(vae, ("vae_name",))},
        "34": {
            "class_type": "DualCLIPLoader",
            "inputs": _loader(
                dual_clip, ("clip_name1", "clip_name2", "type", "device")
            ),
        },
        "38": {
            "class_type": "InpaintModelConditioning",
            "inputs": {
                "positive": ["26", 0],
                "negative": ["46", 0],
                "vae": ["32", 0],
                "pixels": ["17", 0],
                "mask": ["18", 0],
                "noise_mask": _widgets(conditioning, 1)[0],
            },
        },
        "39": {"class_type": "DifferentialDiffusion", "inputs": {"model": ["31", 0]}},
        "46": {
            "class_type": "ConditioningZeroOut",
            "inputs": {"conditioning": ["23", 0]},
        },
    }
    return graph, _defaults(sampler_inputs)


def convert_modern_editor_workflow(
    document: dict[str, Any],
) -> tuple[dict[str, Any], WorkflowDefaults]:
    """Convert one exact supported vendored or Cloud-normalized editor graph.

    Args:
        document: Parsed JSON identical to one of the three vendored
            ``.workflow.v1.json`` snapshots or its allowlisted Cloud normalization.

    Returns:
        An API-format graph and defaults compatible with ``WorkflowDefinition``.

    Raises:
        ComfyCloudError: If the document is not an exact supported snapshot.
    """
    kind = _official_kind(document)
    converter = {
        _TEXT_TO_IMAGE: _convert_text_to_image,
        _IMAGE_TO_IMAGE: _convert_image_to_image,
        _INPAINTING: _convert_inpainting,
    }[kind]
    return converter(document)


def modern_workflow_definition(
    name: str, document: dict[str, Any]
) -> WorkflowDefinition:
    """Build an existing ``WorkflowDefinition`` for a supported modern graph.

    The returned graph must be prepared with ``prepare_modern_workflow`` rather
    than the legacy ``comfy_cloud.prepare_workflow`` function.
    """
    if not isinstance(name, str) or not name.strip() or len(name) > 100:
        _fail("The modern workflow name is invalid.")
    graph, defaults = convert_modern_editor_workflow(document)
    kind = _official_kind(document)
    display_name = name.strip()
    descriptions = {
        _TEXT_TO_IMAGE: "Official FLUX3 Klein text-to-image graph; direct prompt.",
        _IMAGE_TO_IMAGE: (
            "Official FLUX3 Klein image-editing graph; direct prompt and source upload."
        ),
        _INPAINTING: (
            "Official FLUX Fill graph; source and separate red-channel mask uploads."
        ),
    }
    return WorkflowDefinition(
        identifier=display_name,
        name=display_name,
        description=descriptions[kind],
        defaults=defaults,
        workflow=graph,
        image_to_image=kind in {_IMAGE_TO_IMAGE, _INPAINTING},
        inpainting=kind == _INPAINTING,
        source_label="Comfy Cloud",
        version="Official editor/save graph v1",
    )


def _adapted_kind(workflow: Any) -> str:
    """Recognize only the exact node-id/type signatures emitted by the adapters."""
    if not isinstance(workflow, dict):
        _fail("The modern API workflow must be a JSON object.")
    matches = []
    for kind, signature in _ADAPTED_SIGNATURES.items():
        if set(workflow) != set(signature):
            continue
        if all(
            isinstance(workflow[node_id], dict)
            and workflow[node_id].get("class_type") == node_type
            and isinstance(workflow[node_id].get("inputs"), dict)
            for node_id, node_type in signature.items()
        ):
            matches.append(kind)
    if len(matches) != 1:
        _fail("The API graph is not an unmodified-structure modern adapter graph.")
    kind = matches[0]
    if any(
        workflow[node_id]["inputs"].get(input_name) != reference
        for (node_id, input_name), reference in _ADAPTED_LINKS[kind].items()
    ):
        _fail("The modern API graph has unsupported or broken connections.")
    return kind


def is_modern_workflow(workflow: Any) -> bool:
    """Return whether a graph has the exact structure emitted by this adapter."""
    try:
        _adapted_kind(workflow)
    except ComfyCloudError:
        return False
    return True


def _validate_settings(settings: GenerationSettings, kind: str) -> None:
    """Apply the established generation-control limits before local preparation."""
    if not isinstance(settings, GenerationSettings):
        _fail("Modern workflow settings are invalid.")
    if not settings.positive_prompt.strip() or len(settings.positive_prompt) > 20_000:
        _fail("Enter a positive prompt of at most 20,000 characters.")
    if len(settings.negative_prompt) > 20_000:
        _fail("Negative prompt exceeds 20,000 characters.")
    if kind == _INPAINTING and settings.negative_prompt.strip():
        _fail(
            "FLUX Fill derives its negative conditioning; no negative prompt is exposed."
        )
    for label, value in (("Width", settings.width), ("Height", settings.height)):
        if type(value) is not int or not 64 <= value <= 4096 or value % 8:
            _fail(f"{label} must be a multiple of 8 between 64 and 4096 pixels.")
    if type(settings.steps) is not int or not 1 <= settings.steps <= 150:
        _fail("Steps must be an integer between 1 and 150.")
    for label, value, minimum, maximum in (
        ("CFG", settings.cfg, 1, 30),
        ("Denoise", settings.denoise, 0.01, 1),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not minimum <= value <= maximum
        ):
            _fail(f"{label} is outside its supported range.")
    if settings.seed is not None and (
        type(settings.seed) is not int or not 0 <= settings.seed < 2**53
    ):
        _fail("Seed must be between 0 and 2^53 - 1.")
    for label, value in (
        ("Sampler", settings.sampler_name),
        ("Scheduler", settings.scheduler),
    ):
        if not isinstance(value, str) or not value.strip() or len(value) > 100:
            _fail(f"{label} must contain 1 to 100 characters.")


def _upload_name(value: Any, label: str) -> str:
    """Validate an uploaded Cloud input filename."""
    if not isinstance(value, str) or not value.strip() or len(value) > 1024:
        _fail(f"This modern workflow requires an uploaded {label}.")
    return value.strip()


def prepare_modern_workflow(
    workflow: dict[str, Any], settings: GenerationSettings
) -> dict[str, Any]:
    """Copy an adapted graph and apply prompts, inputs, seed, and sampling controls.

    FLUX3 graphs never contain ``TextGenerateV2``. FLUX Fill receives independent
    ``LoadImage`` and red-channel ``LoadImageMask`` uploads. Text-to-image dimensions
    update ``EmptyFlux2LatentImage``; reference editing preserves the uploaded
    source resolution through ``ReferenceMultiLatent`` and restores exact source
    dimensions after VAE decoding with ``GetImageSize`` and ``ImageScale``. No
    network operation is performed.
    """
    kind = _adapted_kind(workflow)
    _validate_settings(settings, kind)
    prepared = copy.deepcopy(workflow)
    controls = _CONTROLS[kind]
    prepared[controls["positive"]]["inputs"]["text"] = settings.positive_prompt.strip()
    if "negative" in controls:
        prepared[controls["negative"]]["inputs"][
            "text"
        ] = settings.negative_prompt.strip()
    sampler = prepared[controls["sampler"]]["inputs"]
    sampler.update(
        seed=secrets.randbelow(2**53) if settings.seed is None else settings.seed,
        steps=settings.steps,
        cfg=float(settings.cfg),
        sampler_name=settings.sampler_name.strip(),
        scheduler=settings.scheduler.strip(),
        denoise=float(settings.denoise),
    )
    if kind == _TEXT_TO_IMAGE:
        prepared["6"]["inputs"].update(width=settings.width, height=settings.height)
    if kind == _IMAGE_TO_IMAGE:
        prepared["54"]["inputs"]["image"] = _upload_name(
            settings.input_image, "active-layer image"
        )
        if settings.input_mask is not None:
            _fail("Image-to-image does not accept a selection mask.")
    if kind == _INPAINTING:
        prepared["17"]["inputs"]["image"] = _upload_name(
            settings.input_image, "active-layer image"
        )
        prepared["18"]["inputs"]["image"] = _upload_name(
            settings.input_mask, "selection mask"
        )
    prepared["9"]["inputs"]["filename_prefix"] = "GimpComfyCloud"
    return prepared
