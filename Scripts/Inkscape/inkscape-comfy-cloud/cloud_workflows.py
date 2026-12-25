"""Exact reviewed editor-to-API adapters for Inkscape's SVG workflows."""

from __future__ import annotations

import copy
from dataclasses import dataclass
import hashlib
import json
from typing import Any, Callable


class WorkflowAdapterError(ValueError):
    """Reject an unsupported or malformed editor/save workflow."""


@dataclass(frozen=True)
class WorkflowSpec:
    """Describe one exact supported local and Cloud workflow document."""

    document_id: str
    title: str
    basename: str
    requires_input: bool = False


SPECS = (
    WorkflowSpec(
        "6df82507-668a-4ee0-83b3-9dfadc5336dc",
        "Quiver Arrow 2 Text to SVG",
        "quiver-arrow2-text-to-svg",
    ),
    WorkflowSpec(
        "dc0c4b4f-b566-42d0-9e41-5b80748b6dac",
        "Recraft V4.1 Text to Vector",
        "recraft-v4-1-text-to-vector",
    ),
    WorkflowSpec(
        "3b7c1f42-7d2e-4c08-9b6a-5c1e9f0a2d31",
        "Quiver Arrow 2.5 Text to SVG",
        "quiver-arrow25-text-to-svg",
    ),
    WorkflowSpec(
        "ae0d6fce-9524-40b8-b062-4864c426d1ad",
        "Nano Banana 3 Layered SVG",
        "nano-banana3-svg-layering",
        requires_input=True,
    ),
)
SPECS_BY_ID = {spec.document_id: spec for spec in SPECS}

# Canonical JSON fingerprints intentionally accept only the reviewed vendored
# snapshots and their observed Cloud-normalized counterparts.
_ALLOWED_HASHES = {
    "6df82507-668a-4ee0-83b3-9dfadc5336dc": {
        "d042e8171f748bde7c26c51c606c4bed4ba8b1ab35bc7390641c3d83aecad229",
        "14fa195f7dc6acd97a89007a937cde47612694c7792bec23cd4bab3569795440",
    },
    "dc0c4b4f-b566-42d0-9e41-5b80748b6dac": {
        "5f8155c65ad0765f316f50f724c4c3c0f5f146c80a92814f7ead7159de90dcf4",
        "efa8f795a8f0bf59c7c446604ef1dfbd3ec4ab64384550712b707a018fc8f373",
        "8f538d0bb9c826fe1facfe1f7abe7d8f74212915c184205ea4bda34012d35b6a",
    },
    "3b7c1f42-7d2e-4c08-9b6a-5c1e9f0a2d31": {
        "600394b8fd971cf0ef46911956820a522fcd860a41cc7b7e84190e7161d2f1e4",
        "7b11980abe86ca66c69f2d0d9bc3434b935df40abf6e0e800a9c3f4c9d6c0202",
    },
    "ae0d6fce-9524-40b8-b062-4864c426d1ad": {
        "4496036d532f2b9242241a0d7c4d78db651ca1c031decc3e4c856d844fc15dcf",
        "921cf68352fa89dcb2785caaedd255ecc859b1178db5c5c0f1e705b4f26a1c6c",
    },
}


