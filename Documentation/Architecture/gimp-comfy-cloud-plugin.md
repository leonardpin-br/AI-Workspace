# GIMP Comfy Cloud Plugin Architecture

## 1. Document Purpose

This document describes the implemented architecture, important design decisions,
security boundaries, and validation status of the GIMP Comfy Cloud plugin.

It supplements the installation and usage instructions in the plugin's `README.md`.
It does not define general workspace engineering policy or replace GIMP's official
plugin documentation.

## 2. Status and Scope

The implementation provides configurable text-to-image, image-to-image, and
selection-mask inpainting with a choice of saved Cloud, optional workspace-local, and bundled workflows:

1. The user selects a workflow, enters prompts, and adjusts generation controls in GIMP.
2. The plugin validates the selection and prepares its ComfyUI API-format workflow.
3. For image-input workflows, explicit consent unlocks Generate. Image-to-image uploads
   a temporary PNG copy of the selected active layer. Inpainting additionally exports
   and uploads a separate PNG mask derived from the current selection; its consent text
   explicitly names both assets.
4. The plugin polls the resulting Cloud job.
5. The generated PNG is downloaded and validated.
6. The downloaded PNG enters bounded dialog-local session history and is inserted into
   the original GIMP image as a new layer. If no image was active, it opens as a new image.
7. While the dialog remains open, the user can preview a retained result and explicitly
   insert it again locally without another Cloud request.

The dialog reports elapsed time and job stages, and can request cancellation of the
specific submitted Cloud job. The plugin does not currently provide persistent history,
persistent settings, local ComfyUI support, or general-purpose editor-workflow conversion.
No bundled inpainting graph is included; a compatible workspace-local or separately saved
Cloud workflow is required.

The implementation is independent of AI agent platforms and MCP clients. Its runtime
dependencies are GIMP 3 with Python and GTK support, a Comfy Cloud account, and the
Python standard library.

"Workspace-local" above means workflow JSON files stored in the workspace; it does not
mean execution on a local ComfyUI server. The current `comfy_cloud.py` is the implemented
GIMP public compatibility adapter over the canonical shared client in
`Scripts/Common/comfy-cloud-client/`. The [GIMP client migration record](../Development/gimp-client-migration.md)
documents its completed Refresh and Cloud text-to-image acceptance. The
[local integration plan](../Development/local-comfyui-integration.md) separately proposes
local-server execution; no GIMP local ComfyUI runtime adapter is implemented or claimed.

## 3. Source Layout

The authoritative source directory is:

`Scripts/GIMP/gimp-comfy-cloud/`

| File | Responsibility |
| --- | --- |
| `gimp-comfy-cloud.py` | GIMP procedure registration, GTK dialog, thread coordination, and image import |
| `comfy_cloud.py` | Public compatibility adapter: workflow preparation, upload ordering, progress/provenance mapping, output selection, and GIMP PNG policy; delegates Cloud transport/jobs to shared code |
| `comfy_cloud_shared.py` | Package-local byte-for-byte copy of the canonical shared Cloud client; development source falls back to `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py` when absent |
| `tests/test_package_comfy_cloud.py` | Archive manifest/path/source identity, exclusive output, canonical shared-runtime identity, and isolated-import tests |
| `workflows.py` | Bundled/workspace catalog loading, legacy editor-to-API conversion, modern/legacy dispatch, remote validation, source/version metadata, workflow definitions, and generation defaults |
| `modern_workflows.py` | Exact-snapshot recognition and template-specific conversion/preparation for the three vendored FLUX editor workflows |
| `history.py` | Immutable job/workflow/source/output metadata and bounded newest-first in-memory PNG retention |
| `native_results.py` | Canonical layer provenance, job-linked labels, PNG dimension/alpha inspection, and exclusive PNG/sidecar export |
| `workflows.json` | Ordered display catalog mapping names and defaults to local JSON graphs |
| `workflow.json` | Self-contained copy of the user-provided API-format workflow |
| `workflow-fast.json` | Lower-step, smaller-default derivative of the supplied workflow |
| `tests/test_comfy_cloud.py` | Offline workflow-preparation and HTTP-client tests |
| `tests/test_workflows.py` | Offline bundled catalog, Cloud selection, and graph-validation tests |
| `tests/test_workspace_workflows.py` | Offline workspace manifests, path safety, provenance, API/editor loading, missing configuration, and compatibility tests |
| `tests/test_modern_workflows.py` | Real-file modern conversion/preparation, local catalog, Cloud Refresh dispatch, input mapping, and rejection tests |
| `tests/fixtures/cloud-normalized/` | Exact saved-Cloud responses used to regression-test normalized node/link ordering and UI metadata |
| `tests/test_history.py` | Offline history retention, eviction, provenance metadata, and cleanup tests |
| `tests/test_native_results.py` | Offline canonical-provenance, PNG inspection, exclusive export, and collision-refusal tests |
| `README.md` | Installation, configuration, privacy, usage, and testing instructions |

`Scripts/GIMP/package_comfy_cloud.py` builds the installable archive from an explicit
source-to-destination manifest. It maps the canonical
`Scripts/Common/comfy-cloud-client/comfy_cloud_client.py` to package-local
`comfy_cloud_shared.py` byte-for-byte, alongside the GIMP adapter and other runtime files. It
uses only the Python standard library, requires `AI_WORKSPACE`, refuses to overwrite an existing
ZIP, records the main plugin's executable mode, and excludes tests, caches, credentials, account
data, generated images, and session history. The migration archive target is
`Exports/GIMP/gimp-comfy-cloud-shared-client.v1.zip`, containing one `gimp-comfy-cloud` folder
with eleven runtime/documentation files. `PACKAGE_FILES` includes `modern_workflows.py`,
`native_results.py`, and `comfy_cloud_shared.py`. Earlier ZIPs were not rebuilt or overwritten.
The completed migration package is
`Exports/GIMP/gimp-comfy-cloud-shared-client.v1.zip` (61,627 bytes; SHA-256
`d5d988ee07e97188f91cf2d8b3d7fc776505f311997d2f6526cada7de43edc8c`). Independent verification
confirmed its exact 11-file manifest, safe relative paths, ZIP integrity, byte identity for every
source, canonical shared-runtime identity, stored 0755 main plugin mode, and isolated extracted
adapter import using only the packaged shared runtime with `AI_WORKSPACE` removed. The
completed P1 package is `Exports/GIMP/gimp-comfy-cloud-p1-complete.v1.zip` (46,506 bytes;
SHA-256 `dd2d0d0808b8cbb28b576e4e6469a25a78834dc1fc5ce3e4ceeb1132db6ccdca`). Its
exact nine-file manifest, ZIP integrity, safe paths, source byte identity, included P1
completion evidence, and stored 0755 main plugin mode pass verification. The completed P2
package is `Exports/GIMP/gimp-comfy-cloud-p2-complete.v1.zip` (52,496 bytes; SHA-256
`fb5ce99d73996e01b54ca7895702a8aa1ba26ef48dc5898a20f573c8cedf67e8`). Its exact ten-file
manifest, native-result module, integrity, safe paths, source byte identity, and stored 0755
main plugin mode pass verification. Earlier archives were preserved rather than overwritten.

A copy under GIMP's plug-ins directory is an installation artifact, not the
authoritative workspace source. Changes should be made in the source directory and
then deliberately installed. The installed copy and source must not be assumed to
be synchronized without verification.

The reference workflow was copied from `Assets/Reference/Krita_Test.json`. The original
reference asset and its packaged copy remain unchanged. The fast workflow changes only
its default dimensions, steps, and CFG; both graphs use the same checkpoint.

## 4. Component Responsibilities

### 4.1 GIMP procedure

`ComfyCloudPlugin` registers the interactive `ai-workspace-comfy-cloud` image
procedure and its menu entry. The procedure creates the Cloud client and dialog.
Non-interactive invocation is rejected because the current workflow requires user
input and interactive document handling.

### 4.2 GTK dialog

