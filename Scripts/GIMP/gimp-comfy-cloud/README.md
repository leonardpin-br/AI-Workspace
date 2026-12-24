# GIMP Comfy Cloud

A deliberately small GIMP 3 plugin for configurable text-to-image, image-to-image, and
selection-mask inpainting with Comfy Cloud. It sends prompts and generation settings with
a selected saved Cloud, workspace-local, or bundled workflow, uploads image inputs only when required and
explicitly authorized, downloads one PNG, and inserts it as a new layer. Successfully
downloaded results are also retained in bounded, dialog-local session history for preview
and explicit reinsertion. The plugin does not depend on an AI agent, MCP server, local
ComfyUI, or third-party Python packages.

## Architecture

Before reviewing, modifying, debugging, or extending this plugin in AI-Workspace,
read the [plugin architecture document](../../../Documentation/Architecture/gimp-comfy-cloud-plugin.md).
It records the implemented component boundaries, dialog lifecycle, threading model,
security decisions, document safeguards, and validation status. This README remains
the entry point for installation, configuration, and use.

The authoritative source is `Scripts/GIMP/gimp-comfy-cloud/`. A copy under GIMP's
plug-ins directory is an installation artifact. After source updates, deliberately
synchronize the installed files and verify that the two copies match.

## Privacy and security

- Uses only `https://cloud.comfy.org` and normal TLS certificate verification.
- Reads the API key from `COMFY_CLOUD_API_KEY`; the plugin never persists it.
- Sends the API key in `X-API-Key` for v1 operations or `Authorization: Bearer`
  for job-specific v2 cancellation, and removes both headers on redirects.
- Text-to-image sends prompts, generation settings, and the workflow, but no document
  pixels. Image-to-image additionally uploads a PNG copy of exactly one selected active
  layer after explicit consent.
- Inpainting uploads **two PNG assets** after explicit consent: the selected active layer
  and a separate mask made from the current GIMP selection. The consent label explicitly
  names both assets. Changing workflows clears consent.
- Never uploads the XCF or other layers. The original layer, selection, and XCF are not
  intentionally modified.
- Does not automatically retry upload, submission, cancellation, or library refresh.
- Listing, retrieving, refreshing, and selecting workflows never submits a Cloud job.
- Limits JSON and image response sizes and accepts only PNG output.
- Keeps network activity off GIMP's main thread and exports/imports on the main thread.
- Preserves existing layers. Existing-image insertion is one GIMP undo group.
- Keeps at most 8 generated PNGs and 64 MiB of compressed image data in memory, newest
  first. Closing the dialog clears history. No history database, credentials, API keys,
  or account details are persisted. Temporary PNG files used for GIMP import are deleted.

Treat prompts, generation settings, workflows, uploaded pixels, and generated downloads as
external Cloud content. Use a dedicated, revocable API key. Uploaded assets remain remote
Cloud content; closing GIMP does not request their deletion.

## Requirements

- GIMP 3 with Python and GTK support.
- A Comfy Cloud subscription and API key.
- The model referenced by each selected workflow must be available to the account.

The plugin itself requires no third-party Python packages. The optional workspace
Linux launcher requires Flatpak, GNOME Keyring, and `secret-tool`.

## Installation and credentials

### Installable ZIP

The installable archive is `Exports/GIMP/gimp-comfy-cloud.zip`. Extract it into a GIMP 3
plug-ins folder shown in **Edit > Preferences > Folders > Plug-ins**. The archive contains
one complete `gimp-comfy-cloud` folder with the plugin, its standard-library modules, both
bundled workflows, the workflow catalog, and this README. It contains no API key, account
data, generated images, session history, test files, or Python caches.

The archive deliberately does not overwrite an existing installation. If a folder with the
same name is already present, move to a different configured plug-ins folder or deliberately
update that installation rather than extracting over it blindly.

Workspace maintainers can build a new archive with only Python's standard library:

```bash
python3 "$AI_WORKSPACE/Scripts/GIMP/package_comfy_cloud.py"
```

