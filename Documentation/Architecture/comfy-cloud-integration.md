# Comfy Cloud integration architecture

**Status:** local-first reference architecture  
**Reviewed:** 2026-12-25; development interfaces cross-linked 2026-12-29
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

### Implemented backend and client boundaries

GIMP now retains its public `comfy_cloud.py` API as a compatibility adapter over the canonical
shared Cloud client. The adapter preserves workflow preparation, source-then-mask upload order,
PNG policy, progress text, first-output behavior, and native-layer provenance; shared code owns
Cloud transport and job lifecycle. Installed packages carry the canonical shared source
byte-for-byte as `comfy_cloud_shared.py`. Offline suites, isolated package import, the
user-operated Refresh button, and one authorized Cloud text-to-image run passed acceptance. No
new live image-to-image/inpainting run was performed. The separate local client and model-free
smoke test establish local plumbing only; no GIMP local-runtime adapter is implemented. See the
[development roadmap](../Development/README.md).

Keep three interfaces distinct:

- **Application client:** preserves each plugin's existing workflow preparation, upload, asynchronous-job, output, error, and provenance behavior. GIMP's old duplicate transport is retired behind the compatibility adapter after this validation; its application-specific policy remains in GIMP. See [GIMP client migration](../Development/gimp-client-migration.md).
- **Execution backend:** Cloud and local ComfyUI expose different capabilities and must not be presented as interchangeable merely because both accept API-format graphs. Backend-specific discovery, conversion, input staging, job/history lookup, output retrieval, cancellation, and errors require explicit adapters and tests. Configuration selects a backend; it never silently falls back to paid Cloud execution after a local failure. See [local client integration](../Development/local-comfyui-integration.md).
- **Agent MCP connections:** hosted Comfy Cloud MCP and local ComfyUI MCP are separate control-plane connections with separate names and credentials. The latest [dual-MCP configuration proposal](../Development/MCP-Local-ComfyUI-Configuration.md) supersedes the earlier need to build a custom server, but remains proposed configuration until installation, discovery, and a controlled local run are verified. MCP access does not migrate application plugins or share their client state automatically.

For local execution, bind workflows to discovered local models/nodes and record the server/version/hardware route. A hosted partner-node graph cannot be executed locally as the same candidate. Local and hosted results belong to separate, explicitly versioned comparison tracks.

Adapters translate interchange assets into safe application operations:

- **GIMP/Krita:** import a copy as a layer or separate document; preserve original layers, masks, color mode, and native project.
- **Inkscape:** import SVG as editable content; inspect IDs, paths, text, gradients, dimensions, and raster fallback behavior.
- **Blender:** import GLB/OBJ into a new collection; normalize scale/orientation, inspect textures and topology, and preserve the `.blend`.
- **Scribus:** place approved raster/vector assets into image frames; retain links and perform layout/preflight checks. Do not replace an `.sla` with a generated PDF.

### Inkscape P2 handoff boundary

`Scripts/Inkscape/inkscape-comfy-cloud/native_handoff.py` is the deterministic preparation/verification adapter between a reviewed generated SVG and an explicitly identified live Inkscape document. It performs no D-Bus calls, Cloud requests, document mutation, or saving. The agent reads a named target through `inkscape_live(get_document_xml)`, prepares a labeled group, applies its fragment once through undoable `inkscape_live(insert_svg)`, reads a fresh after-snapshot, and runs structural verification. Rendered inspection through `inkscape_live(rasterize)` remains a separate mandatory acceptance step.

The source digest determines the group ID and stable descendant IDs. Provenance records the preserved source filename, exact SHA-256, and optional job UUID. Existing IDs, unresolved references, duplicate insertion, raster/active content, target-wide styles, and absent vector geometry fail closed. Verification compares label/provenance, IDs, and element count and rejects unexpected changes outside the inserted group; `namedview`-only view changes are ignored. It does not claim visual correctness, GUI synchronization, or persistence.

The installed MCP server auto-saves live mutations. Multiple open documents and an empty live-document path are not reliable persistence safeguards: the controlled 2026-12-25 run with three windows updated the pre-existing `Projects/Inkscape/drawing.svg`. This server behavior is outside the pure helper, so live handoff requires an unambiguous target, authorized persistence behavior, and separate saved-file verification.

P2 passed live acceptance on 2026-12-25. One insertion into `drawing.svg` preserved `Layer 1` and `rect1`; a discovered missing-ID defect was corrected without repeating insertion, and the four paths received deterministic IDs through targeted edits. Structural before/after verification, duplicate rejection, computed-style inspection, rendered inspection, and byte-for-byte saved-file comparison passed. The saved target SHA-256 is `f61dc3692634ad325cd2e8804133119fd40d9a7eddacd0990cbca7b221fde2ac`; the generated source remained unchanged. At P2 completion, all 44 Inkscape tests and 25 shared-client tests passed; the subsequent P3 foundation increased Inkscape coverage to 50 tests.

