#!/usr/bin/env python3
"""Generate a Comfy Cloud image and place it in GIMP as a new layer."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
from pathlib import Path

import gi

gi.require_version("Gimp", "3.0")
gi.require_version("GimpUi", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gimp, GimpUi, Gio, GLib, Gtk

from comfy_cloud import ComfyCloudClient, ComfyCloudError, prepare_workflow


PLUGIN_DIR = Path(__file__).resolve().parent


class ComfyCloudDialog(GimpUi.Dialog):
    """Provide the intentionally small prompt and generation interface."""

    def __init__(self, image: Gimp.Image | None, client: ComfyCloudClient) -> None:
        """Create the dialog for an optional target image."""
        super().__init__(title="Comfy Cloud", flags=0)
        self._image = image
        self._client = client
        self._busy = False
        self._workflow = self._load_workflow()

        self.set_default_size(480, 300)
        self.set_border_width(12)
        content = self.get_content_area()
        content.set_spacing(10)

        privacy = Gtk.Label(
            label="Text-to-image only. Your prompt and workflow are sent to Comfy Cloud;\n"
            "the current GIMP document is not uploaded."
        )
        privacy.set_xalign(0)
        privacy.set_line_wrap(True)
        content.pack_start(privacy, False, False, 0)

        prompt_label = Gtk.Label(label="Prompt")
        prompt_label.set_xalign(0)
        content.pack_start(prompt_label, False, False, 0)

        self._prompt = Gtk.TextView()
        self._prompt.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self._prompt.set_accepts_tab(False)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self._prompt)
        content.pack_start(scroll, True, True, 0)

        self._status = Gtk.Label(label="Ready")
        self._status.set_xalign(0)
        self._status.set_line_wrap(True)
        content.pack_start(self._status, False, False, 0)

        # A response button would end GimpUi.Dialog.run() and terminate the
        # plugin process. Generate must instead behave as an ordinary button.
        self._generate_button = Gtk.Button.new_with_mnemonic("_Generate")
        self._generate_button.connect("clicked", lambda _button: self._start_generation())
        content.pack_start(self._generate_button, False, False, 0)
        self.add_button("_Close", Gtk.ResponseType.CLOSE)
        self.connect("response", self._on_response)
        self.connect("delete-event", self._on_delete)
        self.show_all()

    @staticmethod
    def _load_workflow() -> dict:
        """Load and validate the bundled API-format workflow."""
        try:
            workflow = json.loads(
                (PLUGIN_DIR / "workflow.json").read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError) as error:
            raise ComfyCloudError(f"Could not load the bundled workflow: {error}") from None
        if not isinstance(workflow, dict):
            raise ComfyCloudError("The bundled workflow is invalid.")
        return workflow

    def _on_response(self, _dialog: Gtk.Dialog, response: int) -> None:
        """Close an idle dialog without treating Generate as a response."""
        if response == Gtk.ResponseType.CLOSE and not self._busy:
            self.destroy()

    def _on_delete(self, _widget: Gtk.Widget, _event: object) -> bool:
        """Prevent ambiguous background results by keeping a busy dialog open."""
        if self._busy:
            self._status.set_text("Please wait for this generation to finish before closing.")
            return True
        return False

    def _start_generation(self) -> None:
        """Validate input and run network work outside GIMP's main thread."""
        buffer = self._prompt.get_buffer()
        prompt = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)
        try:
            workflow = prepare_workflow(self._workflow, prompt)
        except ComfyCloudError as error:
            self._status.set_text(str(error))
            return

        self._set_busy(True)
        self._status.set_text("Submitting generation to Comfy Cloud…")
        threading.Thread(
            target=self._generation_worker,
            args=(workflow,),
            daemon=True,
            name="comfy-cloud-generation",
        ).start()

    def _set_busy(self, busy: bool) -> None:
        """Prevent duplicate submissions while a job is active."""
        self._busy = busy
        self._generate_button.set_sensitive(not busy)
        self._prompt.set_sensitive(not busy)

    def _generation_worker(self, workflow: dict) -> None:
        """Execute Cloud requests without making GTK or GIMP calls."""
        try:
            image_bytes = self._client.generate(
                workflow,
                progress=lambda text: GLib.idle_add(self._status.set_text, text),
            )
        except Exception as error:
            GLib.idle_add(self._generation_failed, str(error))
        else:
            GLib.idle_add(self._generation_succeeded, image_bytes)

    def _generation_failed(self, message: str) -> bool:
        """Show a failure on the main thread without changing the document."""
        self._set_busy(False)
        self._status.set_text(message or "Generation failed.")
        return False

    def _generation_succeeded(self, image_bytes: bytes) -> bool:
        """Import a verified PNG on GIMP's main thread."""
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as output:
                output.write(image_bytes)
                temporary_path = Path(output.name)
            self._insert_result(temporary_path)
            self._status.set_text("Generation added as a new layer.")
        except Exception as error:
            self._status.set_text(f"Image was generated but could not be imported: {error}")
        finally:
            self._set_busy(False)
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except OSError:
                    pass
        return False

    def _insert_result(self, path: Path) -> None:
        """Insert into the original image or create a new GIMP image."""
        source = Gio.File.new_for_path(str(path))
        if self._image is None:
            image = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, source)
            image.get_layers()[0].set_name("Comfy Cloud")
            Gimp.Display.new(image)
            Gimp.displays_flush()
            return

        self._image.undo_group_start()
        try:
            layer = Gimp.file_load_layer(Gimp.RunMode.NONINTERACTIVE, self._image, source)
            layer.set_name("Comfy Cloud")
            layer.set_offsets(
                (self._image.get_width() - layer.get_width()) // 2,
                (self._image.get_height() - layer.get_height()) // 2,
            )
            self._image.insert_layer(layer, None, 0)
        finally:
            self._image.undo_group_end()
        Gimp.displays_flush()