The script requires `AI_WORKSPACE`, creates `Exports/GIMP` when necessary, preserves the
main plugin's executable permission, checks archive integrity and safe relative paths, and
refuses to overwrite an existing ZIP. Remove or deliberately rename an older package before
building another one.

### Manual installation

1. Alternatively, copy the complete `gimp-comfy-cloud` directory into a GIMP 3 plug-ins
   folder. Find configured folders in **Edit > Preferences > Folders > Plug-ins**.
2. On Linux, make `gimp-comfy-cloud.py` executable if necessary. The ZIP retains this
   permission for unzip tools that support Unix modes.
3. Make `COMFY_CLOUD_API_KEY` available to GIMP and restart GIMP when installing
   or changing plug-in discovery. Packaging itself does not require restarting GIMP.

In the configured AI-Workspace Linux setup, the API key is stored encrypted in
GNOME Keyring. `Config/Applications/GIMP/org.gimp.GIMP.desktop` launches
`Scripts/GIMP/start_gimp_comfy.sh`, which retrieves the key with `secret-tool`,
exports it only to GIMP's launch environment, and starts Flatpak GIMP. Neither the
plugin nor the workflow accesses GNOME Keyring directly.

For another launch environment, set `COMFY_CLOUD_API_KEY` securely in the
environment from which GIMP is launched. Do not put the key in source code,
workflow JSON, shell history, `.desktop` files, or workspace configuration.
Terminal, desktop-launcher, Flatpak, agent, and GIMP environments are not
necessarily shared.

## Menu location

The command remains at the top-level **Generate > Comfy Cloud…**. **Generate** describes
what the command does, and the ellipsis correctly indicates that it opens a dialog. Adding
an **AI** submenu would add another navigation step for only one command; **Filters** or
**Tools** would be less accurate and would interrupt an already learned workflow. Revisit
the structure only if several related commands are added later.

## Use

1. Open the top-level **Generate > Comfy Cloud…** menu.
2. Optionally select **Refresh** to load compatible workflows saved in your Comfy Cloud
   account. The selector groups **Comfy Cloud** first and **Bundled workflows** second.
   Refresh is on demand, read-only, and does not generate an image.
3. Choose a workflow and review its description. Enter a positive prompt and,
   optionally, a negative prompt. Both fields use dark, muted green/red backgrounds
   and readable light text.
4. Adjust the image and sampler controls described below.
5. For **image-to-image**, select exactly one regular layer, review the upload warning,
   check **I consent to upload the active layer**, and choose a change strength. Lower
   denoise values preserve more of the source; higher values permit larger changes.
6. For **inpainting**, select exactly one regular layer and make a pixel selection that
   overlaps it. Describe the desired replacement in the positive prompt, review the
   warning, and check **I consent to upload the active layer and selection mask**.
   White mask pixels request replacement, black pixels request preservation, and gray
   or feathered values provide partial selection. Inpainting normally uses denoise `1.0`.
7. Select **Generate** and keep the dialog open while the job is active. Status messages
   distinguish upload, submission, queueing, generation, cancellation, and download;
   a separate elapsed-time counter remains visible.
8. To stop the job, select **Cancel job** once. The button becomes unavailable while
   the plugin waits for Cloud to confirm cancellation. A cancellation request is not
   itself proof that execution stopped.
9. Expand **Session history** to preview results downloaded during this dialog. Select
   an entry and click **Insert selected result** to insert it again locally. This does
   not contact Cloud, create another job, restore prompts, or change sampler settings.

For image-input workflows, the source layer's dimensions are used and the width/height
controls are disabled. The result is placed at the source layer's original offset.
Text-to-image results are centered. Results are inserted as a new `Comfy Cloud` layer;
if no image was active, the result opens as a new image. Existing layers are not replaced.

Cancellation targets only the submitted job through Comfy API v2. If cancellation or
another request fails, or the attempt times out, the Cloud job may still be running.
Check Comfy Cloud before submitting again. Closing the dialog remains blocked while
the local attempt is active.