`ComfyCloudDialog` owns the grouped Cloud/bundled workflow selector, on-demand Refresh,
positive and negative prompts, image dimensions, fixed-or-random seed controls, sampler
settings, image-input consent and denoise controls, status and elapsed-time displays,
Generate and Cancel job buttons, and generation
state for one invocation. Refresh uses a separate daemon worker and main-thread completion
callbacks. It disables Generate and the selector until completion, never calls generation,
and never overlaps an active generation. Its result replaces only the Cloud group;
selection is tracked by stable definition identifier, prompts are preserved, and current
controls are retained when the selected workflow survives. Errors retain the existing
catalog and bundled fallbacks. Closing is also blocked while a refresh is active.

Workflow descriptions explain the available choices. Selecting a workflow applies its
generation defaults without clearing prompts. Both prompts use dark, muted green/red
backgrounds, light text, and explicit selection colors. Sampler settings use an
expandable section, and the complete form is scrollable to remain usable in a smaller
window. The dialog prevents duplicate submissions and setting changes by disabling all
generation controls while a request is active. Settings are retained only for the
current dialog. Selecting an image-input definition exposes the denoise control and an
explicit active-layer upload-consent checkbox, disables dimensions, and blocks Generate
until consent is checked. Inpainting definitions share the image-input controls but use
a privacy warning and consent label that explicitly name both the active layer and
selection mask. Changing workflows clears consent. Text-only definitions retain the
previous privacy message and dimension controls.

A main-thread GLib timer updates elapsed time once per second using a monotonic clock;
the final value remains visible after the attempt ends. Status messages distinguish
submission, queueing, running, download, and cancellation confirmation. Cancel job sets
a thread-safe event and becomes insensitive after one click. The network worker observes
the event and sends one cancellation request for the submitted job. Polling then
continues until Cloud confirms a terminal state. Closing remains blocked throughout the
local attempt, including cancellation confirmation.

Generate is intentionally an ordinary GTK button connected to the `clicked` signal.
It must not be implemented as a dialog-response button. A response would end
`GimpUi.Dialog.run()`, close the dialog, and terminate the plugin procedure while
the background generation was still in progress. This defect occurred during initial
testing and was corrected.

Close is the dialog-closing action. Closing is blocked while generation is active
so that the plugin process remains alive and the result does not arrive without its
intended dialog and document context.

The Session history expander contains a newest-first selector, in-memory preview, and an
explicit Insert selected result button. History controls are disabled during generation
and Refresh. Selecting an entry does not alter prompts, sampler controls, or the document.
Closing the dialog invokes a destroy handler that releases all retained entries.

### 4.3 Cloud client and shared-runtime boundary

`ComfyCloudClient` remains independent of GIMP and GTK and retains its public adapter API. It
constructs the canonical shared `ComfyCloudClient` and delegates saved-library transport,
in-memory upload, single-attempt submission, polling, cancellation, and bounded output-byte
retrieval. Its `_opener` compatibility property aliases the actual shared transport. GIMP code
still owns saved-document conversion, source-then-mask ordering, 50 MiB PNG signature/size
checks, progress strings, first-output selection, exact hashes, and `GenerationResult`.
Package-local `comfy_cloud_shared.py` is the normal installed runtime; only source-tree
development falls back to the canonical file relative to the adapter's resolved `__file__`.

The adapter reads the UUID-keyed saved Cloud library and retrieves and validates compatible
saved graphs through shared calls. Library listing reads at most five 100-record pages and
reports truncation. Individual content or conversion failures skip only that workflow; listing
transport failure aborts that refresh. None of these library operations submits a job. The
converter import is local to the loading method to avoid a module-import cycle.

Cancellation uses the
job-specific Comfy API v2 operation with bearer authentication; a successful request
is not treated as confirmation of a stopped job. For inpainting, missing mask data is rejected before source upload. A failed source or
mask upload prevents submission; an already uploaded source remains remote if the
subsequent mask upload fails. The client has no document-modification responsibility.

### 4.4 Workflow catalog

The dialog independently loads bundled definitions and the optional workspace catalog.
It reads `$AI_WORKSPACE/Workflows/Comfy-Cloud/GIMP/workflows.json` and
`.../Shared/workflows.json` once at dialog construction, using GIMP's own environment.
Missing environment configuration, directories, or manifests produce no workspace
entries. An invalid existing manifest reports an error without replacing or disabling
bundled definitions. Cloud Refresh neither reloads local files nor uploads them.

Workspace manifests require exactly `schema_version` integer `1` and a `workflows` list.
Entries have a lowercase identifier, name, description, same-directory JSON filename,
human-managed `version`, and optional supported default overrides. Absolute, parent,
nested, and resolved-outside file references are rejected. GIMP and Shared IDs receive
separate runtime namespaces and duplicates are rejected. Empty manifest lists are valid.
No directory scan, remote conversion, automatic upload, model installation, or Common
client integration occurs. Manual ComfyUI export/save and Cloud UI import/save remain
user-controlled operations documented in README.

API documents derive defaults from node inputs; supported legacy editor documents use
the same narrow converter as Cloud. All are checked through `prepare_catalog_workflow`
before selection. Exact recognized modern editor snapshots are instead converted by
`modern_workflows.py`, with manifest defaults applied afterward. Modern source/mask
requirements are detected through `ReferenceMultiLatent` and
`InpaintModelConditioning`, in addition to the legacy VAE encoder paths. This does not
broaden API support to arbitrary custom-node graphs or claim preflight model availability.
Legacy model identifiers remain graph data; the modern adapter is intentionally
model/template-specific. `WorkflowDefinition.source_label` and `version` expose GIMP/Shared,
bundled version `1`, or Cloud `Latest saved content` provenance in the UI. Cloud's current
latest-content API is not represented as an immutable revision.


`workflows.json` is the ordered catalog of bundled graphs. Each entry defines a unique
identifier, display name, description, local JSON filename, and generation defaults.
`load_workflow_catalog` loads and validates every entry when the dialog opens. It
rejects empty catalogs, duplicate identifiers or names, unknown default fields, invalid
settings, missing or malformed JSON, unsupported graph structures, and file references
outside the plugin directory.

`WorkflowDefinition` combines the immutable metadata and defaults with the loaded graph.
The dialog retains all three source catalogs for one invocation and passes the selected definition's
graph to workflow preparation. No Cloud workflow-creation API is involved.

Cloud saved records are loaded from `/api/workflows`, then their latest content is read
from `/api/workflows/{UUID}/content`, matching the official Comfy CLI implementation.
`workflow_from_cloud_document` validates API-format graphs directly. For editor documents,
`convert_editor_workflow` supports one CheckpointLoaderSimple, KSampler, VAEDecode, and
SaveImage or SaveImageWebsocket plus two CLIPTextEncode nodes. The latent path is either
one EmptyLatentImage for text-to-image, one LoadImage plus one VAEEncode for
image-to-image, or one LoadImage plus one LoadImageMask plus one VAEEncodeForInpaint
for inpainting. The inpainting mask uses LoadImageMask's red channel, and the encoder's
pixels, vae, and mask inputs connect respectively to LoadImage, CheckpointLoaderSimple,
and LoadImageMask. Editor-only upload widgets are omitted for both input node types.
It validates fixed widget layouts, unique node/link IDs, input connections,
checkpoint/decoder/output topology, active executable nodes, and the existing preparation
contract. Current editor documents may represent widget settings as additional unlinked
input descriptors; these are checked against the fixed widget layout and omitted from API
inputs. Zero-widget nodes may omit `widgets_values`. Disconnected MarkdownNote annotations
are ignored. Unknown or bypassed executable nodes and additional links are rejected. This
is intentionally not a general ComfyUI/custom-node converter.

For both Cloud Refresh and workspace loading, the modern converter is attempted before
the legacy converter for editor documents. `convert_modern_editor_workflow` accepts the
three exact vendored official snapshots and their three observed Cloud-normalized
representations. Each representation has a separate canonical SHA-256 fingerprint and is
checked against its document ID. Cloud normalization reorders nodes/links and changes UI
metadata without changing the adapted graphs or defaults. Semantic edits and different
resaves invalidate the allowlisted fingerprints; such a document then either fits the
independent legacy converter or is rejected. There is no fuzzy matching or arbitrary
subgraph conversion.

The three template-specific conversions are:

- FLUX 3 Klein text-to-image flattens its official subgraph and routes the user's prompt
  directly to `CLIPTextEncode`, bypassing `TextGenerateV2` and its observed AIMDO failure.
