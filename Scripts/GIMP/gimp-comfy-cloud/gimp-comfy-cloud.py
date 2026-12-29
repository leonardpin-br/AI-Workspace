#!/usr/bin/env python3
"""Generate or edit an image with Comfy Cloud and place the result in GIMP."""

from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
from dataclasses import replace
from pathlib import Path

import gi

gi.require_version("Gimp", "3.0")
gi.require_version("GimpUi", "3.0")
gi.require_version("Gegl", "0.4")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gegl, Gimp, GimpUi, Gio, GLib, Gtk

from comfy_cloud import (
    ComfyExecutionAdapter,
    ComfyCloudError,
    GenerationResult,
    GenerationSettings,
)
from history import MAX_HISTORY_BYTES, MAX_HISTORY_ENTRIES, HistoryEntry, SessionHistory
from native_results import (
    PROVENANCE_PARASITE,
    canonical_json_bytes,
    export_result_png,
    inspect_png,
    make_layer_provenance,
    result_layer_name,
)
from workflows import (
    WorkflowDefaults,
    prepare_catalog_workflow,
    load_local_workflow_catalog,
    load_workflow_catalog,
    load_workspace_workflow_catalog,
)

PLUGIN_DIR = Path(__file__).resolve().parent
SAMPLERS = (
    "euler",
    "euler_ancestral",
    "dpmpp_2m",
    "dpmpp_2m_sde",
    "dpmpp_sde",
    "uni_pc",
    "lcm",
    "ddim",
)
SCHEDULERS = (
    "normal",
    "karras",
    "exponential",
    "sgm_uniform",
    "simple",
    "ddim_uniform",
    "beta",
)


