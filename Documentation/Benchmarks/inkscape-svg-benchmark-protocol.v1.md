# Inkscape SVG benchmark protocol v1

**Status:** P3 offline framework implemented; controlled comparison not yet complete.  
**Baseline evidence:** three separately authorized direct sailboat runs plus one separately reviewed saved-Cloud Nano output on 2026-12-25.  
**Spending rule:** no run is authorized by this protocol or by starting P3. Every paid execution requires fresh explicit approval of its model/workflow, inputs, and current charge.

## Scope and claims

Compare Recraft 4.1, Quiver Arrow 2, Quiver Arrow 2.5, and suitable layered-SVG workflows for native vector work. Arrow 2 is the user's preferred verified baseline for the existing sailboat comparison, including after side-by-side review with Arrow 2.5 in `drawing.svg`. This preference and the baseline measurements are **not a universal model ranking**.

The official Arrow 2.5 editor/API artifacts are vendored separately. The API candidate has one completed, reviewed sailboat run; the original editor snapshot remains separately preserved. The current Quiver node catalog states that results are nondeterministic regardless of seed; seed recording therefore supports traceability, not a claim of deterministic reproduction. Nano Banana 3 layered SVG now has a reviewed exact graph, adapter, required-image selector handoff, dual-output handling, and native-vector safety gate. A separately authorized saved-Cloud run produced an initial SVG/PNG pair; the local editor/API artifacts were not directly executed and no job ID or actual charge is recorded. Structural inspection found 18 paths, seven groups, three text elements, no raster images, and one embedded WOFF2 font. Independent Inkscape rendering and white-composited side-by-side inspection are now complete: the transparent background and center mask cutouts work, overall composition closely matches the Cloud model render, and glyph/edge differences are recorded rather than treated as pixel-identical fidelity. Six descriptive component groups are individually selectable. Controlled live edits verified top/bottom `textPath` text and center mask text, with correct rendering and explicit restoration; the final render is pixel-identical to baseline. Center text still requires deliberate mask/XML editing, no Inkscape layers exist, text bounds are unreliable, and three open documents caused auto-save to be declined rather than persisting the live review edits. See `records/nano-banana3-initial-output-review.v1.json`. Production fitness and controlled comparison remain pending; the browser's model-render PNG is not substitute evidence.

## Frozen run manifest

The no-spend controlled-comparison proposal is now prepared in
`inkscape-svg-p3-controlled-comparison-proposal.v1.md`, with exact prompts, graph hashes, staged
replicates, and current estimate ranges in `inkscape-svg-p3-controlled-comparison-manifest.v1.json`.
This preparation does not complete P3 or authorize any paid run.

The frozen controlled comparison is a **hosted Cloud/API track**. The [local testing plan](../Development/local-testing-infrastructure.md) may create a separate local/open-weight track after hardware, nodes, models, and graphs are discovered and validated. It must not substitute local models into the hosted run cells or claim equivalent candidates, costs, latency, or reproducibility. Reuse prompts and offline/review procedures only where the new versioned protocol says they are comparable.

For each run, record before execution:

- stable brief ID, exact prompt and SHA-256, negative prompt where supported;
- model/template ID, revision, local workflow file/hash, exact executed graph and canonical SHA-256;
- output dimensions, seed and all supported controls;
- synthetic/authorized input filenames and SHA-256 values;
- current quoted charge and separate user approval;
- owned job ID, timestamps, terminal state, output availability, and output hashes.

Never silently change settings between candidates. If a model cannot support a setting, record `unsupported` rather than inventing parity. Hosted-model drift remains possible even when local artifacts are frozen.

## Representative brief suite

Use at least these ten briefs for text-to-SVG comparison, with exact text stored in each future run manifest:

| Brief ID | Challenge |
|---|---|
| `svg-icon-sailboat-001` | Simple geometric subject, limited palette, transparency |
| `svg-icon-negative-space-002` | Holes, overlaps, closed/open subpaths |
| `svg-logo-symmetry-003` | Symmetry, alignment, simple mark construction |
| `svg-logo-curves-004` | Curve economy and smooth silhouette |
| `svg-illustration-multiple-objects-005` | Grouping and semantic object separation |
| `svg-illustration-palette-006` | Exact color count and palette compliance |
| `svg-typography-latin-007` | Exact editable Latin text and font handling |
| `svg-typography-multilingual-008` | Authorized non-Latin strings, legibility, glyph accuracy |
| `svg-technical-diagram-009` | Lines, markers, labels, spatial relationships |
| `svg-stress-fine-detail-010` | Small-size legibility without path explosion |

Repeat stochastic runs under an explicitly approved batch plan. Include failures in economics and operational-fit results. Do not replace failed runs with only successful samples.

**Economics unit:** use credits for owned-attempt charges and cost per accepted result. Follow
`Documentation/Guidelines/model-selection-and-evaluation.md` → **Benchmark economics and credit
conversion**. Sum linked API and GPU charges, retain failed/cancelled/retried attempts, and keep
missing charges unknown. Optional USD comparisons use the dated 211 credits/USD UI-derived
estimate, never an invoice-exact per-job claim; invoice-backed aggregate usage remains separate.

## Measurements and review

`svg_benchmark.py` creates preliminary offline run records from preserved SVGs and exact workflow artifacts. It counts geometry, paths, path commands, closed subpaths, groups/layers, text, literal colors, gradients, embedded raster references, and selected SVG features. Path-command count is a complexity indicator, **not** an exact Bézier-node count. Literal colors do not prove visual palette compliance. These structural measurements are not a security certification or visual-quality score.

Separate rendered review must measure transparency/alpha, visible bounds, clipping, visual hierarchy, geometry, typography, and brief compliance. Inspect practical editability in Inkscape, including semantic groups/layers and actual text behavior. Layered-SVG vendor claims require direct verification.

Use the common 1–5 rubric in `Documentation/Guidelines/model-selection-and-evaluation.md`. Blind randomized review where practical; retain reviewer identities/disagreement in the evaluation record, not in anonymized presentation IDs. Report median and worst-case scores, failure counts, latency, cost per accepted result, and missing evidence.

Hard gates include no embedded raster masquerading as vector, no unapproved source overwrite, no unresolved required resources, no unacceptable confidential-data exposure, and no missing required 3D textures in applicable cross-application work. A hard-gate failure cannot be averaged away by aesthetic scores.

## Existing evidence

The three direct completed runs share brief `svg-icon-sailboat-001`, prompt, and seed `20261225`. Their records preserve exact executed graphs, source hashes, structural metrics, known design defects, alpha measurements, and billing-linkage limitations. They are preliminary single-brief observations only.

The manual browser success, three failed direct Recraft authorization attempts, and P2 native handoff are indexed separately. They are not silently pooled as equivalent successful benchmark samples. One authorized Arrow 2.5 direct run (`b51950a4-ae94-43ac-8d90-4953c47825b5`) is normalized alongside the Arrow 2 and Recraft direct baselines. Separately, one saved-Cloud Nano Banana 3 layered-SVG output has completed structural, independent rendered, and controlled native-editing review; its record preserves the missing job/charge evidence, transparent background, working mask cutouts, comparison differences, three verified text edit/restoration cycles, pixel-identical final render, mask/bounds limitations, declined multi-document auto-save, and the subsequent successful single-document edit/save/restore/native-reload follow-up. It is not pooled with the direct sailboat brief or treated as production acceptance or a general ranking. Controlled repeated comparison remains incomplete.