- FLUX 3 Klein image editing likewise bypasses `TextGenerateV2`, omits demo layout and
  bounding-box paths, and supplies one authorized `LoadImage` source through
  `ReferenceMultiLatent` at `images.image0`. The adapter sets
  `resolution="keep resolution"` and omits `resolution.megapixels`, rather than applying
  the official demo's one-megapixel resize target.
- FLUX.1 Fill flattens the official subgraph and wires independent `LoadImage` and
  red-channel `LoadImageMask` uploads to `InpaintModelConditioning`.
  `DifferentialDiffusion`, `FluxGuidance`, and the official `ConditioningZeroOut`
  negative path remain. A nonempty custom negative prompt is rejected because this
  graph does not expose a user-editable negative text input.

`workflow_from_cloud_document` retains the Cloud source label and latest-content version;
the local catalog supplies its own name, description, defaults, and human-managed version.
The three snapshots are explicitly listed in `Workflows/Comfy-Cloud/GIMP/workflows.json` in
text-to-image, inpainting, image-to-image order. Neither local loading nor Refresh uploads
those files to Cloud or submits them.

Cloud workflow names become in-memory remote identifiers; bundled IDs remain namespaced
by their existing `sdxl-...` names. Remote dimensions and sampler defaults come from graph
inputs/widgets. Random seed remains enabled regardless of the saved seed. Only generation
applies new prompt text, so opening the library does not overwrite prompts.

### 4.5 Legacy and modern workflow preparation

The GTK Generate path calls `prepare_catalog_workflow`. Its lazy modern import keeps the
module dependency local to catalog/preparation use. `is_modern_workflow` recognizes exact
adapted node-type/link signatures; recognized graphs go to `prepare_modern_workflow`, and
every other graph goes to the unchanged legacy `prepare_workflow`. Legacy validation
errors therefore retain their existing meaning instead of being replaced by a modern
adapter error.

Modern preparation validates the complete adapted signature and required links before
applying prompt, seed, sampler, dimensions, or authorized upload names. FLUX 3 text and
image editing set the direct text-encoder prompt. Text-to-image dimensions control the
empty latent; image editing ignores those controls and preserves the uploaded source's
resolution. FLUX Fill requires separate source and
mask filenames and rejects a nonempty custom negative prompt. Prepared graphs are new
structures rather than mutations of the selected catalog definition.

`GenerationSettings` is an immutable data object containing the prompts, dimensions,
optional fixed seed, steps, CFG, sampler name, scheduler, denoise, and optional uploaded
input-image name and optional uploaded input-mask name. A `None` seed requests
cryptographically secure random selection; a fixed seed is used verbatim.

`prepare_workflow` validates all settings before network activity and deep-copies the
bundled workflow before every generation. It:

- Requires a positive prompt and bounds both prompt lengths.
- Validates dimensions as multiples of 8 from 64 through 4096 pixels.
- Validates the seed, steps, CFG, and named sampler settings.
- Requires exactly one `KSampler` node.
- Resolves the positive, negative, and latent-image nodes through the sampler's links.
  EmptyLatentImage receives dimensions; VAEEncode must instead link to LoadImage and the
  checkpoint VAE, and LoadImage receives the uploaded Cloud filename.
  VAEEncodeForInpaint additionally requires a LoadImageMask mask link using the red
  channel, puts the uploaded mask filename in that node, and preserves grow_mask_by.
- Applies prompts, seed, steps, CFG, sampler name, scheduler, and denoise without modifying
  the source workflow.
- Converts `SaveImageWebsocket` output nodes to `SaveImage` and sets a filename prefix.

The GTK dialog constrains ordinary input to the same ranges, while the independent
workflow-layer validation remains authoritative. Sampler and scheduler names are
editable; their server-side availability can only be established by Comfy Cloud.

The output conversion allows the result to be retrieved through the Cloud job and
file APIs without a WebSocket connection.

### 4.6 Session history

`SessionHistory` is independent of GIMP, GTK, and the Cloud client. It stores immutable
`HistoryEntry` objects containing only compressed PNG bytes, workflow display name,
positive-prompt label, creation time, and optional result offset. It has no credential,
API-key, account, client, filesystem, or network fields or operations.

History is newest-first and bounded to 8 entries and 64 MiB of compressed PNG bytes.
Adding an entry evicts oldest entries until both limits hold; an individually oversized
or non-PNG value is rejected without changing existing history. The dialog records a
successfully downloaded result before its first import, allowing an explicit insertion
retry after import failure. Reinsertion uses the entry's original offset and a temporary
PNG that is deleted afterward. It does not invoke the Cloud client or restore generation
controls. The destroy handler clears entries and resets the byte count.

## 5. Execution and Threading Model

Only GIMP's main thread may perform GTK operations or modify GIMP images.

```text
Main thread                         Worker thread
-----------                         -------------
Open dialog and validate workflow catalog
Select workflow and apply its defaults
Click Generate
Export temporary active-layer PNG only for an image-input workflow
For inpainting, also export the selection as a matching temporary mask PNG
Prepare selected workflow
Disable controls and start monotonic elapsed-time timer
Start worker ---------------------> Optional source POST /api/upload/image
                                    Optional mask POST /api/upload/image
                                    Submit POST /api/prompt
                                    Poll GET /api/jobs/{job_id}
Display status <------------------- GLib.idle_add status callback
Update elapsed time                 (Optional cancellation event)
                                    POST /api/v2/jobs/{job_id}/cancel
                                    Continue polling for terminal state
                                    Download GET /api/view
Schedule completion <-------------- GLib.idle_add completion callback
Retain PNG in bounded in-memory history
Import PNG
Insert layer or open image
Stop elapsed timer and enable controls
```

The worker catches failures and schedules a main-thread failure callback. Successful
completion schedules a main-thread import callback. The completion callbacks return
`False` so GLib does not repeat them.

An explicit Refresh similarly runs `load_saved_workflows` in a daemon worker. Its success
or failure callback runs through `GLib.idle_add` and returns `False`. Refresh and generation
are mutually exclusive in one dialog; no polling or automatic retry is used for the library.

The network worker is a daemon thread because it must not outlive the plugin process.
The busy-dialog protection is therefore part of the execution model, not merely a
visual preference. Cancellation does not close the dialog or terminate the worker;
Cloud must confirm a terminal state first. Persistent-background execution would
require an explicit lifecycle redesign rather than simply allowing the dialog to close.

## 6. Comfy Cloud Interface

The fixed Cloud origin is `https://cloud.comfy.org`.

| Operation | Interface |
| --- | --- |
| List saved workflow records | `GET /api/workflows?limit=100&offset=...&sort=update_time&order=desc` |
| Retrieve latest saved workflow content | `GET /api/workflows/{workflow_uuid}/content` |
| Upload active-layer or selection-mask PNG | `POST /api/upload/image` (multipart, unique filename, type=input) |
| Submit workflow | `POST /api/prompt` |
| Retrieve job state and outputs | `GET /api/jobs/{job_id}` |
| Request cancellation of the submitted job | `POST /api/v2/jobs/{job_id}/cancel` |
| Download generated PNG | `GET /api/view?filename=...&type=output` |

The existing v1 operations, including saved-workflow listing/content, use `X-API-Key`;
job-specific v2 cancellation uses
`Authorization: Bearer <api-key>` against the same fixed Cloud origin. Both credential
headers are stripped on redirects. The older `POST /api/interrupt` operation is not
used because it interrupts all running jobs for the authenticated user.

Accepted job states are `pending`, `in_progress`, `completed`, `failed`, `cancelled`,
and `canceled`; the spelling difference accommodates v1 and v2 records. Unknown states
are treated as errors rather than ignored. Cancellation success means that the request
was accepted and returns a current job object; only a terminal canceled/cancelled poll
result confirms cancellation.

The implementation deliberately uses HTTPS polling instead of the WebSocket output
mechanism used by the Krita reference. This avoids a WebSocket dependency and avoids
placing the API token in a WebSocket URL query parameter.

## 7. Privacy and Security Boundaries

### 7.1 Data sent externally

