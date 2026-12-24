"""Blender 4.2+ sidebar for explicit Comfy Cloud API-workflow execution."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from . import comfy_cloud_bridge as bridge

bl_info = {
    "name": "Comfy Cloud GLB Bridge",
    "author": "AI Workspace",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "3D View > Sidebar > Comfy Cloud",
    "description": "Run an API workflow and import completed GLB outputs",
    "category": "Import-Export",
}

_STATE: dict[str, Any] = {"controller": None}


def _properties(context: Any) -> Any:
    return context.window_manager.comfy_cloud


def _set_status(context: Any, message: str) -> None:
    _properties(context).status = message


def _job_status_text(job: Any) -> str:
    """Extract a display-only status without assuming one Cloud job schema."""
    if not isinstance(job, dict):
        return "Cloud job is running…"
    status = job.get("status", "in_progress")
    if isinstance(status, dict):
        status = status.get("status") or status.get("status_str") or "in_progress"
    return "Cloud job: {}".format(str(status).replace("_", " "))


def _restore_selection(context: Any, selected: list[Any], active: Any) -> None:
    """Restore the user's pre-import selection and active object exactly."""
    for obj in context.selected_objects:
        obj.select_set(False)
    for obj in selected:
        obj.select_set(True)
    context.view_layer.objects.active = active


def _import_glb(context: Any, filename: str) -> str:
    """Import one validated GLB into a fresh collection without deleting data."""
    path = bridge.validate_glb(filename)
    before_objects = set(bpy.data.objects)
    selected = list(context.selected_objects)
    active = context.view_layer.objects.active
    collection = bpy.data.collections.new("AI Generated")
    context.scene.collection.children.link(collection)
    try:
        result = bpy.ops.import_scene.gltf(filepath=str(path))
        if "FINISHED" not in result:
            raise bridge.BridgeError(
                "Blender's glTF importer did not finish for '{}'.".format(path)
            )
        imported = set(bpy.data.objects) - before_objects
        if not imported:
            raise bridge.BridgeError(
                "The glTF importer finished but created no objects for '{}'.".format(path)
            )
        for obj in imported:
            for old_collection in list(obj.users_collection):
                old_collection.objects.unlink(obj)
            collection.objects.link(obj)
        return "Imported {} object(s) from {} into '{}'".format(
            len(imported), path, collection.name
        )
    except Exception as exc:
        raise bridge.BridgeError(
            "GLB import failed for '{}': {} Any objects created before the failure "
            "were left in the scene for inspection; no existing objects were deleted.".format(
                path, exc
            )
        ) from exc
    finally:
        _restore_selection(context, selected, active)


def _record_provenance(request: Any, job_id: str, paths: list[str], notes: list[str]) -> None:
    """Write credential-free provenance to a new Blender text block."""
    base_name = "Comfy Cloud - {}".format(job_id or "unknown job")
    text = bpy.data.texts.new(base_name)
    text.write(bridge.provenance_text(request, job_id, paths, notes))


def _handle_result(context: Any, event: dict[str, Any]) -> None:
    """Validate, import, and record one queued result on Blender's main thread."""
    paths = event["paths"]
    notes = []
    for filename in paths:
        if Path(filename).suffix.lower() != ".glb":
            notes.append("Skipped non-GLB output: {}".format(filename))
            continue
        try:
            notes.append(_import_glb(context, filename))
        except Exception as exc:
            notes.append(str(exc))
    _record_provenance(event["request"], event["job_id"], paths, notes)
    successes = sum(note.startswith("Imported ") for note in notes)
    failures = len(notes) - successes
    if successes:
        _set_status(
            context,
            "Completed job {}: {} GLB(s) imported; {} other/failed output(s). "
            "See the provenance text block.".format(event["job_id"], successes, failures),
        )
    else:
        _set_status(
            context,
            "Job {} downloaded, but no GLB was imported. See the Comfy Cloud "
            "provenance text block for details.".format(event["job_id"]),
        )


def _poll_worker() -> Optional[float]:
    """Consume worker events and perform Blender data operations on main thread."""
    controller = _STATE.get("controller")
    if controller is None:
        return None
    context = bpy.context
    while not controller.events.empty():
        event = controller.events.get_nowait()
        kind = event["kind"]
        if kind == "status":
            _set_status(context, event["message"])
        elif kind == "progress":
            _set_status(context, _job_status_text(event["job"]))
        elif kind == "submitted":
            _properties(context).job_id = event["job_id"]
            _set_status(context, "Submitted job {}. Waiting for Cloud…".format(event["job_id"]))
        elif kind == "result":
            _handle_result(context, event)
        elif kind == "error":
            _set_status(context, "Stopped: {} No automatic retry was made.".format(event["message"]))
    if not controller.active and controller.events.empty():
        _STATE["controller"] = None
        return None
    return 0.25


