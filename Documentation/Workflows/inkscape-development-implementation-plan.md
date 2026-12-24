# Inkscape development and implementation plan

**Goal:** evaluate native generated SVG and turn accepted results into editable, well-structured vector artwork.

## Development priorities

- **P0:** Use the supplied Recraft 4.1 and Quiver Arrow 2 snapshots as unexecuted baselines. Establish SVG security checks, stable IDs, source preservation, and browser/Inkscape comparison.
- **P1:** Manually import one approved snapshot in Cloud UI; after an authorized run, open the output as a separate SVG and inspect structure before live-document insertion.
- **P2:** Build the handoff with `inkscape_mcp` live selection, XML inspection/editing, native alignment/path operations, and rasterized visual verification. Add Arrow 2.5 as a separate versioned candidate, not an overwrite.
- **P3:** Benchmark Recraft 4.1, Arrow 2/2.5, and any layered-SVG candidate for path economy, text, palette, and editability. Prefer native filters/effects and avoid brittle hand-computed geometry.

## Implementation handoff

1. Validate JSON/source/options and inspect the generated SVG for external references, scripts, embedded raster, dimensions, and malformed resources.
2. Open it separately first; preserve the user’s active SVG until the target is explicit.
3. Import into a labeled group/layer, assign stable IDs, inspect computed styles, and convert text to paths only for an approved final-outline derivative.
4. Check visual parity at intended sizes, excessive nodes, clipping, filter regions, overlaps, and font substitution. Use undoable live edits.
5. Save the authorized SVG, export PNG/PDF only as requested, render the result, and append provenance.

## Acceptance tests

- SVG contains genuine editable vector geometry; any embedded raster or unexpected external reference fails the native-vector gate.
- Canvas/viewBox, colors, gradients, typography, holes, and visible bounds survive Cloud download and Inkscape import.
- Node/path count and grouping are practical for the intended edit; no avoidable explosion of tiny paths.
- Existing document content is preserved and each nontrivial live edit is visually verified.
- Recraft/Quiver source, workflow digest, model variant, settings, and output hash are traceable.