### Image and mask export

Before an image-input submission, GIMP copies only the selected layer into a temporary
RGB image, flattens that copy for PNG compatibility, reads the PNG into memory, and
deletes the temporary objects. The original document is not flattened or saved.

For inpainting, GIMP separately copies the source image's Selection drawable into a
temporary grayscale image, flattens it against black, crops it into the active layer's
coordinates using the layer offset, flattens again, and exports PNG bytes. The selection
must be non-empty and overlap the layer. Feathered values are retained. Only temporary
images are cropped or flattened; temporary files and images are deleted after the export
attempt.

Upload uses `POST /api/upload/image` with a unique filename, multipart form data, and
`X-API-Key`. Cloud's limits are 50 MiB, 16,384 pixels per edge, and 67,108,864 pixels.
The source is uploaded once, then the mask once, followed by one submission. Missing
mask data is rejected before source upload. A failed source or mask upload does not
submit a generation; if mask upload fails after a successful source upload, that source
has already been sent and remains remote Cloud content.

## Session history

Each successfully downloaded result is retained before its first GIMP import, so an
import failure can be retried explicitly from history. Entries contain the compressed PNG,
workflow display name, positive-prompt label, creation time, and original result offset.
They do not contain the Cloud client, API key, account identifier, or other credentials.

The selector is newest-first and shows a small preview decoded directly from memory.
Insertion writes only the temporary PNG needed by GIMP, removes it afterward, and uses the
entry's original placement offset. Every insertion requires an explicit button click;
selecting or previewing an entry does not change the document. History controls are disabled
while generation or Refresh is active.

History is limited to 8 entries and 64 MiB of compressed PNG data. Adding beyond either
limit evicts oldest entries first. Closing the dialog releases the complete history. It is
not available in a later plugin invocation and is not a substitute for saving the XCF or
exporting an image. Closing the dialog does not delete remote Cloud inputs or outputs.

## Workflow selection

The selector opens with the first bundled workflow, so the dialog remains usable
without a workspace catalog or Cloud access. Optional workspace entries are read once
when the dialog opens. Cloud choices appear first, followed by **Workspace — GIMP**,
**Workspace — Shared**, and **Bundled workflows** groups that contain entries. Every
workflow description shows its source and version. Cloud uses `Latest saved content`
because the current read API does not expose an immutable revision number.

Select **Refresh** to enumerate the saved Cloud library. Refresh does not rescan local
files; close and reopen the dialog after deliberately changing a local catalog. Cloud
loading runs in a worker thread; Generate is temporarily
unavailable until it finishes. A later explicit Refresh replaces only the Cloud group.
Selection, listing, retrieval, and conversion do not submit jobs.

Changing the selection applies that workflow's generation defaults without clearing
either prompt. Refresh preserves both prompts and, when the same selection remains,
the current control values. If Cloud fails, the existing selector and bundled fallbacks
remain available. There is no automatic refresh or retry loop.

### Workspace-local reusable catalog

The optional workspace catalog root is `$AI_WORKSPACE/Workflows/ComfyUI` in the
**GIMP process environment**, which is not necessarily the agent or terminal
environment. Missing `AI_WORKSPACE`, missing directories, or missing manifests simply
leave the workspace groups empty. An existing malformed catalog is reported and its
entries are unavailable; bundled workflows remain usable and saved Cloud Refresh is
unchanged. Local loading performs no network request, Cloud upload, or job submission.

The directory contract is:

```text
Workflows/ComfyUI/
├── GIMP/
│   ├── workflows.json       # application-specific manifest
│   └── example.json
└── Shared/
    ├── workflows.json       # reusable cross-application manifest
    └── shared-example.json
```

Only these two directories and their explicit `workflows.json` manifests are read;
arbitrary JSON files are not auto-discovered. Each manifest must contain exactly
`schema_version: 1` and a `workflows` list. Empty lists are allowed. Each entry requires:

