# Inkscape Comfy Cloud SVG extension (MVP)

Runs a reviewed SVG workflow through the workspace's shared Comfy Cloud client, validates one downloaded SVG, and returns it through Inkex as a new document. The selector supports exact vendored editor snapshots and explicitly refreshed saved-Cloud copies; direct local API JSON remains available when the selector is disabled. The effect declares `needs-document="false"`, skips Inkex's default SVG-input parsing, and never reads or replaces the current document. The shared client downloads into the requested output directory with exclusive, collision-safe filenames; the extension does not create a second copy.

> **Paid API warning:** submitting a workflow can consume Comfy Cloud credits and send prompts, workflows, and any selected input image to Comfy Cloud. The client submits once and never automatically retries. After a timeout or ambiguous error, check Cloud before running again. No credentials are included and no Cloud generation is needed to install or test this extension.

## Requirements

- Inkscape **1.2 or newer**, with its bundled Python and `inkex` module.
- `AI_WORKSPACE` set to the absolute workspace root in Inkscape's environment.
- Shared client at `$AI_WORKSPACE/Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`.
- `COMFY_CLOUD_API_KEY` set in Inkscape's environment. Do not put credentials in JSON or SVG files.

On the configured Linux Flatpak setup, `Scripts/Inkscape/start_inkscape.sh` supplies both variables automatically: it derives the workspace root from its resolved script location, retrieves the API key from GNOME Keyring using `secret-tool lookup service comfy-cloud key api` (the same entry as GIMP), and passes both values to Flatpak with `--env`. This requires GNOME Keyring, `secret-tool`, Flatpak, and `readlink`. The launcher does not print or save the key. On other installations, provide both variables securely in Inkscape's launch environment.
- The shared client API used here is `ComfyCloudClient(api_key)` plus `run(workflow, destination, uploads={(node_id, input_name): path}) -> list[Path]`. It handles `upload_file`, `submit`, `wait_for_job`, and `download_outputs`; this extension contains no independent network implementation.

Missing workspace/client/key configuration produces an actionable error. Restart Inkscape after changing environment variables.

## Install

Install `inkscape-comfy-cloud.inx`, `inkscape-comfy-cloud.py`, `cloud_workflows.py`, and `workflow_browser.py` together in Inkscape's user extensions directory. The existing workspace symlink installation must therefore include the two adapter modules as well as the original two files. `native_handoff.py` is a separate agent-side P2 helper: keep it in this workspace directory; it is not loaded by the INX extension and requires no additional symlink or Inkscape restart. `svg_benchmark.py` is likewise an agent-side offline P3 analyzer and requires no installation symlink. The exact `extensions` directory can also be found under **Edit → Preferences → System → User extensions**.

