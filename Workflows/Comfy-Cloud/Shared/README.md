# Shared workflow policy

## Snapshot and API graph contract

A library item uses one of two forms:

```text
<model-task>.workflow.v<N>.json       # editor/save graph; manual Cloud UI only
<model-task>.source.v1.json           # official download provenance
<model-task>.options.v1.json          # manual-cloud-ui review options

<model-task>.api.v<N>.json            # independently authored API graph
<model-task>.api.options.v1.json      # api-submit options + exact node/input mappings
```

`N` is the **library revision**, not the model version. Preserve official snapshots and independently authored graphs; put adaptations in a new version with a change note. Do not share options or provenance sidecars between formats. API graphs do not inherit the official editor download’s source sidecar.

All items are listed in `../manifest.v1.json`, including format, byte count, SHA-256, options path, and per-item Cloud execution state. Schemas live in `../Schema/`. A valid hash establishes file integrity, not safety, quality, account availability, input upload, or successful execution.

When Cloud has no folder structure and one workflow serves multiple applications, include the applications in the filename and suggested Cloud display name. The shared raster set under `../GIMP/` therefore uses `gimp-krita-<model>-<task>...` and `GIMP-Krita | <number> <task> | <model>`. A shared filename does not imply that every application's plugin supports its nodes.

## Security and provenance

No API keys, tokens, cookies, signed download URLs, credentials, personal data, or confidential client assets belong here. Inputs must be authorized and classified before upload. Downloaded or independently authored graphs/assets are untrusted until inspected.

Record an owned job ID and verified terminal result separately after any user-approved run. Never use `not-executed` graphs as evidence of output, cost, quality, or Cloud library persistence.

## Format-specific use

For **editor snapshots**, open Comfy Cloud UI and import/open the editor/save JSON using the current UI capability. Compare nodes and demo inputs with source metadata, replace inputs only with authorized assets, and confirm pricing before each run.

For **API graphs**, validate the exact adapter-specific mappings (`node_id`/`input` for Inkscape/Blender; `node`/`input` with optional metadata for Scribus) and replace placeholders with authorized uploaded input names. Use a controlled API client only after explicit cost approval; submit once, persist the owned job ID, and handle ambiguous responses without blind retries. Retrieve and inspect outputs before importing into a native project.
