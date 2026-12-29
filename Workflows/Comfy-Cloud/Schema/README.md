# Workflow schemas, sidecars, and manifest

## Versioned filenames and formats

- `<model-task>.workflow.v<N>.json` is **ComfyUI editor/save JSON** for manual Cloud UI import.
- `<model-task>.api.v<N>.json` is **ComfyUI API JSON** for controlled API submission only after approval.
- `<model-task>.options.v1.json` accompanies an editor snapshot and contains `editor-review-v1` metadata with `execution.mode=manual-cloud-ui`.
- `<model-task>.api.options.v1.json` accompanies an API graph using the `api-node-input-v1` adapter contract below.
- `<model-task>.source.v1.json` records origin/retrieval/hash for official downloaded editor snapshots. Independently authored API graphs do not claim that source sidecar.
- `workflow-options.schema.v1.json` validates both companion forms; `workflow-manifest.schema.v1.json` validates `../manifest.v1.json`.

`N` is the local graph revision, while `v1` on sidecars/schemas is their metadata format revision. Preserve originals and create a new revision for adaptations.

## Exact API adapter contracts

The schema keeps application adapter contracts disjoint; none uses an `api_inputs` wrapper or embeds execution values.

**Inkscape/Blender (`node_id` contract):** a literal `$AI_WORKSPACE` workflow path plus top-level mappings containing only string `node_id` and `input` fields:

```json
{
  "workflow": "$AI_WORKSPACE/Workflows/Comfy-Cloud/Blender/hunyuan3d-3-6-image-to-model.api.v1.json",
  "source_image": { "node_id": "2", "input": "image" },
  "seed": { "node_id": "3", "input": "seed" }
}
```

Inkscape maps `prompt` and `seed` to node_id `"13"`. The adapter resolves `$AI_WORKSPACE` and supplies authorized values separately. `source_image` identifies where an authorized uploaded input name belongs; it does not store a local path, URL, credential, or replacement value.

**Scribus (`node` contract with metadata):** top-level `prompt` and `seed` mappings use string `node` and `input`, both targeting graph node `"5"`. Its optional `metadata` object currently records model and purpose. This branch does not require a workflow property because the manifest supplies the graph/companion association. It is not interchangeable with the Inkscape/Blender branch.

Editor `.options.v1.json` files remain `manual-cloud-ui` review metadata and are never treated as API companions.

Submission policy remains in manifest/workspace configuration: inventory validation never submits, paid execution requires explicit approval, and an owned job ID plus terminal success is required before claiming output.

## Manifest and validation

The Cloud manifest declares `execution_target=comfy-cloud` and inventories application, workflow path, exact graph format, official template association, source/options sidecars, `options_contract`, bytes, SHA-256, and per-item execution state. Completed entries may record their owned `last_job_id`. Editor entries use `editor-review-v1` and require source sidecars; API entries use `api-node-input-v1` and may omit download provenance because their graphs are independently authored.

Validation parses every JSON file, validates both companion branches, requires nonempty editor `nodes` arrays or API node objects, verifies graph hashes/bytes and sidecar path agreement, expands the literal `$AI_WORKSPACE` companion path safely, and checks each `node_id`/`input` mapping against the referenced graph. It also enforces relative manifest paths and scans for secrets. Validation does not establish output quality, provider availability, upload completion, or execution.

## Import/submission boundary

Editor snapshots remain manual-UI-only; do not hand-convert or submit them as API JSON. API graphs and adapter companions are not editor-import substitutes. Neither format is executed by schema validation or library inventory.
