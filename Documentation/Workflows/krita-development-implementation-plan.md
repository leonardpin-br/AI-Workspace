# Krita development and implementation plan

**Goal:** provide a file-based, local-first raster and paint handoff while Krita automation capability is established; do not assume a Krita MCP server exists.

The [development roadmap](../Development/development-plan.md) lists a possible future fork using the shared client; it does not establish a usable Krita plugin or automation interface. Keep P0 capability discovery and the manual/file-based fallback independent of that proposed migration. Any local execution route requires separately supported local models and graphs.

## Development priorities

- **P0:** Confirm installed Krita version, available scripting/plugin interfaces, `.kra` preservation rules, color management, and safe manual import steps.
- **P1:** Pilot manual Cloud UI generation with synthetic input and manual import into a new paint layer/group. Use the shared provenance sidecar and no credential-bearing project files.
- **P2:** If a supported scripting route exists, automate only verified import/export operations in a copy. Otherwise retain a documented manual adapter rather than fragile GUI automation.
- **P3:** Test layer-decomposition candidates for paint-over workflows and compare raster quality, alpha behavior, and repeatability with GIMP handoffs.

## Implementation handoff

1. Identify the `.kra` document and create an authorized working copy or new layer target.
2. Retrieve only verified Cloud output; keep original references and downloaded rasters unchanged.
3. Import at native resolution into a clearly named group; preserve canvas, color profile, and existing layers.
4. Inspect seams, transparency, generated text, layer registration, and paintability. Record manual corrections separately from provider output.
5. Save the authorized `.kra`, export the requested image, reopen it, and update the provenance record.

## Acceptance tests

- `.kra` reopens with all original and added content editable; no unrelated document was changed.
- Imported layers align to the canvas and preserve requested alpha/profile/resolution.
- Manual steps are complete and reproducible when supported automation is unavailable.
- Output hash and owned Cloud job are recorded; unexecuted snapshots are never reported as generated work.
- Shared timeout, spending, secret, and failure-recovery gates pass.