- **Linux:** `~/.config/inkscape/extensions/`
- **macOS:** `~/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/`
- **Windows:** `%APPDATA%\inkscape\extensions\`

Keep file names unchanged, restart Inkscape, then choose **Extensions → Generate → Comfy Cloud SVG**. Creating this source directory does not install the extension or modify application files.

## Workflow selector and saved-Cloud Refresh

The selector is enabled by default. In the initial **Comfy Cloud SVG** options window, click **Apply** to open the separate GTK selector. This selector initially loads the four reviewed local editor snapshots without contacting Cloud. Click **Refresh saved Cloud workflows** in that second window to perform read-only saved-record listing/content requests; no generation occurs during Refresh. Saved-Cloud entries display their actual record names, distinguishing the original and browser-verified Recraft variants. Only exact allowlisted Quiver Arrow 2, Quiver Arrow 2.5, Recraft V4.1, and Nano Banana 3 layered-SVG snapshots are accepted, including the observed Cloud-normalized forms and separately saved browser-verified Recraft variant where such fixtures exist. Arrow 2.5 accepts its reviewed local official variant and the Cloud-normalized variant retrieved from saved record `c428f8ff-47ab-4fc1-b640-cc98a08bce4b` (canonical SHA-256 `7b11980abe86ca66c69f2d0d9bc3434b935df40abf6e0e800a9c3f4c9d6c0202`). A read-only live Refresh verification accepted that exact record with zero skipped records. Changed or different documents are rejected rather than fuzzily converted.

Choose a workflow, enter its prompt and optional seed, confirm the output directory, and click **Generate (paid)** to authorize that run. The selector also contains an **Input image** field and a **Browse…** button. Browse opens a file chooser filtered to PNG, JPEG, and WebP; choosing a file populates the field, while Cancel preserves its existing value. The image is optional for the text-only candidates but required for Nano Banana 3 layered SVG; Generate remains disabled until an image path is supplied, including when Browse populates it. The selected path is passed to the parent and then to the exact shared-client upload target, never to an inferred node. The parent independently rejects a missing required image before submission. Cancel submits nothing. Uncheck **Use workflow selector with saved-Cloud Refresh** in Inkscape's initial options to use a direct local API workflow path instead. The INX declares `needs-live-preview="false"` because Live preview would launch the interactive selector before Apply and is incompatible with this explicitly approved, paid workflow.

The adapter is intentionally template-specific, not a general ComfyUI converter. Recraft's disabled color-control branch is omitted. Exact API mappings come from each `.api.options.v1.json` companion; node IDs are never guessed.

## Options

| Option | Behavior |
|---|---|
| Use workflow selector | Opens the separate local/saved-Cloud selector with Refresh and an explicit Generate button. Enabled by default. |
| Direct local API workflow JSON path | Used only when the selector is disabled. Editor/save-format graphs with a top-level `nodes` array are rejected on this direct path. Use API format with top-level node IDs, `class_type`, and `inputs`. |
| Prompt override | Optional. Requires an explicit prompt mapping. |
| Seed override | Optional integer from 0 through `2^53 - 2`; blank preserves the workflow value. Requires an explicit seed mapping. |
| Output directory | Defaults to `$AI_WORKSPACE/Exports/Inkscape`. The shared client never overwrites existing outputs. |
| Input image path | Optional PNG, JPEG, or WebP. Requires an explicit image mapping. Its exact `(node_id, input)` pair is passed to the shared client as an upload target. |

Exactly one downloaded `.svg` is required. Ancillary PNG review outputs, such as Nano Banana 3's model render, may coexist but never substitute for SVG review. The extension verifies that the SVG is a file directly inside the requested directory, reads at most 25 MB, and validates it before returning its bytes to stdout. Any SVG `<image>` element is rejected so embedded raster cannot pass the native-vector gate. Its path is reported through Inkscape's extension message channel. If an Inkscape packaging/build does not display the returned effect document, open that reported SVG with **File → Open**; this creates a separate document and leaves the current one untouched.

## Included Recraft API workflow

`$AI_WORKSPACE/Workflows/Comfy-Cloud/Inkscape/recraft-v4-1-text-to-vector.api.v1.json` is an independently authored **API-format** graph, not the official editor-format download. Node `13` is `RecraftV4TextToVectorNode` with `prompt`, `negative_prompt`, `model: recraftv4_1_vector`, `model.size: 1024x1024`, `n: 1`, and `seed`. Optional `recraft_controls` is omitted. Node `14` is `SaveSVGNode`, linked to node `13`, with an Inkscape filename prefix.

The sample `recraft-v4-1-text-to-vector.api.options.v1.json` in this plugin directory targets that graph and maps node `13` inputs `prompt` and `seed`. Copy it beside the API workflow before running:

```text
recraft-v4-1-text-to-vector.api.v1.json
recraft-v4-1-text-to-vector.api.options.v1.json
```

The `api` component is intentional: it prevents collision with the separate existing `recraft-v4-1-text-to-vector.options.v1.json` manual-Cloud-UI metadata. No real credentials or paid run are included.

## Explicit override contract

Node IDs are **never guessed**. Only supplied overrides need mappings. Two explicit mechanisms are supported; sidecar entries take precedence per kind.

### 1. Node title markers

Set a node's full `_meta.title` in API JSON to one of these exact forms:

```text
ComfyCloud:prompt:text
ComfyCloud:seed:seed
ComfyCloud:image:image
```

The suffix is the exact input name. A marker alone does not infer an input. A sidecar/marker target must exist, its input must exist, and the input must be an unlinked scalar. Ambiguous duplicate marker targets are rejected.

### 2. Companion options file

Place the companion beside the selected workflow:

- `flow.json` → `flow.options.json`
- `flow.api.json` → `flow.options.json`
- `flow.api.v1.json` → `flow.api.options.v1.json`

Schema:

```json
{
  "workflow": "$AI_WORKSPACE/Workflows/Comfy-Cloud/Inkscape/recraft-v4-1-text-to-vector.api.v1.json",
  "prompt": {"node_id": "13", "input": "prompt"},
  "image": {"node_id": "EXACT_IMAGE_NODE_KEY", "input": "image"},
  "seed": {"node_id": "13", "input": "seed"}
}
```

`workflow` is optional, but when present it must resolve to the selected workflow. Each mapping contains exactly `node_id` and `input`; unknown top-level fields, placeholder IDs, linked inputs, missing nodes, and missing inputs are rejected. Omit `image` for text-only Recraft.

## Manual Cloud UI alternative

Official workflow downloads are normally editor/save format and are not accepted as this extension's API input. The local JSON is not automatically imported into your Cloud saved-workflow library. To manage or inspect a workflow manually:

1. Sign in to [Comfy Cloud](https://cloud.comfy.org/).
2. Open the workflow canvas and import/upload the editor-format workflow using the UI's supported import mechanism. Keep the independently authored `.api.v1.json` for this extension; do not rename an editor graph as API format.
3. Inspect paid model nodes and exact input mappings before running.
4. Save local API JSON and companion separately; importing to Cloud does not update local files or install this extension.

## Verified Cloud runs

On 2026-12-25, the user ran the official Recraft template in the Cloud browser UI. Job `797d857d-ff54-48bb-9d84-b69e22618cbd` completed and produced one editable SVG; its associated usage event reported **24.14 credits**. The browser-verified editor document was saved as Cloud record `9d86e8e0-c22c-4899-98f7-e2d4190f4f41` and preserved exactly in `tests/fixtures/recraft-v4-1-text-to-vector.browser-verified.cloud-normalized.v1.json` (canonical SHA-256 `8f538d0bb9c826fe1facfe1f7abe7d8f74212915c184205ea4bda34012d35b6a`). Its converted API graph matches the successful job. The earlier saved record `a5d5fa0e-5504-4cc6-9387-32b68d76b23c` remains a separate reviewed baseline.

The downloaded output `$AI_WORKSPACE/Exports/Inkscape/svg_Recraft_v4.1_t2v_00001_.svg` passed structural, safety, geometry, transparency, complexity, and visual review. Its SHA-256 is `d9ba4d08dbb09e7634036ef0f009acec207f20cecf28b65393aaaaa835c0f69c`. It contains one opaque teal compound path with two closed subpaths, 39 cubic curves and 10 line segments; no raster, text, external resource, script, filter, mask, or clip was found. Embedded Comfy workflow metadata and a Recraft C2PA manifest were retained; C2PA cryptographic verification was not available.

This manual success does **not** establish direct extension success. Three authorized direct Inkscape jobs—`6abd8575-bb42-434f-951a-ec6758cbf437`, `484ec896-f42b-4212-b088-d67ceba58824`, and `ce1dc45d-b67d-4393-af24-b62736b66648`—failed at node 13 with `Unauthorized: Please login first to use this node.` The first stored graph differed from the successful browser job only in seed. In the later jobs, the requested sailboat prompt was applied, but the seed remained the saved snapshot value `597515362207619`; do not describe the suggested seed override as applied. A transient browser session-refresh message did not resolve the direct-API failure.

Read-only investigation identified a concrete submission defect: the shared client sent only `prompt`, while Comfy's [API-key integration](https://docs.comfy.org/development/comfyui-server/api-key-integration) requires partner-node credentials in request-level `extra_data.api_key_comfy_org`. The [Cloud website client](https://github.com/Comfy-Org/ComfyUI_frontend/pull/19269) likewise adds that field for API-key callers. The shared client now sends the credential in both `X-API-Key` and `extra_data`, without inserting it into reusable workflow graphs. Direct job `341c35c5-c931-4688-843f-5c4c386062cc` subsequently completed through Inkscape with the sailboat prompt and seed `20261225`, confirming the correction in Cloud. It produced `$AI_WORKSPACE/Exports/Inkscape/f6549ce05b3c761869173af2d4f867bf897b36f787b2215ae79d908be174cf1f.svg` (11,461 bytes; SHA-256 `9f186864e3cf022ecad0674e4fa925e583587573373b20dfe0f2f84a6a7e517b`). Seven editable paths, transparent corners, safe internal references, and clean rendering were verified. One linear gradient and an unconventional hull silhouette require design review; this integration success is not automatic production-design approval. The newest billing feed event reported **24.14 credits**, but that feed entry has no job ID, so the temporal association is recorded rather than treated as a direct job linkage. Failed-run billing remains formally unknown; execution started, so charges are possible. Never retry automatically; each paid run requires fresh approval. Shared-client failures include the owned prompt ID and safe provider/node details from top-level or nested `execution_error` payloads without raw inputs or tracebacks.

A separate user-authorized direct Quiver Arrow 2 run, job `f41adc39-4440-4383-9965-b7ef3053cbb8`, also completed through Inkscape with the same sailboat prompt and seed `20261225`. Its stored two-node graph confirms `QuiverTextToSVGNodeV2` model `arrow-2` and the exact `model.prompt`/`model.seed` mappings. Output `$AI_WORKSPACE/Exports/Inkscape/29707d749556bbd68c3381ef15eee9aa1680a18eb41da5fb82047bafb8ceb628.svg` is 1,746 bytes with SHA-256 `85fe1f12f769a2f681cce05ee484fc1ef4d6c4f845d29c865b40e8ecd57cead9`. Four closed editable paths use three solid colors on a transparent 512×512 canvas; no raster, text, gradients, external resources, scripts, filters, masks, or clips were found. Rendered visual review confirmed a clean, recognizable sailboat. Source paths have no IDs and there are no Inkscape layers, so P2 must provide an explicit, non-destructive handoff rather than treating the download as an organized native document. The billing event directly names this job and model `arrow-2` with **19.31 credits** at `2026-12-25T13:09:32.961036Z`; this is Cloud's usage estimate, not an invoice-level dollar amount. No repeat run was submitted.

## SVG safety and limitations

The output must be well-formed XML with an SVG root, no larger than 25 MB. The extension rejects scripts, `on*` event handlers, doctypes/entities, XML stylesheets, external `href`/source/resource references, external CSS URLs, stylesheet imports, and `javascript:`/`data:` CSS URIs, with one narrow exception: a WOFF2 `data:font/woff2;base64,...` URI is accepted only inside a style element's `@font-face` `src` declaration. Its Base64 must be valid, its decoded payload must be no larger than 5 MB, begin with the `wOF2` signature, and have a matching internal length field. The same URI outside that exact CSS context remains rejected. Internal `#fragment` and `url(#fragment)` references remain supported. Validation is a focused safety gate, not a complete proof that arbitrary SVG or fonts are benign; review generated artwork before redistribution.

