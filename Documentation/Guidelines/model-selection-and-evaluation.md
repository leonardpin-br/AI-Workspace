# Comfy Cloud model selection guideline

**Catalog checkpoint:** 2026-12-24  
**Evidence level:** official Comfy template/catalog discovery and supplied official blog/catalog pages, plus separately authorized controlled Recraft 4.1 and Quiver Arrow 2 runs on 2026-12-25. These single-brief integration checks are not independent quality benchmarks or grounds for promoting a default model.

## Decision rule

Choose by **task evidence, editability, risk, and total cost**, not version number or launch copy. Start with a small authorized bake-off on representative local briefs. Keep an older pinned workflow when it reproduces an approved result; “superseded as default candidate” does not mean “delete” or “unsupported.”

## Critical review of the supplied recommendations

- **Recraft 4.1:** the current template catalog includes text-to-image, Flash, and text-to-vector entries. Prefer it over Recraft V4 for new vector evaluations. The V4 announcement establishes native SVG and design-oriented goals, but its production-quality wording is vendor evidence, not proof of clean paths or correct typography.
- **Quiver Arrow 2 / 2.5:** both text/image-to-SVG families are listed, plus Arrow 2.5 icon sets. **The user prefers the verified `quiver-arrow2-text-to-svg.workflow` over both the tested Recraft workflow and Arrow 2.5 after placing Arrow 2 and Arrow 2.5 side by side in `drawing.svg`.** Retain Arrow 2 as the user-preferred verified baseline and evaluate Arrow 2.5 separately rather than treating its newer version as automatically better. The supplied Quiver article describes Arrow 1.1/1.1 Max, so it is background evidence—not documentation of Arrow 2.5 quality.
- **Hunyuan3D 3.6:** image, multiview, and text-to-model templates are present and supersede Hunyuan3D 3.0 for new comparisons. The supplied 3.0 article is historical background. The inspected 3.6 template itself documents GLB/OBJ/texture outputs, optional views, geometry mode, texture resolution, and face-count controls.
- **FLUX 2:** valid in local/open-weight and partner forms, including Pro/Max and Klein variants. It is not automatically the newest default: the same catalog and supplied FLUX 3 Klein source show FLUX 3, and discovery also lists FLUX 3.1. Select by local hardware, editing/control needs, license, and benchmark result.
- **Nano Banana 3:** valid for generation, editing, upscaling, layer decomposition, and layered SVG templates. Those features make it a strong candidate for image-to-layer handoffs, but text, identity preservation, alpha edges, and layer semantics still require review.
- **Krea 2:** valid in API and local/Int8/Turbo templates, especially aesthetic and style-reference work. Krea 3 is also present, so describe Krea 2 as a valid baseline rather than the current flagship.
- **Seedream 5.5:** text-to-image and image-edit templates are listed, including typography and transparent-background claims. Its version number alone does not establish superiority. Benchmark it against Seedream 5.0 Pro and the best task-specific FLUX/Nano Banana/Recraft candidate before promotion.

Catalog availability can vary by account, region, deployment, and pricing tier. Template usage counters are not quality scores.

## Task/model matrix

| Task | First candidates | Compare against | Acceptance focus |
|---|---|---|---|
| Native SVG logos/icons | Quiver Arrow 2 (user-preferred verified Inkscape workflow) | Recraft 4.1 Text to Vector; Quiver Arrow 2.5 as a separate candidate with one completed sailboat baseline; Nano Banana 3 layered SVG with one initial saved-Cloud output structurally, independently render-reviewed, and live-edit tested | Real paths, node count, shapes/groups, text editability, no embedded raster, browser/Inkscape parity; Nano text edits render and restore, but mask editing and multi-document persistence remain limitations |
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

The P3 protocol and normalized baseline records are in `Documentation/Benchmarks/`. `svg_benchmark.py` provides deterministic offline structural measurements; these are not visual scores or security certification. Arrow 2.5 official revision 0 is vendored separately and has one reviewed sailboat run; this does not displace Arrow 2 as the user-preferred baseline. Its current node documentation explicitly reports nondeterminism regardless of seed, so seed pinning is not a reproducibility guarantee.

Nano Banana 3 layered SVG is vendored with exact graph/adapter/upload tests. A separately authorized run through the saved Cloud record produced one initial SVG/PNG pair; the local editor/API artifacts were not directly executed and no job ID or actual charge is recorded. Structural and independent rendered review found 18 paths, seven groups, three text elements, no raster images, one embedded WOFF2 font, working transparent center cutouts, and close overall Cloud-PNG composition with non-identical glyph/edge geometry. Six descriptive component groups are individually selectable. Controlled live edits verified both top/bottom `textPath` labels and center mask text, with correct rendering and explicit restoration to a pixel-identical baseline. Center text still requires deliberate mask/XML editing, no Inkscape layers exist, text bounds are unreliable, and three open documents caused auto-save to be declined. This single reviewed output is not production acceptance or a general ranking. The node catalog states that the model ignores the seed. Any `<image>` element fails the Inkscape native-vector gate. A read-only estimate on 2026-12-25 was approximately **38–95 credits** at 1K/MEDIUM, not a fixed quote or authorization for another run.

