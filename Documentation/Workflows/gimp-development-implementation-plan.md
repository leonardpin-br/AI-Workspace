# GIMP development and implementation plan

**Goal:** turn approved generated rasters/layer sets into editable XCF work without weakening the existing [GIMP plugin architecture](../Architecture/gimp-comfy-cloud-plugin.md), which remains separately owned.

## Development priorities

- **P0:** Reuse the established GIMP architecture and file-format policy; inventory the installed GIMP MCP version and actual layer/import/export operations. Define job-to-layer provenance and output naming.
- **P1:** Pilot the three reviewed FLUX editor snapshots through the plugin using synthetic/authorized inputs, plus manual Cloud UI and optional layer-decomposition comparisons. The exact-snapshot modern adapter is implemented and text-to-image succeeded in a user-initiated live test. Image editing now requests source-resolution preservation after a 1920 × 1080 input returned 1360 × 768; its offline regression passes, but an authorized live retest must confirm returned dimensions. FLUX Fill live inpainting remains untested.
- **P2:** Add a narrow adapter for import-as-new-layer, layer labels/groups, alpha inspection, and export to a collision-checked path. Keep generation jobs outside image-editing transactions.
- **P3:** Benchmark Nano Banana 3 layer decomposition against approved alternatives; test masks, alpha halos, text, color profiles, and large images.

## Implementation handoff

1. Duplicate or open the identified XCF without changing unrelated images; record source and destination.
2. Run only an approved Cloud job and retrieve its verified output into the authorized staging/export location.
3. Import as a new layer/group or separate image, never by replacing the base layer. Preserve original dimensions until resizing is requested.
4. Check alignment, alpha, halos, color mode/profile, text artifacts, and layer semantics; reject misleading “layers” that are merely cropped duplicates.
5. Save authorized XCF changes, export the requested derivative, reopen/inspect both, and append job/output provenance.

## Acceptance tests

- Original image and pre-existing layers remain intact; target XCF is correctly identified.
- Every expected layer is present, aligned, visible as intended, and independently editable.
- Exported PNG/TIFF/JPEG matches requested dimensions and color/alpha behavior; XCF reopens.
- Failed or uncertain MCP operations are diagnosed before any retry; no automatic layer recreation loop occurs.
- Job, workflow/options version, source/output hashes, and reviewer decision are linked.