This extension expects actual generated SVG. It does **not** trace a raster, convert a PNG into vector paths, or claim that an embedded raster is editable vector artwork.

## P2 native-document handoff

`native_handoff.py` prepares and verifies an explicitly targeted handoff without calling D-Bus, contacting Cloud, inserting content, or saving a document. Generation and native-document editing remain separate transactions. An agent must identify the intended live document through `inkscape_mcp`; with multiple open windows, the active generated SVG is not an acceptable implicit target.

1. Retrieve the identified target with `inkscape_live(operation="get_document_xml")` and preserve that exact response as a UTF-8 before-snapshot file.
2. Prepare a JSON manifest:

   ```bash
   cd "$AI_WORKSPACE/Scripts/Inkscape/inkscape-comfy-cloud"
   python3 native_handoff.py prepare \
     --source "$AI_WORKSPACE/Exports/Inkscape/generated.svg" \
     --before-xml /absolute/path/to/target-before.svg \
     --label "Quiver Arrow 2 — sailboat" \
     --job-id f41adc39-4440-4383-9965-b7ef3053cbb8
   ```

3. Apply the returned `fragment` once with the undoable `inkscape_live(operation="insert_svg")` operation, only after confirming that the response's active document equals `target_document`. Do not retry after an uncertain result; retrieve the document and check for `group_id` first.
4. Retrieve a new `get_document_xml` snapshot and verify it:

   ```bash
   python3 native_handoff.py verify \
     --source "$AI_WORKSPACE/Exports/Inkscape/generated.svg" \
     --before-xml /absolute/path/to/target-before.svg \
     --after-xml /absolute/path/to/target-after.svg \
     --label "Quiver Arrow 2 — sailboat" \
     --job-id f41adc39-4440-4383-9965-b7ef3053cbb8
   ```

