# GIMP raster layer-decomposition benchmark protocol v1

**Status:** P3 active. The agent has submitted no benchmark generation. The first paired poster outputs were supplied as user-run manual exports; owned job IDs, completed statuses, latency, and job-linked credit usage are now recorded. A fresh-context AI reviewer completed a randomized candidate-blinded review and preferred Seedream Pro for this poster. The user subsequently accepted Seedream Pro for this poster only; its poster-only cost per accepted result is 57.95 credits. Nano remains unaccepted under source-dimension Gate 5. Representative briefs and stochastic repeats remain incomplete, so P3 and production readiness are not established.  
**Candidates:** Nano Banana 3 through `api_nano_banana_pro_3_layer_split`; Seedream **5.0 Pro** through `api_bytedance_seedream_5_0_layer_separation`.  
**Spending rule:** this protocol, P3 startup, template downloads, read-only estimates, and proposal preparation authorize neither upload nor generation. Every run or explicitly approved batch requires fresh approval of its exact template/model, input, prompt, controls, and current charge/exposure.

## Scope and claims

Evaluate whether generated raster layer sets are useful for controlled GIMP/Krita editing. Compare semantic separation, full-canvas registration, masks/alpha, halos, text, color metadata, large-image behavior, repeatability, operational failures, and cost per accepted result. Nano Banana 3 and Seedream outputs are re-renderings, not presumed pixel-exact cutouts. A completed image edit, a visually pleasing composite, or a structural measurement alone is not production acceptance or a general model ranking.

The official Seedream template title names 5.0 Pro but revision 0 defaults node 32 to `seedream 5.0 flash`. Flash is not the planned baseline. Every Pro run manifest must explicitly record `model="seedream 5.0 pro"` and `model.prompt_optimization="standard"` or a separately approved alternative. Never silently substitute Flash.

## Frozen briefs and run manifests

Before execution, freeze and retain:

- stable brief ID, source classification/authorization, exact input path and SHA-256;
- exact prompt and SHA-256, expected semantic inventory, and stacking order;
- provider model, official template ID/revision, preserved editor snapshot/hash, and every `input_overrides` value;
- output size/aspect controls, seed, and all supported controls; record `ignored-by-model` where applicable rather than claiming deterministic reproduction;
- the uploaded input name once returned, exact server-submitted API graph and canonical SHA-256 once available, current estimate, separate approval, and approval timestamp;
- owned job ID, submitted/terminal timestamps, terminal state, output availability, latency, output filenames/hashes, failures/retries, and actual billing;
- structural measurements, native import inspection, randomized presentation mapping, reviewers, scores, disagreement, hard gates, and acceptance.

The editor snapshot hash is not mislabeled as the executed API graph hash. If the executed graph cannot be retrieved, record that limitation as missing evidence. Never invent a source, graph, output, job, or billing hash/value. Preserve each version; do not overwrite an approved snapshot or prior record. Hosted-model drift remains possible despite local freezing.

Nano's live node documentation says its seed is ignored and changes only retrigger the node. Record seed `20261225` for traceability, not repeatability. Seedream supports a seed but stochastic repeats remain required. Seedream accepts exactly one image of at least 512×512 and aspect ratio 1:16–16:1; inputs above about 4 MP may be downscaled. For full-canvas evaluation set `model.crop_layers=false`. Nano output count follows the prompt and Seedream output count is model-determined; per-image prices do not provide a fixed whole-run quote.

## Representative brief suite

| Brief ID | Input/challenge | Required focus |
|---|---|---|
| `raster-layer-poster-001` | `Assets/Images/gimp-layer-poster-001.v1.png`, locally created synthetic 1200×900 multi-element poster | Initial paired semantic separation, text, registration |
| `raster-layer-photo-002` | Preserved authorized golden-jacket edit or another explicitly approved photograph | Natural edges, identity, occlusion, background reconstruction |
| `raster-layer-stamp-text-003` | Preserved reviewed 1000×920 Nano stamp PNG | Exact text, negative space, transparency, sparse-content behavior |
| `raster-layer-alpha-halo-004` | Synthetic/authorized hair, glass, smoke, motion and soft shadows | Partial alpha, fringing, halo review on light/dark backgrounds |
| `raster-layer-icc-005` | Synthetic tagged sRGB and authorized non-sRGB test images | ICC/sRGB/gAMA/cHRM retention and visible color shifts |
| `raster-layer-large-006` | Authorized image above 4 MP with known alignment targets | Provider downscale, output registration, restoration strategy |
| `raster-layer-multilingual-007` | Synthetic/authorized non-Latin poster | Glyph accuracy, legibility, semantic grouping |
| `raster-layer-overlap-008` | Synthetic/authorized overlapping objects with occlusions | Layer order, background plate, revealed-region invention |
| `raster-layer-fine-detail-009` | Synthetic/authorized dense fine-detail scene | Thin lines, small objects, mask fragmentation |
| `raster-layer-sparse-010` | Deliberately sparse/flat authorized input | Deterministic rejection handling and economics; never resubmit unchanged after content-level rejection |