Report median and worst-case results, failure counts, and reviewer disagreement. Promote a model only when it passes task-specific hard gates: no embedded raster masquerading as SVG, no unapproved source overwrite, no missing required 3D textures, and no unacceptable confidential-data exposure. Re-run a small regression set when the provider or template revision changes.

## Local execution and comparison tracks

The [local testing plan](../Development/local-testing-infrastructure.md) is an infrastructure proposal, not evidence that the Cloud benchmark candidates are available locally or that local execution will reduce cost by a fixed percentage. Before any local evaluation:

1. Discover the actual server, hardware, installed nodes, and model files. Select a current local template that supports the task; do not submit a hosted partner-node graph to local ComfyUI.
2. Freeze a separate local graph, exact model revision/hash, controls, prompts, inputs, and software/hardware route. A local model with a similar name is not the same candidate as a hosted API model.
3. Run a small feasibility pilot, then measure latency, failures, memory limits, output quality, energy where practical, setup/maintenance effort, and amortized hardware cost. Replace illustrative savings estimates with observed evidence.
4. Preserve the hosted protocol and existing run records unchanged. Report local/open-weight and hosted/API candidates in separate tracks unless a new versioned protocol explicitly defines a valid cross-track comparison.
5. Reuse deterministic offline structural, rendered, native-editability, blind-review, and acceptance procedures where applicable. Local execution removes neither spending controls for any paid fallback nor the requirement for human review.

For Goose, use the separately named local MCP connection proposed in [the dual-MCP configuration](../Development/History/goose-local-comfyui-options-2026-12-28.md) only after verifying its installed tool surface. Agent access through MCP and plugin access through the shared application client are independent implementation paths.

## Benchmark economics and credit conversion

Use **credits as the primary per-run and cost-per-accepted-result unit**. Retrieve owned job
status/output evidence and billing activity read-only; the Activity web UI is not itself a
billing API. Add all linked API-model and GPU credit events for the same attempt. Include
successful, failed, cancelled, and retried attempts in the defined evaluation scope. A failed
or cancelled attempt without a billing event has **unknown** cost, not zero cost. An event
without an owned job ID must not be assigned solely from a nearby timestamp.

```text
known_total_credits = sum of linked credits_used values in scope
credits_per_accepted_result = known_total_credits / accepted_result_count
```

If accepted count is zero, unit cost is undefined (`null`), not infinite or zero. If any
in-scope charge is missing, preserve a missing-evidence count and do not present the known
subtotal as complete total cost. Existing aggregation fields remain in credits; do not replace
them with dollar values.

For model-selection communication, a **dated approximate USD derivative** may accompany, but
never replace, credits. On 2026-12-26 the user observed these Comfy Cloud purchase options:

| UI price | Credits added | Implied rate |
|---:|---:|---:|
| $10 | 2,110 | 211 credits/USD |
| $25 | 5,275 | 211 credits/USD |
| $50 | 10,550 | 211 credits/USD |
| $100 | 21,100 | 211 credits/USD |

All four rows imply the same rate; no volume discount is inferred. Use conversion identifier
`comfy-cloud-ui-credit-packs-2026-12-26.v1` and:

```text
approximate_usd = known_credits / 211
```

For example, 5.82 credits is approximately **$0.0276**, and 57.95 credits is approximately
**$0.2746**. Label these as derived estimates, retain the date/rate alongside reports, and
recheck current UI pricing before later comparisons. Taxes, subscription effects, promotional
credits, and future pricing can change effective cash cost. Comfy Cloud's invoice-backed usage
report remains the authoritative aggregate dollar evidence and must stay separate from these
per-job approximations. No per-job USD value should be described as invoice-exact.

## Official sources

- Recraft V4 background: https://blog.comfy.org/p/recraft-v4-now-available-in-comfyui
- Quiver structured SVG background (Arrow 1.1 generation): https://blog.comfy.org/p/quiver-structured-svg-generation
- Hunyuan 3D 3.0 background: https://blog.comfy.org/p/hunyuan-3d-30-in-comfyui-state-of
- FLUX 3 Image Klein: https://blog.comfy.org/p/flux-3-image-klein-in-comfyui-56b
- Pricing (check immediately before authorization): https://comfy.org/pricing
- Workflow/model hub: https://comfy.org/hub/
- Current snapshot sources: `api_recraft_v4_1_text_to_vector`, `api_quiver_arrow2_text_to_svg`, and `api_hunyuan3d_3_6_image_to_model` under `Workflows/Comfy-Cloud/`.

**Research note:** Brave Search confirmed the Recraft official result on 2026-12-24; concurrent Brave queries for the other pages were rate-limited. Those supplied official URLs were then retrieved successfully with `curl`. Catalog statements above come from read-only Comfy discovery and downloaded official template JSON, not paid execution.
