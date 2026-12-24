# Comfy Cloud integration architecture

**Status:** local-first reference architecture  
**Reviewed:** 2026-12-24  
**Scope:** orchestration and asset handoff; not a replacement for native GIMP, Krita, Inkscape, Blender, or Scribus projects.

## 1. Responsibilities and boundaries

The agent platform is the **control plane**. It discovers templates, prepares approved inputs, submits explicitly authorized jobs, tracks asynchronous state, retrieves outputs, and records provenance. Desktop applications remain the **creative system of record**: `.xcf`, `.kra`, `.svg`, `.blend`, and `.sla` files retain editable layers, vectors, scenes, and publication structure.

Comfy Cloud is an execution and asset service, not an implicit backup or a source of truth for local project state. A generated raster, SVG, GLB, or texture is an input to a reviewed editing stage, never permission to overwrite the originating document.

```text
User brief / local native project
        |
        v
Agent orchestrator -- discovery --> Comfy Cloud catalog/templates
        |                              |
        |-- policy, consent, budget    | async job
        |-- job/provenance ledger <----+
        v
Downloaded interchange asset --> application adapter --> native project
                                      |
                                      +--> export + visual/technical review
```

## 2. Common client and application adapters

Keep provider-specific behavior behind one small client contract:

| Capability | Common client responsibility |
|---|---|
| Discovery | Search models/templates/nodes; report the exact catalog identifier and retrieval date. |
| Template inspection | Distinguish editor/save JSON (`nodes` array) from API JSON; identify required inputs and outputs without executing. |
| Submission | Require an owned job identifier, explicit spend approval where applicable, and an idempotency strategy. |
| Status | Track queued/running/terminal states; distinguish completion from output availability. |
| Retrieval | Download only after terminal success, verify nonempty files, and record output identifiers and hashes. |
| Provenance | Persist model/template, workflow version, settings, input lineage, job state, and output hashes. |

Adapters translate interchange assets into safe application operations:

- **GIMP/Krita:** import a copy as a layer or separate document; preserve original layers, masks, color mode, and native project.
- **Inkscape:** import SVG as editable content; inspect IDs, paths, text, gradients, dimensions, and raster fallback behavior.
- **Blender:** import GLB/OBJ into a new collection; normalize scale/orientation, inspect textures and topology, and preserve the `.blend`.
- **Scribus:** place approved raster/vector assets into image frames; retain links and perform layout/preflight checks. Do not replace an `.sla` with a generated PDF.

Adapters must expose only capabilities actually provided by the installed client, MCP server, or application API. Unsupported automation becomes a documented manual handoff, not simulated GUI activity.

## 3. Security and spending controls

- Store credentials in the client’s supported secret store or environment. Never place tokens, cookies, signed URLs, account identifiers, or API keys in workflow JSON, sidecars, manifests, documentation, logs, or source control.
- Treat downloaded workflows, SVG, GLB, images, fonts, and embedded scripts as untrusted. Parse before use; do not execute embedded code or uninspected downloaded Python.
- Classify source material before upload. Obtain authorization for client/confidential assets and prefer public or synthetic benchmark inputs.
- Require explicit confirmation for paid generation. A template download or dry inspection is not permission to run it.
- Use an allowlist of official sources and expected file types. Verify size, JSON structure, hashes, and destination collisions; retain source URLs and retrieval timestamps.
- Do not publish workflows or assets by default. Saving, sharing, and publishing are separate trust decisions.
- Signed download links are operational secrets with a limited lifetime; use approved nonauthenticated short links for sharing only when the client provides them.

## 4. Asynchronous job lifecycle

Use this state model: `draft -> approved -> submitted -> queued/running -> succeeded|failed|cancelled -> retrieved -> reviewed`.

1. Record the exact workflow/options version and estimated charge before submission.
2. Submit once and persist the returned job ID. Account-wide queue counts do not prove ownership or acceptance.
3. Poll with backoff or block on the client’s wait operation. A wait timeout is not a job failure.
4. On a dropped submission response, establish whether a job exists before retrying; blind resubmission can duplicate charges.
5. Confirm terminal success and actual output availability before claiming completion or library persistence.
6. Download to the intended export/staging location, check file existence and nonzero size, then inspect the result in the target application.
7. Record failures and partial output separately. A generated file is not an accepted design until technical and visual review passes.

Cancellation stops future work where supported; it does not erase completed outputs or prove a refund.

## 5. Provenance and reproducibility

Each workflow snapshot has a source sidecar, options sidecar, SHA-256 digest, and manifest entry. After an authorized run, append a run record containing:

- job ID, template/model ID, workflow digest, submission and completion timestamps;
- prompt/settings and seeds where supported, input asset hashes, and output filenames/hashes;
- spend estimate and reported actual usage separately;
- reviewer, acceptance result, known defects, and subsequent native-project location.

Do not rewrite an approved snapshot silently. Create a new library version and retain the original so a result can be traced even when a hosted model later changes. Hosted reproducibility is best-effort: immutable local assets and settings cannot freeze a provider’s server-side model.

## 6. Local-first and manual Cloud UI import

Native projects stay under `Projects/<Application>/`; approved deliverables stay under `Exports/<Application>/`. The workflow library contains two explicit, unexecuted formats: `.workflow.vN.json` files are **editor/save JSON for manual Cloud UI import**, while `.api.vN.json` files are **independently authored API graphs for controlled submission only after approval**. Neither is evidence of generation. Companions are format-specific: `.options.v1.json` for editor snapshots and `.api.options.v1.json` for API graphs; API graphs do not inherit official editor-download source sidecars.

For editor snapshots, manual use is:

1. Open [Comfy Cloud](https://cloud.comfy.org/) and choose the workflow/template import or open-file action available in the current UI.
2. Import the versioned `.workflow.v1.json` file unchanged. Do not convert editor/save JSON to API JSON by hand.
3. Read its `.source.v1.json` for origin/digest and `.options.v1.json` for review settings.
4. Confirm required nodes, input images, output nodes, model version, and current pricing. Replace demo inputs only with authorized assets.
5. Keep automatic execution disabled until the user approves the specific run and charge.
6. Export the result, then import it into the application as a new asset/layer/collection and verify visually and technically.

If the Cloud UI cannot import a snapshot, retain it and use the named official template from the source sidecar. Do not claim that a local snapshot was uploaded, queued, or run without evidence.

For API graphs, validate the companion’s exact adapter contract—top-level `node_id`/`input` for Inkscape/Blender or `node`/`input` plus optional metadata for Scribus—replace unresolved placeholders with authorized uploaded input names through the adapter, confirm the charge, and submit once through the controlled client. Manual editor options are never API companions. Persist the owned job ID and apply the asynchronous lifecycle above. Never use the manual-UI editor companion as API override metadata or blindly resubmit after an ambiguous transport failure.
