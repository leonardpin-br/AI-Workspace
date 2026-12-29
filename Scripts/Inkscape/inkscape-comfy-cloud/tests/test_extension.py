"""Unit tests for the Inkscape Comfy Cloud extension; no network is used."""

from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parents[1] / "inkscape-comfy-cloud.py"
SPEC = importlib.util.spec_from_file_location("inkscape_comfy_cloud", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
extension = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = extension
SPEC.loader.exec_module(extension)


def workflow() -> dict:
    """Return a minimal API graph with exact marker and sidecar targets."""
    return {
        "7": {
            "class_type": "ExampleText",
            "inputs": {"text": "original"},
            "_meta": {"title": "ComfyCloud:prompt:text"},
        },
        "8": {
            "class_type": "ExampleSeed",
            "inputs": {"seed": 1},
            "_meta": {"title": "Example"},
        },
        "9": {
            "class_type": "LoadImage",
            "inputs": {"image": "example.png"},
        },
    }


class WorkspaceTests(unittest.TestCase):
    """Verify required environment and workspace path expansion."""

    def test_missing_workspace_is_actionable(self) -> None:
        with mock.patch.dict(os.environ, {"AI_WORKSPACE": ""}, clear=False):
            with self.assertRaisesRegex(extension.ExtensionError, "restart Inkscape"):
                extension.require_workspace()

    def test_boolean_option_parsing(self) -> None:
        self.assertFalse(extension.parse_bool("false"))
        self.assertTrue(extension.parse_bool("true"))
        with self.assertRaises(ValueError):
            extension.parse_bool("not-a-boolean")

    def test_workspace_path_expansion(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            actual = extension.resolve_path(
                "$AI_WORKSPACE/Exports/Inkscape", root, "Output"
            )
            self.assertEqual(actual, root / "Exports" / "Inkscape")

    def test_omitted_options_use_inx_defaults(self) -> None:
        parser = argparse.ArgumentParser()
        extension.add_effect_arguments(parser)
        options = parser.parse_args([])
        self.assertTrue(options.workflow_browser)
        self.assertEqual(options.workflow, extension.DEFAULT_WORKFLOW)
        self.assertEqual(options.output_dir, extension.DEFAULT_OUTPUT_DIR)
        options = parser.parse_args(["--workflow_browser=false"])
        self.assertFalse(options.workflow_browser)

    def test_no_input_effect_skips_parsing_and_emits_validated_bytes(self) -> None:
        class NoInputEffect(extension.DocumentIndependentSvgMixin):
            pass

        effect = NoInputEffect()
        effect.load_raw()
        self.assertEqual(effect.document, b"")
        self.assertFalse(effect.has_changed(None))
        data = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "generated.svg"
            path.write_bytes(data)
            effect.emit_svg(path)
        self.assertEqual(effect.document, data)
        self.assertTrue(effect.has_changed(None))


class MappingTests(unittest.TestCase):
    """Verify strict sidecar and marker input mapping."""

    def test_marker_prompt_and_sidecar_seed_image(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "flow.json"
            graph = workflow()
            path.write_text(json.dumps(graph), encoding="utf-8")
            extension.sidecar_path(path).write_text(
                json.dumps(
                    {
                        "seed": {"node_id": "8", "input": "seed"},
                        "image": {"node_id": "9", "input": "image"},
                    }
                ),
                encoding="utf-8",
            )
            mappings = extension.load_mappings(graph, path, root)
            self.assertEqual(mappings["prompt"].node_id, "7")
            prepared = extension.apply_overrides(
                graph, mappings, prompt="new prompt", seed="42"
            )
            self.assertEqual(prepared["7"]["inputs"]["text"], "new prompt")
            self.assertEqual(prepared["8"]["inputs"]["seed"], 42)
            self.assertEqual(graph["7"]["inputs"]["text"], "original")

    def test_versioned_api_companion_name(self) -> None:
        path = Path("recraft-v4-1-text-to-vector.api.v1.json")
        self.assertEqual(
            extension.sidecar_path(path).name,
            "recraft-v4-1-text-to-vector.api.options.v1.json",
        )
        self.assertEqual(
            extension.sidecar_path(Path("flow.json")).name, "flow.options.json"
        )

    def test_unmapped_override_never_guesses(self) -> None:
        graph = workflow()
        with self.assertRaisesRegex(extension.ExtensionError, "no explicit mapping"):
            extension.apply_overrides(graph, {}, seed="3")

    def test_placeholder_and_unknown_nodes_are_rejected(self) -> None:
        with self.assertRaises(extension.ExtensionError):
            extension._target(
                {"node_id": "REPLACE_WITH_EXACT_PROMPT_NODE_ID", "input": "text"},
                "prompt",
            )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "flow.json"
            graph = workflow()
            path.write_text(json.dumps(graph), encoding="utf-8")
            extension.sidecar_path(path).write_text(
                json.dumps({"seed": {"node_id": "999", "input": "seed"}}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(extension.ExtensionError, "absent"):
                extension.load_mappings(graph, path, root)

    def test_editor_format_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "flow.json"
            path.write_text('{"nodes": []}', encoding="utf-8")
            with self.assertRaisesRegex(extension.ExtensionError, "API format"):
                extension.load_workflow(path)

    def test_seed_range(self) -> None:
        with self.assertRaisesRegex(extension.ExtensionError, "between"):
            extension.apply_overrides(workflow(), {"seed": extension.Target("8", "seed")}, seed=str(2**53))


class SvgSecurityTests(unittest.TestCase):
    """Verify SVG structural and active-content validation."""

    def test_valid_svg_and_internal_references(self) -> None:
        data = b'<svg xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g"/></defs><path fill="url(#g)" d="M0 0L1 1"/></svg>'
        root = extension.validate_svg(data)
        self.assertTrue(root.tag.endswith("svg"))

    def test_non_svg_root_is_rejected(self) -> None:
        with self.assertRaisesRegex(extension.ExtensionError, "root"):
            extension.validate_svg(b"<html/>")

    def test_script_and_handlers_are_rejected(self) -> None:
        samples = (
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><path onclick="run()"/></svg>',
        )
        for sample in samples:
            with self.subTest(sample=sample), self.assertRaises(extension.ExtensionError):
                extension.validate_svg(sample)

    def test_external_references_are_rejected(self) -> None:
        samples = (
            b'<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.com/a.png"/></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><style>@import url(https://example.com/a.css);</style></svg>',
            b'<svg xmlns="http://www.w3.org/2000/svg"><path fill="url(https://example.com/a.svg#g)"/></svg>',
            b'<?xml-stylesheet href="https://example.com/a.css"?><svg xmlns="http://www.w3.org/2000/svg"/>',
        )
        for sample in samples:
            with self.subTest(sample=sample), self.assertRaises(extension.ExtensionError):
                extension.validate_svg(sample)

    def test_embedded_raster_is_rejected_even_with_internal_reference(self) -> None:
        data = b'<svg xmlns="http://www.w3.org/2000/svg"><image href="#raster"/></svg>'
        with self.assertRaisesRegex(extension.ExtensionError, "native-vector"):
            extension.validate_svg(data)

    def test_actual_nano_embedded_woff2_output_is_accepted_unchanged(self) -> None:
        path = (
            Path(__file__).resolve().parents[4]
            / "Exports/Inkscape/771e2581c4995722b517d65618ff2c68a836481c16620c7619c2f88769275e7f.svg"
        )
        data = path.read_bytes()
        root = extension.validate_svg(data)
        texts = [
            element for element in root.iter()
            if extension._local_name(element.tag) == "text"
        ]
        self.assertEqual(len(texts), 3)
        self.assertIn(b"data:font/woff2;base64,", data)
        self.assertEqual(path.read_bytes(), data)

    def test_embedded_woff2_exception_rejects_invalid_or_out_of_scope_css(self) -> None:
        font = bytearray(48)
        font[:4] = b"wOF2"
        font[8:12] = len(font).to_bytes(4, "big")
        payload = base64.b64encode(font).decode("ascii")
        valid = (
            '<svg xmlns="http://www.w3.org/2000/svg"><style>'
            '@font-face { font-family: Test; src: url(data:font/woff2;base64,'
            + payload
            + '); }</style><text>Test</text></svg>'
        ).encode("ascii")
        extension.validate_svg(valid)

        invalid_font = bytearray(font)
        invalid_font[:4] = b"wOFF"
        invalid_payload = base64.b64encode(invalid_font).decode("ascii")
        invalid_length = bytearray(font)
        invalid_length[8:12] = (len(font) + 1).to_bytes(4, "big")
        invalid_length_payload = base64.b64encode(invalid_length).decode("ascii")
        samples = (
            valid.replace(payload.encode("ascii"), invalid_payload.encode("ascii")),
            valid.replace(payload.encode("ascii"), invalid_length_payload.encode("ascii")),
            valid.replace(payload.encode("ascii"), b"not*base64"),
            valid.replace(b"@font-face", b".badge"),
            valid.replace(b"src:", b"font-family:"),
            valid.replace(b"data:font/woff2", b"data:image/png"),
        )
        for sample in samples:
            with self.subTest(sample=sample[:140]):
                with self.assertRaises(extension.ExtensionError):
                    extension.validate_svg(sample)

    def test_entities_are_rejected(self) -> None:
        data = b'<!DOCTYPE svg [<!ENTITY x "y">]><svg xmlns="http://www.w3.org/2000/svg"><text>&x;</text></svg>'
        with self.assertRaisesRegex(extension.ExtensionError, "entities"):
            extension.validate_svg(data)


class ClientAndOutputTests(unittest.TestCase):
    """Mock the shared client and verify safe downloaded-output handling."""

    def test_generic_client_receives_graph_and_exact_upload_mapping(self) -> None:
        client = mock.Mock()
        client.run.return_value = [Path("result.svg")]
        graph = workflow()
        output = Path("exports")
        image = Path("input.png")
        uploads = {("9", "image"): image}
        result = extension.run_generation(client, graph, output, uploads)
        self.assertEqual(result, [Path("result.svg")])
        client.run.assert_called_once_with(
            graph, destination=output, uploads=uploads
        )

    def test_client_contract_is_checked(self) -> None:
        with self.assertRaisesRegex(extension.ExtensionError, r"provide run\("):
            extension.run_generation(object(), workflow(), Path("exports"))

    def test_missing_shared_client_is_actionable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(extension.ExtensionError, "client is missing"):
                extension.bootstrap_client(Path(directory))

    def test_downloaded_svg_is_validated_without_resaving(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            downloaded = output / "result.svg"
            data = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>'
            downloaded.write_bytes(data)
            before = downloaded.stat().st_mtime_ns
            actual = extension.validate_downloaded_svg([downloaded], output)
            self.assertEqual(actual, downloaded)
            self.assertEqual(downloaded.read_bytes(), data)
            self.assertEqual(downloaded.stat().st_mtime_ns, before)

    def test_ancillary_review_image_does_not_replace_svg(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            downloaded = output / "result.svg"
            review = output / "review.png"
            downloaded.write_bytes(
                b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>'
            )
            review.write_bytes(b"offline-test-placeholder")
            actual = extension.validate_downloaded_svg([downloaded, review], output)
            self.assertEqual(actual, downloaded)
            self.assertEqual(review.read_bytes(), b"offline-test-placeholder")

    def test_output_must_be_unique_local_safe_svg(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            outside = output / "outside.svg"
            outside.write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg"/>')
            with self.assertRaises(extension.ExtensionError):
                extension.validate_downloaded_svg([outside], output / "child")
            outside.write_bytes(b"<script/>")
            with self.assertRaises(extension.ExtensionError):
                extension.validate_downloaded_svg([outside], output)


class NanoBananaWorkflowTests(unittest.TestCase):
    """Verify exact image upload, dual outputs, and selector enforcement offline."""

    def test_api_graph_mappings_and_selector_image_handoff(self) -> None:
        workspace = Path(__file__).resolve().parents[4]
        graph_path = (
            workspace
            / "Workflows/Comfy-Cloud/Inkscape/nano-banana3-svg-layering.api.v1.json"
        )
        graph = extension.load_workflow(graph_path)
        mappings = extension.load_mappings(graph, graph_path, workspace)
        self.assertEqual(mappings["image"], extension.Target("1", "image"))
        self.assertEqual(mappings["prompt"], extension.Target("2", "prompt"))
        self.assertEqual(mappings["seed"], extension.Target("2", "seed"))

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            image = output / "authorized-input.png"
            image.write_bytes(b"offline-test-input")
            downloaded = output / "result.svg"
            downloaded.write_bytes(
                b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>'
            )
            review = output / "review.png"
            review.write_bytes(b"offline-test-review")
            client = mock.Mock()
            client.run.return_value = [downloaded, review]
            options = argparse.Namespace(input_image="", workflow_browser=True)
            with mock.patch.dict(
                os.environ, {"AI_WORKSPACE": str(workspace)}, clear=False
            ), mock.patch.object(
                extension,
                "choose_browser_workflow",
                return_value=(
                    client,
                    graph,
                    graph_path,
                    "layered test brief",
                    "20261225",
                    output,
                    image,
                ),
            ):
                actual = extension.execute(options)
            self.assertEqual(actual, downloaded)
            submitted = client.run.call_args.args[0]
            self.assertEqual(submitted["1"]["inputs"]["image"], "strelitzia.png")
            self.assertEqual(submitted["2"]["inputs"]["prompt"], "layered test brief")
            self.assertEqual(submitted["2"]["inputs"]["seed"], 20261225)
            self.assertEqual(
                client.run.call_args.kwargs["uploads"], {("1", "image"): image}
            )

    def test_required_selector_image_blocks_submission(self) -> None:
        workspace = Path(__file__).resolve().parents[4]
        graph_path = (
            workspace
            / "Workflows/Comfy-Cloud/Inkscape/nano-banana3-svg-layering.workflow.v1.json"
        )
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        choice = {
            "graph": graph,
            "prompt": "test",
            "seed": "42",
            "input_image": "",
            "output_dir": str(workspace / "Exports/Inkscape"),
        }
        options = argparse.Namespace(
            prompt="", seed="", output_dir=choice["output_dir"], input_image=""
        )
        with mock.patch.object(extension, "bootstrap_client"), mock.patch.object(
            extension.subprocess,
            "run",
            return_value=argparse.Namespace(
                returncode=0, stdout=json.dumps(choice), stderr=""
            ),
        ):
            with self.assertRaisesRegex(extension.ExtensionError, "no job was submitted"):
                extension.choose_browser_workflow(workspace, options)


class RecraftWorkflowTests(unittest.TestCase):
    """Verify the authored Recraft API graph and its exact sample mappings."""

    def test_graph_and_sample_companion(self) -> None:
        workspace = Path(__file__).resolve().parents[4]
        graph_path = (
            workspace
            / "Workflows"
            / "Comfy-Cloud"
            / "Inkscape"
            / "recraft-v4-1-text-to-vector.api.v1.json"
        )
        graph = extension.load_workflow(graph_path)
        self.assertEqual(set(graph), {"13", "14"})
        self.assertEqual(graph["13"]["class_type"], "RecraftV4TextToVectorNode")
        self.assertEqual(graph["14"]["class_type"], "SaveSVGNode")
        self.assertEqual(graph["14"]["inputs"]["svg"], ["13", 0])
        self.assertNotIn("recraft_controls", graph["13"]["inputs"])
        self.assertEqual(graph["13"]["inputs"]["model"], "recraftv4_1_vector")
        self.assertEqual(graph["13"]["inputs"]["model.size"], "1024x1024")

        companion = (
            MODULE_PATH.parent
            / "recraft-v4-1-text-to-vector.api.options.v1.json"
        )
        config = json.loads(companion.read_text(encoding="utf-8"))
        declared = extension.resolve_path(config["workflow"], workspace, "workflow")
        self.assertEqual(declared, graph_path)
        mappings = {
            kind: extension._target(config[kind], kind)
            for kind in ("prompt", "seed")
        }
        prepared = extension.apply_overrides(
            graph, mappings, prompt="test brief", seed="42"
        )
        self.assertEqual(prepared["13"]["inputs"]["prompt"], "test brief")
        self.assertEqual(prepared["13"]["inputs"]["seed"], 42)


if __name__ == "__main__":
    unittest.main()
