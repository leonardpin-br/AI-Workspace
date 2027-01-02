# GIMP Comfy Cloud / ComfyUI Local

A GIMP 3 plugin for text-to-image, image-to-image, and selection-mask inpainting
through **Comfy Cloud** or an explicitly selected **loopback ComfyUI** server.
The dialog title is exactly **Comfy Cloud / ComfyUI Local**. It uses only Python's
standard library plus GIMP/GTK and inserts one downloaded PNG as a new layer.

For implementation boundaries and validation detail, read the
[plugin architecture](../../../Documentation/Architecture/gimp-comfy-cloud-plugin.md).
The authoritative source is this directory; installed copies must be deliberately
synchronized after source changes.

## Requirements and credentials

- GIMP 3 with Python and GTK support.
- **Cloud:** a Comfy Cloud subscription, `COMFY_CLOUD_API_KEY`, and account access
  to every model/node in the selected workflow.
- **Local:** ComfyUI at `http://127.0.0.1:8188` (the current fixed UI endpoint),
  with required nodes/models already installed. No Cloud API key is needed.

The plugin never persists the Cloud key. In the configured AI-Workspace Linux
setup, `Scripts/GIMP/gimp-comfy-cloud/start_gimp_comfy.sh` retrieves it from
GNOME Keyring and exports it only to GIMP's launch environment. Do not place keys in workflow JSON,
source, shell history, `.desktop` files, or provenance.

## Installation

Copy the complete `gimp-comfy-cloud` directory into a GIMP 3 plug-ins folder
(**Edit > Preferences > Folders > Plug-ins**) and restart GIMP. On Linux, keep
`gimp-comfy-cloud.py` executable.

Maintainers can create a non-overwriting ZIP with:

```bash
python3 "$AI_WORKSPACE/Scripts/GIMP/gimp-comfy-cloud/package_comfy_cloud.py" \
  --output "$AI_WORKSPACE/Exports/GIMP/gimp-comfy-cloud-dual-backend.v1.zip"
```

The production packager includes `comfy_execution_client.py` and
`comfy_local_client.py`, plus `comfy_cloud_shared.py` copied from the canonical
Cloud client. It also includes the adapter, catalogs, graphs, history/native
result modules, and this README. It excludes tests, caches, credentials, account
data, generated images, and the maintainer-only packager and launcher. Use a new
output path; existing ZIPs are not replaced.

## Select a backend and workflow

Open **Generate > Comfy Cloud…**. The noneditable **Execution backend** selector
is directly above **Workflow** and defaults to **Comfy Cloud**. Switch between
**Comfy Cloud** and **ComfyUI Local** only while the dialog is idle.

Clients are lazy: opening the dialog or selecting a backend does not contact it.
A client is constructed only on first actual Refresh or generation and is cached
separately per backend. There is no autodetection and no Cloud fallback if local
execution fails.

### Cloud catalog

The Cloud selector can contain:

1. saved Cloud workflows loaded by explicit **Refresh**;
2. `Workflows/Comfy-Cloud/GIMP` and `Workflows/Comfy-Cloud/Shared` entries;
3. bundled SDXL Turbo workflows.

Refresh is read-only, on demand, and does not generate an image or reload local
catalogs. It lists at most 500 saved workflows, then retrieves compatible content.
Unreadable/unsupported entries are skipped and reported. Cloud credentials are
required for Refresh and generation.

### Local catalog

The local selector contains only:

- **ComfyUI Local — GIMP** from `$AI_WORKSPACE/Workflows/ComfyUI-Local/GIMP`;
- **ComfyUI Local — Shared** from `$AI_WORKSPACE/Workflows/ComfyUI-Local/Shared`.

Cloud saved and bundled workflows are not shown locally. **Refresh is hidden and
disabled** for local. Close and reopen the dialog after deliberately changing
local manifests. Missing catalogs produce an empty local selector; malformed
catalogs are reported and fail closed.

The local library's reviewed/adapted SDXL Turbo text-to-image graph and catalog
entry are **live adapter-validated**. The checkpoint was verified, one controlled
`ComfyExecutionAdapter` generation succeeded, and its output passed visual review.
This is not real GTK interaction, production acceptance, or Cloud equivalence.

## Generate

1. Choose the backend and workflow, review its source/description, and enter a
   positive prompt. The negative prompt is optional.
2. Adjust dimensions, seed, steps, CFG, sampler, and scheduler as exposed by the
   selected graph. Image-input workflows use the source layer dimensions and
   expose change strength (denoise).
3. For image-to-image, select exactly one regular layer and explicitly consent to
   processing/uploading that layer. For inpainting, also make an overlapping
   pixel selection; the plugin creates a separate mask (white replaces, black
   preserves).
4. Select **Generate** and keep the dialog open. Network work runs on a worker;
   GIMP export/import remains on the main thread.
5. For Cloud, **Cancel job** sends at most one job-scoped cancellation request.
   For local, cancellation is disabled: the shared backend never sends the
   server-wide `/interrupt` operation.
6. Review the inserted result and save/export deliberately.

Changing either backend or workflow clears image consent. Backend changes also
replace the catalog atomically and apply the newly selected workflow's defaults;
prompt text is retained. Local warnings identify the loopback destination, never
Comfy Cloud.