5. Inspect the new group and its computed styles through `inkscape_mcp`, then perform separate rendered visual inspection with `inkscape_live(operation="rasterize")`. Structural verification is not visual approval.

The helper reuses the extension's SVG safety gate and additionally rejects raster/active elements, animation, target-wide style elements, missing vector geometry, duplicate IDs, unresolved internal references, invalid job UUIDs, and target ID collisions. Source `metadata` and `namedview` elements stay out of the target. Every copied element receives a stable ID; internal `href`, `url(#...)`, and ARIA ID-list references are remapped. The labeled group records the source filename, exact SHA-256, and optional job UUID. Its deterministic ID is `comfy-cloud-<first 16 digest characters>`; an existing matching group blocks duplicate insertion.

Verification requires exactly one planned group in the same named document, checks its label/provenance/IDs/element count, and compares normalized before/after content outside that group. Only `namedview` view-state changes are ignored. Any other change to existing artwork fails verification. The helper does not scale, align, convert text to paths, or otherwise redesign the imported content; use separate authorized native operations when needed.

**Persistence warning:** the helper itself never saves. The installed `inkscape_mcp` auto-saves live mutations, including `insert_svg` and `edit_xml`. Do not rely on multiple open documents or an empty live-document path to prevent persistence. During the controlled 2026-12-25 test with three windows, MCP updated the pre-existing `$AI_WORKSPACE/Projects/Inkscape/drawing.svg` even though live inspection reported an empty document path. Confirm the target and authorize its persistence behavior before insertion. Neither an insertion response nor a rasterized image alone proves where or whether the document was saved; inspect the actual file separately.

