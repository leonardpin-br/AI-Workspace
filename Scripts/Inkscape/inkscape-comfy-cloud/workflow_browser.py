#!/usr/bin/env python3
"""GTK selector for reviewed local and saved-Cloud Inkscape workflows."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any

from cloud_workflows import SPECS_BY_ID, WorkflowAdapterError, prepare_workflow


def local_entries(workspace: Path) -> list[dict[str, Any]]:
    """Load the exact supported vendored editor snapshots."""
    entries = []
    root = workspace / "Workflows" / "Comfy-Cloud" / "Inkscape"
    for spec in SPECS_BY_ID.values():
        path = root / (spec.basename + ".workflow.v1.json")
        graph = json.loads(path.read_text(encoding="utf-8"))
        checked_spec, _api = prepare_workflow(graph)
        entries.append(
            {
                "source": "local",
                "title": checked_spec.title,
                "document_id": checked_spec.document_id,
                "workflow_path": str(path),
                "requires_input": checked_spec.requires_input,
                "graph": graph,
            }
        )
    return entries


def cloud_entries(client: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """Refresh only recognized saved records; return entries and skip reasons."""
    records, truncated = client.list_saved_workflows()
    candidates = []
    names = {spec.basename + ".workflow.v1" for spec in SPECS_BY_ID.values()}
    names.update(
        spec.basename + ".browser-verified.v1" for spec in SPECS_BY_ID.values()
    )
    filenames = {name + ".json" for name in names}
    for record in records:
        name = record.get("name")
        path = record.get("path")
        workflow_id = record.get("workflow_id") or record.get("id")
        if name in names or path in filenames or (
            isinstance(path, str) and Path(path).name in filenames
        ):
            candidates.append((str(workflow_id), name or path))

    entries = []
    skipped = []
    for workflow_id, name in candidates:
        try:
            graph = client.get_saved_workflow(workflow_id)
            spec, _api = prepare_workflow(graph)
        except (WorkflowAdapterError, ValueError, RuntimeError) as error:
            skipped.append("{}: {}".format(name, error))
            continue
        entries.append(
            {
                "source": "cloud",
                "title": str(name),
                "document_id": spec.document_id,
                "workflow_id": workflow_id,
                "requires_input": spec.requires_input,
                "graph": graph,
            }
        )
    if truncated:
        skipped.append("Cloud listing exceeded 500 records; later records were not inspected.")
    return entries, skipped


def _browse_for_input_image(parent: Any, image_entry: Any, Gtk: Any) -> None:
    """Choose a supported raster input and populate the existing image entry.

    Args:
        parent: Parent dialog for the modal file chooser.
        image_entry: GTK entry whose text receives the selected filename.
        Gtk: GTK 3 module, supplied by the caller after version initialization.
    """
    chooser = Gtk.FileChooserDialog(
        title="Select input image",
        transient_for=parent,
        action=Gtk.FileChooserAction.OPEN,
    )
    chooser.add_buttons(
        "Cancel",
        Gtk.ResponseType.CANCEL,
        "Open",
        Gtk.ResponseType.OK,
    )
    image_filter = Gtk.FileFilter()
    image_filter.set_name("Raster images (PNG, JPEG, WebP)")
    for mime_type in ("image/png", "image/jpeg", "image/webp"):
        image_filter.add_mime_type(mime_type)
    chooser.add_filter(image_filter)
    try:
        if chooser.run() == Gtk.ResponseType.OK:
            filename = chooser.get_filename()
            if filename:
                image_entry.set_text(filename)
    finally:
        chooser.destroy()


def choose_with_gtk(
    client: Any,
    workspace: Path,
    prompt: str,
    seed: str,
    output_dir: str,
    input_image: str = "",
) -> dict[str, Any] | None:
    """Display the selector and return a choice only after Generate is clicked."""
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    entries = local_entries(workspace)
    selected: dict[str, Any] | None = None

    dialog = Gtk.Dialog(title="Comfy Cloud SVG Workflows")
    dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
    generate = dialog.add_button("Generate (paid)", Gtk.ResponseType.OK)
    generate.get_style_context().add_class("suggested-action")
    dialog.set_default_size(700, 420)
    box = dialog.get_content_area()
    box.set_spacing(8)
    box.set_margin_top(12)
    box.set_margin_bottom(12)
    box.set_margin_start(12)
    box.set_margin_end(12)

    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    selector = Gtk.ComboBoxText()
    refresh = Gtk.Button(label="Refresh saved Cloud workflows")
    row.pack_start(selector, True, True, 0)
    row.pack_start(refresh, False, False, 0)
    box.pack_start(row, False, False, 0)

    status = Gtk.Label(label="Local reviewed snapshots loaded; Cloud is not contacted until Refresh.")
    status.set_xalign(0)
    status.set_line_wrap(True)
    box.pack_start(status, False, False, 0)
    box.pack_start(Gtk.Label(label="Prompt"), False, False, 0)
    prompt_buffer = Gtk.TextBuffer()
    prompt_buffer.set_text(prompt)
    prompt_view = Gtk.TextView(buffer=prompt_buffer)
    prompt_view.set_wrap_mode(Gtk.WrapMode.WORD)
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    scroll.add(prompt_view)
    box.pack_start(scroll, True, True, 0)

    settings = Gtk.Grid(column_spacing=8, row_spacing=8)
    settings.attach(Gtk.Label(label="Seed (blank keeps snapshot value)"), 0, 0, 1, 1)
    seed_entry = Gtk.Entry(text=seed)
    settings.attach(seed_entry, 1, 0, 1, 1)
    settings.attach(Gtk.Label(label="Output directory"), 0, 1, 1, 1)
    output_entry = Gtk.Entry(text=output_dir)
    output_entry.set_hexpand(True)
    settings.attach(output_entry, 1, 1, 1, 1)
    settings.attach(Gtk.Label(label="Input image (required when indicated)"), 0, 2, 1, 1)
    image_entry = Gtk.Entry(text=input_image)
    image_entry.set_hexpand(True)
    browse_image = Gtk.Button(label="Browse…")
    image_controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    image_controls.pack_start(image_entry, True, True, 0)
    image_controls.pack_start(browse_image, False, False, 0)
    settings.attach(image_controls, 1, 2, 1, 1)
    box.pack_start(settings, False, False, 0)

    def on_browse_image(_button: Any) -> None:
        _browse_for_input_image(dialog, image_entry, Gtk)

    browse_image.connect("clicked", on_browse_image)

    def update_generate_sensitivity(*_args: Any) -> None:
        index = selector.get_active()
        available = 0 <= index < len(entries)
        required = available and entries[index].get("requires_input", False)
        generate.set_sensitive(
            available and (not required or bool(image_entry.get_text().strip()))
        )

    def rebuild() -> None:
        selector.remove_all()
        for index, entry in enumerate(entries):
            selector.append(str(index), "{} — {}".format(entry["source"].title(), entry["title"]))
        if entries:
            selector.set_active(0)
        update_generate_sensitivity()

    def on_refresh(_button: Any) -> None:
        refresh.set_sensitive(False)
        status.set_text("Reading saved Cloud workflows; no jobs are being submitted…")
        try:
            cloud, skipped = cloud_entries(client)
            entries[:] = [*local_entries(workspace), *cloud]
            message = "Loaded {} local and {} saved-Cloud workflows.".format(
                len(entries) - len(cloud), len(cloud)
            )
            if skipped:
                message += " Skipped {} unsupported record(s).".format(len(skipped))
            status.set_text(message)
        except Exception as error:
            status.set_text("Cloud Refresh failed: {}".format(error))
        finally:
            rebuild()
            refresh.set_sensitive(True)

    refresh.connect("clicked", on_refresh)
    selector.connect("changed", update_generate_sensitivity)
    image_entry.connect("changed", update_generate_sensitivity)
    rebuild()
    dialog.show_all()
    response = dialog.run()
    if response == Gtk.ResponseType.OK and selector.get_active() >= 0:
        selected = dict(entries[selector.get_active()])
        bounds = prompt_buffer.get_bounds()
        selected["prompt"] = prompt_buffer.get_text(*bounds, True)
        selected["seed"] = seed_entry.get_text()
        selected["output_dir"] = output_entry.get_text()
        selected["input_image"] = image_entry.get_text()
    dialog.destroy()
    return selected


def _bootstrap_client(workspace: Path) -> Any:
    """Load the workspace shared client without exposing its credential."""
    client_path = (
        workspace / "Scripts/Common/comfy-cloud-client/comfy_cloud_client.py"
    )
    spec = importlib.util.spec_from_file_location("inkscape_comfy_shared_client", client_path)
    if spec is None or spec.loader is None or not client_path.is_file():
        raise RuntimeError("Shared Comfy Cloud client is unavailable: {}".format(client_path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    api_key = os.environ.get("COMFY_CLOUD_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("COMFY_CLOUD_API_KEY is not configured.")
    return module.ComfyCloudClient(api_key)


def main() -> None:
    """Run the trusted selector helper and serialize its nonsecret choice."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", default="")
    parser.add_argument("--seed", default="")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--input-image", default="")
    args = parser.parse_args()
    workspace_text = os.environ.get("AI_WORKSPACE", "")
    if not workspace_text:
        raise SystemExit("AI_WORKSPACE is not configured.")
    workspace = Path(workspace_text).resolve()
    client = _bootstrap_client(workspace)
    result = choose_with_gtk(
        client, workspace, args.prompt, args.seed, args.output_dir, args.input_image
    )
    if result is None:
        raise SystemExit(2)
    sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
