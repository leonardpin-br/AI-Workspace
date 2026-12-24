# Comfy Cloud model selection guideline

**Catalog checkpoint:** 2026-12-24  
**Evidence level:** official Comfy template/catalog discovery and supplied official blog/catalog pages; no paid runs or independent quality benchmarks were performed.

## Decision rule

Choose by **task evidence, editability, risk, and total cost**, not version number or launch copy. Start with a small authorized bake-off on representative local briefs. Keep an older pinned workflow when it reproduces an approved result; “superseded as default candidate” does not mean “delete” or “unsupported.”

## Critical review of the supplied recommendations

- **Recraft 4.1:** the current template catalog includes text-to-image, Flash, and text-to-vector entries. Prefer it over Recraft V4 for new vector evaluations. The V4 announcement establishes native SVG and design-oriented goals, but its production-quality wording is vendor evidence, not proof of clean paths or correct typography.
- **Quiver Arrow 2 / 2.5:** both text/image-to-SVG families are listed, plus Arrow 2.5 icon sets. Use Arrow 2.5 as the new evaluation candidate and retain the downloaded Arrow 2 snapshot as a baseline. The supplied Quiver article describes Arrow 1.1/1.1 Max, so it is background evidence—not documentation of Arrow 2.5 quality.
- **Hunyuan3D 3.6:** image, multiview, and text-to-model templates are present and supersede Hunyuan3D 3.0 for new comparisons. The supplied 3.0 article is historical background. The inspected 3.6 template itself documents GLB/OBJ/texture outputs, optional views, geometry mode, texture resolution, and face-count controls.
- **FLUX 2:** valid in local/open-weight and partner forms, including Pro/Max and Klein variants. It is not automatically the newest default: the same catalog and supplied FLUX 3 Klein source show FLUX 3, and discovery also lists FLUX 3.1. Select by local hardware, editing/control needs, license, and benchmark result.
- **Nano Banana 3:** valid for generation, editing, upscaling, layer decomposition, and layered SVG templates. Those features make it a strong candidate for image-to-layer handoffs, but text, identity preservation, alpha edges, and layer semantics still require review.
- **Krea 2:** valid in API and local/Int8/Turbo templates, especially aesthetic and style-reference work. Krea 3 is also present, so describe Krea 2 as a valid baseline rather than the current flagship.
- **Seedream 5.5:** text-to-image and image-edit templates are listed, including typography and transparent-background claims. Its version number alone does not establish superiority. Benchmark it against Seedream 5.0 Pro and the best task-specific FLUX/Nano Banana/Recraft candidate before promotion.

Catalog availability can vary by account, region, deployment, and pricing tier. Template usage counters are not quality scores.

## Task/model matrix

| Task | First candidates | Compare against | Acceptance focus |
|---|---|---|---|
| Native SVG logos/icons | Recraft 4.1 Text to Vector; Quiver Arrow 2.5 | Arrow 2 baseline; Nano Banana 3 layered SVG | Real paths, node count, shapes/groups, text editability, no embedded raster, browser/Inkscape parity |
| Raster-to-SVG | Quiver Arrow 2.5 Image to SVG | Arrow 2; application trace | Topology, holes/overlaps, palette fidelity, curve economy |
| Photoreal hero image | FLUX 2 Pro/Max or FLUX 3.x; Nano Banana 3 | Recraft 4.1; Seedream 5.5 | Materials, anatomy, lighting, brief compliance, resolution |
| Precise image edit | Nano Banana 3; FLUX 3.x/2 | Seedream 5.5; Recraft 4.1 | Unmasked preservation, identity, local change accuracy |
| Typography/poster concept | Seedream 5.5; Nano Banana 3 | Recraft 4.1; FLUX candidates | Glyph accuracy, hierarchy, language coverage, print resolution |
| Aesthetic/style exploration | Krea 2; Krea 3 | Recraft 4.1; FLUX candidates | Variety without drift, reference-style fidelity, controllability |
| Layered handoff to GIMP/Krita | Nano Banana 3 layer decomposition | Seedream 5.0 Pro layer separation | Semantic separation, full-canvas alignment, alpha/halos, text layers |
| Single/multi-view 3D asset | Hunyuan3D 3.6 | Approved alternative only if task requires | Silhouette, rear/occluded geometry, scale, UVs, PBR, mesh health |
| Local/private or fine-tunable image work | FLUX 2/Klein or Krea 2 local template | Other hardware-compatible open weights | License, VRAM/RAM, latency, reproducibility, data locality |

## Benchmark protocol and criteria

Use synthetic or authorized inputs and obtain spending approval before any run. Freeze prompt, input hashes, output size, seed/control settings where supported, and workflow digest. Use at least 10 representative briefs per task and repeated runs for stochastic models; include difficult cases, not only launch-style demos. Blind randomized review where practical.

Score each on a common 1–5 rubric:

1. **Brief compliance and visual quality:** subject, composition, style, detail, absence of artifacts.
2. **Edit integrity:** requested change versus unintended changes; identity and layout preservation.
3. **Production editability:** actual SVG paths/layers or usable image layers; mesh health, UVs, materials, scale for 3D.
4. **Typography and accessibility:** exact strings, language coverage, contrast/legibility; never assume generated text is final.
5. **Operational fit:** queue plus execution latency, failure/retry rate, output availability, hardware needs.
6. **Economics:** quoted and actual charge, cost per accepted result (including retries), storage/egress where relevant.
7. **Governance:** input/output terms, license, confidentiality, retention, model/version traceability.

Report median and worst-case results, failure counts, and reviewer disagreement. Promote a model only when it passes task-specific hard gates: no embedded raster masquerading as SVG, no unapproved source overwrite, no missing required 3D textures, and no unacceptable confidential-data exposure. Re-run a small regression set when the provider or template revision changes.

## Official sources

- Recraft V4 background: https://blog.comfy.org/p/recraft-v4-now-available-in-comfyui
- Quiver structured SVG background (Arrow 1.1 generation): https://blog.comfy.org/p/quiver-structured-svg-generation
- Hunyuan 3D 3.0 background: https://blog.comfy.org/p/hunyuan-3d-30-in-comfyui-state-of
- FLUX 3 Image Klein: https://blog.comfy.org/p/flux-3-image-klein-in-comfyui-56b
- Pricing (check immediately before authorization): https://comfy.org/pricing
- Workflow/model hub: https://comfy.org/hub/
- Current snapshot sources: `api_recraft_v4_1_text_to_vector`, `api_quiver_arrow2_text_to_svg`, and `api_hunyuan3d_3_6_image_to_model` under `Workflows/ComfyUI/`.

**Research note:** Brave Search confirmed the Recraft official result on 2026-12-24; concurrent Brave queries for the other pages were rate-limited. Those supplied official URLs were then retrieved successfully with `curl`. Catalog statements above come from read-only Comfy discovery and downloaded official template JSON, not paid execution.