class ComfyCloudPlugin(Gimp.PlugIn):
    """Register and run the GIMP 3 image procedure."""

    PROCEDURE_NAME = "ai-workspace-comfy-cloud"

    def do_query_procedures(self) -> list[str]:
        """Return the procedures implemented by this plugin."""
        return [self.PROCEDURE_NAME]

    def do_create_procedure(self, name: str) -> Gimp.ImageProcedure:
        """Create the interactive menu procedure."""
        procedure = Gimp.ImageProcedure.new(
            self, name, Gimp.PDBProcType.PLUGIN, self.run, None
        )
        procedure.set_sensitivity_mask(Gimp.ProcedureSensitivityMask.ALWAYS)
        procedure.set_image_types("*")
        procedure.set_menu_label("Comfy Cloud…")
        procedure.set_documentation(
            "Generate an image with Comfy Cloud",
            "Send a text prompt to Comfy Cloud and insert the result as a new layer.",
            name,
        )
        procedure.set_attribution("AI-Workspace contributors", "AI-Workspace contributors", "2026")
        procedure.add_menu_path("<Image>/Generate")
        return procedure

    def run(
        self,
        procedure: Gimp.ImageProcedure,
        run_mode: Gimp.RunMode,
        image: Gimp.Image | None,
        drawables: list,
        config_args: object,
        run_data: object,
    ) -> object:
        """Open the interactive plugin dialog."""
        if run_mode != Gimp.RunMode.INTERACTIVE:
            return procedure.new_return_values(
                Gimp.PDBStatusType.CALLING_ERROR,
                GLib.Error("Comfy Cloud supports interactive mode only."),
            )
        GimpUi.init(self.PROCEDURE_NAME)
        try:
            client = ComfyCloudClient(os.environ.get("COMFY_CLOUD_API_KEY", ""))
            dialog = ComfyCloudDialog(image, client)
            dialog.run()
        except Exception as error:
            Gimp.message(f"Comfy Cloud: {error}")
            return procedure.new_return_values(
                Gimp.PDBStatusType.EXECUTION_ERROR, GLib.Error(str(error))
            )
        return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())


if __name__ == "__main__":
    Gimp.main(ComfyCloudPlugin.__gtype__, sys.argv)
