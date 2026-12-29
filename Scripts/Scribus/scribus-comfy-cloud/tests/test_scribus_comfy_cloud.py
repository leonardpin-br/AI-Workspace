"""Offline tests for Scribus Comfy Cloud logic with mocked Scripter/client APIs."""

import copy
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "scribus-comfy-cloud.py"
SPEC = importlib.util.spec_from_file_location("scribus_comfy_cloud", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def workflow_fixture():
    """Return a small API graph with exact configurable inputs."""
    return {
        "4": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "example.safetensors"},
        },
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "original"}},
        "3": {
            "class_type": "KSampler",
            "inputs": {"seed": 7, "positive": ["6", 0]},
        },
        "10": {"class_type": "LoadImage", "inputs": {"image": "old.png"}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "test"}},
    }


def options_fixture():
    """Return mappings that deliberately use non-guessable node IDs."""
    return {
        "prompt": {"node": "6", "input": "text"},
        "seed": {"node": "3", "input": "seed"},
        "source_image": {"node": "10", "input": "image"},
        "metadata": {"purpose": "test"},
    }


def png_fixture(width=120, height=80):
    """Return enough valid PNG signature/IHDR data for dimension logic tests."""
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(
        ">II", width, height
    ) + b"\x08\x06\x00\x00\x00" + b"test"


class FakeScribus:
    """Implement only the legacy Scripter calls used by the script."""

    ICON_WARNING = 1
    ICON_CRITICAL = 2
    BUTTON_YES = 3
    BUTTON_NO = 4

    def __init__(self, selected="HeroImage", object_type="ImageFrame", answers=None):
        self.selected = selected
        self.object_type = object_type
        self.answers = list(answers or [])
        self.loaded = []
        self.created = []
        self.messages = []
        self.dialog_values = {}

    def haveDoc(self):
        return True

    def getSelectedObject(self):
        return self.selected

    def getObjectType(self, name):
        assert name == self.selected
        return self.object_type

    def loadImage(self, path, name):
        assert Path(path).is_file(), "PNG must exist before Scribus links it"
        self.loaded.append((path, name))

    def createImage(self, x, y, width, height, name):
        self.created.append((x, y, width, height, name))
        return name

    def getPageSize(self):
        return (595.0, 842.0)

    def getPageMargins(self):
        return (36.0, 42.0, 42.0, 36.0)

    def messageBox(self, title, message, *args):
        self.messages.append((title, message))
        return self.answers.pop(0) if self.answers else self.BUTTON_YES

    def valueDialog(self, title, message, default):
        return self.dialog_values.get(title, default)

    def fileDialog(self, title, file_filter):
        return self.dialog_values.get(title, "")