**Live acceptance (2026-12-25):** one insertion into `drawing.svg` added `comfy-cloud-85fe1f12f769a2f6` with four editable paths and full source/job provenance. The existing `Layer 1` and red `rect1` remained unchanged. The first inspection exposed that source elements without IDs were not receiving generated IDs; the helper was corrected and the four existing paths received their planned IDs through targeted undoable edits without a second insertion. Before/after verification then passed, duplicate preparation failed closed, and a 794×1123 rendered inspection showed the complete, unclipped sailboat overlapping—but not altering—the red rectangle. The auto-saved project exactly matched the verified after-snapshot: 2,540 bytes, SHA-256 `f61dc3692634ad325cd2e8804133119fd40d9a7eddacd0990cbca7b221fde2ac`. The generated Quiver source remained unchanged. This confirms the technical handoff, not final placement or production-design approval.

## Nano Banana 3 layered-SVG candidate

`$AI_WORKSPACE/Workflows/Comfy-Cloud/Inkscape/nano-banana3-svg-layering.workflow.v1.json` is the exact official revision-0 editor graph, with byte SHA-256 `9bb0232dca82e88a7ac70d99537d70281506b93c41526ed88e05e3c4a55ee72a` and canonical adapter SHA-256 `4496036d532f2b9242241a0d7c4d78db651ca1c031decc3e4c856d844fc15dcf`. Its independent API graph has SHA-256 `d4be2bbd50e2c727eaca4c02f27750cacabe44c27b2211caddbdb18b60b527c4`. The local editor and independent API artifacts were not directly executed. A separately authorized run through the user-saved Cloud record subsequently produced an initial SVG/PNG pair; its job ID and actual charge are not recorded. The adapter converts the four executable nodes, omits MarkdownNote, maps the authorized image to node `1` input `image`, and links it to node `2` as `images.image_1`. The second `SaveImage` output is a review derivative, not proof of SVG fidelity. The preserved SVG is `771e2581c4995722b517d65618ff2c68a836481c16620c7619c2f88769275e7f.svg` (26,751 bytes; SHA-256 `a41a835f772ebebc9b4af7d96f23c23b4f765e3c55b105504f1bef98880723da`). Structural inspection found 18 paths, seven groups, three text elements, no raster images, and one embedded PT Serif WOFF2 font. Its initial CSS rejection led to the narrow validated-font exception documented below. Independent 1000×920 Inkscape rendering and side-by-side Cloud-PNG review are now complete: the transparent background and center mask cutouts work, and overall composition closely matches, but glyph contours/spacing and edges are not pixel-identical. Six descriptive component groups are individually selectable. Controlled live `FAKE`-to-`TEST` edits verified both top/bottom `textPath` labels and center `FAKE` text inside `banner-cutout-mask`; each rendered correctly and was explicitly restored. The final live render is pixel-identical to baseline, with 45 unique IDs, both masks, and no raster image. The reviewed working copy is `$AI_WORKSPACE/Projects/Inkscape/nano-banana3-native-editing-review.v1.svg`; its restored render and five-state contact sheet are under `Exports/Inkscape/`. Three open documents initially caused every edit to return `saved:false`; a later single-window follow-up verified `saved:true`, independent on-disk edit/restoration, and restored text/rendering after native reload. Multi-document persistence remains unestablished. Center editing still requires deliberate mask/XML work, no Inkscape layers exist, and curved/mask text bounds report zero-sized dimensions despite correct rendering. Full measurements and render hashes are in `Documentation/Benchmarks/records/nano-banana3-initial-output-review.v1.json`. No production acceptance is claimed.

