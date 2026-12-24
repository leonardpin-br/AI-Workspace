# Inkscape workflow snapshots and API graphs

| Graph | Format | Companion | Purpose | State |
|---|---|---|---|---|
| `recraft-v4-1-text-to-vector.workflow.v1.json` | Editor/save | `recraft-v4-1-text-to-vector.options.v1.json` | Prompt-to-native-SVG manual Cloud UI baseline | Validated; not executed |
| `recraft-v4-1-text-to-vector.api.v1.json` | API | `recraft-v4-1-text-to-vector.api.options.v1.json` | Controlled Recraft API submission after approval | Graph and adapter companion validated; not executed |
| `quiver-arrow2-text-to-svg.workflow.v1.json` | Editor/save | `quiver-arrow2-text-to-svg.options.v1.json` | Arrow 2 structured-SVG manual Cloud UI baseline | Validated; not executed |

The two Recraft graphs are separate artifacts: the editor snapshot remains manual-UI-only, while the API graph uses node `13` for generation and node `14` for SVG output. Its adapter companion maps top-level `prompt` and `seed` options to node_id `"13"` inputs `prompt` and `seed`, with the literal `$AI_WORKSPACE` workflow path.

Official editor snapshots have source sidecars and provider demo prompts that are not approved design briefs. The independently authored API graph does not inherit those source sidecars. Quiver Arrow 2.5 remains a separate benchmark candidate and is not vendored.

Inspect SVG for actual paths, embedded raster, external references, IDs, text/fonts, filters, viewBox, and practical node counts. Verify the rendered result before merging into user artwork.

See the [Inkscape plan](../../../Documentation/Workflows/inkscape-development-implementation-plan.md), [model-selection guide](../../../Documentation/Guidelines/comfy-cloud-model-selection.md), and [shared policy](../Shared/README.md).