- `id`: unique lowercase hyphenated identifier within that source directory; the plugin
  namespaces runtime IDs as `workspace-gimp-...` or `workspace-shared-...`.
- `name` and `description`: nonempty display/provenance text.
- `file`: a `.json` filename beside the manifest, not an absolute or parent path. Resolved
  files must remain inside that catalog directory, including when symlinks are used.
- `version`: a nonempty, human-managed version label of at most 64 characters. Increment
  it deliberately when changing graph structure, node/widget defaults, model, inputs, or
  expected behavior. It is provenance metadata, not an automatic migration or hash.
- Optional `defaults`: supported generation-control overrides. Omitted controls are
  derived from the API node inputs or converted editor widgets. Random seed remains
  enabled unless explicitly overridden by a valid manifest default.

Example manifest entry:

```json
{
  "schema_version": 1,
  "workflows": [
    {
      "id": "product-sketch",
      "name": "Product sketch",
      "description": "Local product sketch graph maintained by the design team.",
      "file": "product-sketch.json",
      "version": "1.0.0",
      "defaults": {"steps": 8, "cfg": 2.0}
    }
  ]
}
```

To add a workflow manually, use ComfyUI's UI to **Export (API)** for API-format JSON,
or save the ordinary editor document for the supported editor subset. Copy the inspected
JSON into `GIMP` or `Shared`, add its manifest entry and version, then reopen the plugin
dialog. The plugin does not install models, resolve custom nodes, copy workflow files,
or automatically upload local files to Cloud. To make the same graph a saved Cloud
workflow, manually import/open it in the Comfy Cloud UI and save it there, then use the
plugin's explicit **Refresh**. Workspace and Cloud copies have independent provenance.

The legacy path is model-agnostic: model names remain ordinary graph inputs/manifest
content. The modern path below is deliberately model/template-specific. Neither path
installs models. The account must already have each referenced model, and Cloud validates
actual node/model availability at submission. API JSON is accepted only when the existing
`prepare_workflow` mapping or exact modern-adapter preparation and settings validation
succeed. Other editor JSON remains limited to the narrow legacy structures listed below.
Supporting a file on disk does not imply arbitrary ComfyUI/custom-node support, remote
conversion, or guaranteed execution.

The three exact `gimp-krita-*.workflow.v1.json` snapshots are supported by the
template-specific `modern_workflows.py` adapter and listed in
`Workflows/ComfyUI/GIMP/workflows.json`. They work both from the workspace catalog and
through explicit Cloud Refresh. Separate exact canonical fingerprints allowlist the
vendored documents and the observed Cloud-normalized representations, whose node/link
ordering and UI metadata differ. Semantic edits or different resaves can require a new
reviewed adapter. This is not fuzzy matching or arbitrary subgraph support.

FLUX 3 text-to-image and image-to-image deliberately bypass `TextGenerateV2` and send
the entered prompt directly to the text encoder. This avoids the observed AIMDO
prompt-upsampler failure and omits demo layout/bounding-box paths. Image-to-image uses
one authorized active-layer upload through `ReferenceMultiLatent` with
`resolution="keep resolution"`; it does not apply the official demo's one-megapixel
resize target. FLUX Fill flattens
its official subgraph and connects separate source and red-channel `LoadImageMask`
uploads to `InpaintModelConditioning`; its negative conditioning is derived by the
official graph, so leave the optional negative prompt empty for this workflow.

The Cloud library uses the UUID-keyed store documented by the official Comfy CLI:
`GET /api/workflows` with at most five 100-record pages, followed by
`GET /api/workflows/{id}/content` for each listed workflow. Both use `X-API-Key`.
The status reports the number of compatible workflows, incompatible or unreadable
entries skipped, and whether the 500-record safety cap truncated the listing.

Saved API-format graphs are validated directly. Saved editor-format graphs are converted
locally only when they contain exactly one of these structures:

- **Text-to-image:** one `CheckpointLoaderSimple`, one `KSampler`, two `CLIPTextEncode`
  nodes, one `EmptyLatentImage`, one `VAEDecode`, and one `SaveImage` or
  `SaveImageWebsocket`.
