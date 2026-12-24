# GIMP and Krita shared workflow candidates

Three official **editor/save** snapshots are vendored here for manual Comfy Cloud UI import and subsequent file-based GIMP or Krita handoffs:

| Suggested Cloud library name | Manual-import file | Purpose |
|---|---|---|
| `GIMP-Krita \| 01 Text to Image \| FLUX 3 Klein` | `gimp-krita-flux3-klein-text-to-image.workflow.v1.json` | New raster from an approved brief |
| `GIMP-Krita \| 02 Inpainting \| FLUX.1 Fill` | `gimp-krita-flux1-fill-inpainting.workflow.v1.json` | Masked replacement with FLUX Fill |
| `GIMP-Krita \| 03 Image to Image \| FLUX 3 Klein` | `gimp-krita-flux3-klein-image-to-image.workflow.v1.json` | Instruction-based editing of one authorized source |

The `GIMP-Krita` prefix compensates for the Cloud library's lack of folders. The files remain under `GIMP/` because that location was explicitly chosen for this shared raster set; their options companions use `target_application: Shared`.

## Import boundary and compatibility

Import **only** the three `.workflow.v1.json` files through the Cloud UI. Do not import the `.source.v1.json` or `.options.v1.json` companions: they are local provenance/review metadata. Rename or save the imported workflows using the suggested prefixes above.

These official graphs use newer nodes/subgraphs and **do not pass the current GIMP plugin's narrow editor converter**. They are deliberately absent from `GIMP/workflows.json`; adding them there would make the workspace catalog invalid. Use the Cloud UI manually, then import the reviewed PNG into a new GIMP layer or Krita paint layer/group. Plugin support for these graphs is a separate development task.

All image-input snapshots retain official demo inputs and instructions. Replace the source, prompt, and applicable mask/bounding-box controls before running. Review the corresponding `.options.v1.json` locally. No snapshot has been executed, benchmarked, or approved for paid generation.

For layer-decomposition evaluation, compare Nano Banana 3 against an approved Seedream baseline. Test semantic separation, full-canvas registration, transparency, halos, and text artifacts before automation.

Implementation and acceptance requirements: [GIMP plan](../../../Documentation/Workflows/gimp-development-implementation-plan.md) and [Krita plan](../../../Documentation/Workflows/krita-development-implementation-plan.md). Common rules: [Shared](../Shared/README.md). No job is authorized by this directory.