Text-to-image sends the positive prompt, negative prompt, generation settings, and workflow
to Comfy Cloud without uploading document pixels. Image-to-image additionally sends a PNG
copy of exactly one selected regular layer, but only after its privacy warning is visible
and the user checks the consent control. Inpainting additionally uploads a separate
selection-mask PNG, and its consent control explicitly names both assets. The XCF and
other layers are not uploaded. The active layer is copied into a temporary image,
flattened there, exported to a temporary PNG, and read into memory. For the mask, the
source image's Selection drawable is copied into a temporary grayscale image, flattened
against black, cropped using the active layer's offset, flattened again, and exported.
The selection must be non-empty and overlap the layer; white and gray values represent
full and partial replacement. Temporary objects are removed without intentionally
flattening, cropping, saving, or changing the selection of the source document.

Cloud's upload limits are 50 MiB, 16,384 pixels per edge, and 67,108,864 pixels. Uploaded
assets remain remote Cloud content; closing the dialog does not request their deletion.
If the mask upload fails after a successful source upload, no generation is submitted,
but the source remains uploaded remotely.

### 7.2 Credential handling

The API key is read from `COMFY_CLOUD_API_KEY`. It is sent only in the documented
Cloud authentication headers and is not written to the workflow, source code,
workspace configuration, or plugin settings.

The key must be configured in the environment from which GIMP is launched. In the
workspace's Linux integration, the desktop launcher runs
`Scripts/GIMP/start_gimp_comfy.sh`, which retrieves the encrypted secret from GNOME
Keyring using `secret-tool` and exports it to the Flatpak GIMP process. The plugin
remains independent of that launcher and secret-storage implementation. An agent,
terminal, desktop launcher, Flatpak, and GIMP process do not necessarily share an
environment.

A dedicated, revocable Cloud API key is recommended. Environment variables are not
a general-purpose secret vault; they are the simplest initial mechanism that avoids
plaintext workspace storage.

### 7.3 Transport and downloads

- Only HTTPS is accepted, including redirects.
- Standard TLS certificate verification is retained.
- The API key and bearer authorization headers are removed from redirected requests,
  including redirects to signed download URLs.
- Requests have individual timeouts, and generation has a total timeout.
- JSON responses are limited to 2 MiB.
- Image downloads are limited to 50 MiB.
- Only PNG output with a valid PNG signature is accepted.
- Downloaded content remains external content and is decoded by GIMP during import.

### 7.4 Local result retention

History stores downloaded PNGs and limited display/placement metadata only in process
memory. It never serializes or persists the API key, Cloud client, or account details.
Preview decoding and entry selection are local. Explicit reinsertion uses a temporary
PNG solely for GIMP's import API and removes it afterward. History is not written to a
history database or promised across invocations. This local retention does not delete or
alter remote Cloud content.

## 8. Document Integrity

For an existing image, the plugin retains the image reference captured when the
dialog opens. The result is loaded with `Gimp.file_load_layer`, named `Comfy Cloud`,
placed at the source layer's original offset for image-input workflows, centered for
text-to-image, and inserted at the top of the layer stack. Existing layers are not
replaced or flattened. Insertion is enclosed in one GIMP undo group.

If no image was active, the downloaded PNG is loaded as a new image, its layer is
named `Comfy Cloud`, and a new display is created.

The plugin does not save the XCF project automatically. Temporary downloaded PNG
files are removed after the import attempt. If import fails after Cloud generation,
the UI reports that distinction and points to the retained history entry. History
reinsertion is also one undo group for an existing image and occurs only after an explicit
button click; previewing or selecting an entry does not modify the document.

## 9. Failure and Retry Policy

Cloud refresh is explicitly requested and is never automatically retried. A listing
failure retains the current catalog. Individual unreadable or unsupported saved workflows
are counted and skipped. Refresh performs only reads and never submits a generation.

Active-layer and mask uploads and workflow submission are never automatically retried.
A failed upload does not submit a generation. Missing mask data is rejected before source
upload; a mask-upload failure can leave an already uploaded source remote. An uncertain
submission may have created a billable
remote job, so repeating it could create duplicates. Cancellation is also sent at most
once per local attempt; its failure is not retried. Cancellation requested before upload
prevents both upload and submission; a request during upload is deferred until submission
because the plugin cannot cancel a job before Cloud returns its identifier.

Polling, cancellation, or download failures end the current attempt. A failed or timed
out cancellation request and a total timeout do not prove that the remote job stopped.
The UI warns that the job may still be running and instructs the user to check Comfy
Cloud before submitting again.

Errors are presented in the dialog when it remains open. Failures are distinguished
from successful generation and successful document import. No automatic document
repair or layer recreation is attempted.

## 10. Validation Status

### Shared-client migration acceptance (2026-12-29)

- All 110 GIMP offline tests and 43 shared/local tests passed. The GIMP total includes 37
  adapter tests and three package tests for exact manifest/path/source identity,
  non-overwriting output, canonical shared bytes, and isolated extracted import without
  `AI_WORKSPACE`.
- GIMP successfully imported the installed adapter from its configured GIMP 3.2 plug-ins path.
  With no packaged module in that source-linked installation, the adapter loaded the canonical
  shared source as `comfy_cloud_shared`; the constructed client used that shared runtime.
- An installed-adapter `load_saved_workflows()` call returned three compatible workflows,
  skipped seven records, and reported no truncation. After restarting GIMP, the user clicked the
  actual Refresh button and confirmed it worked. An earlier failed programmatic button attempt
  is not counted as successful control evidence.
- The user separately authorized and ran saved Cloud workflow
  `gimp-krita-flux3-klein-text-to-image.workflow.v1`. Job
  `fb7f3b7e-9f81-471c-bc92-09553bd4176e` completed. GIMP created one job-linked 512×512 layer in
  a new unsaved image and attached canonical provenance with workflow SHA-256
  `59484b7ef7bc0b32f007b103f2e1cfa6706c634968bc09f2ddc004f73068a1b8` and output SHA-256
  `17c0c1f2da2c98dd0248b77e5143d6397aff82b01cc62d56fdd394a0b7c52a48`. A separate read-only
  shared-client job query returned `completed` and matched the output descriptor, including the
  output filename, `image/png`, 244,825 bytes, and 512×512 metadata. Source/mask hashes were null
  as expected for text-to-image.
- Live migration acceptance is therefore complete for Refresh and Cloud text-to-image. No new
  live image-to-image/inpainting run, real remote-cancellation test, or pre-existing-source-XCF
  preservation test was performed; those behaviors are not inferred from this run. The local
  model-free smoke test remains separate backend plumbing evidence.

### Earlier validation records

The following historical checks remain in their recorded scope:

- Eighty-five offline unit tests pass, including the 1920 × 1080 image-edit
  source-resolution and exact-output-size regressions and workspace-local catalog loading,
  source/version provenance, missing environment/path handling, manifest/path/graph
  rejection, bundled compatibility, generation controls, bounded history, saved-library
  pagination/content loading, legacy text/image-to-image/inpainting conversion, real-file
  modern conversion, local-catalog and Cloud Refresh dispatch, direct-prompt wiring,
  modern source/mask preparation, exact-snapshot and malformed-graph rejection, legacy
  preparer independence, red-channel validation, current editor widget descriptors,
  WebSocket output conversion, multipart source/mask upload, upload-before-submission
  ordering, source/mask-upload failure and pre-upload cancellation guards,
  job/workflow/source/mask/output linkage, canonical layer provenance, PNG alpha/dimension
  inspection, collision-checked PNG/sidecar export, status stages, and cancellation behavior.
- The official Comfy CLI SD 1.5 editor fixture converts successfully, with its seven
  executable nodes retained and disconnected MarkdownNote annotations ignored.
- Python compilation checks pass for the plugin, Cloud client, legacy catalog, modern
  adapter, packaging script, and tests.
- Black formatting checks pass for the current modern adapter and its regression tests.
- The packaged reference workflow was verified to match the original reference JSON.
- Both catalog entries and their defaults are loaded and validated by offline tests.
- The Generate dialog-response defect was corrected, and the source was checked to
  ensure that Generate no longer uses that response.
- The installed plugin files, including the workflow catalog and both graphs, were
  compared with the authoritative source.
- The user verified that the initial version's real Comfy Cloud generation appeared
  in a new GIMP layer.
- A subsequent real integration test of the generation controls succeeded in GIMP
  3.2.8 in the Linux environment. Exactly one Cloud submission was made, with no
  automatic retry or duplicate submission.

The integration test used a separate, unsaved 512 × 512 image and these settings:

- Positive prompt: `A minimal red circle centered on a plain white background`.
- Negative prompt: `text, watermark, frame, shadow, gradient`.
- Fixed seed `123456`, with random seed disabled.
- Four steps, CFG `1.0`, sampler `euler`, and scheduler `normal`.

The dialog remained open through submission and queueing, and its generation controls
were disabled while busy. After completion, GIMP reported two layers: the original
`Background` and a new `Comfy Cloud` layer above it. Screenshot inspection confirmed
red circular artwork on a white canvas and that the controls were enabled again.
Closing the dialog normally ended the plugin process. The test did not modify the
pre-existing document, and no image was saved or exported.

Integration verification used the GTK interface and GIMP screenshots. The Cloud job
ID was not exposed or independently queried, and the result was not subjected to a
separate pixel-level analysis. These checks do not establish compatibility with
every GIMP 3 release, operating system, workflow, or Comfy Cloud response. Windows
compatibility and repeated real-world generation remain separate validation
activities.

Offline tests cover prompt validation, source-workflow preservation, all exposed
workflow controls, invalid values, required node links, output-node conversion,
fixed and random seeds, output extraction, HTTPS authentication headers, API-key
exclusion from a tested HTTP error, catalog contents, duplicate entries, local-file
constraints, missing files, defaults, and unsupported graphs. They do not replace
end-to-end testing.

The workflow selector and prompt colors were added after the real integration runs.
The installed dialog was then opened once in GIMP 3.2.8. Both workflow choices loaded;
selecting Fast applied 512 × 512 dimensions and preserved the entered positive and
negative prompts. Screenshot inspection confirmed the dark green and dark red fields
with readable light text. Programmatic dialog checks also verified the 4-step and CFG
1.0 defaults and clean dialog destruction. The test dialog was closed without clicking
Generate, so no new Cloud submission or document modification occurred. These checks
do not constitute a new Cloud generation test.

For step 3, the installed source was loaded in GIMP's Python environment with mocked
Cloud responses. Programmatic GTK checks verified the busy controls, one-second elapsed
timer, single Cancel job request, confirmed-cancelled terminal status, final timer
shutdown, and clean dialog destruction. No network request or image modification was
made. The normal installed dialog was also opened once in the running GIMP 3.2.8.
Screenshot inspection confirmed the darker, less saturated prompt backgrounds, readable
light text, elapsed-time label, and Generate/Cancel controls. It was closed without
Generate, leaving the existing two-layer image unchanged. The source and installed
artifacts were compared after installation.

No real Cloud generation or real remote cancellation was performed for step 3. The
job-specific v2 endpoint and response semantics are implemented from the official API
specification, but live service interoperability and billing behavior remain unverified.
The standalone GTK test produced non-fatal `canberra-gtk-module` and `pk-gtk-module`
load messages; its functional assertions passed.

For the saved Cloud workflow selector, endpoint paths, response shapes, pagination fields,
UUID content access, and API-key support were inspected in the official Comfy CLI source.
A real read-only refresh initially retrieved one editor-format Krita_Test workflow but
skipped it because it used SaveImageWebsocket and current unlinked widget input descriptors.
The narrow converter was extended for those known formats, with regression tests. A second
read-only client validation then loaded one compatible workflow with zero skipped and no
truncation, recovered its 1024 × 1024, 20-step, CFG 7 defaults, and prepared its output as
SaveImage. No Cloud workflow was created, changed, or submitted; live execution remains
separate from this verified library interoperability. An initial standalone GTK harness
found two initialization-order defects, which were corrected; that harness did not reach
its refresh assertions and is not counted as successful GTK verification. The normal
installed dialog was opened in GIMP 3.2.8
and its workflow menu was inspected visually. The insensitive **Comfy Cloud** and
**Bundled workflows** headings, both bundled choices, and the separate Refresh button
were visible; the dark, muted prompt fields retained readable light text. The dialog was
then closed normally without Refresh or Generate. No Cloud request, submission, or image
modification occurred, and `test-01.xcf` remained clean with its single Background layer.

After the converter fix was installed, the normal installed dialog was reopened once through
GIMP's procedure interface and **Refresh** was clicked once. The dialog reported one compatible
Cloud workflow with no skipped-workflow warning. Its selector showed **Krita_Test** under the
insensitive **Comfy Cloud** heading, followed by **Bundled workflows** and both bundled choices.
The selector and dialog were then closed normally without selecting Generate. No Cloud workflow
was created, changed, or submitted, and `test-01.xcf` remained a clean 1920 × 1080 RGB document
with one Background layer.

For step 4, all 41 tests ran offline with mocks, no credentials, and no Cloud access. They
verify the LoadImage/VAEEncode graph mapping, denoise, editor-widget removal, multipart
upload authentication and limits, exactly one upload before one submission, and that an
upload failure or pre-upload cancellation prevents submission. The active-layer export
method was also invoked once in GIMP 3.2.8 against `test-01.xcf`. It returned a valid
9,064-byte PNG from the selected 1920 × 1080 Background layer; the document still had one
layer, retained the same selection, and remained clean. The temporary image and PNG were
removed by the method. No upload, generation, XCF save, or source-layer modification occurred.

A subsequent standalone mocked-dialog check of image-input controls lost its GIMP MCP
connection, after which the server could not be reached. Its assertions are therefore not
counted as successful GTK verification. GIMP was not restarted and the check was not repeated.

The user subsequently created the private Cloud workflow `GIMP_Image_to_Image` in another
session and performed a real image-to-image generation with the installed plugin. The user
confirmed that a new `Comfy Cloud` layer appeared. This is a successful end-to-end user
validation of active-layer upload, Cloud execution, output retrieval, and GIMP import for
that workflow and run. No screenshot, Cloud job ID, or layer metadata was independently
inspected, and this single run does not separately validate every GTK state, cancellation,
repeated execution, or other workflow.

The changed Python files, README, and tests were synchronized to GIMP's plug-ins directory;
byte comparisons also confirmed both bundled graphs and the catalog match the authoritative
source. This comparison is not a substitute for live execution.


For step 5, the plugin added the supported VAEEncodeForInpaint path, separate red-channel
LoadImageMask conversion, source/mask preparation and upload ordering, inpainting-specific
privacy/consent text, selection/layer-overlap checks, layer-coordinate mask cropping, and
source-offset result placement. The source and mask are exported only from temporary
images. The workflow defaults, including grow_mask_by, remain in the selected graph.
There is no bundled inpainting workflow and no Cloud workflow was created by this work.

Forty-eight offline tests pass with mocks and no credentials or Cloud access. They include
the exact source/mask node mapping, grow_mask_by preservation, required red channel,
source-then-mask upload order, one submission, mask-upload failure, and rejection of a
missing mask before source upload. Black formatting/checks, Python compilation, JSON
parsing, Markdown local-link validation, reference-workflow byte identity, and
`git diff --check` pass. The changed source, tests, README, and this document were
synchronized as appropriate and the installed plugin files were byte-compared with source.

Initial disposable-image export harnesses failed because their lightweight test objects
were constructed incorrectly; their temporary images were removed, and those attempts are
not counted as successful verification. A subsequent user Generate attempt exposed a real
GIMP 3.2 compatibility defect before network activity: Layer.get_offsets returns a named
result containing a success flag, offset_x, and offset_y, rather than a two-item tuple.
All three offset reads now use a helper that returns the two integer fields. The fix also
applies to ordinary image-to-image result placement.

The corrected installed method was then verified locally against the user's identified
1920 x 1080 XCF and its selected Comfy Cloud layer. It produced matching 1920 x 1080 source
and mask PNGs (2,501,730 and 5,602 bytes respectively), preserved selection bounds
(116,724)-(311,1001), returned black outside and white at the selected center, and recorded
result offset (0,0). Temporary images/files were removed; the dirty state, two layers, and
selection remained unchanged. No upload, generation, XCF save, or source-document edit
occurred. All 48 offline tests still pass, and the corrected plugin was installed and
byte-compared. Real Cloud execution, output import, and visual inpainting quality remain
unverified until the user retries through a newly opened plugin dialog.

