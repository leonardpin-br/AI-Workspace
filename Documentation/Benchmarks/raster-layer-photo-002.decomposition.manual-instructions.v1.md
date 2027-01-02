> **Historical instructions.** These steps record a specific proposed/manual attempt and do not authorize a new run. Confirm the outcome in the linked validation or ingestion evidence before further work.

# Manual instructions — raster-layer-photo-002 / decomposition r00

**No run has been submitted.** These instructions prepare two possible user-run jobs but do not themselves constitute approval. Confirm the exact proposal and current output-dependent exposure before each run. Do not automatically retry an ambiguous or failed submission.

## Frozen input for both candidates

- Local: `Assets/Images/raster-layer-photo-002.input.v1.png`
- SHA-256: `f0b56b721ae74bbd26d451c15dd162efb5c6551553a46938b501a43abb6897ec`
- Cloud LoadImage name: `6edd02229398487f84dfbe8ad1b73cc1831a79c5312d60f9847ff4b0e0ca3436.png`
- Shared seed: **20261225**; do not randomize after generation.
- Initial replicate: **r00 only** for each candidate. Later stochastic repeats are excluded.

## Shared decomposition prompt

```text
Separate the supplied photograph into these four registered components: (1) a clean background plate containing the grass, winding gravel path, shrubs, distant trees, low hills, pale blue sky, and clouds, with the cyclist, bicycle, foreground tree, and wooden sign removed and the vacated areas plausibly reconstructed; (2) the adult cyclist and red road bicycle together, including fine curly hair, clothing, anatomy, spokes, and contact details; (3) the complete foreground tree, including its canopy and textured trunk, preserving its occlusion of the bicycle rear wheel; and (4) the blank wooden information sign on two posts. Return one clean background plate and one transparent full-canvas layer for each separated foreground component. Preserve original positions, dimensions, colors, natural edges, transparency, and spatial overlap. The tree must remain above the bicycle in layer order so the rear-wheel occlusion is retained. Do not add people, objects, text, logos, or watermarks. Do not remove, crop, resize, or redesign content.
```

SHA-256: `901a1ac583e0afbcf19182923c26b0cf2b75a9cb75c6e5b5da3e365fbe3a9962`

## Current read-only charge estimates

- Nano Banana 3: **~10 credits/Image**; four requested images imply **~40 API credits**.
- Seedream 5.0 Pro: **~7–14 credits × images/Run**; four requested images imply an indicative **28–56 API credits**.
- Indicative combined API arithmetic for four images from each: **68–96 credits**.
- These are **not fixed totals or caps**. Output count and GPU/provider usage can change charges; GPU, queue time, and storage are excluded from the estimates.
- Prior poster totals (Nano 44.01, Seedream 57.95 credits) are historical evidence from a different brief, not current quotes.

## Candidate 1 — Nano Banana 3, r00 only

1. Open saved workflow `nano-banana3-layer-decomposition.workflow.v1` (`e9e40343-b05e-4199-b050-c00df225aba0`, version 1).
2. In LoadImage node **1**, select the uploaded frozen input named above.
3. In Gemini Nano Banana 3 node **5**, enter the shared prompt and use:
   - Resolution: **1K**
   - Aspect ratio: **auto**
   - Background: **auto**
   - Thinking level: **MINIMAL**
   - Seed: **20261225**
   - Response modalities: **IMAGE**
   - Input detail: **auto**
   - System prompt: retain the workflow default unchanged.
4. Preserve the existing SaveImage and SaveText outputs.
5. After exact approval and checking current exposure, manually queue **one** run. Do not retry automatically.
6. Save the complete export under:
   `Exports/GIMP/P3/raster-layer-photo-002/decomposition/nano-banana-3/r00/`
   Suggested ZIP: `raster-layer-photo-002.decomposition.nano-banana-3.r00.zip`.

## Candidate 2 — Seedream 5.0 Pro, r00 only

1. Open saved workflow `seedream-layer-separation.workflow.v1` (`f3dd6a09-a9bd-4291-a861-afe55e9a6cb5`, version 1).
2. In LoadImage node **15**, select the same uploaded frozen input.
3. In ByteDance Layer Separation node **32**, enter the shared prompt and use:
   - Model: **seedream 5.0 pro**
   - Prompt optimization: **standard**
   - Size: **auto**
   - Seed: **20261225**
   - Watermark: **false**
   - Crop layers: **false**
4. Preserve the existing output graph. Final evaluated PNGs are the `layers/image_layer` outputs; preserve any ancillary/intermediate exports without treating them as final layers.
5. After exact approval and checking current exposure, manually queue **one** run. The account currently reports one maximum concurrent job, so wait for the first job to become terminal before starting the second.
6. Save the complete export under:
   `Exports/GIMP/P3/raster-layer-photo-002/decomposition/seedream-5-0-pro/r00/`
   Suggested ZIP: `raster-layer-photo-002.decomposition.seedream-5-0-pro.r00.zip`.

## Required after each run

Supply the run ID, workflow ID, status, submitted/terminal time when available, elapsed time, credit usage, original export name, and export location. Unknown fields remain null. Preserve failed/cancelled billed attempts.

No output is accepted merely because it completed. Deterministic ingestion, direct neutral-layer inspection, native XCF verification, randomized candidate-blinded AI review, and separate human acceptance remain required. Poster-specific Seedream acceptance does not carry over. No stochastic repeats, P3 completion, or production readiness are authorized or implied.

Machine-readable records:
- `raster-layer-photo-002.decomposition.paired-proposal.v1.json`
- `raster-layer-photo-002.decomposition.nano-banana-3.proposal.v1.json`
- `raster-layer-photo-002.decomposition.seedream-5-0-pro.proposal.v1.json`
