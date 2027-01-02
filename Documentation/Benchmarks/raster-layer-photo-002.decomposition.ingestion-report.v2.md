> **Superseded evidence.** Retain this report for chronology; use [ingestion report v3](raster-layer-photo-002.decomposition.ingestion-report.v3.md) for the current scoped outcome.

# Photographic decomposition r00 — native/review report v2

**Brief:** `raster-layer-photo-002`  
**Frozen input SHA-256:** `f0b56b721ae74bbd26d451c15dd162efb5c6551553a46938b501a43abb6897ec`  
**Status:** native verification passed; blinded AI review not completed; human acceptance pending.

| Candidate | Output | Canvas gate | Fresh XCF reload | Tree 100→40→100% | Accepted |
|---|---:|---|---|---|---|
| Nano Banana 3 | 4 × 1152x864 | **Fail (Gate 5)** | Pass | Pass | **No** |
| Seedream 5.0 Pro | 5 × 1600x1200 | Pass | Pass | Pass | **No** |

## Native documents

- `Projects/GIMP/raster-layer-photo-002.nano.v1.xcf` — 10,662,135 bytes; SHA-256 `9b3db700bae1dc6bc641865c0f0eea376888346df4463d3b26a0fcca944bd8ea`.
- `Projects/GIMP/raster-layer-photo-002.seedream-pro.v1.xcf` — 9,679,901 bytes; SHA-256 `ad0e75c1f34b7fca2b10cee3e582926e601ff2010a04f12fbe109f9e86d95055`.

Fresh native loads retained full-canvas layers, root order, offsets (0,0), visibility, and 100% opacity. Independent tree edits were visually inspected at 40% and restored to 100%. Disk hashes remained unchanged; no unnecessary resave occurred. Four unrelated poster documents were not modified or closed.

## Neutral review package

`Exports/GIMP/P3/raster-layer-photo-002/blinded-review.v1`

It contains the frozen source, metadata-stripped pixel-identical neutral layers, reconstructions, contact sheets, black/white/magenta/checker halo sheets, fresh-reload-tested neutral XCFs, scoring form, instructions, manifest, and `HUMAN-REVIEW.md`. The randomized mapping is stored separately in `Documentation/Benchmarks/raster-layer-photo-002.decomposition.blinded-review-key.v1.json`.

## Blinded AI review limitation

Two fresh delegated sessions (`20261225_3`, `20261225_4`) lacked the required filesystem/PNG-inspection tools. Neither inspected any files nor returned scores. The retry limit was reached. Coordinator inspection of contact/halo sheets verified artifact readability but is **not** blinded candidate review. There is no AI preference to report.

## Decision required

Review the neutral package and record a separate human decision for each candidate, limited to this photographic brief and r00. Nano remains rejected by the hard canvas gate regardless of native editability. Seedream is eligible for human consideration but is not accepted yet. Poster-specific acceptance does not carry over.

Actual photographic run IDs, statuses, timestamps, elapsed times, charges, original automatic export names, and uploaded-input byte hashes remain unknown. Missing charges are not zero. At least three stochastic replicates per candidate/brief and other representative briefs remain; P3 and production readiness are not claimed.