After reopening the corrected dialog, the user confirmed that the generated layer appeared.
This is successful end-to-end user validation of source/mask upload, Cloud inpainting,
output retrieval, and GIMP import. GIMP inspection showed three 1920 x 1080 layers, with
Comfy Cloud #1 at offset (0,0). Screenshot inspection showed that the woman/background were
preserved and the requested vase appeared at the verified selection location, but a pale
halo surrounded the object. This supports correct mask alignment and placement while
showing imperfect generated content. SDXL Turbo is a general fast checkpoint rather than
a dedicated inpainting model; model choice, prompt description of the whole replacement
region, and model-appropriate sampler defaults remain quality-improvement options. No
further automatic generation or document modification was performed.

The companion Comfy MCP session subsequently inspected the account's 86 available
CheckpointLoaderSimple model options and found no dedicated SDXL inpainting checkpoint.
It identified two SD 1.5-era inpainting checkpoints, 512-inpainting-ema.safetensors and
sd15-lcm-icbinpICantBelieveIts.safetensors. Per the revision prompt, GIMP_Inpainting remains
unchanged at version 1 with SDXL Turbo; no model revision, upload, or generation occurred.
Those dedicated SD 1.5 models are not an automatic improvement for the verified 1920 x 1080
input because their expected operating scale differs, and the supported narrow graph has
no crop/resize path. Prompt refinement and selection feathering are lower-risk next tests.

The user subsequently created private editor workflow GIMP_Inpainting, ID
f43f6833-5572-4fdf-ba1c-0e3501da8bfc, version 1, with nine active nodes and twelve
verified links. A real read-only Refresh through the installed client loaded three
compatible workflows with zero skipped and no truncation. The library API normalized its
display name to gimp-inpainting. Direct latest-content retrieval and conversion also
passed, confirming red-channel LoadImageMask, grow_mask_by 6, four steps, CFG 1.0,
euler/normal, denoise 1.0, SaveImageWebsocket, placeholder source/mask filenames, and
removal of editor-only upload widgets. Comfy's upload-selector mapping warnings therefore
do not prevent plugin conversion. No upload, generation, or document edit occurred.

The GIMP MCP plugin continued to report v0.10.0 against server v0.12.0. No plugin update
or reinstallation was performed. GIMP was reconnected after its MCP socket became
unreachable; no application restart was performed by the agent. No further Cloud
inpainting run was performed after the user-confirmed run documented above.


For step 6, the plugin added bounded dialog-local session history without changing any
Cloud workflow or API contract. Fifty-six offline tests pass without credentials or Cloud
access, including newest-first retention, original-offset metadata, count and byte
eviction, invalid/oversized input rejection, clear/reuse behavior, bounded labels, invalid
limits, and the absence of credential/client fields. Black formatting/checks, Python
compilation, JSON and documentation-link checks, reference-workflow byte identity, and
`git diff --check` pass. The new history module, plugin, tests, and README were deliberately
synchronized to the installation and byte-compared with authoritative source.

A GIMP 3.2.8 mocked GTK integration harness was attempted with a synthetic 64 x 32 PNG,
a mocked client, and mocked insertion. It returned `Error communicating with GIMP:
Expecting value: line 1 column 1 (char 0)`; a following state inspection could not connect
to localhost:9877. The harness is therefore not counted as successful GTK verification.
It was not retried, GIMP was not restarted, and no real Cloud request was made. The
pre-existing dirty four-layer XCF was not intentionally modified by implementation or that
validation attempt.

The user subsequently performed a normal generation and an explicit history reinsertion.
The plugin automatically inserted Comfy Cloud #1, then Insert selected result inserted
Comfy Cloud #2 without another Cloud request. Independent GIMP inspection found both at
1920 x 1080 and offset (0,0), above the earlier Comfy Cloud and original photo layers.
Temporary-copy PNG export and decoded-pixel hashing verified that layer IDs 17 and 14 are
pixel-identical, with pixel SHA-256
784de7e1c571cff7629f837c210e6d9f9d48b811c7b61336aa15a1fffd047029. Their PNG container
hashes differed, so the verification correctly compared decoded pixels rather than relying
on compressed-byte identity. Temporary images/files were removed, and the document's dirty
state and four-layer structure were unchanged by inspection. This is successful end-to-end
user validation of automatic insertion and explicit local history reinsertion. Preview
appearance, oldest-entry eviction in the real dialog, and close-time memory release remain
covered by implementation/offline tests rather than a separate visual or memory-profile
validation.

For step 7, the menu remains **Generate > Comfy Cloud…**. This preserves the learned
workflow and an accurate action-oriented top-level menu. An additional AI submenu would
add depth for one command, while Filters or Tools would describe the action less clearly.
Only packaging changed; the registration source and all runtime behavior remained intact.

`Scripts/GIMP/package_comfy_cloud.py` created
`Exports/GIMP/gimp-comfy-cloud.zip` (34,493 bytes, SHA-256
`627ee002532b2a2f43ba1c90d0bcfd182b2472fb307ececc5fa4286c58d734f4`).
The archive passed ZIP integrity checking and contains exactly eight safe relative paths
under one `gimp-comfy-cloud` directory: the main plugin, three runtime support modules,
the catalog, two bundled graphs, and README. The main plugin retains mode 0755; support
files retain mode 0644. No tests, caches, credentials, account data, generated images,
or session-history files are included.

The archive was extracted only into a temporary test directory. All eight extracted files
were byte-identical to authoritative source, the extracted main plugin was executable, and
all four extracted Python modules compiled. The 56 offline tests passed against the
extracted runtime modules with no credentials or Cloud access. A second build invocation
refused the existing destination and left its SHA-256 unchanged. Black checks, JSON/reference
identity checks, and `git diff --check` passed. The unchanged Krita_Test reference retained
SHA-256 `8aaec751fc0197eca97409d8ed8b980fd05b0d79dd477d442277babe6058e795`.
Temporary extraction files were removed. The updated README was deliberately synchronized
to the installed plugin and byte-compared; no runtime file or open GIMP document was changed,
and GIMP was not restarted.

This validates archive construction and extracted-source consistency, not a fresh GIMP
installation or menu discovery from the ZIP. Installation on other operating systems and
unzip tools' handling of Unix executable modes remain unverified; Linux users can restore
the main plugin's executable bit manually if necessary.

### Modern adapter validation and remaining limits

The current modern-adapter work is validated by the 76-test offline GIMP suite, including
all three real vendored snapshots, their exact Cloud-normalized regression fixtures, and
their workspace-catalog/Cloud Refresh conversion paths. Dedicated regressions verify
that both forms of the image-edit document request `keep resolution`, omit the demo
one-megapixel target, derive dimensions from the uploaded source with `GetImageSize`,
and restore exact output dimensions through non-cropping Lanczos `ImageScale`. These
tests use no credentials or Cloud access. Python compilation, Black checks, and
`git diff --check` also pass. No live GTK behavior or returned pixel dimensions are
inferred from these offline checks. All nine workflow manifest entries, hashes, formats,
and optional companions also validate successfully.

A local Cloud `dry_run` of the adapted FLUX 3 text-to-image graph passed preflight without
creating a job or spending credits. It carried a nonblocking bundled-index advisory for
`flux3-image-klein-base-int8-convrot.safetensors`. Image-edit preflight stopped at node
54's intentional `placeholder.png` `LoadImage`; inpainting stopped at nodes 17 and 18 for
the intentional source and mask placeholders. No placeholder was uploaded merely to
satisfy validation, and no graph was submitted. These dry-runs do not establish successful
generation, output quality, or final model/node availability with authorized input files.

The earlier unmodified FLUX 3 Cloud test failed at `TextGenerateV2` with the observed
AIMDO prompt-upsampler error. It was not automatically retried. The user subsequently
confirmed a successful adapted text-to-image generation using seed 123456, 1024 × 1024,
50 steps, CFG 3.5, and euler/simple. That establishes the direct-prompt text-to-image
path, but does not validate image editing or inpainting.

The first user dialog Refresh after modern-adapter installation loaded the workspace
entries but skipped all three Cloud documents. Read-only inspection found unchanged
workflow document IDs but different canonical hashes: Cloud had normalized node/link
ordering and editor UI metadata. Direct template-specific conversion of all three actual
Cloud documents succeeded, isolating the fault to full-document fingerprint recognition.
The three exact normalized responses were then separately allowlisted and retained as
offline regression fixtures; no fuzzy recognition was introduced.

