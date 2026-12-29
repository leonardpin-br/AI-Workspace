# ComfyUI Local workflow library

This directory is reserved for workflows authored or adapted for the **local ComfyUI server** and validated against its installed nodes, models, inputs, and hardware.

No local model workflows are currently cataloged. The existing local test fixture is an infrastructure smoke test, not a reusable model workflow, and remains with its test suite. The verified local environment has an NVIDIA GeForce RTX 3060 Ti with 8 GiB nominal VRAM and no installed diffusion checkpoints or diffusion-model files; suitability must be assessed per model rather than inferred from a Cloud workflow.

For hosted editor snapshots and Cloud API graphs, use [Comfy Cloud](../Comfy-Cloud/README.md). Do not copy a Cloud graph here as evidence of local support: hosted partner nodes, unavailable models, missing custom nodes, and incompatible resource requirements require deliberate adaptation.

## Local ComfyUI Workflows panel

The application folders are symbolic links from the local server's default-user workflow directory:

```text
/home/john/comfy/ComfyUI/user/default/workflows/GIMP
  → $AI_WORKSPACE/Workflows/ComfyUI-Local/GIMP

/home/john/comfy/ComfyUI/user/default/workflows/Inkscape
  → $AI_WORKSPACE/Workflows/ComfyUI-Local/Inkscape
```

ComfyUI's live userdata API reports both folders under the Workflows panel's storage root. Place editor/save-format `.json` workflows in these workspace folders to open them from the left panel. Saving or modifying a panel workflow through either path changes the same workspace file; no copying or synchronization step is required. The links persist across ComfyUI restarts as long as the workspace remains at the same location.

These links expose files to the UI but do not make a graph executable. Cloud API graphs and incompatible editor graphs must not be added here without local adaptation and validation.

## Adding a local workflow

1. Discover the live local server, installed nodes, available model files, and free VRAM before selecting a graph.
2. Preserve the source graph; store a separately versioned local adaptation here with a README entry and provenance.
3. Validate the graph and required inputs locally. API JSON must include an appropriate save/output node.
4. Record the owned local `prompt_id`, terminal result, graph SHA-256, and output verification after any authorized run.
5. Never fall back to paid Cloud execution after a local failure without explicit user approval.

Local execution does not require Comfy Cloud credentials or credits, but it still requires explicit review of resource use, inputs, outputs, and destination paths.