The first proposal covers only `raster-layer-poster-001`, replicate 0 for each candidate. The other briefs are not pre-approved. The next end-to-end implementation pilot is now selected as `raster-layer-photo-002`, using a controlled AI-generated photographic input followed by validation and freezing; see `raster-layer-photo-002.pilot-selection.v1.json`. This selection authorizes no generation or spend. After pilot review, plan at least three stochastic replicates per candidate/brief under a separate batch proposal with an explicit exposure limit. Include failed and cancelled billed attempts in economics; do not replace them with successful-only samples. After Seedream reports `the image content could not be processed for layer decomposition`, treat that input/brief as deterministically rejected: change the image or brief rather than resubmitting unchanged.

**Photographic r00 update (2026-12-25):** The frozen 1600×1200 input was used for two explicitly approved user-run manual exports. Nano returned four 1152×864 layers and remains unaccepted under Gate 1. Seedream 5.0 Pro returned five 1600×1200 layers, including an editable grass/background stratum. Both controlled XCFs passed fresh native reload and independent tree-opacity 100% → 40% → 100% testing. A randomized candidate-neutral package was created, but two fresh AI delegations lacked filesystem/PNG tools and produced no blinded scores or preference. The user explicitly stated, “Seedream 5.0 Pro is acceptable.” This records human acceptance for Seedream on `raster-layer-photo-002` replicate r00 only, not a general ranking, repeatability result, P3 completion, or production readiness. Actual run-linked charges and owned Cloud statuses remain unknown, so cost per accepted result is `null`; the accepted record is excluded from `aggregate_runs` while `status=null`. Current records are `raster-layer-photo-002.decomposition.nano-banana-3.r00.run.v2.json`, `raster-layer-photo-002.decomposition.seedream-5-0-pro.r00.run.v3.json`, and `raster-layer-photo-002.decomposition.ingestion-report.v3.json`.

## Structural measurements versus review

`Scripts/GIMP/gimp-comfy-cloud/layer_benchmark.py` validates PNG structure/CRC and records exact source hashes, dimensions, bit depth, color type, interlace, iCCP/sRGB/gAMA/cHRM metadata, alpha distribution, and nontransparent bounds for supported non-interlaced 8-bit gray/RGB/gray-alpha/RGBA PNGs. ICC bytes are hashed but not color-managed. Unsupported pixel formats return metadata plus an explicit limitation rather than fabricated alpha statistics.

These measurements do **not** establish semantic correctness, visual quality, halo absence, exact text, color appearance, mask usability, or acceptance. Separately inspect the returned background and every layer in GIMP on light, dark, and checkerboard backgrounds; verify dimensions, offsets, masks, stacking, independent editability, reconstruction differences, and source preservation. Record actual color conversion and large-image rescaling rather than inferring it from metadata.

## Hard gates

A run cannot be accepted when any applicable gate fails:

1. No unapproved upload/spend, ambiguous duplicate submission, missing owned job ID, or unreported retry.
2. Original input/native document and pre-existing layers remain unchanged; no deliverable or evidence overwrite.
3. Required output set is retrievable and linked to exact output hashes; missing layers/masks or corrupt PNGs fail.
4. Requested background and semantic foreground components exist as independently editable content, not merely cropped duplicate composites.
5. Full-canvas outputs share one registered canvas when requested; missing placement, incompatible dimensions, or unrecoverable cropping fails.
6. Alpha/mask behavior supports the intended composite without destructive fringing or unacceptable halos.
7. Exact required text and confidential-data constraints pass; unresolved external resources or unacceptable exposure fail.
8. Actual charge is retrieved or explicitly recorded as missing; absent billing cannot be treated as zero.

Hard-gate failures remain visible and cannot be averaged away by aesthetic scores. Acceptance requires all applicable hard gates plus human visual/native-edit review.

## Common review and reporting

Use the shared 1–5 rubric: brief compliance/visual quality, edit integrity, production editability, typography/accessibility, operational fit, and economics. Governance is a hard gate and provenance requirement, not a score that can compensate for a failure. Where practical, two reviewers inspect randomized, blind candidate-neutral presentation IDs on the same displays/backgrounds. Keep reviewer identity and the presentation-to-candidate mapping in a restricted evaluation record, not in blinded labels.

Report per candidate and brief, then pooled only with weighting/missingness disclosed:

- run/status/failure/hard-gate counts and accepted count;
- median and worst score for every rubric, per-run reviewer ranges and maximum disagreement;
- median and worst latency, output counts, missing evidence, and deterministic rejection counts;
- total known credits including failed/cancelled/retried runs and cost per accepted result;
- optional approximate USD derivatives follow `Documentation/Guidelines/model-selection-and-evaluation.md`
  → **Benchmark economics and credit conversion**: dated 211 credits/USD, clearly estimated,
  with invoice-backed aggregate usage and missing-charge evidence kept separate;
- null when denominator or evidence is absent—never a misleading zero or infinite precision estimate.

`aggregate_runs()` rejects `accepted=true` with any hard-gate failure and retains missing evidence explicitly. P3 remains incomplete until controlled alternatives, representative briefs, stochastic repeats, blind randomized review where practical, native inspection, disagreement, failures, and cost per accepted result are actually recorded.