After that correction, a real read-only `load_saved_workflows` call loaded four compatible
Cloud workflows with zero skipped and no truncation: the three FLUX graphs plus the
existing legacy `GIMP_Text_to_Image`. No generation, upload, Cloud modification, or GIMP
document modification occurred. This verifies client-level Cloud retrieval and conversion,
not a post-fix click of the dialog's Refresh button or successful paid generation.

A user-initiated image-edit test uploaded a 1920 × 1080 active layer but returned a
1360 × 768 layer at offset (0,0). Screenshot and layer-metadata inspection confirmed a
real size change, exposing the original content at the canvas's right and bottom edges.
The adapter had retained the official `ReferenceMultiLatent` settings
`resolution="resize"` and `resolution.megapixels=1`. The adapter now requests
`keep resolution` instead. This is an offline-validated correction; a new explicitly
authorized live test must measure the returned layer before calling the fix verified
end to end. Existing returned layers and the dirty XCF were not resized, repaired, or
saved.

During read-only inspection, `/home/john/.config/GIMP/3.2/plug-ins/gimp-comfy-cloud`
was a symbolic link to the authoritative workspace source, and the main plugin, dispatcher,
modern adapter, and README matched. The modern-adapter work did not create or modify that
link; its earlier unsynchronized status is therefore historical.

On 2026-12-25, GIMP MCP connected to GIMP 3.2.8 with matching plugin/server 0.12.0,
resolving the earlier running-version question without an agent restart or upgrade. The
identified `girl-red-hair-makeup-outdoors.xcf` was clean, RGB, 1920 × 1080, and contained
ten preserved layers. Read-only inspection found `Comfy Cloud #6` and `#7` at 1920 × 1072
and offset (0,0), plus top `Comfy Cloud #8` at 1920 × 1080. The XCF contains no job-linked
layer provenance, so these layers are evidence of returned dimensions, not proof by
themselves of a particular workflow, prompt, job ID, or charge. Temporary duplicate-image
PNGs used for visual inspection left the source clean and unchanged.

The preserved conversation records a user-confirmed adapted FLUX Fill success; the prior
statement that adapted FLUX Fill remained untested was therefore stale. That success is
separate from the earlier legacy SDXL Turbo vase inpainting result and its pale halo. No
reliable FLUX Fill job ID or actual charge is recorded, so none is invented.

For image editing, the later 1920 × 1072 layers show why `keep resolution` alone is not
an exact-dimension guarantee. The adapted graph now reads the uploaded source dimensions
with `GetImageSize` and restores them after VAE decoding with non-cropping Lanczos
`ImageScale`; `SaveImage` consumes that exact-size output. This avoids both the demo
one-megapixel resize and hardcoded 1920 × 1080 values. A Cloud dry-run of the revised graph
passed with only the known nonblocking bundled-model-index advisory. No job was created
and no credits were spent. The credit estimator reported **not estimated** because GPU
time is excluded; this is not a zero-cost quote.

The subsequent user-controlled live image edit completed as Cloud job
`db293f8d-95b0-4ca8-bd61-75e5ba7d926a`. Read-only job inspection confirmed the revised
12-node graph, exact approved prompts, and seed 20261225. GIMP inspection independently
verified new `Comfy Cloud #9` (layer ID 117) at exactly 1920 × 1080 and offset (0,0), above
all ten preserved prior layers. The visible result showed the requested golden-yellow
jacket and recognizable preserved composition. Billing activity directly linked the job to
25.544929 GPU seconds on RTX Pro 6000 and 6.98 credits. The XCF became dirty through the
expected new-layer insertion and was not automatically saved.

**P1 is complete for the three modern workflow pilots.** At that checkpoint it did not
establish P2 native-document acceptance, production readiness, or P3 benchmark results. Semantic edits
or different resaves of modern editor documents can require newly reviewed exact
fingerprints; every future paid run still requires fresh approval.

### P2 native-document integration and acceptance

P2 retains the original `ComfyCloudClient.generate() -> bytes` compatibility wrapper and
adds `generate_result() -> GenerationResult`. The immutable result carries the owned job
ID, output filename, exact canonical submitted-workflow SHA-256, and exact uploaded
source/mask PNG hashes when present; its output hash covers the downloaded PNG bytes.
`HistoryEntry` retains the same non-secret linkage plus workflow identifier/version.
Neither API keys, clients, nor account identifiers are added to history or provenance.

`native_results.py` supplies job-linked labels, canonical ASCII-escaped JSON provenance, bounded
PNG IHDR/chunk inspection, and exclusive export. New results are regular root layers named
`Comfy Cloud <job-id>`, not children of whichever group happened to be selected. The
persistent `comfy-cloud-provenance` parasite uses schema
`gimp-comfy-cloud.layer-provenance.v1` and records workflow/job/source/output identity,
prompt, offset, dimensions, alpha state, and reviewer decision. Cloud polling and download
finish before GIMP's separate one-undo-group insertion begins. Session-history reinsertion
uses the same metadata and remains local. **Export selected PNG + provenance…** exclusively
creates the chosen PNG and its `.provenance.json` sidecar; an existing PNG, sidecar, or
symlink refuses the operation before writing. No export or reinsertion contacts Cloud.

On 2026-12-25, native acceptance reused only completed P1 job
`db293f8d-95b0-4ca8-bd61-75e5ba7d926a`; no generation or charge occurred. A duplicate of
the identified dirty 11-layer in-memory document became
`Projects/GIMP/girl-red-hair-makeup-outdoors-p2-acceptance.v1.xcf`. Two fresh native loads
verified all 11 layers, the regular root result at 1920 × 1080/(0,0), and persistent
provenance with reviewer decision `accepted-p2-native-save-reopen`. Only the controlled
copy received the new job-linked label/parasite. The original in-memory `Comfy Cloud #9`
remains unchanged and the original remains open/dirty. Its disk SHA-256 stayed
`902df430fd9544666328d63a8616c46804d7c0d3abdd7170b54e3641fcfebf94` before and after.

`Exports/GIMP/gimp-p2-db293f8d-layer.v1.png` and its sidecar were created through the new
collision-checked exporter. The native and previously downloaded Cloud PNGs are both
1920 × 1080 RGB without embedded ICC profiles. Pixel comparison found a null difference
bounding box and zero extrema in every RGB channel. The layer has no alpha channel, so
transparent-edge/halo analysis is not applicable; visual inspection confirmed the expected
golden-jacket image. A deliberate second export to the same path was refused without a
hash change. P1 did not retain the exact uploaded source PNG, so the retrospective record
uses a null source-PNG hash and links the original XCF hash and Cloud input filename rather
than inventing one. New P2 runs capture source/mask PNG hashes before submission.

The actual shipped `_insert_result` method was also imported without starting the plugin
dialog and executed on a disposable two-layer test: it preserved the base, created the
job-linked regular root layer, and attached the expected persistent provenance. The 85
offline tests, Python compilation, scoped Black checks, JSON parsing, and Git whitespace
checks pass. The unmodified pre-existing `workflows.py` does not satisfy a
whole-tree Black check and was not reformatted as an unrelated P2 change. Full evidence is
in `Documentation/Workflows/gimp-p2-validation.v1.json`. **P2 is complete**, but production
readiness and P3 controlled layer-decomposition benchmarking remain unclaimed. After the
user restarted GIMP, MCP reported GIMP 3.2.8 with matching plugin/server 0.12.0. The sole
open original document is clean, 1920 × 1080, and retains all 11 layers. Runtime loading is
verified, although not every new dialog control was clicked. The observed post-restart
original disk SHA-256 is `86d5b734e515a84357f3e65c36eb214a2ac0961d6f4a56f06de897947b45b436`;
it differs from the controlled P2 checkpoint and no save attribution is inferred. The
separate P2 acceptance XCF and package still match their recorded hashes.

#### 2026-12-26 non-ASCII provenance regression

Two user-visible imports failed after successful Cloud generation and PNG download. Live
GIMP 3.2.8 reproduction isolated `Gimp.Parasite.new`: canonical UTF-8 containing the curly
apostrophe in `amigurumi’s` supplied byte 226, which PyGObject's signed `int8` conversion
rejected with `OverflowError: 226 not in range -128 to 127`. The defect was in native
provenance attachment, not Cloud generation or output download.

