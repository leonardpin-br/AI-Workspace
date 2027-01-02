# Comfy Cloud workflow library

Versioned workflow references stored locally for **Comfy Cloud execution**. This directory is not the local ComfyUI library; see [ComfyUI Local](../ComfyUI-Local/README.md) for that separate backend.

Two distinct formats are present:

- **`.workflow.vN.json` — editor/save JSON:** manual Comfy Cloud UI import only.
- **`.api.vN.json` — API JSON:** declarative Cloud API graphs for a controlled submission client after explicit approval; they are not editor snapshots.

Execution state is **per workflow**, not global. The manifest currently records six completed workflows and eight marked `not-executed`. Consult [the manifest](manifest.v1.json) and the corresponding run or benchmark evidence rather than inferring current state from the file format. A completed execution is not blanket approval for another paid run.

## Library map

- [Shared policy and naming](Shared/README.md)
- [GIMP](GIMP/README.md) — three `GIMP-Krita` Cloud editor snapshots for text-to-image, masked inpainting, and instruction-based image editing
- [Krita](Krita/README.md) — file-first raster/paint handoffs using the shared `GIMP-Krita` Cloud snapshots
- [Inkscape](Inkscape/README.md) — Recraft 4.1 editor/API graphs and Quiver Arrow editor snapshots
- [Blender](Blender/README.md) — Hunyuan3D 3.6 editor/API graphs
- [Scribus](Scribus/README.md) — independently authored Nano Banana 3 editorial-image Cloud API graph with its `node`/`input` adapter companion
- [Schemas and manifest guide](Schema/README.md)
- [Library manifest](manifest.v1.json)

Official editor downloads have `.source.v1.json` provenance sidecars. Every graph has a format-matched `.options.v1.json` or `.api.options.v1.json` companion, and the manifest records workflow SHA-256 digests. API companions use adapter-specific top-level mappings: `node_id`/`input` for Inkscape/Blender and `node`/`input` plus optional metadata for Scribus. Independently authored API graphs do not inherit the editor snapshot’s source sidecar.

See the [integration architecture](../../Documentation/Architecture/comfy-cloud-integration.md), [model-selection guideline](../../Documentation/Guidelines/model-selection-and-evaluation.md), and [implementation plans](../../Documentation/Workflows/README.md).

## Safe use

Validate JSON, hash, and companion metadata. For editor snapshots, use only manual Cloud UI import. For API graphs, verify required node inputs and API options mappings, replace placeholders with authorized uploaded assets, confirm current pricing, and obtain explicit approval before a controlled client submits once. Record the owned job ID and verified terminal result. Never treat a stored graph as evidence of generation.

Cloud graphs may contain hosted partner nodes or model requirements unavailable locally. Do not run them on local ComfyUI merely because they use ComfyUI JSON; local use requires a separately reviewed and validated graph under `Workflows/ComfyUI-Local/`.
