"""Offline tests for bundled workflow discovery and validation."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comfy_cloud import (
    ComfyCloudError,
    GenerationSettings,
    prepare_workflow,
)  # noqa: E402
from workflows import (  # noqa: E402
    convert_editor_workflow,
    load_workflow_catalog,
    workflow_from_cloud_document,
)

PLUGIN_DIR = Path(__file__).resolve().parents[1]
WORKFLOW = {
    "1": {"class_type": "SaveImageWebsocket", "inputs": {"images": ["5", 0]}},
    "2": {
        "class_type": "KSampler",
        "inputs": {
            "seed": 0,
            "steps": 4,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "normal",
            "positive": ["3", 0],
            "negative": ["4", 0],
            "latent_image": ["6", 0],
        },
    },
    "3": {"class_type": "CLIPTextEncode", "inputs": {"text": ""}},
    "4": {"class_type": "CLIPTextEncode", "inputs": {"text": ""}},
    "6": {
        "class_type": "EmptyLatentImage",
        "inputs": {"width": 512, "height": 512},
    },
}


def catalog_entry(**changes: object) -> dict:
    """Build a valid catalog entry with explicit per-test overrides."""
    entry = {
        "id": "test-workflow",
        "name": "Test workflow",
        "description": "A test text-to-image graph.",
        "file": "workflow.json",
        "defaults": {
            "width": 512,
            "height": 512,
            "seed": 0,
            "random_seed": True,
            "steps": 4,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "normal",
        },
    }
    entry.update(changes)
    return entry


def editor_workflow() -> dict:
    """Build the supported editor graph, including a disconnected annotation."""
    nodes = [
        (4, "CheckpointLoaderSimple", [], ["model.safetensors"]),
        (
            3,
            "KSampler",
            [("model", 1), ("positive", 4), ("negative", 6), ("latent_image", 2)],
            [123, "randomize", 4, 1.5, "euler", "normal", 1],
        ),
        (8, "VAEDecode", [("samples", 7), ("vae", 8)], []),
        (9, "SaveImage", [("images", 9)], ["ComfyUI"]),
        (7, "CLIPTextEncode", [("clip", 5)], ["bad"]),
        (5, "EmptyLatentImage", [], [512, 768, 1]),
        (6, "CLIPTextEncode", [("clip", 3)], ["good"]),
        (15, "MarkdownNote", [], ["Annotation only"]),
    ]
    return {
        "nodes": [
            {
                "id": node_id,
                "type": node_type,
                "inputs": [{"name": name, "link": link} for name, link in inputs],
                "outputs": [],
                "widgets_values": widgets,
                "mode": 0,
            }
            for node_id, node_type, inputs, widgets in nodes
        ],
        "links": [
            [1, 4, 0, 3, 0, "MODEL"],
            [2, 5, 0, 3, 3, "LATENT"],
            [3, 4, 1, 6, 0, "CLIP"],
            [4, 6, 0, 3, 1, "CONDITIONING"],
            [5, 4, 1, 7, 0, "CLIP"],
            [6, 7, 0, 3, 2, "CONDITIONING"],
            [7, 3, 0, 8, 0, "LATENT"],
            [8, 4, 2, 8, 1, "VAE"],
            [9, 8, 0, 9, 0, "IMAGE"],
        ],
    }


def image_editor_workflow() -> dict:
    """Build the narrow LoadImage-to-VAEEncode editor variant."""
    document = editor_workflow()
    document["nodes"] = [
        node
        for node in document["nodes"]
        if node["type"] not in {"EmptyLatentImage", "MarkdownNote"}
    ]
    sampler = next(node for node in document["nodes"] if node["type"] == "KSampler")
    sampler["widgets_values"][-1] = 0.55
    document["nodes"].extend(
        [
            {
                "id": 10,
                "type": "LoadImage",
                "inputs": [],
                "outputs": [],
                "widgets_values": ["source.png", "image"],
                "mode": 0,
            },
            {
                "id": 11,
                "type": "VAEEncode",
                "inputs": [
                    {"name": "pixels", "link": 10},
                    {"name": "vae", "link": 11},
                ],
                "outputs": [],
                "widgets_values": [],
                "mode": 0,
            },
        ]
    )
    document["links"] = [
        [2, 11, 0, 3, 3, "LATENT"] if link[0] == 2 else link
        for link in document["links"]
    ]
    document["links"].extend([[10, 10, 0, 11, 0, "IMAGE"], [11, 4, 2, 11, 1, "VAE"]])
    return document


def inpainting_editor_workflow() -> dict:
    """Build the narrow source-plus-selection-mask inpainting variant."""
    document = image_editor_workflow()
    document["nodes"] = [
        node for node in document["nodes"] if node["type"] != "VAEEncode"
    ]
    sampler = next(node for node in document["nodes"] if node["type"] == "KSampler")
    sampler["widgets_values"][-1] = 1.0
    document["nodes"].extend(
        [
            {
                "id": 12,
                "type": "LoadImageMask",
                "inputs": [],
                "outputs": [],
                "widgets_values": ["mask.png", "red", "image"],
                "mode": 0,
            },
            {
                "id": 13,
                "type": "VAEEncodeForInpaint",
                "inputs": [
                    {"name": "pixels", "link": 10},
                    {"name": "vae", "link": 11},
                    {"name": "mask", "link": 12},
                ],
                "outputs": [],
                "widgets_values": [6],
                "mode": 0,
            },
        ]
    )
    document["links"] = [
        [
            link[0],
            13 if link[1] == 11 else link[1],
            link[2],
            13 if link[3] == 11 else link[3],
            link[4],
            link[5],
        ]
        for link in document["links"]
    ]
    document["links"].append([12, 12, 0, 13, 2, "MASK"])
    return document


def current_editor_workflow() -> dict:
    """Build the current Krita editor shape with unlinked widget descriptors."""
    document = editor_workflow()
    document["nodes"] = [
        node for node in document["nodes"] if node["type"] != "MarkdownNote"
    ]
    widget_names = {
        "CheckpointLoaderSimple": ("ckpt_name",),
        "KSampler": (
            "seed",
            "steps",
            "cfg",
            "sampler_name",
            "scheduler",
            "denoise",
        ),
        "CLIPTextEncode": ("text",),
        "EmptyLatentImage": ("width", "height", "batch_size"),
        "VAEDecode": (),
        "SaveImageWebsocket": (),
    }
    for node in document["nodes"]:
        if node["type"] == "SaveImage":
            node["type"] = "SaveImageWebsocket"
        if node["type"] in {"VAEDecode", "SaveImageWebsocket"}:
            node.pop("widgets_values")
        for name in widget_names[node["type"]]:
            node["inputs"].append(
                {"name": name, "link": None, "widget": {"name": name}}
            )
    return document


class CloudConversionTests(unittest.TestCase):
    def test_supported_editor_graph_converts_and_derives_defaults(self) -> None:
        definition = workflow_from_cloud_document("My Cloud graph", editor_workflow())

        self.assertEqual(definition.identifier, "My Cloud graph")
        self.assertEqual(definition.defaults.width, 512)
        self.assertEqual(definition.defaults.height, 768)
        self.assertEqual(definition.defaults.steps, 4)
        self.assertEqual(definition.defaults.cfg, 1.5)
        self.assertTrue(definition.defaults.random_seed)
        self.assertEqual(
            definition.workflow["4"]["inputs"]["ckpt_name"], "model.safetensors"
        )
        self.assertNotIn("15", definition.workflow)
        prepared = prepare_workflow(
            definition.workflow, GenerationSettings(positive_prompt="replacement")
        )
        self.assertEqual(prepared["6"]["inputs"]["text"], "replacement")
        self.assertEqual(prepared["7"]["inputs"]["text"], "")

    def test_current_krita_editor_shape_converts_websocket_output(self) -> None:
        definition = workflow_from_cloud_document(
            "Krita_Test", current_editor_workflow()
        )

        self.assertEqual(definition.workflow["9"]["class_type"], "SaveImageWebsocket")
        self.assertEqual(definition.defaults.width, 512)
        self.assertEqual(definition.defaults.height, 768)
        prepared = prepare_workflow(
            definition.workflow, GenerationSettings(positive_prompt="replacement")
        )
        self.assertEqual(prepared["9"]["class_type"], "SaveImage")

    def test_image_editor_graph_converts_and_applies_uploaded_image(self) -> None:
        definition = workflow_from_cloud_document(
            "GIMP_Image_to_Image", image_editor_workflow()
        )

        self.assertTrue(definition.image_to_image)
        self.assertEqual(definition.defaults.denoise, 0.55)
        self.assertNotIn("upload", definition.workflow["10"]["inputs"])
        prepared = prepare_workflow(
            definition.workflow,
            GenerationSettings(
                positive_prompt="Make it a watercolor",
                input_image="uploaded.png",
                denoise=0.55,
            ),
        )
        self.assertEqual(prepared["10"]["inputs"]["image"], "uploaded.png")
        self.assertEqual(prepared["3"]["inputs"]["latent_image"], ["11", 0])
        self.assertEqual(prepared["3"]["inputs"]["denoise"], 0.55)

    def test_inpainting_editor_graph_converts_and_applies_source_and_mask(self) -> None:
        definition = workflow_from_cloud_document(
            "GIMP_Inpainting", inpainting_editor_workflow()
        )

        self.assertTrue(definition.image_to_image)
        self.assertTrue(definition.inpainting)
        self.assertEqual(definition.defaults.denoise, 1.0)
        self.assertNotIn("upload", definition.workflow["10"]["inputs"])
        self.assertNotIn("upload", definition.workflow["12"]["inputs"])
        prepared = prepare_workflow(
            definition.workflow,
            GenerationSettings(
                positive_prompt="Replace the selected object",
                input_image="source.png",
                input_mask="selection.png",
                denoise=1.0,
            ),
        )
        self.assertEqual(prepared["10"]["inputs"]["image"], "source.png")
        self.assertEqual(prepared["12"]["inputs"]["image"], "selection.png")
        self.assertEqual(prepared["12"]["inputs"]["channel"], "red")
        self.assertEqual(prepared["3"]["inputs"]["latent_image"], ["13", 0])
        self.assertEqual(prepared["13"]["inputs"]["grow_mask_by"], 6)

    def test_linked_widget_descriptor_is_rejected(self) -> None:
        document = current_editor_workflow()
        sampler = next(node for node in document["nodes"] if node["type"] == "KSampler")
        seed = next(item for item in sampler["inputs"] if item["name"] == "seed")
        seed["link"] = 1
        with self.assertRaisesRegex(ComfyCloudError, "inputs are not supported"):
            convert_editor_workflow(document)

    def test_api_graph_uses_its_control_defaults(self) -> None:
        definition = workflow_from_cloud_document("API graph", copy.deepcopy(WORKFLOW))
        self.assertEqual(definition.defaults.width, 512)
        self.assertEqual(definition.defaults.steps, 4)
        self.assertTrue(definition.defaults.random_seed)

    def test_unknown_and_bypassed_executable_nodes_are_rejected(self) -> None:
        for node_type, mode in (("UnknownCustomNode", 0), ("KSampler", 4)):
            with self.subTest(node_type=node_type, mode=mode):
                document = editor_workflow()
                node = next(
                    node
                    for node in document["nodes"]
                    if node["type"] == ("KSampler" if mode else "MarkdownNote")
                )
                node["type"] = node_type
                node["mode"] = mode
                with self.assertRaisesRegex(ComfyCloudError, "unknown or bypassed"):
                    convert_editor_workflow(document)

    def test_inconsistent_link_is_rejected(self) -> None:
        document = editor_workflow()
        document["links"][0][3] = 9
        with self.assertRaisesRegex(ComfyCloudError, "wrong input"):
            convert_editor_workflow(document)

    def test_invalid_remote_name_and_content_are_rejected(self) -> None:
        with self.assertRaisesRegex(ComfyCloudError, "name"):
            workflow_from_cloud_document("", editor_workflow())
        with self.assertRaisesRegex(ComfyCloudError, "JSON object"):
            workflow_from_cloud_document("Graph", [])


class PackagedCatalogTests(unittest.TestCase):
    def test_packaged_catalog_contains_reference_and_fast_workflows(self) -> None:
        definitions = load_workflow_catalog(PLUGIN_DIR)

        self.assertEqual(
            [definition.identifier for definition in definitions],
            ["sdxl-turbo-reference", "sdxl-turbo-fast"],
        )
        reference, fast = definitions
        self.assertEqual(
            (reference.defaults.width, reference.defaults.steps), (1024, 20)
        )
        self.assertEqual((fast.defaults.width, fast.defaults.steps), (512, 4))
        self.assertEqual(fast.defaults.cfg, 1.0)
        self.assertIsNot(reference.workflow, fast.workflow)

        prepared = prepare_workflow(
            fast.workflow,
            GenerationSettings(
                positive_prompt="A circle",
                width=fast.defaults.width,
                height=fast.defaults.height,
                seed=123456,
                steps=fast.defaults.steps,
                cfg=fast.defaults.cfg,
            ),
        )
        self.assertEqual(prepared["2"]["inputs"]["seed"], 123456)
        self.assertEqual(prepared["6"]["inputs"]["width"], 512)


class CatalogValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.plugin_dir = Path(self._temporary_directory.name)
        self.write_workflow(WORKFLOW)

    def tearDown(self) -> None:
        self._temporary_directory.cleanup()

    def write_workflow(self, workflow: dict, filename: str = "workflow.json") -> None:
        """Write one test workflow without contacting Comfy Cloud."""
        (self.plugin_dir / filename).write_text(json.dumps(workflow), encoding="utf-8")

    def write_catalog(self, entries: list[dict]) -> None:
        """Write a test catalog containing the supplied entries."""
        (self.plugin_dir / "workflows.json").write_text(
            json.dumps({"workflows": entries}), encoding="utf-8"
        )

    def test_catalog_rejects_duplicate_identifiers(self) -> None:
        self.write_catalog(
            [
                catalog_entry(),
                catalog_entry(name="Another workflow", file="other.json"),
            ]
        )
        self.write_workflow(WORKFLOW, "other.json")
        with self.assertRaisesRegex(ComfyCloudError, "unique"):
            load_workflow_catalog(self.plugin_dir)

    def test_catalog_rejects_files_outside_plugin_directory(self) -> None:
        self.write_catalog([catalog_entry(file="../workflow.json")])
        with self.assertRaisesRegex(ComfyCloudError, "plugin directory"):
            load_workflow_catalog(self.plugin_dir)

    def test_catalog_rejects_missing_workflow_file(self) -> None:
        self.write_catalog([catalog_entry(file="missing.json")])
        with self.assertRaisesRegex(ComfyCloudError, "Could not load"):
            load_workflow_catalog(self.plugin_dir)

    def test_catalog_rejects_invalid_defaults(self) -> None:
        entry = catalog_entry()
        entry["defaults"]["steps"] = 0
        self.write_catalog([entry])
        with self.assertRaisesRegex(ComfyCloudError, "Steps"):
            load_workflow_catalog(self.plugin_dir)

    def test_catalog_rejects_unsupported_workflow_graph(self) -> None:
        workflow = copy.deepcopy(WORKFLOW)
        del workflow["2"]
        self.write_workflow(workflow)
        self.write_catalog([catalog_entry()])
        with self.assertRaisesRegex(ComfyCloudError, "exactly one KSampler"):
            load_workflow_catalog(self.plugin_dir)

    def test_catalog_must_not_be_empty(self) -> None:
        self.write_catalog([])
        with self.assertRaisesRegex(ComfyCloudError, "at least one"):
            load_workflow_catalog(self.plugin_dir)


if __name__ == "__main__":
    unittest.main()
