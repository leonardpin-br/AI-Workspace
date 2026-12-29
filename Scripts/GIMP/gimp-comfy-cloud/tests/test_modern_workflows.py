"""Offline tests for vendored and Cloud-normalized modern editor adapters."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest

PLUGIN_DIR = Path(__file__).resolve().parents[1]
WORKSPACE = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(PLUGIN_DIR))

from comfy_cloud import (  # noqa: E402
    ComfyCloudError,
    GenerationSettings,
    prepare_workflow,
)
from modern_workflows import (  # noqa: E402
    convert_modern_editor_workflow,
    modern_workflow_definition,
    prepare_modern_workflow,
)
from workflows import (  # noqa: E402
    convert_editor_workflow,
    load_workspace_workflow_catalog,
    prepare_catalog_workflow,
    workflow_from_cloud_document,
)

WORKFLOW_DIR = WORKSPACE / "Workflows" / "Comfy-Cloud" / "GIMP"
TEXT_FILE = WORKFLOW_DIR / "gimp-krita-flux3-klein-text-to-image.workflow.v1.json"
IMAGE_FILE = WORKFLOW_DIR / "gimp-krita-flux3-klein-image-to-image.workflow.v1.json"
INPAINT_FILE = WORKFLOW_DIR / "gimp-krita-flux1-fill-inpainting.workflow.v1.json"
CLOUD_FIXTURE_DIR = PLUGIN_DIR / "tests" / "fixtures" / "cloud-normalized"


def official(path: Path) -> dict:
    """Load one real vendored editor/save graph."""
    return json.loads(path.read_text(encoding="utf-8"))


def settings(**changes: object) -> GenerationSettings:
    """Build deterministic generation settings with per-test overrides."""
    values = {
        "positive_prompt": "A precise replacement prompt",
        "negative_prompt": "A real negative prompt",
        "width": 1280,
        "height": 768,
        "seed": 987654321,
        "steps": 37,
        "cfg": 4.25,
        "sampler_name": "dpmpp_2m",
        "scheduler": "karras",
        "denoise": 0.75,
    }
    values.update(changes)
    return GenerationSettings(**values)


class ModernWorkflowTests(unittest.TestCase):
    """Validate all three real graphs without network or Cloud execution."""

    def assert_sampling(self, graph: dict, sampler_id: str) -> None:
        """Check common sampler modifications."""
        inputs = graph[sampler_id]["inputs"]
        self.assertEqual(inputs["seed"], 987654321)
        self.assertEqual(inputs["steps"], 37)
        self.assertEqual(inputs["cfg"], 4.25)
        self.assertEqual(inputs["sampler_name"], "dpmpp_2m")
        self.assertEqual(inputs["scheduler"], "karras")
        self.assertEqual(inputs["denoise"], 0.75)

    def test_text_to_image_direct_prompt_dimensions_and_sampling(self) -> None:
        document = official(TEXT_FILE)
        graph, defaults = convert_modern_editor_workflow(document)
        self.assertEqual((defaults.width, defaults.height), (1024, 1024))
        self.assertEqual((defaults.steps, defaults.cfg), (50, 3.5))
        self.assertEqual(
            (defaults.sampler_name, defaults.scheduler), ("euler", "simple")
        )
        self.assertEqual(defaults.seed, 758781618552631)
        self.assertNotIn(
            "TextGenerateV2",
            {node["class_type"] for node in graph.values()},
        )

        prepared = prepare_modern_workflow(graph, settings())
        self.assertEqual(
            prepared["4"]["inputs"]["text"], "A precise replacement prompt"
        )
        self.assertEqual(prepared["5"]["inputs"]["text"], "A real negative prompt")
        self.assertEqual(prepared["6"]["inputs"]["width"], 1280)
        self.assertEqual(prepared["6"]["inputs"]["height"], 768)
        self.assertEqual(prepared["7"]["inputs"]["positive"], ["4", 0])
        self.assertEqual(prepared["7"]["inputs"]["latent_image"], ["6", 0])
        self.assert_sampling(prepared, "7")
        self.assertEqual(prepared["9"]["inputs"]["filename_prefix"], "GimpComfyCloud")
        self.assertEqual(graph["6"]["inputs"]["width"], 1024)
        self.assertNotEqual(
            graph["4"]["inputs"]["text"], prepared["4"]["inputs"]["text"]
        )

    def test_image_to_image_direct_prompt_and_source_resolution(self) -> None:
        document = official(IMAGE_FILE)
        graph, defaults = convert_modern_editor_workflow(document)
        self.assertEqual(defaults.seed, 341993890347040)
        self.assertEqual((defaults.steps, defaults.cfg), (50, 1))
        self.assertEqual(
            (defaults.sampler_name, defaults.scheduler), ("euler", "simple")
        )
        self.assertNotIn(
            "TextGenerateV2",
            {node["class_type"] for node in graph.values()},
        )
        self.assertNotIn("55", graph, "Demo bounding-box nodes must be omitted")

        prepared = prepare_modern_workflow(
            graph,
            settings(input_image="authorized-source.png"),
        )
        self.assertEqual(
            prepared["4"]["inputs"]["text"], "A precise replacement prompt"
        )
        self.assertEqual(prepared["58"]["inputs"]["text"], "A real negative prompt")
        self.assertEqual(prepared["54"]["inputs"]["image"], "authorized-source.png")
        self.assertEqual(prepared["17"]["inputs"]["images.image0"], ["54", 0])
        self.assertEqual(prepared["17"]["inputs"]["resolution"], "keep resolution")
        self.assertNotIn("resolution.megapixels", prepared["17"]["inputs"])
        self.assertEqual(prepared["60"]["inputs"]["image"], ["54", 0])
        self.assertEqual(prepared["61"]["inputs"]["width"], ["60", 0])
        self.assertEqual(prepared["61"]["inputs"]["height"], ["60", 1])
        self.assertEqual(prepared["61"]["inputs"]["crop"], "disabled")
        self.assertEqual(prepared["9"]["inputs"]["images"], ["61", 0])
        self.assertEqual(prepared["7"]["inputs"]["positive"], ["17", 0])
        self.assertEqual(prepared["7"]["inputs"]["negative"], ["17", 1])
        self.assert_sampling(prepared, "7")
        self.assertEqual(
            graph["54"]["inputs"]["image"], "fashion_portrait_blue_silk_gown_vis.png"
        )

    def test_image_to_image_1920_by_1080_restores_exact_source_size(self) -> None:
        """Regress both demo downscaling and the observed 1072-pixel VAE height."""
        for source in (
            IMAGE_FILE,
            CLOUD_FIXTURE_DIR / "image-to-image.json",
        ):
            with self.subTest(source=source.name):
                graph, _ = convert_modern_editor_workflow(official(source))
                prepared = prepare_catalog_workflow(
                    graph,
                    settings(
                        width=1920,
                        height=1080,
                        input_image="authorized-1920-by-1080-source.png",
                    ),
                )
                reference = prepared["17"]["inputs"]
                self.assertEqual(reference["resolution"], "keep resolution")
                self.assertNotIn("resolution.megapixels", reference)
                self.assertNotIn("width", reference)
                self.assertNotIn("height", reference)
                self.assertEqual(prepared["60"]["class_type"], "GetImageSize")
                self.assertEqual(prepared["60"]["inputs"]["image"], ["54", 0])
                resize = prepared["61"]["inputs"]
                self.assertEqual(resize["image"], ["8", 0])
                self.assertEqual(resize["upscale_method"], "lanczos")
                self.assertEqual(resize["width"], ["60", 0])
                self.assertEqual(resize["height"], ["60", 1])
                self.assertEqual(resize["crop"], "disabled")
                self.assertEqual(prepared["9"]["inputs"]["images"], ["61", 0])
                self.assertNotEqual(resize["width"], 1920)
                self.assertNotEqual(resize["height"], 1080)

    def test_inpainting_uses_independent_source_and_red_mask(self) -> None:
        graph, defaults = convert_modern_editor_workflow(official(INPAINT_FILE))
        self.assertEqual(defaults.seed, 190664687740330)
        self.assertEqual((defaults.steps, defaults.cfg), (20, 1))
        self.assertEqual(
            (defaults.sampler_name, defaults.scheduler), ("euler", "normal")
        )
        self.assertEqual(graph["38"]["inputs"]["pixels"], ["17", 0])
        self.assertEqual(graph["38"]["inputs"]["mask"], ["18", 0])
        self.assertEqual(graph["18"]["inputs"]["channel"], "red")

        prepared = prepare_modern_workflow(
            graph,
            settings(
                negative_prompt="",
                input_image="authorized-source.png",
                input_mask="authorized-mask.png",
            ),
        )
        self.assertEqual(
            prepared["23"]["inputs"]["text"], "A precise replacement prompt"
        )
        self.assertEqual(prepared["17"]["inputs"]["image"], "authorized-source.png")
        self.assertEqual(prepared["18"]["inputs"]["image"], "authorized-mask.png")
        self.assertNotEqual(
            prepared["17"]["inputs"]["image"], prepared["18"]["inputs"]["image"]
        )
        self.assertEqual(prepared["38"]["inputs"]["positive"], ["26", 0])
        self.assertEqual(prepared["38"]["inputs"]["negative"], ["46", 0])
        self.assertEqual(prepared["46"]["class_type"], "ConditioningZeroOut")
        self.assert_sampling(prepared, "3")

    def test_definition_exposes_existing_metadata_contract(self) -> None:
        cases = (
            (TEXT_FILE, False, False),
            (IMAGE_FILE, True, False),
            (INPAINT_FILE, True, True),
        )
        for path, image_to_image, inpainting in cases:
            with self.subTest(path=path.name):
                definition = modern_workflow_definition(path.stem, official(path))
                self.assertEqual(definition.image_to_image, image_to_image)
                self.assertEqual(definition.inpainting, inpainting)
                self.assertEqual(definition.source_label, "Comfy Cloud")
                prepared = prepare_modern_workflow(
                    definition.workflow,
                    settings(
                        negative_prompt="" if inpainting else "negative",
                        input_image="source.png" if image_to_image else None,
                        input_mask="mask.png" if inpainting else None,
                    ),
                )
                self.assertIsNot(prepared, definition.workflow)

    def test_missing_source_and_mask_are_rejected(self) -> None:
        image_graph, _ = convert_modern_editor_workflow(official(IMAGE_FILE))
        with self.assertRaisesRegex(ComfyCloudError, "active-layer"):
            prepare_modern_workflow(image_graph, settings())
        inpaint_graph, _ = convert_modern_editor_workflow(official(INPAINT_FILE))
        with self.assertRaisesRegex(ComfyCloudError, "active-layer"):
            prepare_modern_workflow(inpaint_graph, settings(negative_prompt=""))
        with self.assertRaisesRegex(ComfyCloudError, "selection mask"):
            prepare_modern_workflow(
                inpaint_graph,
                settings(negative_prompt="", input_image="source.png"),
            )

    def test_inpainting_does_not_pretend_negative_prompt_is_editable(self) -> None:
        graph, _ = convert_modern_editor_workflow(official(INPAINT_FILE))
        with self.assertRaisesRegex(ComfyCloudError, "no negative prompt"):
            prepare_modern_workflow(
                graph,
                settings(input_image="source.png", input_mask="mask.png"),
            )

    def test_modified_or_arbitrary_editor_graphs_are_rejected(self) -> None:
        for path in (TEXT_FILE, IMAGE_FILE, INPAINT_FILE):
            with self.subTest(path=path.name):
                malformed = official(path)
                malformed["nodes"] = copy.deepcopy(malformed["nodes"])
                malformed["nodes"][0]["id"] += 1000
                with self.assertRaisesRegex(ComfyCloudError, "exact supported"):
                    convert_modern_editor_workflow(malformed)
        for value in (None, [], {}, {"nodes": [], "links": []}):
            with self.subTest(value=value):
                with self.assertRaises(ComfyCloudError):
                    convert_modern_editor_workflow(value)

    def test_malformed_adapted_graph_is_rejected(self) -> None:
        graph, _ = convert_modern_editor_workflow(official(TEXT_FILE))
        broken = copy.deepcopy(graph)
        del broken["7"]
        with self.assertRaisesRegex(ComfyCloudError, "unmodified-structure"):
            prepare_modern_workflow(broken, settings())
        broken = copy.deepcopy(graph)
        broken["7"]["class_type"] = "KSamplerAdvanced"
        with self.assertRaises(ComfyCloudError):
            prepare_modern_workflow(broken, settings())
        broken = copy.deepcopy(graph)
        broken["7"]["inputs"]["positive"] = ["5", 0]
        with self.assertRaisesRegex(ComfyCloudError, "broken connections"):
            prepare_modern_workflow(broken, settings())

    def test_random_seed_and_control_validation(self) -> None:
        graph, _ = convert_modern_editor_workflow(official(TEXT_FILE))
        first = prepare_modern_workflow(graph, settings(seed=None))
        second = prepare_modern_workflow(graph, settings(seed=None))
        self.assertIs(type(first["7"]["inputs"]["seed"]), int)
        self.assertNotEqual(first["7"]["inputs"]["seed"], second["7"]["inputs"]["seed"])
        with self.assertRaises(ComfyCloudError):
            prepare_modern_workflow(graph, settings(width=1279))
        with self.assertRaises(ComfyCloudError):
            prepare_modern_workflow(graph, settings(seed=-1))

    def test_real_workspace_catalog_and_cloud_refresh_dispatch(self) -> None:
        definitions = load_workspace_workflow_catalog(WORKSPACE)
        self.assertEqual(len(definitions), 3)
        self.assertEqual(
            [definition.inpainting for definition in definitions],
            [False, True, False],
        )
        for path in (TEXT_FILE, IMAGE_FILE, INPAINT_FILE):
            with self.subTest(path=path.name):
                definition = workflow_from_cloud_document(path.stem, official(path))
                prepared = prepare_catalog_workflow(
                    definition.workflow,
                    settings(
                        negative_prompt="" if definition.inpainting else "negative",
                        input_image="source.png" if definition.image_to_image else None,
                        input_mask="mask.png" if definition.inpainting else None,
                    ),
                )
                self.assertEqual(prepared["9"]["class_type"], "SaveImage")

    def test_cloud_normalized_snapshots_match_the_official_adapters(self) -> None:
        """Accept the exact normalized documents returned by saved Cloud content."""
        cases = (
            ("text-to-image.json", TEXT_FILE),
            ("image-to-image.json", IMAGE_FILE),
            ("inpainting.json", INPAINT_FILE),
        )
        for fixture_name, source_path in cases:
            with self.subTest(fixture=fixture_name):
                cloud_document = official(CLOUD_FIXTURE_DIR / fixture_name)
                expected_graph, expected_defaults = convert_modern_editor_workflow(
                    official(source_path)
                )
                actual_graph, actual_defaults = convert_modern_editor_workflow(
                    cloud_document
                )
                self.assertEqual(actual_graph, expected_graph)
                self.assertEqual(actual_defaults, expected_defaults)

                definition = workflow_from_cloud_document(
                    fixture_name.removesuffix(".json"), cloud_document
                )
                self.assertEqual(definition.workflow, expected_graph)
                self.assertEqual(definition.version, "Latest saved content")

    def test_legacy_converter_and_preparation_remain_independent(self) -> None:
        legacy = {
            "nodes": [
                {
                    "id": 1,
                    "type": "CheckpointLoaderSimple",
                    "inputs": [],
                    "widgets_values": ["model.safetensors"],
                    "mode": 0,
                },
                {
                    "id": 2,
                    "type": "KSampler",
                    "inputs": [
                        {"name": "model", "link": 1},
                        {"name": "positive", "link": 2},
                        {"name": "negative", "link": 3},
                        {"name": "latent_image", "link": 4},
                    ],
                    "widgets_values": [12, "randomize", 4, 2, "euler", "normal", 1],
                    "mode": 0,
                },
                {
                    "id": 3,
                    "type": "CLIPTextEncode",
                    "inputs": [{"name": "clip", "link": 5}],
                    "widgets_values": ["positive"],
                    "mode": 0,
                },
                {
                    "id": 4,
                    "type": "CLIPTextEncode",
                    "inputs": [{"name": "clip", "link": 6}],
                    "widgets_values": ["negative"],
                    "mode": 0,
                },
                {
                    "id": 5,
                    "type": "EmptyLatentImage",
                    "inputs": [],
                    "widgets_values": [512, 768, 1],
                    "mode": 0,
                },
                {
                    "id": 6,
                    "type": "VAEDecode",
                    "inputs": [
                        {"name": "samples", "link": 7},
                        {"name": "vae", "link": 8},
                    ],
                    "widgets_values": [],
                    "mode": 0,
                },
                {
                    "id": 7,
                    "type": "SaveImageWebsocket",
                    "inputs": [{"name": "images", "link": 9}],
                    "widgets_values": [],
                    "mode": 0,
                },
            ],
            "links": [
                [1, 1, 0, 2, 0, "MODEL"],
                [2, 3, 0, 2, 1, "CONDITIONING"],
                [3, 4, 0, 2, 2, "CONDITIONING"],
                [4, 5, 0, 2, 3, "LATENT"],
                [5, 1, 1, 3, 0, "CLIP"],
                [6, 1, 1, 4, 0, "CLIP"],
                [7, 2, 0, 6, 0, "LATENT"],
                [8, 1, 2, 6, 1, "VAE"],
                [9, 6, 0, 7, 0, "IMAGE"],
            ],
        }
        graph, defaults = convert_editor_workflow(legacy)
        self.assertEqual((defaults.width, defaults.height), (512, 768))
        prepared = prepare_workflow(graph, settings())
        self.assertEqual(
            prepared["3"]["inputs"]["text"], "A precise replacement prompt"
        )
        self.assertEqual(prepared["5"]["inputs"]["width"], 1280)
        self.assertEqual(prepared["7"]["class_type"], "SaveImage")
        with self.assertRaises(ComfyCloudError):
            prepare_modern_workflow(graph, settings())


if __name__ == "__main__":
    unittest.main()
