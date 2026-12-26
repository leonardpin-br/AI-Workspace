# Photographic decomposition r00 — human acceptance report v3

**Recorded:** 2026-12-25T19:21:50.618857-03:00  
**User statement:** “Seedream 5.0 Pro is acceptable.”

## Decision

- **Seedream 5.0 Pro: accepted** for `raster-layer-photo-002`, replicate `r00` only.
- **Nano Banana 3: not accepted.** Its four 1152×864 outputs fail the required 1600×1200 canvas gate.

Seedream's five-layer native XCF preserved the 1600×1200 canvas, passed fresh native reload, and passed independent tree-opacity 100% → 40% → 100% testing with visual verification and restoration. The additional grass/background stratum remains editable.

## Evidence and limitations

- Human acceptance record: `raster-layer-photo-002.decomposition.seedream-5-0-pro.r00.human-acceptance.v1.json`.
- Seedream run record: `raster-layer-photo-002.decomposition.seedream-5-0-pro.r00.run.v3.json`.
- Nano run record: `raster-layer-photo-002.decomposition.nano-banana-3.r00.run.v2.json`.
- Native verification: `raster-layer-photo-002.decomposition.native-verification.v1.json`.
- The randomized package was human-reviewed with candidate identities available to the user; this decision is not described as blinded human review.
- Two fresh AI delegations lacked file/PNG tools. No blinded AI scores or preference exist; the failed attempts remain preserved.
- Photographic run IDs, owned statuses, timestamps, elapsed times, actual credits, original automatic export names, and uploaded-input byte hashes remain unknown. Cost per accepted result is therefore `null`, not zero.
- Because owned Cloud status is `null`, the accepted Seedream record is conservatively excluded from `aggregate_runs`; this does not negate the user's output acceptance.

This acceptance does not extend to other briefs, stochastic replicates, models, the earlier poster, P3 completion, or production readiness. Further representative briefs and at least three stochastic replicates per candidate/brief require separately approved exact proposals and current charge/exposure disclosure.