The catalog states that this model ignores the seed. The initial output substantiates the presence of real vector geometry, descriptive groups, and editable text structures, but does not establish universal output quality or a general model ranking. Photographic content may remain embedded and is rejected by this extension. The user-saved Cloud record `154b724a-0983-4ce0-9908-552c453a5814` initially failed the exact fingerprint gate because Cloud added editor metadata. Its reviewed normalized fixture is now allowlisted separately with canonical SHA-256 `921cf68352fa89dcb2785caaedd255ecc859b1178db5c5c0f1e705b4f26a1c6c`; actual read-only Refresh accepted it with zero skipped records and no submission. Local dry-run validation passed without creating a job; read-only estimation for 1K/MEDIUM returned approximately **38–95 credits**, not a fixed quote. Fresh approval of the exact input, prompt, workflow, and current charge is required before any run.

## P3 offline benchmark records

`svg_benchmark.py` builds deterministic preliminary run records from preserved SVGs and exact API workflow artifacts. It never contacts Cloud, mutates a document, submits a job, or overwrites an existing record. Structural measurements include geometry, paths/path commands, groups/layers, text, literal colors, gradients, and embedded-raster references; they do not replace rendered visual review, exact node analysis, security review, or human scoring.

```bash
cd "$AI_WORKSPACE/Scripts/Inkscape/inkscape-comfy-cloud"
python3 svg_benchmark.py \
  --source /absolute/path/to/preserved-output.svg \
  --workflow /absolute/path/to/exact.api.v1.json \
  --job-id 00000000-0000-0000-0000-000000000000 \
  --brief-id svg-icon-sailboat-001 \
  --output /absolute/path/to/new-record.v1.json
```

Use a real completed job UUID and exact submitted workflow for an actual record. The placeholder above is illustrative only. The protocol, ten-brief suite, and existing baseline index are under `$AI_WORKSPACE/Documentation/Benchmarks/`. Arrow 2.5 completed one authorized sailboat run, job `b51950a4-ae94-43ac-8d90-4953c47825b5`; its normalized record preserves output SHA-256 `aa3a1df7f92034ae8d430f4834866f836b3f3e9a42566d78192b5d36cb0d7848` and directly linked usage of 32.82 credits. Every future paid run requires fresh approval.

## Release readiness

The no-generation review is recorded in `$AI_WORKSPACE/Documentation/Workflows/inkscape-plugin-release-readiness.v1.json`. Offline release-candidate checks passed: all 14 manifest workflows and referenced sidecars validated, four installed extension symlinks resolve to their workspace sources, Python compilation and `git diff --check` passed, and 192 workspace tests passed (61 Inkscape, 25 shared-client, 76 GIMP, 13 Blender, and 17 Scribus).

