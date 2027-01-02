> **Superseded evidence.** Retain this report for chronology; use [ingestion report v3](raster-layer-photo-002.decomposition.ingestion-report.v3.md) for the current scoped outcome.

# raster-layer-photo-002 — decomposition r00 ingestion report

Created: 2026-12-25T19:11:51.775644-03:00

Frozen input SHA-256: `f0b56b721ae74bbd26d451c15dd162efb5c6551553a46938b501a43abb6897ec`

| Candidate | Valid PNGs | Dimensions | Initial result | Accepted |
|---|---:|---|---|---|
| Nano Banana 3 | 4 | 1152×864 | **Gate 5 failed:** wrong canvas | No |
| Seedream 5.0 Pro | 5 | 1600×1200 | Initial structural/visual checks passed; extra grass/background stratum; native/blind/human review pending | No |

Both original ZIPs passed CRC/path-safety checks. All nine extracted files match their ZIP entries byte-for-byte and passed bounded PNG/CRC/pixel analysis. Original archives, extracted exports, frozen source, and saved workflows were preserved.

Both candidates preserve the principal scene and rear-wheel occlusion in reconstruction. Direct layer/contact and black/white/magenta/checker halo inspections found no obvious destructive halo at review scale. Nano has mostly opaque foregrounds and 26 partial-alpha stray sign pixels outside a conservative sign region. Seedream uses broad partial alpha and adds a separate grass/background stratum.

Nano's recovered prompt/settings exactly match its proposal. Seedream's recovered prompt has one additional trailing newline; all other settings match. These graphs are recovered output metadata, not agent-owned submission receipts.

Run IDs, owned terminal statuses, timestamps, elapsed times, actual credits, original automatic export names, and Cloud-side input byte hashes remain unknown/null. Missing charges are not zero.

## Review artifacts

- `Exports/GIMP/P3/raster-layer-photo-002/decomposition/nano-banana-3/r00/review/`
- `Exports/GIMP/P3/raster-layer-photo-002/decomposition/seedream-5-0-pro/r00/review/`

Each contains direct-layer contact, numeric-order reconstruction, source comparison, and halo sheets. Nano source comparisons used a resampled source for review only; no evaluated output was resized.

## Next

Native XCF creation and fresh-load/edit/restoration tests, randomized candidate-neutral blinded AI review with direct neutral-layer inspection, automatic scoring aggregation, and separate human acceptance remain required. Poster-specific acceptance does not carry over. P3 and production readiness are not claimed.