For image inputs, GIMP copies only the selected layer into temporary RGB PNG
data. Inpainting separately creates a grayscale PNG from the current Selection,
cropped to layer coordinates. The source document is not flattened or saved.
Source is uploaded before mask, and missing mask data prevents both upload and
submission. Failed/ambiguous submissions are not automatically retried.

### Controls

| Control | Contract |
| --- | --- |
| Positive/negative prompt | Positive required; each at most 20,000 characters |
| Width/height | Text-to-image: 64–4096, multiples of 8 |
| Denoise | Image input: 0.01–1.0 |
| Seed | Random by default; fixed values 0 through 2^53 − 1 |
| Steps | 1–150 |
| CFG | 1–30 in 0.1 increments |
| Sampler/scheduler | Named values; server support is confirmed only at submission |

Settings and history are not persisted between plugin invocations.

## Results, history, and provenance

Only PNG output is accepted, with bounded downloads. Results insert as a new
regular root layer at the original source offset, or centered for text-to-image;
if no image is active, a new image opens. Existing layers/groups are preserved.
The result layer label and `comfy-cloud-provenance` parasite identify the backend,
owned job ID, output filename/hash, exact submitted workflow hash, source/mask
hashes where applicable, prompt, and placement.

The optional **Session history** retains at most 8 PNGs and 64 MiB, newest first,
for preview and explicit reinsertion. **Export selected PNG + provenance…**
exclusively creates the PNG and sidecar and refuses collisions. These operations
are local and do not submit another job. Closing the dialog clears history; it
does not stop a job or delete remote/local inputs and outputs.

## Workflow compatibility

API JSON and the supported narrow editor subset are validated locally before
selection. Legacy graphs support the existing checkpoint/`KSampler` paths for
text-to-image, VAE image-to-image, and VAE inpainting. Exact reviewed modern Cloud
snapshots use `modern_workflows.py`; arbitrary custom nodes and general editor
conversion are not supported.

Workspace manifests use `schema_version: 1`, an explicit `workflows` list, and
entries with unique lowercase hyphenated `id`, `name`, `description`, adjacent
`.json` `file`, human-managed `version`, and optional valid `defaults`. Absolute,
parent, escaping, and symlink-escape paths are rejected. Cloud and local manifests
are separate even if their graphs look similar.

A local API graph must have a `SaveImage`, valid internal links, and models/nodes
already installed on the selected server. No catalog action installs models,
resolves custom nodes, uploads files to Cloud, or submits a job.

## Security and failure handling

- Cloud uses only HTTPS `cloud.comfy.org`, normal TLS verification, and credential
  stripping on redirects. Local accepts only explicit loopback HTTP(S) URLs.
- JSON, upload, output descriptor, and download sizes are bounded. Local shared
  uploads support PNG/JPEG/WEBP up to 50 MiB; GIMP deliberately remains PNG-only.
- Upload, submission, Refresh, download, and cancellation are not automatically
  retried. Inspect the selected service after ambiguous submission before retry.
- A timeout or closed dialog does not prove execution stopped. Local has no safe
  job-scoped cancellation and never calls `/interrupt`.
- Never place credentials in generated provenance or history.

## Maintainer documentation

Use this README for installation, operation, and the current verification
summary. Keep implementation changes aligned with the
[plugin architecture](../../../Documentation/Architecture/gimp-comfy-cloud-plugin.md)
and [shared integration architecture](../../../Documentation/Architecture/comfy-cloud-integration.md).
Application milestones and acceptance gates belong in the
[GIMP development plan](../../../Documentation/Workflows/gimp-development-plan.md);
completed migrations and dated evidence remain in the linked historical records
rather than being copied into this guide.

## Verification status

Current recorded offline verification passes **119 GIMP tests**, alongside
54 shared, 61 Inkscape, and 17 Scribus tests: **251 total**. GIMP coverage includes
backend switching state, lazy construction, catalog isolation, consent reset,
local no-key execution, hidden Refresh/disabled local cancellation, facade error
normalization, bounded upload/download behavior, and package contents. These are
mocked/fixture tests, **not real GTK interaction**.

A new live model-free local smoke passed job
`050523f4-285a-48b5-b433-13726ce97909`, with workflow SHA-256
`c808f613d4270f2eff3a4d260b3b479df8572554ecdb4ead6b0c4003f48b60cd` and output SHA-256
`003d06aae50780da5e94ecbb6da5e74abb5c8a8e53684cc4ee6cc457ba9edc29`. Output:
`Exports/ComfyUI/local-solid-image-smoke-v2/solid-image/outputs/AIWorkspaceLocalSmoke_00001.png`,
visually reviewed as uniform 64 × 64 dark blue.

SDXL Turbo live adapter validation also passed. Catalog
`local-gimp-sdxl-turbo-text-to-image` version `local-v1` completed owned job
`9ea2d401-b157-46cf-b1a2-8afac4839e03`. The reviewed 512 × 512 RGB PNG is
`Exports/ComfyUI/local-sdxl-turbo-gimp-v1/GimpComfyCloud_00001_.png`, SHA-256
`10ee8d4cfd039b4bd0d1df542802382947425b2c0473b603efb2cd634a79cb3b`.
The single 7.027-second adapter observation is not a benchmark. Real GTK behavior
and native GIMP insertion remain unverified; this is not production acceptance,
a general model ranking, or Cloud equivalence. Full evidence is linked from the
[local integration record](../../../Documentation/Development/local-comfyui-integration.md).

Run offline tests from this directory:

```bash
python3 -m unittest discover -s tests -v
```
