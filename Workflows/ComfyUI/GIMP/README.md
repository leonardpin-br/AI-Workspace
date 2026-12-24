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

These exact official snapshots are supported by the workspace plugin's template-specific `modern_workflows.py` adapter and listed in `GIMP/workflows.json`. They can be selected locally or retrieved through explicit Cloud Refresh. The adapter separately allowlists the vendored snapshots and their observed Cloud-normalized representations, which reorder nodes/links and normalize UI metadata. Semantic edits or different resaves can require a new reviewed adapter; this is not fuzzy matching or arbitrary subgraph support.

FLUX 3 generation/editing bypasses the failed `TextGenerateV2` prompt upsampler and uses the entered prompt directly. In the plugin adapter, FLUX 3 image editing uses `ReferenceMultiLatent` with `resolution="keep resolution"` so it does not apply the official demo's one-megapixel downscale. FLUX Fill receives the active layer plus the separately exported GIMP selection mask. Leave its negative prompt empty because the official graph derives negative conditioning. Generated results still enter GIMP as new layers; Krita uses the documented file-based handoff.

All image-input snapshots retain official demo inputs and instructions for manual Cloud UI use. Replace the source, prompt, and applicable mask/bounding-box controls before running; the GIMP adapter supplies its reviewed prompt/source/mask/resolution behavior during preparation. Review the corresponding `.options.v1.json` locally.

The user confirmed one successful adapted text-to-image run. An adapted image-edit run exposed the one-megapixel downscale, which is now corrected and covered offline but still requires an explicitly authorized live retest. Adapted FLUX Fill inpainting also remains untested. These snapshots are not benchmarked, and no future paid generation is approved by this document.

For layer-decomposition evaluation, compare Nano Banana 3 against an approved Seedream baseline. Test semantic separation, full-canvas registration, transparency, halos, and text artifacts before automation.

Implementation and acceptance requirements: [GIMP plan](../../../Documentation/Workflows/gimp-development-implementation-plan.md) and [Krita plan](../../../Documentation/Workflows/krita-development-implementation-plan.md). Common rules: [Shared](../Shared/README.md). No job is authorized by this directory.
