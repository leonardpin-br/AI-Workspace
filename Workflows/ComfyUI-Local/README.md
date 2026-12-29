# ComfyUI Local workflow library

This directory is reserved for workflows authored or adapted for the **local ComfyUI server** and validated against its installed nodes, models, inputs, and hardware.

The GIMP folder contains a separately adapted and versioned SDXL Turbo text-to-image graph. See [its model, license, adaptation, and validation record](GIMP/README.md). The existing model-free local test fixture remains with its test suite and is not presented as a model workflow. The verified local environment has an NVIDIA GeForce RTX 3060 Ti with 8 GiB nominal VRAM; suitability must be assessed per model rather than inferred from a Cloud workflow.

For hosted editor snapshots and Cloud API graphs, use [Comfy Cloud](../Comfy-Cloud/README.md). Do not copy a Cloud graph here as evidence of local support: hosted partner nodes, unavailable models, missing custom nodes, and incompatible resource requirements require deliberate adaptation.

## Local ComfyUI Workflows panel

The local server's default-user workflow directory contains `GIMP` and `Inkscape` panel directories. Each editor/save JSON file in a panel directory is a symbolic link to the authoritative file in the corresponding workspace application folder. For example:

```text
/home/john/comfy/ComfyUI/user/default/workflows/GIMP/sdxl-turbo-text-to-image.workflow.v1.json
  → $AI_WORKSPACE/Workflows/ComfyUI-Local/GIMP/sdxl-turbo-text-to-image.workflow.v1.json
```

Per-file links keep API graphs, manifests, README files, and source-review artifacts out of the panel while exposing the editable workflow snapshots. Saving or modifying a linked panel workflow changes the same workspace file; no copying or synchronization step is required. The links persist across ComfyUI restarts as long as the workspace remains at the same location. Add a new panel-file link when adding a new editor workflow; do not copy its content.

These links expose files to the UI but do not make a graph executable. Cloud API graphs and incompatible editor graphs must not be added here without local adaptation and validation.

## Adding a local workflow

1. Discover the live local server, installed nodes, available model files, and free VRAM before selecting a graph.
2. Preserve the source graph; store a separately versioned local adaptation here with a README entry and provenance.
3. Validate the graph and required inputs locally. API JSON must include an appropriate save/output node.
4. Record the owned local `prompt_id`, terminal result, graph SHA-256, and output verification after any authorized run.
5. Never fall back to paid Cloud execution after a local failure without explicit user approval.

Local execution does not require Comfy Cloud credentials or credits, but it still requires explicit review of resource use, inputs, outputs, and destination paths.
