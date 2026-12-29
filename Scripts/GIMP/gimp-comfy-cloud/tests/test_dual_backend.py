"""Offline tests for dual-backend catalogs, execution, and dialog state."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

PLUGIN_DIR = Path(__file__).resolve().parents[1]
WORKSPACE = PLUGIN_DIR.parents[2]
sys.path.insert(0, str(PLUGIN_DIR))

from comfy_cloud import ComfyCloudError, ComfyExecutionAdapter  # noqa: E402
from test_comfy_cloud import INPAINT_WORKFLOW, WORKFLOW  # noqa: E402
from workflows import load_local_workflow_catalog  # noqa: E402


def write_local_catalog(workspace: Path, application: str, identifier: str) -> None:
    """Write one valid local manifest and API graph."""
    directory = workspace / "Workflows" / "ComfyUI-Local" / application
    directory.mkdir(parents=True)
    (directory / "graph.json").write_text(json.dumps(WORKFLOW), encoding="utf-8")
    entry = {
        "id": identifier,
        "name": identifier,
        "description": "Local test graph.",
        "file": "graph.json",
        "version": "1.0",
        "defaults": {},
    }
    (directory / "workflows.json").write_text(
        json.dumps({"schema_version": 1, "workflows": [entry]}), encoding="utf-8"
    )


class LocalCatalogTests(unittest.TestCase):
    def test_local_catalog_uses_only_local_root_and_distinct_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            write_local_catalog(workspace, "GIMP", "paint")
            write_local_catalog(workspace, "Shared", "shared")
            cloud = workspace / "Workflows" / "Comfy-Cloud" / "GIMP"
            cloud.mkdir(parents=True)
            (cloud / "workflows.json").write_text("not json", encoding="utf-8")

            definitions = load_local_workflow_catalog(workspace)

            self.assertEqual(
                [item.identifier for item in definitions],
                ["local-gimp-paint", "local-shared-shared"],
            )
            self.assertEqual(
                [item.source_label for item in definitions],
                ["ComfyUI Local — GIMP", "ComfyUI Local — Shared"],
            )
            self.assertTrue(
                all("never" not in item.description for item in definitions)
            )

    def test_missing_local_catalog_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(load_local_workflow_catalog(Path(directory)), ())


class LocalExecutionTests(unittest.TestCase):
    def make_client(self) -> ComfyExecutionAdapter:
        client = ComfyExecutionAdapter("local")
        client._execution = mock.Mock()
        client._execution.supports_cancellation = False
        return client

    def test_local_inpainting_preserves_order_provenance_and_png_contract(self) -> None:
        client = self.make_client()
        facade = client._execution
        facade.upload_bytes.side_effect = ["source.png", "mask.png"]
        facade.submit.return_value = "local-job"
        job = {
            "outputs": {
                "9": {
                    "images": [
                        {
                            "filename": "result.png",
                            "subfolder": "nested",
                            "type": "output",
                        }
                    ]
                }
            }
        }
        facade.wait_for_job.return_value = job
        output = b"\x89PNG\r\n\x1a\nresult"
        facade.download_output_bytes.return_value = output
        workflow = copy.deepcopy(INPAINT_WORKFLOW)
        source = b"\x89PNG\r\n\x1a\nsource"
        mask = b"\x89PNG\r\n\x1a\nmask"
        progress = []

        result = client.generate_result(
            workflow,
            input_image_png=source,
            mask_image_png=mask,
            progress=progress.append,
        )

        self.assertEqual(facade.upload_bytes.call_args_list[0].args[0], source)
        self.assertEqual(facade.upload_bytes.call_args_list[1].args[0], mask)
        facade.submit.assert_called_once_with(workflow)
        facade.download_output_bytes.assert_called_once_with(
            "result.png", "nested", "output", 50 * 1024 * 1024
        )
        facade.cancel_job.assert_not_called()
        self.assertEqual(result.job_id, "local-job")
        self.assertEqual(result.image_png, output)
        self.assertEqual(result.source_png_sha256, hashlib.sha256(source).hexdigest())
        self.assertEqual(result.mask_png_sha256, hashlib.sha256(mask).hexdigest())
        submitted_hash = hashlib.sha256(
            json.dumps(
                workflow, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(result.workflow_sha256, submitted_hash)
        self.assertEqual(progress[0], "Uploading the active layer to local ComfyUI…")

    def test_local_rejects_non_png_and_never_cancels(self) -> None:
        client = self.make_client()
        client._execution.download_output_bytes.return_value = b"not png"
        with self.assertRaisesRegex(ComfyCloudError, "not a PNG"):
            client._download_local_png("result.jpg")
        with self.assertRaisesRegex(ComfyCloudError, "no interrupt"):
            client.cancel_job("local-job")
        client._execution.cancel_job.assert_not_called()


class DialogStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Import the GTK module with minimal bases, then test methods with mocks."""
        gi = types.ModuleType("gi")
        gi.require_version = lambda *_args: None
        repository = types.ModuleType("gi.repository")
        gimp_ui = types.SimpleNamespace(Dialog=object)
        gimp = types.SimpleNamespace(PlugIn=object)
        for name in (
            "Gdk",
            "GdkPixbuf",
            "Gegl",
            "Gio",
            "GLib",
            "Gtk",
        ):
            setattr(repository, name, types.SimpleNamespace())
        repository.Gimp = gimp
        repository.GimpUi = gimp_ui
        gi.repository = repository
        cls._gi_patch = mock.patch.dict(
            sys.modules, {"gi": gi, "gi.repository": repository}
        )
        cls._gi_patch.start()
        spec = importlib.util.spec_from_file_location(
            "gimp_comfy_cloud_dialog", PLUGIN_DIR / "gimp-comfy-cloud.py"
        )
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._gi_patch.stop()

    def test_dialog_title_and_lazy_local_client_need_no_cloud_key(self) -> None:
        factory = mock.Mock()
        local = mock.Mock()
        factory.return_value = local
        dialog = types.SimpleNamespace(
            _clients={},
            _client_factory=factory,
            _api_key="",
            _local_base_url="http://127.0.0.1:8188",
            _client=None,
        )
        get_client = self.module.ComfyCloudDialog._get_client
        self.assertIs(get_client(dialog, "local"), local)
        factory.assert_called_once_with(
            backend="local", api_key="", local_base_url="http://127.0.0.1:8188"
        )
        self.assertIs(get_client(dialog, "local"), local)
        factory.assert_called_once()
        source = (PLUGIN_DIR / "gimp-comfy-cloud.py").read_text(encoding="utf-8")
        self.assertIn('title="Comfy Cloud / ComfyUI Local"', source)

    def test_empty_local_catalog_disables_generate_and_cancel(self) -> None:
        generate = mock.Mock()
        consent = mock.Mock()
        consent.get_active.return_value = False
        dialog = types.SimpleNamespace(
            _selected_workflow=mock.Mock(return_value=None),
            _image_consent=consent,
            _generate_button=generate,
            _busy=False,
            _refreshing=False,
        )
        self.module.ComfyCloudDialog._update_generate_sensitivity(dialog)
        generate.set_sensitive.assert_called_once_with(False)

        cancel = mock.Mock()
        event = mock.Mock()
        dialog = types.SimpleNamespace(
            _backend="local",
            _busy=True,
            _cancel_requested=False,
            _cancel_event=event,
        )
        self.module.ComfyCloudDialog._request_cancellation(dialog)
        event.set.assert_not_called()
        cancel.set_sensitive.assert_not_called()

    def test_backend_switch_clears_consent_and_hides_cloud_refresh(self) -> None:
        combo = mock.Mock()
        combo.get_active_id.return_value = "local"
        consent = mock.Mock()
        refresh = mock.Mock()
        status = mock.Mock()
        rebuild = mock.Mock()
        update_mode = mock.Mock()
        dialog = types.SimpleNamespace(
            _backend_combo=combo,
            _backend="cloud",
            _busy=False,
            _refreshing=False,
            _clients={},
            _image_consent=consent,
            _selected_workflow_id=mock.Mock(return_value="workspace-gimp-cloud"),
            _rebuild_workflow_model=rebuild,
            _cloud_remote_workflows=(mock.Mock(),),
            _refresh_button=refresh,
            _local_server_workflows=(),
            _local_error=None,
            _status=status,
            _update_workflow_mode=update_mode,
        )
        self.module.ComfyCloudDialog._on_backend_changed(dialog, combo)
        self.assertEqual(dialog._backend, "local")
        self.assertIsNone(dialog._client)
        consent.set_active.assert_called_once_with(False)
        refresh.set_visible.assert_called_once_with(False)
        refresh.set_sensitive.assert_called_once_with(False)
        self.assertIn("No local workflows found", status.set_text.call_args.args[0])
        update_mode.assert_called_once_with()

    def test_busy_locks_backend_and_local_cancel_stays_disabled(self) -> None:
        backend = mock.Mock()
        cancel = mock.Mock()
        dialog = types.SimpleNamespace(
            _busy=False,
            _backend="local",
            _cancel_requested=False,
            _refreshing=False,
            _cancel_button=cancel,
            _refresh_button=mock.Mock(),
            _backend_combo=backend,
            _controls=[],
            _update_generate_sensitivity=mock.Mock(),
            _update_history_sensitivity=mock.Mock(),
            _update_seed_sensitivity=mock.Mock(),
            _update_mode_sensitivity=mock.Mock(),
        )
        self.module.ComfyCloudDialog._set_busy(dialog, True)
        backend.set_sensitive.assert_called_with(False)
        cancel.set_sensitive.assert_called_with(False)


class PackageRuntimeTests(unittest.TestCase):
    def test_packaged_facade_imports_only_package_local_modules(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            package = Path(directory)
            shutil.copy2(
                WORKSPACE
                / "Scripts/Common/comfy-cloud-client/comfy_cloud_client.py",
                package / "comfy_cloud_shared.py",
            )
            for name in ("comfy_execution_client.py", "comfy_local_client.py"):
                shutil.copy2(PLUGIN_DIR / name, package / name)
            code = (
                "import os, sys; "
                f"sys.path.insert(0, {str(package)!r}); "
                "os.environ.pop('AI_WORKSPACE', None); "
                "import comfy_execution_client as runtime; "
                "client = runtime.ComfyExecutionClient(backend='local'); "
                "assert client.supports_uploads and not client.supports_cancellation; "
                "assert client._client.__class__.__module__ == 'comfy_local_client'; "
                "print('dual-backend package import passed')"
            )
            result = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=package,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("dual-backend package import passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