class ComfyCloudDialog(GimpUi.Dialog):
    """Provide prompts and validated generation controls in a compact dialog."""

    def __init__(
        self,
        image: Gimp.Image | None,
        client: ComfyExecutionAdapter | None = None,
        *,
        api_key: str | None = None,
        local_base_url: str = "http://127.0.0.1:8188",
        client_factory=ComfyExecutionAdapter,
    ) -> None:
        """Create the dialog with lazy, backend-specific execution clients."""
        super().__init__(title="Comfy Cloud / ComfyUI Local", flags=0)
        self._image = image
        self._backend = "cloud"
        self._api_key = (
            os.environ.get("COMFY_CLOUD_API_KEY", "") if api_key is None else api_key
        )
        self._local_base_url = local_base_url
        self._client_factory = client_factory
        self._clients = {"cloud": client} if client is not None else {}
        self._client = client
        self._busy = False
        self._cancel_requested = False
        self._cancel_event: threading.Event | None = None
        self._started_at: float | None = None
        self._elapsed_timer: int | None = None
        self._result_offset: tuple[int, int] | None = None
        self._history = SessionHistory()
        self._bundled_workflows = load_workflow_catalog(PLUGIN_DIR)
        self._workspace_error = None
        try:
            self._workspace_workflows = load_workspace_workflow_catalog()
        except ComfyCloudError as error:
            self._workspace_workflows = ()
            self._workspace_error = str(error)
        self._cloud_catalog_workflows = self._workspace_workflows + self._bundled_workflows
        self._local_error = None
        try:
            self._local_server_workflows = load_local_workflow_catalog()
        except ComfyCloudError as error:
            self._local_server_workflows = ()
            self._local_error = str(error)
        self._workflows = self._cloud_catalog_workflows
        self._cloud_remote_workflows = ()
        self._refreshing = False
        self._suspend_workflow_defaults = False
        self._controls: list[Gtk.Widget] = []
        self._install_prompt_colors()

        self.set_default_size(620, 720)
        self.set_border_width(12)
        content = self.get_content_area()
        outer_scroll = Gtk.ScrolledWindow()
        outer_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        content.pack_start(outer_scroll, True, True, 0)
        form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        form.set_border_width(4)
        outer_scroll.add(form)

        self._privacy = Gtk.Label(
            label="Text-to-image. Your prompts and workflow are sent to Comfy Cloud;\n"
            "the current GIMP document and its layers are not uploaded."
        )
        self._privacy.set_xalign(0)
        self._privacy.set_line_wrap(True)
        form.pack_start(self._privacy, False, False, 0)

        self._add_backend_controls(form)
        self._add_workflow_controls(form)
        self._positive_prompt = self._add_prompt(
            form, "Positive prompt", 90, "comfy-positive-prompt"
        )
        self._negative_prompt = self._add_prompt(
            form, "Negative prompt (optional)", 65, "comfy-negative-prompt"
        )
        self._add_image_controls(form)
        self._add_sampler_controls(form)
        self._add_history_controls(form)
        self._workflow_combo.connect("changed", self._on_workflow_changed)
        self._select_workflow(self._bundled_workflows[0].identifier)

        initial_status = (
            "Bundled workflows ready. Select Refresh to load Comfy Cloud workflows."
            if not self._workspace_workflows
            else f"Loaded {len(self._workspace_workflows)} workspace workflow(s); "
            "bundled workflows and explicit Cloud Refresh are also available."
        )
        if self._workspace_error:
            initial_status = (
                f"Workspace catalog not loaded: {self._workspace_error} "
                "Bundled workflows remain available."
            )
        self._status = Gtk.Label(label=initial_status)
        self._status.set_xalign(0)
        self._status.set_line_wrap(True)
        form.pack_start(self._status, False, False, 0)
        self._elapsed = Gtk.Label(label="Elapsed: 0:00")
        self._elapsed.set_xalign(0)
        form.pack_start(self._elapsed, False, False, 0)

        # Response buttons would end GimpUi.Dialog.run() and terminate the
        # plugin process. These must instead behave as ordinary buttons.
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._generate_button = Gtk.Button.new_with_mnemonic("_Generate")
        self._generate_button.connect(
            "clicked", lambda _button: self._start_generation()
        )
        button_box.pack_start(self._generate_button, True, True, 0)
        self._cancel_button = Gtk.Button.new_with_mnemonic("_Cancel job")
        self._cancel_button.set_sensitive(False)
        self._cancel_button.connect(
            "clicked", lambda _button: self._request_cancellation()
        )
        button_box.pack_start(self._cancel_button, True, True, 0)
        form.pack_start(button_box, False, False, 0)
        self.add_button("_Close", Gtk.ResponseType.CLOSE)
        self.connect("response", self._on_response)
        self.connect("delete-event", self._on_delete)
        self.connect("destroy", self._on_destroy)
        self.show_all()
        self._update_seed_sensitivity()
        self._update_workflow_mode()

    def _get_client(self, backend: str | None = None) -> ComfyExecutionAdapter:
        """Create only the selected backend's client, on first actual use."""
        backend = backend or self._backend
        client = self._clients.get(backend)
        if client is None:
            client = self._client_factory(
                backend=backend,
                api_key=self._api_key,
                local_base_url=self._local_base_url,
            )
            self._clients[backend] = client
        self._client = client
        return client

    def _add_backend_controls(self, parent: Gtk.Box) -> None:
        """Add a noneditable backend selector above the workflow controls."""
        frame = Gtk.Frame(label="Execution backend")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(8)
        frame.add(box)
        parent.pack_start(frame, False, False, 0)
        self._backend_combo = Gtk.ComboBoxText()
        self._backend_combo.append("cloud", "Comfy Cloud")
        self._backend_combo.append("local", "ComfyUI Local")
        self._backend_combo.set_active_id("cloud")
        self._backend_combo.set_tooltip_text(
            "Choose Comfy Cloud or a local ComfyUI server at http://127.0.0.1:8188"
        )
        self._backend_combo.connect("changed", self._on_backend_changed)
        box.pack_start(self._backend_combo, False, False, 0)

    def _on_backend_changed(self, _combo: Gtk.ComboBoxText) -> None:
        """Switch catalogs atomically without mixing Cloud and local definitions."""
        backend = self._backend_combo.get_active_id() or "cloud"
        if backend == self._backend or self._busy or self._refreshing:
            return
        self._backend = backend
        self._client = self._clients.get(backend)
        self._image_consent.set_active(False)
        selected_id = self._selected_workflow_id()
        self._rebuild_workflow_model(self._cloud_remote_workflows)
        self._refresh_button.set_visible(backend == "cloud")
        self._refresh_button.set_sensitive(backend == "cloud")
        if backend == "local":
            count = len(self._local_server_workflows)
            if self._local_error:
                status = (
                    f"Local catalog not loaded: {self._local_error} Add valid manifests "
                    "under Workflows/ComfyUI-Local/GIMP or Shared and restart the dialog."
                )
            elif count:
                status = f"Loaded {count} local ComfyUI workflow(s) from GIMP and Shared."
            else:
                status = (
                    "No local workflows found. Add schema_version 1 manifests under "
                    "Workflows/ComfyUI-Local/GIMP or Shared, then restart the dialog."
                )
        else:
            status = (
                "Comfy Cloud selected. Bundled and workspace workflows are ready; "
                "select Refresh for saved Cloud workflows."
            )
        self._status.set_text(status)
        self._update_workflow_mode()

    @staticmethod
    def _install_prompt_colors() -> None:
        """Apply restrained prompt colors with readable text and selection contrast."""
        provider = Gtk.CssProvider()
        provider.load_from_data(b"""
            textview.comfy-positive-prompt,
            textview.comfy-positive-prompt text {
                background-color: #182521;
                color: #f4f1ea;
                caret-color: #f4f1ea;
            }
            textview.comfy-negative-prompt,
            textview.comfy-negative-prompt text {
                background-color: #2a1d20;
                color: #f4f1ea;
                caret-color: #f4f1ea;
            }
            textview.comfy-positive-prompt text selection {
                background-color: #40574c;
                color: #ffffff;
            }
            textview.comfy-negative-prompt text selection {
                background-color: #604448;
                color: #ffffff;
            }
            textview.comfy-positive-prompt:disabled,
            textview.comfy-positive-prompt:disabled text {
                background-color: #182521;
                color: #e2e8e5;
            }
            textview.comfy-negative-prompt:disabled,
            textview.comfy-negative-prompt:disabled text {
                background-color: #2a1d20;
                color: #eee2e3;
            }
            """)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _add_workflow_controls(self, parent: Gtk.Box) -> None:
        """Add grouped Cloud/bundled workflows and an on-demand Refresh button."""
        frame = Gtk.Frame(label="Workflow")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(8)
        frame.add(box)
        parent.pack_start(frame, False, False, 0)

        self._workflow_description = Gtk.Label()
        self._workflow_description.set_xalign(0)
        self._workflow_description.set_line_wrap(True)
        selection_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._workflow_model = Gtk.ListStore(str, int)
        self._workflow_combo = Gtk.ComboBox.new_with_model(self._workflow_model)
        renderer = Gtk.CellRendererText()
        self._workflow_combo.pack_start(renderer, True)
        self._workflow_combo.add_attribute(renderer, "text", 0)

        def format_row(
            _layout: object,
            cell: Gtk.CellRenderer,
            model: Gtk.TreeModel,
            iterator: Gtk.TreeIter,
            _data: object,
        ) -> None:
            is_group = model[iterator][1] < 0
            cell.set_property("sensitive", not is_group)
            cell.set_property("weight", 700 if is_group else 400)

        self._workflow_combo.set_cell_data_func(renderer, format_row, None)
        self._rebuild_workflow_model(())
        self._controls.append(self._workflow_combo)
        selection_row.pack_start(self._workflow_combo, True, True, 0)
        self._refresh_button = Gtk.Button.new_with_mnemonic("_Refresh")
        self._refresh_button.set_tooltip_text(
            "List compatible workflows saved in Comfy Cloud; does not generate an image"
        )
        self._refresh_button.connect(
            "clicked", lambda _button: self._refresh_cloud_workflows()
        )
        selection_row.pack_start(self._refresh_button, False, False, 0)
        box.pack_start(selection_row, False, False, 0)

        box.pack_start(self._workflow_description, False, False, 0)

    def _rebuild_workflow_model(self, remote_workflows: tuple) -> None:
        """Rebuild source groups while preserving the selected workflow."""
        selected_id = self._selected_workflow_id()
        if self._backend == "local":
            self._workflows = self._local_server_workflows
        else:
            self._cloud_remote_workflows = remote_workflows
            self._workflows = remote_workflows + self._cloud_catalog_workflows
        self._suspend_workflow_defaults = True
        try:
            self._workflow_model.clear()
            groups = (
                ("Comfy Cloud", remote_workflows),
                (
                    "Workspace — GIMP",
                    tuple(
                        item
                        for item in self._workspace_workflows
                        if item.source_label == "Workspace — GIMP"
                    ),
                ),
                (
                    "Workspace — Shared",
                    tuple(
                        item
                        for item in self._workspace_workflows
                        if item.source_label == "Workspace — Shared"
                    ),
                ),
                ("Bundled workflows", self._bundled_workflows),
            )
            if self._backend == "local":
                groups = (
                    ("ComfyUI Local — GIMP", tuple(item for item in self._local_server_workflows if item.source_label == "ComfyUI Local — GIMP")),
                    ("ComfyUI Local — Shared", tuple(item for item in self._local_server_workflows if item.source_label == "ComfyUI Local — Shared")),
                )
            for label, definitions in groups:
                if self._backend == "local" and not definitions:
                    continue
                if label.startswith("Workspace") and not definitions:
                    continue
                self._workflow_model.append([label, -1])
                for definition in definitions:
                    index = self._workflows.index(definition)
                    self._workflow_model.append([definition.name, index])
            self._select_workflow(selected_id)
        finally:
            self._suspend_workflow_defaults = False
        if hasattr(self, "_width") and selected_id != self._selected_workflow_id():
            self._on_workflow_changed(self._workflow_combo)

    def _selected_workflow_id(self) -> str | None:
        """Return the selected definition identifier, ignoring group headings."""
        index = self._workflow_combo.get_active()
        if 0 <= index < len(self._workflow_model):
            definition_index = self._workflow_model[index][1]
            if 0 <= definition_index < len(self._workflows):
                return self._workflows[definition_index].identifier
        return None

    def _select_workflow(self, identifier: str | None) -> None:
        """Select a stable workflow identifier or the first bundled fallback."""
        if self._backend == "local":
            target = identifier or (self._local_server_workflows[0].identifier if self._local_server_workflows else None)
        else:
            target = identifier or self._bundled_workflows[0].identifier
        if target is None:
            self._workflow_combo.set_active(-1)
            return
        for row_index, row in enumerate(self._workflow_model):
            definition_index = row[1]
            if (
                0 <= definition_index < len(self._workflows)
                and self._workflows[definition_index].identifier == target
            ):
                self._workflow_combo.set_active(row_index)
                return

    def _selected_workflow(self):
        """Return the selected definition or None for a group/no selection."""
        index = self._workflow_combo.get_active()
        if 0 <= index < len(self._workflow_model):
            definition_index = self._workflow_model[index][1]
            if 0 <= definition_index < len(self._workflows):
                return self._workflows[definition_index]
        return None

    def _add_prompt(
        self, parent: Gtk.Box, label_text: str, height: int, style_class: str
    ) -> Gtk.TextView:
        """Add a labeled, color-coded multiline prompt text view."""
        label = Gtk.Label(label=label_text)
        label.set_xalign(0)
        parent.pack_start(label, False, False, 0)
        view = Gtk.TextView()
        view.get_style_context().add_class(style_class)
        view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        view.set_accepts_tab(False)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(height)
        scroll.add(view)
        parent.pack_start(scroll, False, False, 0)
        self._controls.append(view)
        return view

    @staticmethod
    def _add_row(grid: Gtk.Grid, row: int, text: str, widget: Gtk.Widget) -> None:
        """Attach one label and control to a two-column settings grid."""
        label = Gtk.Label(label=text)
        label.set_xalign(0)
        label.set_yalign(0.5)
        widget.set_hexpand(True)
        grid.attach(label, 0, row, 1, 1)
        grid.attach(widget, 1, row, 1, 1)

    def _spin(
        self, minimum: float, maximum: float, step: float, value: float, digits: int = 0
    ) -> Gtk.SpinButton:
        """Create and register a numeric generation control."""
        spin = Gtk.SpinButton.new_with_range(minimum, maximum, step)
        spin.set_value(value)
        spin.set_digits(digits)
        spin.set_numeric(True)
        self._controls.append(spin)
        return spin

    def _add_image_controls(self, parent: Gtk.Box) -> None:
        """Add dimensions and fixed-or-random seed controls."""
        frame = Gtk.Frame(label="Image")
        grid = Gtk.Grid(column_spacing=12, row_spacing=8)
        grid.set_border_width(8)
        frame.add(grid)
        parent.pack_start(frame, False, False, 0)

        self._width = self._spin(64, 4096, 8, 1024)
        self._height = self._spin(64, 4096, 8, 1024)
        self._seed = self._spin(0, 2**53 - 1, 1, 0)
        self._random_seed = Gtk.CheckButton.new_with_mnemonic("_Random seed")
        self._random_seed.set_active(True)
        self._random_seed.connect(
            "toggled", lambda _button: self._update_seed_sensitivity()
        )
        self._controls.append(self._random_seed)
        self._add_row(grid, 0, "Width (pixels)", self._width)
        self._add_row(grid, 1, "Height (pixels)", self._height)
        self._add_row(grid, 2, "Seed", self._seed)
        grid.attach(self._random_seed, 1, 3, 1, 1)

        self._denoise = self._spin(0.01, 1.0, 0.01, 0.55, digits=2)
        self._denoise.set_tooltip_text(
            "Lower values preserve more of the active layer; higher values change it more"
        )
        self._denoise_label = Gtk.Label(label="Change strength (denoise)")
        self._denoise_label.set_xalign(0)
        grid.attach(self._denoise_label, 0, 4, 1, 1)
        grid.attach(self._denoise, 1, 4, 1, 1)
        self._image_consent = Gtk.CheckButton.new_with_label(
            "I consent to upload the active layer"
        )
        self._image_consent.connect(
            "toggled", lambda _button: self._update_generate_sensitivity()
        )
        self._controls.append(self._image_consent)
        grid.attach(self._image_consent, 0, 5, 2, 1)
        self._image_only_widgets = (
            self._denoise_label,
            self._denoise,
            self._image_consent,
        )

    def _add_sampler_controls(self, parent: Gtk.Box) -> None:
        """Add collapsible KSampler controls with editable named values."""
        expander = Gtk.Expander(label="Sampler settings")
        grid = Gtk.Grid(column_spacing=12, row_spacing=8)
        grid.set_border_width(8)
        expander.add(grid)
        parent.pack_start(expander, False, False, 0)

        self._steps = self._spin(1, 150, 1, 20)
        self._cfg = self._spin(1, 30, 0.1, 7, digits=1)
        self._sampler_name = self._combo(SAMPLERS)
        self._scheduler = self._combo(SCHEDULERS)
        self._add_row(grid, 0, "Steps", self._steps)
        self._add_row(grid, 1, "CFG", self._cfg)
        self._add_row(grid, 2, "Sampler", self._sampler_name)
        self._add_row(grid, 3, "Scheduler", self._scheduler)

    def _add_history_controls(self, parent: Gtk.Box) -> None:
        """Add a temporary result selector, preview, and explicit local insertion."""
        self._history_expander = Gtk.Expander(label="Session history (0)")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(8)
        self._history_expander.add(box)
        parent.pack_start(self._history_expander, False, False, 0)

        explanation = Gtk.Label(
            label=(
                "Generated results are kept in memory only while this dialog is open. "
                f"Newest first; up to {MAX_HISTORY_ENTRIES} results and "
                f"{MAX_HISTORY_BYTES // (1024 * 1024)} MiB. No credentials are stored."
            )
        )
        explanation.set_xalign(0)
        explanation.set_line_wrap(True)
        box.pack_start(explanation, False, False, 0)

        self._history_combo = Gtk.ComboBoxText()
        self._history_combo.connect("changed", self._on_history_changed)
        box.pack_start(self._history_combo, False, False, 0)
        self._history_preview = Gtk.Image()
        box.pack_start(self._history_preview, False, False, 0)
        self._history_insert = Gtk.Button.new_with_label("Insert selected result")
        self._history_insert.set_tooltip_text(
            "Insert this retained PNG locally without contacting Comfy Cloud"
        )
        self._history_insert.connect("clicked", self._insert_history_result)
        box.pack_start(self._history_insert, False, False, 0)
        self._history_export = Gtk.Button.new_with_label(
            "Export selected PNG + provenance…"
        )
        self._history_export.set_tooltip_text(
            "Choose a new PNG path; existing PNG and JSON sidecar files are refused"
        )
        self._history_export.connect("clicked", self._export_history_result)
        box.pack_start(self._history_export, False, False, 0)
        self._update_history_sensitivity()

    def _remember_result(self, result: GenerationResult) -> HistoryEntry:
        """Retain one downloaded result and its provenance before first import."""
        definition = self._selected_workflow()
        entry = self._history.add(
            image_png=result.image_png,
            workflow_name=definition.name if definition else "Unknown workflow",
            workflow_id=definition.identifier if definition else "unknown",
            workflow_version=definition.version if definition else "unknown",
            positive_prompt=self._text(self._positive_prompt),
            result_offset=self._result_offset,
            job_id=result.job_id,
            output_filename=result.output_filename,
            workflow_sha256=result.workflow_sha256,
            source_png_sha256=result.source_png_sha256,
            mask_png_sha256=result.mask_png_sha256,
            output_png_sha256=result.output_png_sha256,
        )
        self._reload_history_choices()
        return entry

    def _reload_history_choices(self) -> None:
        """Rebuild newest-first labels after a result is retained or evicted."""
        self._history_combo.remove_all()
        for entry in self._history.entries:
            self._history_combo.append_text(entry.label)
        count = len(self._history.entries)
        mebibytes = self._history.total_bytes / (1024 * 1024)
        self._history_expander.set_label(
            f"Session history ({count}; {mebibytes:.1f} MiB)"
        )
        if count:
            self._history_combo.set_active(0)
        self._update_history_sensitivity()

    def _selected_history_entry(self):
        """Return the selected retained entry, if any."""
        index = self._history_combo.get_active()
        entries = self._history.entries
        return entries[index] if 0 <= index < len(entries) else None

    def _entry_provenance(
        self,
        entry: HistoryEntry,
        width: int,
        height: int,
        has_alpha: bool,
        document_path: str | None,
    ) -> dict:
        """Link retained Cloud and source identities to native-layer metadata."""
        return make_layer_provenance(
            job_id=entry.job_id,
            output_filename=entry.output_filename,
            workflow_id=entry.workflow_id,
            workflow_name=entry.workflow_name,
            workflow_version=entry.workflow_version,
            workflow_sha256=entry.workflow_sha256,
            output_png_sha256=entry.output_png_sha256,
            source_png_sha256=entry.source_png_sha256,
            mask_png_sha256=entry.mask_png_sha256,
            positive_prompt=entry.positive_prompt,
            result_offset=entry.result_offset,
            width=width,
            height=height,
            has_alpha=has_alpha,
            created_at=entry.created_at,
            document_path=document_path,
        )

    def _export_history_result(self, _button: Gtk.Button) -> None:
        """Export retained PNG bytes and provenance without any Cloud request."""
        entry = self._selected_history_entry()
        if entry is None or self._busy or self._refreshing:
            return
        chooser = Gtk.FileChooserDialog(
            title="Export generated PNG and provenance",
            transient_for=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        chooser.add_buttons(
            "_Cancel", Gtk.ResponseType.CANCEL, "_Export", Gtk.ResponseType.ACCEPT
        )
        chooser.set_do_overwrite_confirmation(False)
        suggested = Path(entry.output_filename).name
        chooser.set_current_name(
            suggested if suggested.endswith(".png") else "comfy-cloud-result.png"
        )
        try:
            if chooser.run() != Gtk.ResponseType.ACCEPT:
                return
            filename = chooser.get_filename()
            if not filename:
                raise ValueError("Choose an export destination.")
            width, height, has_alpha = inspect_png(entry.image_png)
            document = self._image.get_file() if self._image is not None else None
            provenance = self._entry_provenance(
                entry,
                width,
                height,
                has_alpha,
                document.get_path() if document is not None else None,
            )
            destination, sidecar = export_result_png(
                Path(filename), entry.image_png, provenance
            )
            self._status.set_text(
                f"Exported {destination.name} and {sidecar.name}; no Cloud request was made."
            )
        except Exception as error:
            self._status.set_text(f"Export refused or incomplete: {error}")
        finally:
            chooser.destroy()

    def _on_history_changed(self, _combo: Gtk.ComboBoxText) -> None:
        """Preview the selected in-memory PNG without filesystem or network access."""
        entry = self._selected_history_entry()
        if entry is None:
            self._history_preview.clear()
            return
        try:
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            loader.write(entry.image_png)
            loader.close()
            pixbuf = loader.get_pixbuf()
            if pixbuf is None:
                raise ValueError("The retained PNG has no preview pixels.")
            scale = min(280 / pixbuf.get_width(), 160 / pixbuf.get_height(), 1.0)
            width = max(1, round(pixbuf.get_width() * scale))
            height = max(1, round(pixbuf.get_height() * scale))
            self._history_preview.set_from_pixbuf(
                pixbuf.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)
            )
        except Exception:
            self._history_preview.set_from_icon_name(
                "image-missing", Gtk.IconSize.DIALOG
            )
            self._history_preview.set_tooltip_text(
                "Preview unavailable; the retained PNG can still be inserted."
            )

    def _update_history_sensitivity(self) -> None:
        """Permit local history actions only while the dialog is idle."""
        enabled = (
            bool(self._history.entries) and not self._busy and not self._refreshing
        )
        self._history_combo.set_sensitive(enabled)
        self._history_insert.set_sensitive(enabled)
        self._history_export.set_sensitive(enabled)

    def _insert_history_result(self, _button: Gtk.Button) -> None:
        """Insert the selected retained PNG without a Cloud request."""
        entry = self._selected_history_entry()
        if entry is None or self._busy or self._refreshing:
            return
        previous_offset = self._result_offset
        temporary_path: Path | None = None
        self._history_insert.set_sensitive(False)
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as output:
                output.write(entry.image_png)
                temporary_path = Path(output.name)
            self._result_offset = entry.result_offset
            self._insert_result(temporary_path, entry)
            self._status.set_text(
                "History result opened in GIMP; no Cloud request was made."
                if self._image is None
                else "History result added as a new layer; no Cloud request was made."
            )
        except Exception as error:
            self._status.set_text(f"Could not insert the history result: {error}")
        finally:
            self._result_offset = previous_offset
            self._update_history_sensitivity()
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except OSError:
                    pass

    def _on_destroy(self, _widget: Gtk.Widget) -> None:
        """Release all dialog-local result history on close."""
        self._history.clear()

    def _combo(self, values: tuple[str, ...]) -> Gtk.ComboBoxText:
        """Create an editable combo with a safe default selection."""
        combo = Gtk.ComboBoxText.new_with_entry()
        for value in values:
            combo.append_text(value)
        combo.set_active(0)
        self._controls.append(combo)
        return combo

    def _refresh_cloud_workflows(self) -> None:
        """Start one explicit read-only Cloud library refresh off the GTK thread."""
        if self._backend != "cloud" or self._refreshing or self._busy:
            return
        self._refreshing = True
        self._refresh_button.set_sensitive(False)
        self._workflow_combo.set_sensitive(False)
        self._backend_combo.set_sensitive(False)
        self._generate_button.set_sensitive(False)
        self._update_history_sensitivity()
        self._status.set_text("Loading saved workflows from Comfy Cloud…")
        threading.Thread(
            target=self._refresh_worker,
            daemon=True,
            name="comfy-cloud-workflows",
        ).start()

    def _refresh_worker(self) -> None:
        """Fetch and validate saved workflows without calling GTK or generating."""
        try:
            result = self._get_client("cloud").load_saved_workflows()
        except Exception as error:
            GLib.idle_add(self._refresh_failed, str(error))
        else:
            GLib.idle_add(self._refresh_succeeded, *result)

    def _refresh_finished(self) -> None:
        """Restore refresh controls after either outcome."""
        self._refreshing = False
        self._refresh_button.set_sensitive(self._backend == "cloud")
        self._refresh_button.set_visible(self._backend == "cloud")
        self._workflow_combo.set_sensitive(True)
        self._backend_combo.set_sensitive(True)
        self._update_generate_sensitivity()
        self._update_history_sensitivity()

    def _refresh_failed(self, message: str) -> bool:
        """Retain the current catalog and prompts when Cloud cannot be read."""
        self._refresh_finished()
        self._status.set_text(
            f"Could not load Cloud workflows: {message or 'Unknown error'} "
            "Bundled workflows remain available."
        )
        return False

    def _refresh_succeeded(
        self, remote_workflows: tuple, skipped: int, truncated: bool
    ) -> bool:
        """Install validated Cloud definitions without changing prompt text."""
        self._rebuild_workflow_model(remote_workflows)
        self._refresh_finished()
        details = []
        if skipped:
            details.append(f"{skipped} incompatible or unreadable skipped")
        if truncated:
            details.append("showing the first 500 Cloud records")
        suffix = f" ({'; '.join(details)})" if details else ""
        self._status.set_text(
            f"Loaded {len(remote_workflows)} compatible Cloud workflow(s); "
            f"workspace and bundled workflows are also available{suffix}. "
            "Refresh never generates or reloads local files."
        )
        return False

    def _on_workflow_changed(self, combo: Gtk.ComboBox) -> None:
        """Show the selected workflow and apply its defaults without clearing prompts."""
        definition = self._selected_workflow()
        if definition is None:
            self._workflow_description.set_text("")
            return
        self._workflow_description.set_text(
            f"Source: {definition.source_label} · Version: {definition.version}\n"
            f"{definition.description}"
        )
        if not self._suspend_workflow_defaults:
            self._apply_workflow_defaults(definition.defaults)
            self._image_consent.set_active(False)
        self._update_workflow_mode()

    def _apply_workflow_defaults(self, defaults: WorkflowDefaults) -> None:
        """Copy validated workflow defaults into the generation controls."""
        self._width.set_value(defaults.width)
        self._height.set_value(defaults.height)
        self._seed.set_value(defaults.seed)
        self._random_seed.set_active(defaults.random_seed)
        self._steps.set_value(defaults.steps)
        self._cfg.set_value(defaults.cfg)
        self._sampler_name.get_child().set_text(defaults.sampler_name)
        self._scheduler.get_child().set_text(defaults.scheduler)
        self._denoise.set_value(defaults.denoise)
        self._update_seed_sensitivity()

    def _update_workflow_mode(self) -> None:
        """Show upload consent and denoise only for image-input workflows."""
        definition = self._selected_workflow()
        image_to_image = bool(definition and definition.image_to_image)
        for widget in self._image_only_widgets:
            widget.set_visible(image_to_image)
        inpainting = bool(definition and definition.inpainting)
        if self._backend == "local":
            if inpainting:
                self._privacy.set_text(
                    "Local inpainting. Prompts, workflow, active-layer PNG, and selection mask "
                    "go only to local ComfyUI at http://127.0.0.1:8188, never Comfy Cloud. "
                    "The original layer, selection, and XCF are not modified."
                )
                self._image_consent.set_label(
                    "I consent to process the active layer and selection mask locally"
                )
            elif image_to_image:
                self._privacy.set_text(
                    "Local image-to-image. Prompts, workflow, and active-layer PNG go only "
                    "to local ComfyUI at http://127.0.0.1:8188, never Comfy Cloud. "
                    "The original layer and XCF are not modified."
                )
                self._image_consent.set_label("I consent to process the active layer locally")
            else:
                self._privacy.set_text(
                    "Local text-to-image. Prompts and workflow go only to local ComfyUI at "
                    "http://127.0.0.1:8188, never Comfy Cloud; document layers are not read."
                )
            self._update_generate_sensitivity()
            self._update_mode_sensitivity()
            return
        if inpainting:
            self._privacy.set_text(
                "Inpainting. Your prompts, workflow, a PNG copy of the active layer, "
                "and your selection mask are sent to Comfy Cloud. White mask areas "
                "are replaced. The original layer, selection, and XCF are not modified."
            )
            self._image_consent.set_label(
                "I consent to upload the active layer and selection mask"
            )
        elif image_to_image:
            self._privacy.set_text(
                "Image-to-image. Your prompts, workflow, and a PNG copy of the active "
                "layer are sent to Comfy Cloud. The original layer and XCF are not "
                "modified. Output size comes from the active layer."
            )
            self._image_consent.set_label("I consent to upload the active layer")
        else:
            self._privacy.set_text(
                "Text-to-image. Your prompts and workflow are sent to Comfy Cloud;\n"
                "the current GIMP document and its layers are not uploaded."
            )
        self._update_generate_sensitivity()
        self._update_mode_sensitivity()

    def _update_generate_sensitivity(self) -> None:
        """Require an idle dialog and upload consent for image generation."""
        definition = self._selected_workflow()
        consent_required = bool(definition and definition.image_to_image)
        consent_given = not consent_required or self._image_consent.get_active()
        self._generate_button.set_sensitive(
            not self._busy
            and not self._refreshing
            and definition is not None
            and consent_given
        )

    def _update_mode_sensitivity(self) -> None:
        """Use source dimensions for image-to-image and disable irrelevant controls."""
        definition = self._selected_workflow()
        image_to_image = bool(definition and definition.image_to_image)
        dimensions_enabled = (
            not image_to_image and not self._busy and not self._refreshing
        )
        self._width.set_sensitive(dimensions_enabled)
        self._height.set_sensitive(dimensions_enabled)

    def _on_response(self, _dialog: Gtk.Dialog, response: int) -> None:
        """Close an idle dialog without treating Generate as a response."""
        if (
            response == Gtk.ResponseType.CLOSE
            and not self._busy
            and not self._refreshing
        ):
            self.destroy()

    def _on_delete(self, _widget: Gtk.Widget, _event: object) -> bool:
        """Prevent ambiguous background results by keeping a busy dialog open."""
        if self._refreshing:
            self._status.set_text(
                "Please wait for the Cloud workflow refresh to finish."
            )
            return True
        if self._busy:
            message = (
                "Cancellation is still being confirmed; please wait."
                if self._cancel_requested
                else "Wait for local generation to finish before closing."
                if self._backend == "local"
                else "Cancel the job or wait for it to finish before closing."
            )
            self._status.set_text(message)
            return True
        return False

    @staticmethod
    def _text(view: Gtk.TextView) -> str:
        """Return all text from a GTK text view."""
        buffer = view.get_buffer()
        return buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)

    def _collect_settings(self) -> GenerationSettings:
        """Collect immutable settings from the dialog controls."""
        return GenerationSettings(
            positive_prompt=self._text(self._positive_prompt),
            negative_prompt=self._text(self._negative_prompt),
            width=self._width.get_value_as_int(),
            height=self._height.get_value_as_int(),
            seed=(
                None
                if self._random_seed.get_active()
                else self._seed.get_value_as_int()
            ),
            steps=self._steps.get_value_as_int(),
            cfg=self._cfg.get_value(),
            sampler_name=self._sampler_name.get_active_text() or "",
            scheduler=self._scheduler.get_active_text() or "",
            denoise=self._denoise.get_value(),
        )

    def _start_generation(self) -> None:
        """Validate input and run network work outside GIMP's main thread."""
        try:
            selected = self._selected_workflow()
            if selected is None:
                raise ComfyCloudError("Select a workflow before generating.")
            input_image_png = None
            input_mask_png = None
            self._result_offset = None
            if selected.image_to_image:
                if not self._image_consent.get_active():
                    raise ComfyCloudError(
                        "Consent to upload the active layer"
                        + (" and selection mask" if selected.inpainting else "")
                        + " before generating."
                    )
                if selected.inpainting:
                    input_image_png, input_mask_png = self._export_inpainting_inputs()
                else:
                    input_image_png = self._export_active_layer()
            settings = replace(
                self._collect_settings(),
                input_image="pending-upload.png" if selected.image_to_image else None,
                input_mask="pending-mask.png" if selected.inpainting else None,
            )
            workflow = prepare_catalog_workflow(selected.workflow, settings)
        except ComfyCloudError as error:
            self._status.set_text(str(error))
            return
        except Exception as error:
            self._status.set_text(f"Could not export the active layer: {error}")
            return

        self._cancel_requested = False
        self._cancel_event = threading.Event()
        self._set_busy(True)
        self._status.set_text(
            "Submitting generation to local ComfyUI…"
            if self._backend == "local"
            else "Submitting generation to Comfy Cloud…"
        )
        self._started_at = time.monotonic()
        self._update_elapsed()
        self._elapsed_timer = GLib.timeout_add(1000, self._update_elapsed)
        threading.Thread(
            target=self._generation_worker,
            args=(workflow, self._cancel_event, input_image_png, input_mask_png),
            daemon=True,
            name=f"comfy-{self._backend}-generation",
        ).start()

    def _selected_regular_layer(self) -> Gimp.Layer:
        """Return exactly one selected regular layer within Cloud's size limits."""
        if self._image is None:
            raise ComfyCloudError("Open an image and select a layer before generating.")
        layers = self._image.get_selected_layers()
        if len(layers) != 1:
            raise ComfyCloudError("Select exactly one active layer for image input.")
        layer = layers[0]
        if layer.is_group():
            raise ComfyCloudError("Select a regular layer, not a layer group.")
        width, height = layer.get_width(), layer.get_height()
        if width > 16384 or height > 16384 or width * height > 67_108_864:
            raise ComfyCloudError(
                "The active layer exceeds Cloud's 16,384-pixel edge or "
                "64-megapixel limit."
            )
        return layer

    @staticmethod
    def _read_temporary_png(image: Gimp.Image, label: str) -> bytes:
        """Export a temporary image to PNG bytes and delete the temporary file."""
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as output:
                temporary_path = Path(output.name)
            Gimp.file_save(
                Gimp.RunMode.NONINTERACTIVE,
                image,
                Gio.File.new_for_path(str(temporary_path)),
                None,
            )
            if temporary_path.stat().st_size > 50 * 1024 * 1024:
                raise ComfyCloudError(f"The {label} PNG exceeds the 50 MB limit.")
            return temporary_path.read_bytes()
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except OSError:
                    pass

    def _export_layer_png(self, layer: Gimp.Layer) -> bytes:
        """Copy one layer into a temporary RGB image and return PNG bytes."""
        temporary_image = Gimp.Image.new(
            layer.get_width(), layer.get_height(), Gimp.ImageBaseType.RGB
        )
        try:
            copied_layer = Gimp.Layer.new_from_drawable(layer, temporary_image)
            temporary_image.insert_layer(copied_layer, None, 0)
            copied_layer.set_offsets(0, 0)
            temporary_image.flatten()
            return self._read_temporary_png(temporary_image, "active-layer")
        finally:
            temporary_image.delete()

    @staticmethod
    def _layer_offsets(layer: Gimp.Layer) -> tuple[int, int]:
        """Return integer offsets from GIMP 3's named offset result."""
        offsets = layer.get_offsets()
        return offsets.offset_x, offsets.offset_y

    def _export_active_layer(self) -> bytes:
        """Export the active layer and remember its offset for result placement."""
        layer = self._selected_regular_layer()
        png = self._export_layer_png(layer)
        self._result_offset = self._layer_offsets(layer)
        return png

    def _export_inpainting_inputs(self) -> tuple[bytes, bytes]:
        """Export matching source and selection-mask PNGs without changing the XCF."""
        layer = self._selected_regular_layer()
        source_png = self._export_layer_png(layer)
        mask_png = self._export_selection_mask(layer)
        self._result_offset = self._layer_offsets(layer)
        return source_png, mask_png

    def _export_selection_mask(self, layer: Gimp.Layer) -> bytes:
        """Rasterize the source selection into the active layer's coordinates.

        White and gray selection values become the replacement mask; unselected
        pixels are black. Only temporary images are cropped and flattened.
        """
        bounds = Gimp.Selection.bounds(self._image)
        if not bounds.non_empty:
            raise ComfyCloudError("Make a non-empty GIMP selection before inpainting.")
        layer_x, layer_y = self._layer_offsets(layer)
        if not (
            bounds.x1 < layer_x + layer.get_width()
            and bounds.x2 > layer_x
            and bounds.y1 < layer_y + layer.get_height()
            and bounds.y2 > layer_y
        ):
            raise ComfyCloudError("The selection must overlap the active layer.")

        temporary_image = Gimp.Image.new(
            self._image.get_width(),
            self._image.get_height(),
            Gimp.ImageBaseType.GRAY,
        )
        previous_background = Gimp.context_get_background()
        try:
            Gimp.context_set_background(Gegl.Color.new("black"))
            copied_selection = Gimp.Layer.new_from_drawable(
                self._image.get_selection(), temporary_image
            )
            temporary_image.insert_layer(copied_selection, None, 0)
            copied_selection.set_offsets(0, 0)
            temporary_image.flatten()
            temporary_image.crop(
                layer.get_width(), layer.get_height(), -layer_x, -layer_y
            )
            temporary_image.flatten()
            return self._read_temporary_png(temporary_image, "selection-mask")
        finally:
            Gimp.context_set_background(previous_background)
            temporary_image.delete()

    def _request_cancellation(self) -> None:
        """Request one remote cancellation without closing the active dialog."""
        if (
            self._backend != "cloud"
            or not self._busy
            or self._cancel_requested
            or self._cancel_event is None
        ):
            return
        self._cancel_requested = True
        self._cancel_event.set()
        self._cancel_button.set_sensitive(False)
        self._status.set_text("Cancellation will be sent to Comfy Cloud…")

    @staticmethod
    def _format_elapsed(seconds: float) -> str:
        """Format nonnegative elapsed seconds as minutes and seconds."""
        whole_seconds = int(max(0.0, seconds))
        return f"{whole_seconds // 60}:{whole_seconds % 60:02d}"

    def _update_elapsed(self) -> bool:
        """Refresh elapsed time on the GTK main thread once per second."""
        if self._started_at is not None:
            elapsed = self._format_elapsed(time.monotonic() - self._started_at)
            self._elapsed.set_text(f"Elapsed: {elapsed}")
        return self._busy

    def _stop_elapsed_timer(self) -> None:
        """Stop the timer while retaining the final elapsed time in the dialog."""
        self._update_elapsed()
        if self._elapsed_timer is not None:
            GLib.source_remove(self._elapsed_timer)
            self._elapsed_timer = None

    def _update_seed_sensitivity(self) -> None:
        """Enable the fixed seed only when random generation is off and idle."""
        self._seed.set_sensitive(not self._busy and not self._random_seed.get_active())

    def _set_busy(self, busy: bool) -> None:
        """Prevent edits and duplicate submissions while a job is active."""
        self._busy = busy
        self._update_generate_sensitivity()
        self._cancel_button.set_sensitive(
            busy and self._backend == "cloud" and not self._cancel_requested
        )
        self._refresh_button.set_sensitive(
            not busy and not self._refreshing and self._backend == "cloud"
        )
        self._backend_combo.set_sensitive(not busy and not self._refreshing)
        for control in self._controls:
            control.set_sensitive(not busy and not self._refreshing)
        self._update_history_sensitivity()
        self._update_seed_sensitivity()
        self._update_mode_sensitivity()

    def _generation_progress(self, text: str) -> bool:
        """Show a worker status update on the GTK main thread."""
        self._status.set_text(text)
        self._cancel_button.set_sensitive(
            self._busy
            and self._backend == "cloud"
            and not self._cancel_requested
            and text != "Downloading generated PNG…"
        )
        return False

    def _generation_worker(
        self,
        workflow: dict,
        cancel_event: threading.Event,
        input_image_png: bytes | None,
        input_mask_png: bytes | None,
    ) -> None:
        """Execute upload and Cloud requests without making GTK or GIMP calls."""
        try:
            result = self._get_client().generate_result(
                workflow,
                progress=lambda text: GLib.idle_add(self._generation_progress, text),
                cancel_requested=cancel_event.is_set,
                input_image_png=input_image_png,
                mask_image_png=input_mask_png,
            )
        except Exception as error:
            GLib.idle_add(self._generation_failed, str(error))
        else:
            GLib.idle_add(self._generation_succeeded, result)

    def _generation_failed(self, message: str) -> bool:
        """Show a failure on the main thread without changing the document."""
        self._stop_elapsed_timer()
        self._set_busy(False)
        self._status.set_text(message or "Generation failed.")
        return False

    def _generation_succeeded(self, result: GenerationResult) -> bool:
        """Retain and import a verified PNG on GIMP's main thread."""
        image_bytes = result.image_png
        entry = self._remember_result(result)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as output:
                output.write(image_bytes)
                temporary_path = Path(output.name)
            self._insert_result(temporary_path, entry)
            alpha_note = (
                "Alpha channel present; review transparent edges and halos."
                if inspect_png(image_bytes)[2]
                else "No alpha channel; transparency-halo review is not applicable."
            )
            self._status.set_text(
                (
                    "Completed: image opened in GIMP. "
                    if self._image is None
                    else "Completed: image added as a new regular layer. "
                )
                + alpha_note
            )
        except Exception as error:
            self._status.set_text(
                f"Image was generated but could not be imported: {error} "
                "The downloaded result is available in Session history for an explicit retry."
            )
        finally:
            self._stop_elapsed_timer()
            self._set_busy(False)
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except OSError:
                    pass
        return False

    def _insert_result(self, path: Path, entry: HistoryEntry | None = None) -> None:
        """Insert a labeled regular root layer and attach persistent provenance.

        Generation remains outside this GIMP undo transaction. Existing layers and
        groups are neither selected as input containers nor replaced.
        """
        source = Gio.File.new_for_path(str(path))
        if self._image is None:
            image = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, source)
            layer = image.get_layers()[0]
            layer.set_name(result_layer_name(entry.job_id) if entry else "Comfy Cloud")
            if entry is not None:
                provenance = self._entry_provenance(
                    entry,
                    layer.get_width(),
                    layer.get_height(),
                    layer.has_alpha(),
                    None,
                )
                layer.attach_parasite(
                    Gimp.Parasite.new(
                        PROVENANCE_PARASITE,
                        Gimp.PARASITE_PERSISTENT,
                        canonical_json_bytes(provenance),
                    )
                )
            Gimp.Display.new(image)
            Gimp.displays_flush()
            return

        document = self._image.get_file()
        document_path = document.get_path() if document is not None else None
        self._image.undo_group_start()
        try:
            layer = Gimp.file_load_layer(
                Gimp.RunMode.NONINTERACTIVE, self._image, source
            )
            if layer.is_group():
                raise ComfyCloudError("Cloud PNG import unexpectedly produced a group.")
            layer.set_name(result_layer_name(entry.job_id) if entry else "Comfy Cloud")
            if self._result_offset is not None:
                layer.set_offsets(*self._result_offset)
            else:
                layer.set_offsets(
                    (self._image.get_width() - layer.get_width()) // 2,
                    (self._image.get_height() - layer.get_height()) // 2,
                )
            if entry is not None:
                provenance = self._entry_provenance(
                    entry,
                    layer.get_width(),
                    layer.get_height(),
                    layer.has_alpha(),
                    document_path,
                )
                layer.attach_parasite(
                    Gimp.Parasite.new(
                        PROVENANCE_PARASITE,
                        Gimp.PARASITE_PERSISTENT,
                        canonical_json_bytes(provenance),
                    )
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
            "Send text prompts and generation settings to Comfy Cloud and insert the result as a new layer.",
            name,
        )
        procedure.set_attribution(
            "AI-Workspace contributors", "AI-Workspace contributors", "2026"
        )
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
            dialog = ComfyCloudDialog(image)
            dialog.run()
        except Exception as error:
            Gimp.message(f"Comfy Cloud: {error}")
            return procedure.new_return_values(
                Gimp.PDBStatusType.EXECUTION_ERROR, GLib.Error(str(error))
            )
        return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, GLib.Error())


if __name__ == "__main__":
    Gimp.main(ComfyCloudPlugin.__gtype__, sys.argv)