class COMFY_CLOUD_OT_run(bpy.types.Operator):
    """Validate local fields and start one non-blocking Cloud job."""

    bl_idname = "comfy_cloud.run"
    bl_label = "Run Workflow"
    bl_description = "Submit once; completed GLBs import through the main-thread timer"

    def execute(self, context: Any) -> set[str]:
        if _STATE.get("controller") is not None:
            self.report({"WARNING"}, "A Cloud job is already active or being processed.")
            return {"CANCELLED"}
        props = _properties(context)
        try:
            request = bridge.build_request(
                workflow_path=props.workflow_path,
                output_directory=props.output_directory,
                source_image=props.source_image,
                use_seed=props.use_seed,
                seed=props.seed,
            )
            client_module = bridge.bootstrap_client()
            controller = bridge.BridgeController()
            controller.start(request, client_module.ComfyCloudClient)
        except Exception as exc:
            _set_status(context, "Not submitted: {}".format(exc))
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _STATE["controller"] = controller
        props.job_id = ""
        _set_status(context, "Worker started. No workflow has been submitted yet.")
        bpy.app.timers.register(_poll_worker, first_interval=0.25)
        return {"FINISHED"}


class COMFY_CLOUD_OT_cancel(bpy.types.Operator):
    """Request one cooperative cancellation of the active job."""

    bl_idname = "comfy_cloud.cancel"
    bl_label = "Cancel Job"
    bl_description = "Cancel cooperatively; wait for Cloud confirmation, never resubmit"

    def execute(self, context: Any) -> set[str]:
        controller = _STATE.get("controller")
        if controller is None:
            self.report({"INFO"}, "No active Cloud job.")
            return {"CANCELLED"}
        controller.cancel()
        _set_status(
            context,
            "Cancellation requested. If submitted, Cloud must confirm cancellation; "
            "do not assume the job stopped.",
        )
        return {"FINISHED"}


class COMFY_CLOUD_PT_panel(bpy.types.Panel):
    """Expose local workflow configuration in the 3D View sidebar."""

    bl_label = "Comfy Cloud"
    bl_idname = "COMFY_CLOUD_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Comfy Cloud"

    def draw(self, context: Any) -> None:
        layout = self.layout
        props = _properties(context)
        layout.label(
            text="API key: {}".format(
                "configured" if __import__("os").environ.get("COMFY_API_KEY") else "missing COMFY_API_KEY"
            )
        )
        layout.prop(props, "workflow_path", text="Workflow JSON")
        layout.prop(props, "source_image", text="Source image")
        layout.prop(props, "output_directory", text="Output directory")
        layout.prop(props, "use_seed", text="Set seed")
        row = layout.row()
        row.enabled = props.use_seed
        row.prop(props, "seed", text="Seed")
        active = _STATE.get("controller") is not None
        row = layout.row()
        row.enabled = not active
        row.operator("comfy_cloud.run", icon="PLAY")
        row = layout.row()
        row.enabled = active
        row.operator("comfy_cloud.cancel", icon="CANCEL")
        layout.label(text="Status:")
        layout.label(text=props.status[:250])
        if props.job_id:
            layout.label(text="Job: " + props.job_id)


class ComfyCloudProperties(bpy.types.PropertyGroup):
    """Store non-secret UI fields; the API key is always read from the environment."""

    workflow_path: StringProperty(
        name="API workflow JSON", subtype="FILE_PATH", default=""
    )
    source_image: StringProperty(name="Optional source image", subtype="FILE_PATH", default="")
    output_directory: StringProperty(
        name="Output directory",
        subtype="DIR_PATH",
        default=bridge.default_output_directory(),
    )
    use_seed: BoolProperty(name="Set mapped seed", default=False)
    seed: IntProperty(name="Seed", default=0, min=0, max=2**63 - 1)
    status: StringProperty(name="Status", default="Ready; no Cloud request made.")
    job_id: StringProperty(name="Job ID", default="")


_CLASSES = (ComfyCloudProperties, COMFY_CLOUD_OT_run, COMFY_CLOUD_OT_cancel, COMFY_CLOUD_PT_panel)


def register() -> None:
    """Register sidebar classes and non-secret window-manager properties."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.comfy_cloud = bpy.props.PointerProperty(type=ComfyCloudProperties)


def unregister() -> None:
    """Unregister the UI and request worker cancellation without blocking Blender."""
    controller = _STATE.get("controller")
    if controller is not None:
        controller.cancel()
    _STATE["controller"] = None
    if hasattr(bpy.types.WindowManager, "comfy_cloud"):
        del bpy.types.WindowManager.comfy_cloud
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