def canonical_digest(workflow: dict[str, Any]) -> str:
    """Return a stable SHA-256 fingerprint of parsed workflow JSON."""
    canonical = json.dumps(
        workflow, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def spec_for(workflow: dict[str, Any]) -> WorkflowSpec:
    """Return the exact supported specification or reject the document."""
    if not isinstance(workflow, dict) or not isinstance(workflow.get("nodes"), list):
        raise WorkflowAdapterError("The workflow is not an editor/save JSON object.")
    document_id = workflow.get("id")
    if document_id not in SPECS_BY_ID:
        raise WorkflowAdapterError("The editor workflow is not supported by Inkscape.")
    if canonical_digest(workflow) not in _ALLOWED_HASHES[document_id]:
        raise WorkflowAdapterError(
            "The editor workflow is not an exact supported snapshot. "
            "Review and version a changed Cloud or local graph before using it."
        )
    return SPECS_BY_ID[document_id]


def _node(workflow: dict[str, Any], node_id: int, class_type: str) -> dict[str, Any]:
    """Return one required node after checking its executable type."""
    node = next(
        (item for item in workflow["nodes"] if item.get("id") == node_id), None
    )
    if not isinstance(node, dict) or node.get("type") != class_type:
        raise WorkflowAdapterError(
            "The exact snapshot is missing its reviewed {} node.".format(class_type)
        )
    return node


def _quiver_api(workflow: dict[str, Any]) -> dict[str, Any]:
    """Convert the reviewed two-node Quiver editor graph."""
    source = _node(workflow, 6, "QuiverTextToSVGNodeV2")
    values = source.get("widgets_values_named") or dict(
        zip(
            (
                "model",
                "model.prompt",
                "model.reasoning_effort",
                "model.temperature",
                "model.top_p",
                "model.presence_penalty",
                "model.width",
                "model.height",
                "model.seed",
            ),
            source["widgets_values"],
        )
    )
    values.setdefault("model.instructions", "")
    output = _node(workflow, 5, "SaveSVGNode")
    output_values = output.get("widgets_values_named") or {
        "filename_prefix": output["widgets_values"][0]
    }
    return {
        "5": {
            "class_type": "SaveSVGNode",
            "inputs": {
                "filename_prefix": output_values["filename_prefix"],
                "svg": ["6", 0],
            },
            "_meta": {"title": "Save SVG"},
        },
        "6": {
            "class_type": "QuiverTextToSVGNodeV2",
            "inputs": {
                key: copy.deepcopy(values[key])
                for key in (
                    "model",
                    "model.prompt",
                    "model.reasoning_effort",
                    "model.temperature",
                    "model.top_p",
                    "model.presence_penalty",
                    "model.width",
                    "model.height",
                    "model.seed",
                    "model.instructions",
                )
            },
            "_meta": {"title": "Quiver Text to SVG"},
        },
    }


def _recraft_api(workflow: dict[str, Any]) -> dict[str, Any]:
    """Convert Recraft while omitting its disabled color-control branch."""
    source = _node(workflow, 13, "RecraftV4TextToVectorNode")
    values = source.get("widgets_values_named") or dict(
        zip(
            (
                "prompt",
                "negative_prompt",
                "model",
                "model.size",
                "n",
                "seed",
            ),
            source["widgets_values"],
        )
    )
    values.setdefault("style_id", "")
    values.setdefault("style_match", "precise")
    output = _node(workflow, 14, "SaveSVGNode")
    output_values = output.get("widgets_values_named") or {
        "filename_prefix": output["widgets_values"][0]
    }
    return {
        "13": {
            "class_type": "RecraftV4TextToVectorNode",
            "inputs": {
                key: copy.deepcopy(values[key])
                for key in (
                    "prompt",
                    "negative_prompt",
                    "model",
                    "model.size",
                    "n",
                    "seed",
                    "style_id",
                    "style_match",
                )
            },
            "_meta": {"title": "Recraft V4 Text to Vector"},
        },
        "14": {
            "class_type": "SaveSVGNode",
            "inputs": {
                "filename_prefix": output_values["filename_prefix"],
                "svg": ["13", 0],
            },
            "_meta": {"title": "Save SVG"},
        },
    }


def _nano_banana_api(workflow: dict[str, Any]) -> dict[str, Any]:
    """Convert the reviewed image-conditioned layered-SVG editor graph."""
    image = _node(workflow, 1, "LoadImage")
    source = _node(workflow, 2, "GeminiNanoBanana3SVG")
    image_values = image.get("widgets_values_named") or {
        "image": image["widgets_values"][0]
    }
    values = source.get("widgets_values_named") or dict(
        zip(
            ("prompt", "resolution", "thinking_level", "seed"),
            source["widgets_values"],
        )
    )
    values.setdefault("system_prompt", "")
    svg_output = _node(workflow, 3, "SaveSVGNode")
    svg_values = svg_output.get("widgets_values_named") or {
        "filename_prefix": svg_output["widgets_values"][0]
    }
    image_output = _node(workflow, 4, "SaveImage")
    image_output_values = image_output.get("widgets_values_named") or {
        "filename_prefix": image_output["widgets_values"][0]
    }
    return {
        "1": {
            "class_type": "LoadImage",
            "inputs": {"image": image_values["image"]},
            "_meta": {"title": "Load authorized input design"},
        },
        "2": {
            "class_type": "GeminiNanoBanana3SVG",
            "inputs": {
                **{
                    key: copy.deepcopy(values[key])
                    for key in (
                        "prompt",
                        "resolution",
                        "thinking_level",
                        "seed",
                        "system_prompt",
                    )
                },
                "images.image_1": ["1", 0],
            },
            "_meta": {"title": "Nano Banana 3 layered SVG"},
        },
        "3": {
            "class_type": "SaveSVGNode",
            "inputs": {
                "filename_prefix": svg_values["filename_prefix"],
                "svg": ["2", 0],
            },
            "_meta": {"title": "Save editable SVG"},
        },
        "4": {
            "class_type": "SaveImage",
            "inputs": {
                "filename_prefix": image_output_values["filename_prefix"],
                "images": ["2", 1],
            },
            "_meta": {"title": "Save ancillary review image"},
        },
    }


_CONVERTERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    SPECS[0].document_id: _quiver_api,
    SPECS[1].document_id: _recraft_api,
    SPECS[2].document_id: _quiver_api,
    SPECS[3].document_id: _nano_banana_api,
}


def prepare_workflow(workflow: dict[str, Any]) -> tuple[WorkflowSpec, dict[str, Any]]:
    """Validate an exact snapshot and return its independent API graph copy."""
    spec = spec_for(workflow)
    return spec, _CONVERTERS[spec.document_id](workflow)
