# Reusable GIMP raster-layer benchmark methodology v1

**Status:** step 2 complete for `raster-layer-photo-002`; proposal only, no generation or spending authorized.

## Principles

Use two separate stages: controlled challenge-input production, then candidate decomposition of the same frozen input. Freeze and hash every accepted input. Reuse it for future candidates and stochastic replicates. Automate deterministic validation, packaging, and reporting; retain human acceptance and explicit paid-run approval.

Use a hybrid suite over time: AI-generated images for controlled realism, deterministic synthetic assets for ground truth, and separately licensed real photographs for production-like evidence. Do not use a candidate to generate its own test input when that could bias comparison.

## Workspace structure

No top-level workspace reorganization is required.

```text
Assets/Images/
  raster-layer-photo-002.input.v1.png              # future accepted frozen source
Projects/GIMP/
  raster-layer-photo-002.<review>.xcf              # future controlled native derivatives
Exports/GIMP/P3/raster-layer-photo-002/
  input-generation/flux3-klein/r00/                # original ZIP, extracted PNG, attempt evidence
  decomposition/nano-banana-3/rNN/                 # future candidate exports
  decomposition/seedream-5-0-pro/rNN/              # future candidate exports
  review/                                          # future neutral visual derivatives
Documentation/Benchmarks/
  raster-layer-photo-002.*.json                    # proposals, manifests, run/review records
  gimp-layer-decomposition-*-report.*.json         # future deterministic aggregate
  gimp-layer-decomposition-*-report.*.md           # future readable report
```

Create later candidate/review directories only when needed. Preserve original Cloud ZIP names in manifests even when a copy is renamed. Never overwrite an export, source, manifest, review, or report.

## Naming

```text
raster-layer-photo-002.input-generation.flux3-klein.r00.zip
raster-layer-photo-002.decomposition.nano-banana-3.r00.zip
raster-layer-photo-002.decomposition.seedream-5-0-pro.r00.zip
```

A rerun or changed prompt/settings receives a new replicate or proposal version; it never replaces r00.

## Repeatable process

1. Select a challenge brief and record its scope.
2. Freeze an exact input-generation proposal: workflow/hash, prompts, controls, inventory, input gates, names, and storage.
3. Generate manually only after confirming current exposure; record run ID, status, times, usage, and original export name.
4. Validate the actual image against the input gates, then freeze the accepted source with exclusive creation and hash verification.
5. Prepare a separate exact decomposition proposal for both candidates and stochastic repeats, with current charge/exposure and fresh approval.
6. Ingest exports without overwriting; validate ZIP/PNG structure, hashes, dimensions, alpha, metadata, registration, and failures.
7. Produce randomized candidate-neutral review packages and obtain fresh-context blinded AI review without revealing the mapping.
8. Generate JSON/Markdown reports using common rubrics, median/worst values, disagreement, failures, credits, and cost per accepted result. Missing values remain null.
9. Obtain explicit human acceptance decisions per brief. AI review and structural metrics do not substitute for them.
10. Preserve the suite and repeat it for future models. If inputs or rubrics change, assign a new suite version rather than claiming direct comparability.

## Current proposal

See `raster-layer-photo-002.input-generation.proposal.v1.json` and `raster-layer-photo-002.input-generation.r00.manual-instructions.v1.md`. No current charge was estimated and no run was submitted.
