# Inkscape P3 controlled-comparison proposal v1

**Prepared:** 2026-12-26  
**State:** prepared; no new paid execution authorized or submitted.  
**Protocol:** `inkscape-svg-benchmark-protocol.v1.md`  
**Machine-readable manifest:** `inkscape-svg-p3-controlled-comparison-manifest.v1.json`  
**Frozen prompt suite:** `inkscape-svg-p3-prompt-suite.v1.json`

**Execution track:** hosted Comfy Cloud partner APIs. The later [local testing plan](../Development/local-testing-infrastructure.md) does not convert these graphs or candidates into local/open-weight equivalents. Any local feasibility study requires separately discovered models, versioned local graphs, and a new proposal; it must not alter this proposal's estimates, hashes, run cells, or approval scope.

## Controlled scope

Compare the direct text-to-SVG candidates below across all ten protocol briefs. Nano Banana 3
layered SVG is excluded because it requires an input image and is a separate evidence track.

| Candidate | Frozen P3 graph | Prompt input | Seed input |
|---|---|---|---|
| Recraft 4.1 | `Workflows/Comfy-Cloud/Inkscape/recraft-v4-1-text-to-vector.api.p3.v1.json` | `13.prompt` | `13.seed` |
| Quiver Arrow 2 | `Workflows/Comfy-Cloud/Inkscape/quiver-arrow2-text-to-svg.api.p3.v1.json` | `6.model.prompt` | `6.model.seed` |
| Quiver Arrow 2.5 | `Workflows/Comfy-Cloud/Inkscape/quiver-arrow25-text-to-svg.api.p3.v1.json` | `6.model.prompt` | `6.model.seed` |

The P3 graphs are exact copies of the three owned, executed r00 Cloud graphs. They are distinct
from the older local default artifacts. Only the brief prompt and replicate seed change. Recraft
retains `1024x1024`, `n=1`, empty negative prompt, empty style ID and precise style match. Both
Quiver candidates retain high reasoning, temperature 1, top-p 1, presence penalty 0, width/height
0 and empty instructions. Unsupported cross-model controls are not invented.

Each brief uses byte-identical prompt text for all three candidates. The manifest stores every
prompt hash and expected executed-graph canonical hash. Seeds are provenance, not deterministic
reproduction: Quiver explicitly reports nondeterminism regardless of seed, and hosted drift is
possible for every candidate.

## Replicates and staging

Three existing sailboat r00 results are reused; they are not repeated. New runs use r00 seed
`20261225`, r01 seed `20261226`, and r02 seed `20261227`.

| Stage | New work | Runs | Current estimate, credits | Approx. USD maximum* |
|---|---|---:|---:|---:|
| A0 | Existing sailboat r00, all candidates | 0 new | existing evidence | — |
| A1 | Negative space, symmetry, curves; all candidates | 9 | 186–1,929 | $9.1422 |
| A2 | Multiple objects, palette, Latin type; all candidates | 9 | 186–1,929 | $9.1422 |
| A3 | Multilingual type, diagram, fine detail; all candidates | 9 | 186–1,929 | $9.1422 |
| B | r01, all ten briefs and candidates | 30 | 620–6,430 | $30.4739 |
| C | r02, all ten briefs and candidates | 30 | 620–6,430 | $30.4739 |
| **Total** | **87 new runs; 90 cells including reused r00** | **87** | **1,798–18,647** | **$88.3744** |

The manifest computes stage totals from individual candidates. Each candidate has 29 new runs. The lower bound is not a promised final charge. These estimates exclude GPU,
queue time and storage, exclude retries, and can lag provider pricing.

\* Dated derivative only: 211 credits/USD, conversion
`comfy-cloud-ui-credit-packs-2026-12-26.v1`; not invoice-exact per-job USD.

Current read-only per-run estimates on 2026-12-26 are Recraft 24 credits, Arrow 2 14–218 credits,
and Arrow 2.5 24–401 credits. The observed balance was approximately 3,778 credits; this is a
balance observation, not authorization or a spend cap.

## First proposed paid batch: A1 only

If separately approved, submit exactly nine jobs in one `submit_batch` call:

- `svg-icon-negative-space-002`: Recraft 4.1, Arrow 2, Arrow 2.5;
- `svg-logo-symmetry-003`: Recraft 4.1, Arrow 2, Arrow 2.5;
- `svg-logo-curves-004`: Recraft 4.1, Arrow 2, Arrow 2.5.

All use r00 seed `20261225` and the exact frozen prompts/settings in the manifest. Current
estimated exposure is **186–1,929 credits**, approximately **$0.8815–$9.1422** using the dated
UI conversion. A2/A3/B/C and any retries remain unauthorized. The platform's spend confirmation
still applies; if its final terms differ materially, stop and request approval again.

## Verification and acceptance

1. Confirm each owned job's terminal state and output availability; do not infer submissions from
   account-wide queue totals.
2. Retrieve outputs to unique preserved destinations, hash them, and never overwrite existing
   documents or records.
3. Apply strict SVG security validation before rendering/import. Fail raster masquerading as
   vector, scripts, event handlers, unsafe/external resources, or unresolved dependencies as
   defined by the existing validator; do not silently sanitize away a benchmark defect.
4. Run `svg_benchmark.py` offline for structural measurements. Path counts and literal colors are
   not visual-quality scores or security certification.
5. Render independently and inspect alpha, visible bounds, geometry, palette, typography, clipping,
   hierarchy and exact brief compliance. Include 32×32 review for the bicycle brief.
6. Inspect actual native editability on controlled working copies, never the user's unrelated open
   document. Preserve generated originals and record text/group/layer limitations.
7. Use randomized candidate-neutral presentation where practical. Conceal model, job, seed and
   charge until review is locked; retain reviewer identity and disagreement separately.
8. Keep human acceptance separate from completion, structural gates and AI review. Arrow 2 remains
   preferred only for the existing sailboat comparison.

## Failure-inclusive economics

For every separately approved scope, include successful, failed, cancelled and retried attempts.
Sum directly linked API and GPU credit events. Preserve job/billing IDs, timestamps, terminal state
and missing-evidence counts. Missing charges are unknown, not zero. Timestamp-only events are not
assigned to jobs solely by proximity.

The existing direct sailboat evidence has 52.13 credits directly linked to Arrow 2/Arrow 2.5 jobs.
Recraft's 24.14-credit event remains temporal-only, and three earlier Recraft authorization
failures retain unknown billing. No general accepted-result count or cost per accepted result is
inferred from completion or preference. Zero acceptances produce a null unit cost.

No automatic retry is allowed. Diagnose and inspect owned state first; a paid retry needs separate
approval and remains an additional economic attempt. P3 completion and production readiness remain
unclaimed.