The reviewed plugin core is **complete for its MVP scope**: the single-document persistence check passed with exactly one Inkscape window and the intended Nano working copy active. Top `textPath20` changed from `FAKE` to `TEST` with `saved:true`; independent disk inspection confirmed the edit and unchanged other labels, and rasterization verified the visible change. Explicit restoration also returned `saved:true`, with all three labels restored on disk. Native `document-revert` reloaded the saved document, and its identity, restored text, and pixel-identical render were verified. The final working copy has SHA-256 `ca80544f846dc2f73bfbdeaee08988a5a7999d90acf3077ae96ca67fc0675d96`; its baseline/restored/reloaded render has SHA-256 `4dc587bd826678f8e559d60c9ca321d02359312411e8276628201582cf8beafc`. Production readiness is still not claimed: P2 target-wide-style compatibility and P3 controlled comparison remain separate. No Cloud generation was submitted.

## Development and maintenance

Before reviewing or changing the extension, load `professional-code` and `inkscape-design`, then read this README and the [Comfy execution integration architecture](../../../Documentation/Architecture/comfy-cloud-integration.md). Inkscape currently supports Cloud execution only; the shared facade's local-backend support does not add a local Inkscape mode. Keep generation separate from native-document editing, and preserve explicit paid-run approval and provenance requirements.

The extension directory contains its complete implementation and test suite:

- `inkscape-comfy-cloud.inx` declares the Inkex effect; `inkscape-comfy-cloud.py` implements its options, validation, and Cloud execution.
- `cloud_workflows.py` adapts reviewed workflows and validates exact companion mappings; `workflow_browser.py` implements workflow selection and saved-Cloud Refresh.
- `native_handoff.py` prepares and verifies explicit native-document handoffs; `svg_benchmark.py` produces offline benchmark records. Neither helper is loaded by the INX effect.
- `recraft-v4-1-text-to-vector.api.options.v1.json` defines the Recraft submission overrides; `tests/` contains offline tests and reviewed fixtures.

Keep reusable Inkscape graphs under `$AI_WORKSPACE/Workflows/Comfy-Cloud/Inkscape/`, with editor/save snapshots separate from API-submission graphs. Use `$AI_WORKSPACE/Workflows/Comfy-Cloud/manifest.v1.json` for catalog state rather than treating a saved editor document as an executable API graph. The shared client remains in `$AI_WORKSPACE/Scripts/Common/comfy-cloud-client/` as a deliberate workspace dependency.

The [Inkscape development and evidence record](../../../Documentation/Workflows/inkscape-development-plan.md) retains implementation history, acceptance evidence, and remaining work; do not duplicate its run chronology here. The parent-level `start_inkscape.sh` and `Start-InkscapeMCP.ps1` scripts are application/MCP launchers, not extension package files.

## Tests and syntax check

No test contacts Comfy Cloud. The client is mocked and the Recraft graph/mappings are checked locally.

```bash
cd "$AI_WORKSPACE/Scripts/Inkscape/inkscape-comfy-cloud"
python3 -m unittest discover -s tests -v
python3 -m py_compile inkscape-comfy-cloud.py cloud_workflows.py workflow_browser.py native_handoff.py svg_benchmark.py tests/test_extension.py tests/test_cloud_workflows.py tests/test_native_handoff.py tests/test_svg_benchmark.py
```

On Windows, use `py` instead of `python3` if that is your configured launcher. All 61 tests pass: 43 extension/adapter/selector/font-validation tests, 13 native-handoff tests, and 5 SVG-benchmark tests. Coverage includes configuration, INX-matching default options, strict mappings and naming, exact upload targets, path handling, no-input SVG output, SVG security, downloaded-output validation, exact editor-to-API adapters and reviewed Cloud-normalized fixtures (including the browser-verified Recraft variant), rejection of semantic edits, mocked Refresh behavior, deterministic handoff IDs/provenance, reference remapping, collision/unsafe-content rejection, CLI prepare/verify, document identity, and preservation of unrelated artwork. The separate shared-client suite has 25 passing tests. Separate Flatpak Inkex harnesses verified that empty stdin is not parsed, omitted options activate the selector and configured paths, and exact SVG bytes are returned. No test clicks Generate, submits a job, calls the live Inkscape bridge, or modifies a native document.