Adapters must expose only capabilities actually provided by the installed client, MCP server, or application API. Unsupported automation becomes a documented manual handoff, not simulated GUI activity.

### Inkscape P3 evaluation boundary

P3 separates offline measurement from paid generation. `svg_benchmark.py` reads preserved SVG/workflow files and creates non-overwriting preliminary records; it performs no network, Cloud submission, native-document mutation, or saving. The P3 protocol/index under `Documentation/Benchmarks/` preserve the three direct sailboat runs as single-brief evidence, with exact executed graph hashes and separate billing-linkage confidence. Manual browser success, pre-correction authorization failures, and P2 handoff are indexed independently rather than pooled as equivalent quality samples.

Official Quiver Arrow 2.5 revision 0 is vendored independently with exact canonical hash `600394b8fd971cf0ef46911956820a522fcd860a41cc7b7e84190e7161d2f1e4`, editor/API/options/source artifacts, and adapter tests. The API artifact subsequently completed authorized job `b51950a4-ae94-43ac-8d90-4953c47825b5`; its output and exact graph are normalized in the P3 records. The official editor snapshot remains separately preserved. The user subsequently saved the editor graph as Cloud record `c428f8ff-47ab-4fc1-b640-cc98a08bce4b`; its reviewed Cloud-normalized canonical hash `7b11980abe86ca66c69f2d0d9bc3434b935df40abf6e0e800a9c3f4c9d6c0202` is allowlisted independently, and read-only live Refresh verification passed. Arrow 2 remains the user-preferred verified sailboat baseline. Quiver's current schema reports nondeterminism regardless of seed; seeds are provenance, not deterministic-reproduction evidence. Nano Banana 3 layered SVG is vendored and adapter-tested. A separately authorized run through the saved Cloud record produced the initial output; neither local vendored graph was directly executed, and no job ID or actual charge is recorded. Independent rendering and Cloud-PNG comparison are complete, with working transparency/masks, descriptive groups, editable text structures, and measured glyph/edge differences recorded in the P3 review record. Controlled live editing subsequently verified top/bottom `textPath` labels and center mask text, including rendered `FAKE`-to-`TEST` changes and explicit restoration to a pixel-identical final baseline. Center editing still requires mask/XML work and live text bounds are unreliable. Three open documents initially caused every edit to return `saved:false`; a subsequent single-window follow-up returned `saved:true` for a controlled top-label edit and its explicit restoration, independently verified both disk states, and confirmed restored text and pixel-identical rendering after native `document-revert`. Multi-document persistence remains unestablished, but the reviewed single-document MVP gate passed. No production acceptance or general model ranking is inferred.

The Nano Banana 3 candidate preserves official editor document `ae0d6fce-9524-40b8-b062-4864c426d1ad`, revision 0, under the separate `nano-banana3-svg-layering` family. Its exact adapter maps an authorized local image to node `1` `LoadImage.image`, prompt/seed to node `2`, and the single auto-grow connection `images.image_1` to `['1', 0]`; it never constructs an `images` array. Nodes `3` and `4` retain independent SVG and raster-review outputs. The selector propagates its image field through the helper to the shared client's exact upload map and disables Generate for this candidate while the field is blank. Its **Browse…** button uses a GTK file chooser restricted to PNG, JPEG, and WebP, populates the same entry, and therefore follows the existing changed-event sensitivity and upload flow; cancelling the chooser preserves the current path. Direct API mode retains the existing strict image mapping. SVG validation rejects every `<image>` element, including internally referenced raster content, while ancillary PNG review output does not substitute for SVG acceptance. Following the first saved-Cloud output, the style-element gate now makes one narrow exception for a bounded Base64 WOFF2 payload in an `@font-face` `src` declaration only: it requires the `wOF2` signature, a matching internal length, and a 5 MB decoded-size ceiling. Other contexts, MIME types, malformed payloads, external CSS URLs, and active content remain rejected. This applies to standalone downloaded-SVG validation; P2's target-wide-style exclusion remains a separate native-handoff limitation. Cloud-normalized Nano record `154b724a-0983-4ce0-9908-552c453a5814` was subsequently retrieved read-only, reviewed, and allowlisted separately with canonical SHA-256 `921cf68352fa89dcb2785caaedd255ecc859b1178db5c5c0f1e705b4f26a1c6c`; its exact fixture and Refresh regression are preserved. Actual Refresh accepted it with zero skipped records and no submission. The current catalog explicitly says the model ignores the seed.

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
2. Submit once and persist the returned job ID. For API-key submission of partner-node workflows, send the credential in both the `X-API-Key` header and request-level `extra_data.api_key_comfy_org`; never insert it into the reusable `prompt` graph. Account-wide queue counts do not prove ownership or acceptance. Terminal failure messages must retain this owned ID and safe provider/node diagnostics from top-level or nested `execution_error` payloads without serializing raw inputs or tracebacks.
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
