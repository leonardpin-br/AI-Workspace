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

FLUX 3 generation/editing bypasses the failed `TextGenerateV2` prompt upsampler and uses the entered prompt directly. In the plugin adapter, FLUX 3 image editing uses `ReferenceMultiLatent` with `resolution="keep resolution"` so it does not apply the official demo's one-megapixel downscale. Because VAE decoding can round an edge to its latent granularity (the saved 1920 × 1080 test produced 1920 × 1072), the adapter also reads the uploaded source with `GetImageSize` and restores those exact dimensions after decoding with non-cropping Lanczos `ImageScale`. FLUX Fill receives the active layer plus the separately exported GIMP selection mask. Leave its negative prompt empty because the official graph derives negative conditioning. Generated results still enter GIMP as new layers; Krita uses the documented file-based handoff.

All image-input snapshots retain official demo inputs and instructions for manual Cloud UI use. Replace the source, prompt, and applicable mask/bounding-box controls before running; the GIMP adapter supplies its reviewed prompt/source/mask/resolution behavior during preparation. Review the corresponding `.options.v1.json` locally.

P1 live validation is complete. The user confirmed successful adapted text-to-image and FLUX Fill inpainting runs; neither earlier run has a reliably recorded job ID or actual charge here. Adapted image editing exposed first the one-megapixel downscale and then a residual 1920 × 1072 VAE-rounded result from a 1920 × 1080 source. Exact source-size restoration is implemented, covered offline, dry-run validated, and confirmed by live job `db293f8d-95b0-4ca8-bd61-75e5ba7d926a`: the new GIMP layer is exactly 1920 × 1080 at offset (0,0). The job used seed 20261225, 25.544929 GPU seconds, and 6.98 credits. These snapshots are not benchmarked, and no future paid generation is approved by this document.

For layer-decomposition evaluation, compare Nano Banana 3 against an approved Seedream baseline. Test semantic separation, full-canvas registration, transparency, halos, and text artifacts before automation.

P3 offline preparation now preserves `nano-banana3-layer-decomposition.workflow.v1.json` and `seedream-layer-separation.workflow.v1.json` with source sidecars. These are official revision-0 editor snapshots for inspection/manual use and controlled `run_template` proposals; they are **not** added to the plugin's exact FLUX snapshot allowlist, local runtime catalog, or modern adapter. The Seedream proposal explicitly selects `seedream 5.0 pro`, standard prompt optimization, and `crop_layers=false`, overriding the template node's Flash default. See `Documentation/Benchmarks/gimp-layer-decomposition-benchmark-protocol.v1.md` and the separate pilot proposal. The synthetic pilot source is `Assets/Images/gimp-layer-poster-001.v1.png`. No upload or generation is authorized by these artifacts.

Implementation and acceptance requirements: [GIMP plan](../../../Documentation/Workflows/gimp-development-implementation-plan.md) and [Krita plan](../../../Documentation/Workflows/krita-development-implementation-plan.md). Common rules: [Shared](../Shared/README.md). No job is authorized by this directory.