- **Image-to-image:** the same checkpoint, sampler, two prompts, decoder, and output,
  but with one `LoadImage` connected through one `VAEEncode` to the sampler instead
  of `EmptyLatentImage`.
- **Inpainting:** the same checkpoint, sampler, two prompts, decoder, and output, with
  one `LoadImage`, one `LoadImageMask` using the `red` channel, and one
  `VAEEncodeForInpaint`. Its pixels, VAE, and mask inputs connect respectively to the
  source image, checkpoint VAE, and separate mask; its latent output feeds the sampler.
- The expected fixed widgets, links, and connections between those nodes. Current
  editor documents may also contain validated, unlinked widget input descriptors;
  zero-widget nodes may omit `widgets_values`. Editor-only upload-button widgets are
  discarded for both image-input node types.
- Optionally, disconnected `MarkdownNote` annotations, which are not executable.

Unknown or bypassed executable nodes, extra links, unexpected widgets, malformed graph
content, and individual retrieval failures cause that workflow to be skipped. The plugin
does not attempt general custom-node conversion or use a remote conversion service.
Remote defaults come from converted graph widgets; Random seed always remains enabled.
Model and sampler availability can only be confirmed by Cloud at submission time.

| Bundled workflow | Defaults |
| --- | --- |
| SDXL Turbo - Reference | Original supplied graph: 1024 × 1024, 20 steps, CFG 7.0 |
| SDXL Turbo - Fast | Same model and graph structure: 512 × 512, 4 steps, CFG 1.0 |

The bundled `workflows.json` defines display names, descriptions, filenames, defaults,
and version `1` provenance. It is independent of either workspace manifest.
`workflow.json` is the unchanged copy of the supplied reference;
`workflow-fast.json` is a derivative with faster defaults. Both use
`sd_xl_turbo_1.0_fp16.safetensors`, so the second choice adds no model dependency.
No bundled inpainting graph is included; add a compatible workspace manifest entry or
create a separate compatible private Cloud workflow such as `GIMP_Inpainting` and load it
with explicit Refresh. Cloud may normalize
the library display name, for example to `gimp-inpainting`.

To add another compatible bundled workflow, place its API-format JSON file beside the
plugin modules and add an entry to `workflows.json`. Each entry requires a unique
lowercase `id`, a `name`, `description`, local JSON `file`, and `defaults`. Files outside
the plugin directory are not accepted. The graph must satisfy the mapping contract below.

## Generation controls

| Control | Behavior |
| --- | --- |
| Positive prompt | Required; maximum 20,000 characters |
| Negative prompt | Optional; maximum 20,000 characters |
| Width and height | Text-to-image only: independently adjustable from 64 to 4096 pixels, in multiples of 8 |
| Change strength (denoise) | Image-input workflows: 0.01 to 1.0; saved workflow default, normally 0.55 for image-to-image and 1.0 for inpainting |
| Upload consent | Required for image inputs; names the layer and, for inpainting, mask; unchecked when changing workflows |
| Random seed | Enabled by default; selects a new seed for each generation |
| Seed | Used when Random seed is disabled; accepts 0 through 2^53 - 1 |
| Steps | Integer from 1 to 150; default 20 |
| CFG | From 1 to 30 in increments of 0.1; default 7.0 |
| Sampler | Editable named value with common presets; default `euler` |
| Scheduler | Editable named value with common presets; default `normal` |

Sampler settings are grouped in an expandable section. Custom sampler and scheduler
names must be supported by the Cloud workflow's `KSampler`; the plugin validates
their format but cannot establish server-side support before submission.

Larger dimensions and higher step counts can increase generation time and Cloud
usage. The current UI does not persist settings between plugin invocations.

## Workflow mapping

Generation calls `prepare_catalog_workflow`, which recognizes exact adapted modern
graphs and sends all other graphs through the unchanged legacy `prepare_workflow`.
Modern input detection includes `ReferenceMultiLatent` for FLUX 3 image editing and
`InpaintModelConditioning` for FLUX Fill, so the dialog requires the corresponding
source/mask consent and supplies the authorized upload names.