class ConfigurationTests(unittest.TestCase):
    """Cover local JSON, exact mappings, and pure workflow transformations."""

    def test_load_configuration_uses_sibling_options(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "art.json"
            path.write_text(json.dumps(workflow_fixture()), encoding="utf-8")
            path.with_suffix(".options.json").write_text(
                json.dumps(options_fixture()), encoding="utf-8"
            )
            config = MODULE.load_configuration(path)
            self.assertEqual(config["options"]["prompt"]["node"], "6")
            self.assertEqual(config["options_path"], path.with_suffix(".options.json"))

    def test_options_are_optional(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "art.json"
            path.write_text(json.dumps(workflow_fixture()), encoding="utf-8")
            config = MODULE.load_configuration(path)
            self.assertEqual(config["options"], {})
            self.assertIsNone(config["options_path"])

    def test_versioned_api_companion_name(self):
        path = MODULE.companion_options_path(
            "/tmp/nano-banana-3-text-to-image.api.v1.json"
        )
        self.assertEqual(
            path.name, "nano-banana-3-text-to-image.api.options.v1.json"
        )
        self.assertEqual(
            MODULE.companion_options_path("/tmp/picture.json").name,
            "picture.options.json",
        )

    def test_shipped_scribus_workflow_and_mapping_offline(self):
        workspace = MODULE_PATH.parents[3]
        workflow_path = (
            workspace
            / "Workflows"
            / "Comfy-Cloud"
            / "Scribus"
            / "nano-banana-3-text-to-image.api.v1.json"
        )
        config = MODULE.load_configuration(workflow_path)
        self.assertEqual(
            config["options_path"].name,
            "nano-banana-3-text-to-image.api.options.v1.json",
        )
        self.assertEqual(config["workflow"]["5"]["class_type"], "GeminiNanoBanana3")
        self.assertEqual(config["workflow"]["2"]["inputs"]["images"], ["5", 0])
        self.assertEqual(config["workflow"]["5"]["inputs"]["resolution"], "1K")
        self.assertEqual(
            config["workflow"]["5"]["inputs"]["resolution.aspect_ratio"], "auto"
        )
        self.assertEqual(config["workflow"]["5"]["inputs"]["response_modalities"], ["IMAGE"])
        self.assertEqual(config["options"]["metadata"]["model"], "Nano Banana 3")
        prepared = MODULE.apply_prompt_and_seed(
            config["workflow"], config["options"], "A quiet reading room", "84"
        )
        self.assertEqual(prepared["5"]["inputs"]["prompt"], "A quiet reading room")
        self.assertEqual(prepared["5"]["inputs"]["seed"], 84)
        self.assertEqual(config["workflow"]["5"]["inputs"]["seed"], 42)

    def test_editor_format_is_rejected(self):
        with self.assertRaises(MODULE.ConfigurationError):
            MODULE.validate_api_workflow({"nodes": [], "links": []})

    def test_mapping_must_target_exact_existing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "art.json"
            path.write_text(json.dumps(workflow_fixture()), encoding="utf-8")
            options = options_fixture()
            options["seed"] = {"node": "3", "input": "wrong"}
            path.with_suffix(".options.json").write_text(json.dumps(options), encoding="utf-8")
            with self.assertRaises(MODULE.ConfigurationError):
                MODULE.load_configuration(path)

    def test_prompt_seed_and_original_are_independent(self):
        original = workflow_fixture()
        snapshot = copy.deepcopy(original)
        prepared = MODULE.apply_prompt_and_seed(
            original, options_fixture(), "  new prompt  ", "42"
        )
        self.assertEqual(prepared["6"]["inputs"]["text"], "new prompt")
        self.assertEqual(prepared["3"]["inputs"]["seed"], 42)
        self.assertEqual(original, snapshot)

    def test_invalid_seed_is_rejected(self):
        for value in (None, "1.5", "-1", "true", str(2**53)):
            with self.subTest(value=value), self.assertRaises(MODULE.ConfigurationError):
                MODULE.apply_prompt_and_seed(workflow_fixture(), options_fixture(), "x", value)

    def test_model_metadata_has_only_named_fields(self):
        metadata = MODULE.extract_model_metadata(workflow_fixture(), {"purpose": "test"})
        self.assertEqual(metadata["models"][0]["inputs"]["ckpt_name"], "example.safetensors")
        self.assertNotIn("positive", json.dumps(metadata))


class ResultAndPlacementTests(unittest.TestCase):
    """Mock raster results and all document modifications."""

    def test_exactly_one_downloaded_png_is_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "result.PNG"
            image.write_bytes(png_fixture())
            other = Path(directory) / "notes.txt"
            other.write_text("ignored", encoding="utf-8")
            selected, data = MODULE.select_downloaded_png([other, image])
        self.assertEqual(selected, image)
        self.assertTrue(data.startswith(b"\x89PNG"))

    def test_zero_or_multiple_downloaded_pngs_are_explicit_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.png"
            second = Path(directory) / "second.png"
            first.write_bytes(png_fixture())
            second.write_bytes(png_fixture())
            for paths in ([], [first, second]):
                with self.subTest(paths=paths), self.assertRaisesRegex(
                    RuntimeError, "exactly one downloaded PNG"
                ):
                    MODULE.select_downloaded_png(paths)

    def test_invalid_downloaded_png_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "bad.png"
            image.write_bytes(b"not a png")
            with self.assertRaisesRegex(RuntimeError, "invalid signature"):
                MODULE.select_downloaded_png([image])

    def test_selected_frame_is_loaded_without_creating_anything(self):
        api = FakeScribus()
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "result.png"
            image.write_bytes(png_fixture())
            placement = MODULE.place_raster(api, image, lambda: self.fail("no confirmation needed"))
        self.assertEqual(placement["action"], "loaded_selected_frame")
        self.assertEqual(api.loaded[0][1], "HeroImage")
        self.assertEqual(api.created, [])

    def test_non_image_selection_never_modified(self):
        api = FakeScribus(selected="Headline", object_type="TextFrame")
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "result.png"
            image.write_bytes(png_fixture())
            placement = MODULE.place_raster(api, image, lambda: False)
        self.assertEqual(placement["action"], "not_inserted")
        self.assertEqual(api.loaded, [])
        self.assertEqual(api.created, [])

    def test_new_frame_requires_confirmation_and_uses_current_page(self):
        api = FakeScribus(selected=None)
        confirmations = []

        def confirm():
            confirmations.append(True)
            return True

        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "result.png"
            image.write_bytes(png_fixture(120, 80))
            placement = MODULE.place_raster(api, image, confirm)
        self.assertTrue(confirmations)
        self.assertEqual(placement["action"], "created_and_loaded_frame")
        self.assertTrue(api.created[0][4].startswith("Comfy Cloud "))
        self.assertEqual(api.loaded[0][1], api.created[0][4])


class MainFlowTests(unittest.TestCase):
    """Exercise paid consent, upload targeting, and sidecar output offline."""

    def test_paid_warning_cancel_prevents_client_and_output(self):
        api = FakeScribus(answers=[FakeScribus.BUTTON_NO])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workflow = root / "workflow.json"
            workflow.write_text(json.dumps(workflow_fixture()), encoding="utf-8")
            api.dialog_values["Choose a local Comfy API workflow JSON"] = str(workflow)
            factory = mock.Mock()
            result = MODULE.main(
                api,
                client_factory=factory,
                environ={"AI_WORKSPACE": str(root), "COMFY_API_KEY": "secret"},
            )
        self.assertFalse(result)
        factory.assert_not_called()

    def test_generation_uploads_to_exact_mapping_and_preserves_sla(self):
        api = FakeScribus(answers=[FakeScribus.BUTTON_YES])
        api.dialog_values["Comfy Cloud prompt"] = "poster artwork"
        api.dialog_values["Comfy Cloud seed"] = "123"
        client = mock.Mock()
        client.upload_file.return_value = "uploaded.png"
        client.submit.return_value = "job-abc"
        client.wait_for_job.return_value = {
            "status": "completed",
            "outputs": {"9": {"images": [{"filename": "result.png"}]}},
        }

        def download_outputs(job, destination):
            output = Path(destination) / "result.png"
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(png_fixture())
            return [output]

        client.download_outputs.side_effect = download_outputs
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workflow = root / "workflow.json"
            workflow.write_text(json.dumps(workflow_fixture()), encoding="utf-8")
            workflow.with_suffix(".options.json").write_text(
                json.dumps(options_fixture()), encoding="utf-8"
            )
            source = root / "source.png"
            source.write_bytes(png_fixture(20, 10))
            api.dialog_values["Choose a local Comfy API workflow JSON"] = str(workflow)
            api.dialog_values["Choose the source image to upload"] = str(source)
            result = MODULE.main(
                api,
                client_factory=mock.Mock(return_value=client),
                environ={"AI_WORKSPACE": str(root), "COMFY_API_KEY": "secret"},
            )
            self.assertTrue(result)
            submitted = client.submit.call_args.args[0]
            self.assertEqual(submitted["6"]["inputs"]["text"], "poster artwork")
            self.assertEqual(submitted["3"]["inputs"]["seed"], 123)
            self.assertEqual(submitted["10"]["inputs"]["image"], "uploaded.png")
            client.upload_file.assert_called_once_with(source)
            client.wait_for_job.assert_called_once_with("job-abc")
            client.download_outputs.assert_called_once_with(
                client.wait_for_job.return_value, root / "Exports" / "Scribus"
            )
            sidecars = list((root / "Exports" / "Scribus").glob("*.provenance.json"))
            self.assertEqual(len(sidecars), 1)
            provenance = json.loads(sidecars[0].read_text(encoding="utf-8"))
            self.assertEqual(provenance["prompt_id"], "job-abc")
            self.assertEqual(provenance["job_id"], "job-abc")
            self.assertEqual(provenance["job_metadata"]["status"], "completed")
            self.assertFalse(provenance["sla_saved_by_script"])
            self.assertNotIn("secret", sidecars[0].read_text(encoding="utf-8"))
            self.assertNotIn("poster artwork", sidecars[0].read_text(encoding="utf-8"))
        self.assertEqual(api.loaded[0][1], "HeroImage")
        self.assertFalse(hasattr(api, "saveDoc"))


if __name__ == "__main__":
    unittest.main()