`canonical_json_bytes` now uses `ensure_ascii=True` and ASCII encoding. This retains the
exact strings after JSON decoding while every byte passed to GIMP is below 128. Native
parasite creation, attachment, and semantic readback passed; the regression test covers the
curly apostrophe, byte range, determinism, and JSON round-trip. All 103 offline tests and
Python compilation pass. Black was unavailable in the shell environment, so no new Black
check is claimed. The authoritative source is the installed symlink target, but a full
interactive corrected-dialog import has not been performed. Closing/reopening the plugin
dialog starts a new `Gimp.main` procedure invocation; an already-open dialog may retain the
old module and its dialog-local history is cleared on close. GIMP was not restarted.

Read-only recovery confirmed three owned completed jobs and preserved all outputs. The first
900×1600 result (`59b224bb-4902-4cc6-8a0f-4ad08bc853a6`) is visibly noise/corruption; its
local SHA-256 is `9c08718765516594484572b68099e2f9ac870d2b36b99f924a7d285c64f8e500`.
The second image-edit result (`3f9061d9-52dd-46ba-acd0-6789b45556e5`) is byte-identical to
`/home/john/Downloads/GimpComfyCloud_00001_.png`, SHA-256
`414151914a73e221257fc4eef12ab6fa7be5a270a837987f5951397ffe7e964e`.
The inpainting result (`daa69f46-04bb-49d7-b046-3dfd0cfd3237`) is 896×1600 and its RGB
pixels match the existing top layer in `/home/john/Downloads/IMG-20261226-WA0000.xcf`.
The XCF remains open, clean, and unchanged at SHA-256
`38e6866ac4b79e1bae4347f31cfe91b323ffb711b03b06b18c6959743e0c22fd`; no duplicate
recovery layer or save was created, and no job was resubmitted.

### P3 controlled benchmark framework

`layer_benchmark.py` adds standard-library-only, deterministic PNG validation/metadata,
alpha/bounds measurements for supported 8-bit non-interlaced formats, and conservative
run aggregation. It preserves missing evidence, rejects acceptance with hard-gate failures,
includes failed/cancelled charges in economics, and reports median/worst scores, reviewer
disagreement, latency, and cost per accepted result. These structural measurements are not
visual-quality scores, color-managed rendering, semantic judgments, or production approval.
The full offline suite now has 102 passing tests.

The controlled protocol and first paired proposal are under `Documentation/Benchmarks/`.
The initial input is the locally created synthetic 1200 × 900 poster
`Assets/Images/gimp-layer-poster-001.v1.png`; the sparse reviewed stamp remains an
adversarial brief rather than the sole pilot. Official Nano Banana 3 and Seedream revision-0
editor snapshots and source sidecars are preserved under `Workflows/Comfy-Cloud/GIMP/`. The
proposal explicitly selects Seedream **5.0 Pro** with standard prompt optimization and
`crop_layers=false`, rather than accepting the official node's Flash default. The agent has
uploaded no input, submitted no paid run, and spent no credits. Fresh approval of the exact
run/input/prompt/settings/current variable-price exposure remains required.

The first poster outputs arrived as user-supplied manual exports, not agent-owned jobs.
Nano returned four full-canvas 1152 × 864 layers; this is internally registered but fails
the 1200 × 900 source-dimension requirement. Seedream Pro returned five 1200 × 900 layers,
with the background split into two strata. Initial visual review found close reconstructions,
legible required text, and no obvious destructive black/white/checker halo. Both controlled
XCFs support an independent tree-opacity edit and restoration. Seedream's predominantly
partial-alpha foregrounds need harder edge cases. A no-spend randomized Candidate A/B
package with neutral native XCF copies was reviewed by a fresh-context AI subagent without
the concealed mapping. It preferred Candidate A, revealed as Seedream Pro, and recommended
only advancement to human review; Nano again failed Gate 5 for source-dimension preservation.
This aligned with the user's non-blinded slight preference, and the user subsequently accepted
Seedream Pro for this poster only. Nano remains unaccepted under Gate 5. The poster-only Seedream
cost per accepted result is 57.95 credits; this is not a suite-wide estimate, general ranking,
P3 completion, or production readiness. The reviewer used contact/halo sheets, reconstructions,
and native metadata rather than directly inspecting the neutral per-layer PNGs. Read-only Cloud verification confirmed Nano job `5eac2aae-212d-489d-8de9-d1540ee2eac2`
at 34 seconds/44.01 credits and Seedream job `286fd6b5-899b-417a-8016-f9e042594d04` at
90 seconds/57.95 total credits (33.94 API + 24.01 GPU). Exact output/native hashes, job-linked
billing, both AI score sets, AI-reviewer disagreement, and poster-specific human acceptance are in
`gimp-layer-decomposition-poster-001.nano.run.v3.json`,
`gimp-layer-decomposition-poster-001.seedream-pro.run.v4.json`, and
`gimp-layer-decomposition-poster-001.paired-review.v4.json` under `Documentation/Benchmarks/`;
the blinded result and restricted mapping key are separate records. These workflows remain outside the GIMP
adapter/exact-snapshot allowlist pending multi-output design and benchmark evidence.

## 11. Design Constraints for Future Changes

Future changes should preserve these constraints unless an explicit architecture
revision says otherwise:

1. Keep network work off GIMP's main thread.
2. Keep GTK and GIMP document operations on the main thread.
3. Do not turn Generate into a dialog-response action while background work is used.
4. Do not automatically retry workflow submission.
5. Do not log, persist, or forward credentials to another origin.
6. Do not upload image data without clearly changing the documented privacy boundary.
7. Preserve existing layers and the editable XCF source.
8. Keep the Cloud client testable without GIMP or real credentials.
9. Keep the plugin independent of AI agent platforms and MCP integrations.
10. Prefer small, verified increments over a broad plugin framework.
11. Load bundled workflows only from validated local catalog entries, and validate every
    local or remote graph against the supported node contract before submission.
12. Keep Cloud library access on explicit Refresh, preserve bundled fallbacks and prompts,
    and never submit jobs while listing, retrieving, converting, or selecting workflows.
13. Keep workspace catalogs optional, manifest-driven, path-validated, read-only, and
    independent of bundled/Cloud loading; do not add automatic local-catalog retries or
    implicit Cloud uploads.
14. Require separate, explicit consent for source-layer and selection-mask uploads;
    preserve the source document and never retry either upload or submission automatically.

Potential enhancements include a general editor-to-API converter, persistent user
preferences, and broader workflow support. Each requires corresponding tests, format or privacy analysis,
and lifecycle review; none is implied by the current narrow converter.

## 12. References

- [GIMP Python plug-in tutorial](https://developer.gimp.org/resource/writing-a-plug-in/tutorial-python/)
- [Comfy Cloud API overview](https://docs.comfy.org/development/cloud/api-reference)
- [Comfy Cloud workflow submission](https://docs.comfy.org/api-reference/cloud/workflow/submit-a-workflow-for-execution)
- [Comfy Cloud image upload](https://docs.comfy.org/api-reference/cloud/file/upload-an-image-file)
- [ComfyUI image-to-image tutorial](https://docs.comfy.org/tutorials/basic/image-to-image)
- [ComfyUI inpainting tutorial](https://docs.comfy.org/tutorials/basic/inpaint)
- [LoadImageMask node](https://docs.comfy.org/built-in-nodes/LoadImageMask)
- [VAEEncodeForInpaint node](https://docs.comfy.org/built-in-nodes/VAEEncodeForInpaint)
- [Comfy Cloud job details](https://docs.comfy.org/api-reference/cloud/job/get-full-job-details)
- [Comfy API v2 cancellation](https://docs.comfy.org/api-reference/v2/jobs/request-cancellation)
- [Comfy Cloud file download](https://docs.comfy.org/api-reference/cloud/file/view-a-file)
- [Comfy Cloud OpenAPI specification](https://docs.comfy.org/openapi-cloud.yaml)
- [Comfy API v2 OpenAPI specification](https://docs.comfy.org/openapi-v2.yaml)
- [Comfy CLI saved workflows](https://docs.comfy.org/comfy-cli/getting-started#saved-workflows)
- [Krita ComfyUI reference project](https://github.com/dacert/krita-comfyui)
- [GIMP Comfy Tools reference project](https://github.com/nchenevey1/gimp-comfy-tools)