For a **legacy** graph, the selected workflow must contain exactly one `KSampler`
linked to positive and negative `CLIPTextEncode` nodes and one supported latent path:
`EmptyLatentImage`, `VAEEncode` plus `LoadImage`, or `VAEEncodeForInpaint` plus separate
`LoadImage` and `LoadImageMask` nodes. It must also have a `SaveImage` or
`SaveImageWebsocket` output. Before submission, the legacy preparer:

- Sets the positive and negative `CLIPTextEncode` nodes linked to the `KSampler`.
- Sets dimensions on `EmptyLatentImage`, or puts uploaded Cloud filenames in the
  respective `LoadImage` and `LoadImageMask` nodes.
- Preserves `VAEEncodeForInpaint.grow_mask_by` from the saved workflow.
- Applies denoise to the `KSampler`; image-input workflows expose it as change strength.
- Applies either the fixed seed or a new random seed.
- Applies steps, CFG, sampler name, and scheduler to the `KSampler`.
- Converts `SaveImageWebsocket` to `SaveImage` so the result is available through
  the Cloud job and file APIs.

The current version intentionally has no persistent settings, persistent history,
local-server support, or general-purpose editor workflow converter. Legacy image-to-image
and inpainting require compatible workspace-local or separately saved Cloud workflows;
the three exact modern snapshots provide the additional catalog choices documented above.
Krita_Test is text-to-image only.

## Offline tests

Run from this directory:

```bash
python3 -m unittest discover -s tests -v
```

The current 76 tests use mocks, synthetic in-memory values, the real vendored modern
workflow snapshots, and their observed Cloud-normalized regression fixtures. They require no API key and do not contact Comfy Cloud. They cover
the 1920 × 1080 source-resolution regression, generation controls, bundled/workspace workflow catalogs, source/version metadata, path
and manifest rejection, missing workspace configuration, API/editor local loading,
defaults, Cloud listing/retrieval, legacy and exact-snapshot modern conversion, identical
adaptation of vendored/Cloud-normalized documents, modern local-catalog/Cloud Refresh
dispatch, direct-prompt wiring, independent FLUX Fill
source/mask preparation, modified-snapshot and malformed-graph rejection, legacy
preparation independence, upload order and failure behavior, bounded history and eviction,
history cleanup and metadata boundaries, stage reporting, transport behavior, and
cancellation semantics. Real Cloud library access and execution, real remote cancellation,
GTK control behavior, menu integration, and image insertion require separate local tests.

## API references

- [Cloud API overview](https://docs.comfy.org/development/cloud/api-reference)
- [Submit a workflow](https://docs.comfy.org/api-reference/cloud/workflow/submit-a-workflow-for-execution)
- [Upload an image](https://docs.comfy.org/api-reference/cloud/file/upload-an-image-file)
- [Image-to-image workflow](https://docs.comfy.org/tutorials/basic/image-to-image)
- [Inpainting tutorial](https://docs.comfy.org/tutorials/basic/inpaint)
- [LoadImageMask node](https://docs.comfy.org/built-in-nodes/LoadImageMask)
- [VAEEncodeForInpaint node](https://docs.comfy.org/built-in-nodes/VAEEncodeForInpaint)
- [Get full job details](https://docs.comfy.org/api-reference/cloud/job/get-full-job-details)
- [Request job cancellation](https://docs.comfy.org/api-reference/v2/jobs/request-cancellation)
- [View a file](https://docs.comfy.org/api-reference/cloud/file/view-a-file)
- [Comfy CLI saved workflows](https://docs.comfy.org/comfy-cli/getting-started#saved-workflows)
- [Comfy CLI command reference](https://docs.comfy.org/comfy-cli/reference)
- [Official CLI saved-workflow implementation](https://github.com/Comfy-Org/comfy-cli/blob/main/comfy_cli/command/workflow.py)
