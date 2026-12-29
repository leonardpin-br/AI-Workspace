# GIMP local workflows

`workflows.json` is the local-only catalog read by GIMP's **ComfyUI Local** backend. It never imports the bundled Cloud catalog or falls back to paid Cloud execution.

## SDXL Turbo — Local Text to Image

- **Catalog/API:** `sdxl-turbo-text-to-image.api.v1.json`, catalog version `local-v1`.
- **Left-panel editor:** `sdxl-turbo-text-to-image.workflow.v1.json`. It has the same nodes, links, widgets, and sampling settings as the API companion.
- **Source:** official local ComfyUI template `sdxlturbo_example`, preserved unchanged as `sdxl-turbo-official.workflow.v1.json`.
- **Deliberate adaptation:** the template's `SamplerCustom` + `KSamplerSelect` + `SDTurboScheduler` trio is replaced by built-in `KSampler` so the existing GIMP adapter can control prompt, seed, dimensions, and sampling. The local graph uses 512×512, one step, CFG 1, `euler_ancestral`, and the `normal` scheduler. This is an independently versioned adaptation, not a claim of exact equivalence to a Cloud graph.
- **Required model:** `models/checkpoints/sd_xl_turbo_1.0_fp16.safetensors`, 6,938,081,905 bytes. Published model SHA-256: `e869ac7d6942cb327d68d5ed83a40447aadf20e0c3358d98b2cc9e270db0da26`.
- **Source URL:** https://huggingface.co/stabilityai/sdxl-turbo/resolve/main/sd_xl_turbo_1.0_fp16.safetensors
- **Nodes:** built-in `CheckpointLoaderSimple`, `CLIPTextEncode`, `EmptyLatentImage`, `KSampler`, `VAEDecode`, and `SaveImage`; no custom or paid partner nodes.
- **Resource review:** the 8 GiB RTX 3060 Ti is an appropriate first small-image candidate at 512×512, batch 1. This assessment does not extend to video, larger models, or arbitrary dimensions.

### License and use limits

SDXL Turbo is under the **Stability AI Community License Agreement** (July 5, 2024), not a permissive OSI open-source license. Review the [model card](https://huggingface.co/stabilityai/sdxl-turbo) and [license](https://huggingface.co/stabilityai/sdxl-turbo/blob/main/LICENSE.md). Research and noncommercial use are permitted subject to the agreement. Commercial use requires registration; at more than USD 1,000,000 annual revenue the agreement requires an enterprise license. Distribution and attribution conditions and the Stability AI Acceptable Use Policy apply. Users are responsible for determining whether their use satisfies those terms.

### Validation status

Passed on 2026-12-29. The checkpoint's exact 6,938,081,905-byte size and SHA-256 matched the published values; live model discovery and graph validation passed with no errors, warnings, custom nodes, partner nodes, or credit spend. One execution through GIMP's `ComfyExecutionAdapter` completed as job `9ea2d401-b157-46cf-b1a2-8afac4839e03`. The 512×512 PNG passed full decoding and visual review against the blue-cup prompt.

Evidence, the exact prepared graph, hashes, prompt/settings, runtime observation, and separate review are in `Exports/ComfyUI/local-sdxl-turbo-gimp-v1/`. This establishes one controlled local execution through the application adapter, not real GTK interaction, Cloud equivalence, a model-quality ranking, or production acceptance. The model-free smoke fixture is separate infrastructure evidence and is intentionally not offered as a GIMP generation workflow.
