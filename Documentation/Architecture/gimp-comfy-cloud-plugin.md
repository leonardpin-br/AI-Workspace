# GIMP Comfy Cloud / ComfyUI Local plugin architecture

**Status:** dual-backend execution and dialog implemented; offline/package and local SDXL Turbo adapter validation passed; real GTK interaction pending
**Reviewed:** 2027-01-02

## 1. Purpose and scope

The GIMP 3 plugin prepares supported workflows, obtains explicit consent for
image inputs, executes on Comfy Cloud or loopback ComfyUI, downloads one bounded
PNG, and inserts it without replacing existing content. The dialog title is
exactly **Comfy Cloud / ComfyUI Local**.

The implementation is not a mode-switching `ComfyCloudClient` and performs no
backend autodetection. The shared facade selects one backend explicitly; Cloud
and local implementations remain separate. No local failure falls back to Cloud.

Native `.xcf` content remains authoritative. History is dialog-local, generated
results require review, and neither backend implicitly saves the source document.

## 2. Runtime components

| Component | Responsibility |
| --- | --- |
| `gimp-comfy-cloud.py` | GIMP procedure, GTK dialog, backend/catalog state, consent, worker/main-thread handoff, cancellation controls, and native insertion coordination. |
| `comfy_cloud.py` | Application adapter: settings/workflow preparation, source-then-mask ordering, PNG policy, progress, first-output selection, result provenance, and backend-specific errors. |
| `comfy_execution_client.py` | Package-local explicit facade for common upload/submit/wait/download/cancel execution operations. |
| `comfy_cloud_shared.py` | Byte-for-byte packaged canonical `ComfyCloudClient`; also provides saved Cloud library operations. |
| `comfy_local_client.py` | Package-local `LocalComfyUIClient` for loopback API graphs, history, uploads, and bounded output retrieval. |
| `workflows.py` | Bundled/workspace/local manifest loading, supported editor conversion, definitions/defaults, and graph preparation dispatch. |
| `modern_workflows.py` | Exact reviewed modern Cloud snapshot recognition/adaptation. |
| `history.py`, `native_results.py` | Bounded dialog history, PNG/provenance export, native provenance and insertion helpers. |

Source-tree development resolves the canonical modules from
`Scripts/Common/comfy-cloud-client/`: `comfy_cloud_client.py`,
`comfy_execution_client.py`, and `local_comfyui_client.py`. Installed packages
use their package-local equivalents and require no source-tree imports or
`AI_WORKSPACE` for runtime client loading. Catalog discovery still uses the
GIMP process's optional `AI_WORKSPACE`.

The maintainer-only packager is
`Scripts/GIMP/gimp-comfy-cloud/package_comfy_cloud.py`. Its `PLUGIN_FILES`
explicitly includes `comfy_execution_client.py` and `comfy_local_client.py`;
`SHARED_SOURCE` adds the canonical Cloud client as `comfy_cloud_shared.py`.
Package tests verify members, safe paths, source identity, non-overwriting
creation, and isolated import without source-tree fallback. The packager also
preserves source executable modes and uses fixed member timestamps.

## 3. Execution facade contract

`ComfyExecutionClient(backend=...)` accepts exactly `cloud` or `local`. Cloud
constructs `ComfyCloudClient`; local constructs `LocalComfyUIClient`.
Construction validates configuration only and performs no network access.
Backend identity is stable for that instance.

The common surface is:

- `backend`, `supports_uploads`, `supports_cancellation`;
- `upload_bytes`, `submit`, `wait_for_job`, `download_output_bytes`, `cancel_job`.

Both backends support bounded PNG/JPEG/WEBP upload bytes and bounded output
retrieval by filename/subfolder/type descriptor. GIMP retains stricter PNG-only
input/output checks. Local supports no job-scoped cancellation:
`supports_cancellation` is false, `cancel_job` raises an unsupported error, and
neither path ever sends `/interrupt`, which is server-wide.

Cloud saved-workflow listing/content retrieval is outside the common execution
facade and remains available only through the Cloud adapter. Expected provider
errors are normalized without leaking the API key; invalid programmer arguments
remain `ValueError`. Submission and other operations have no automatic retry.

## 4. Dialog state and lazy clients

The noneditable **Execution backend** combo appears above **Workflow**, with
entries **Comfy Cloud** (`cloud`) and **ComfyUI Local** (`local`). Cloud is the
default. The combo is insensitive during generation or Refresh.

The dialog holds separate cached clients keyed by backend. `_get_client()` creates
only the requested backend on first actual use. Dialog initialization, backend
selection, and local catalog loading do not instantiate/contact a server.
`COMFY_CLOUD_API_KEY` is required only when Cloud is actually used; local uses the
explicit default loopback URL `http://127.0.0.1:8188` and no Cloud key.

Backend changes are rejected while busy/refreshing. An accepted idle change:

1. updates backend and selects only that backend's definitions;
2. clears image consent;
3. hides and disables Cloud Refresh for local, or restores it for Cloud;
4. rebuilds selector groups and applies selected defaults without clearing prompts;
5. updates backend-specific destination/warning text and Cancel availability.

This prevents mixing a Cloud definition with local submission or retaining
consent granted for a different destination.

## 5. Separate workflow catalogs

### Cloud

Cloud choices comprise explicit saved-library Refresh results, optional
`Workflows/Comfy-Cloud/GIMP` and `Shared` manifests, and bundled workflows.
Refresh runs only on user request in a worker. It neither submits jobs nor reloads
local files. Failure preserves the previous selector and fallbacks. Saved content
uses the same narrow legacy/exact-modern validation as workspace entries.

### Local

Local choices comprise only `Workflows/ComfyUI-Local/GIMP` and `Shared`, displayed
as **ComfyUI Local — GIMP** and **ComfyUI Local — Shared**. No saved Cloud or
bundled Cloud entries are appended. Local Refresh is hidden and disabled. Catalog
changes require deliberately reopening the dialog.

Both workspace formats use explicit schema-version-1 manifests; arbitrary JSON
is not recursively discovered. IDs, text, defaults, adjacent JSON paths, resolved
path containment, and supported graph structure are validated before selection.
Local API graphs must contain valid links and `SaveImage`; editor/save JSON is not
submitted directly by the local client.

The local library's reviewed/adapted SDXL Turbo graph and catalog are **live
adapter-validated**. Checkpoint verification and one controlled GIMP adapter
generation passed technical and visual review. This does not establish real GTK
interaction, production acceptance, or Cloud equivalence.

## 6. Generation, consent, and threading

```text
Idle dialog -> validate selection/settings/consent on GTK main thread
           -> copy source and optional mask to temporary PNG data
           -> worker: upload source -> upload mask -> submit once
           -> worker: poll selected backend -> download first PNG
           -> main thread: retain history -> import PNG -> one undo group
           -> restore idle controls and review status
```

Cloud uses its saved job APIs and optional job-scoped v2 cancellation. Local uses
`/upload/image`, `/prompt`, owned `/history/{prompt_id}`, and bounded `/view`
output retrieval. A local cancellation callback reports unsupported behavior and
never interrupts the server.

Backend/workflow changes clear consent. Image-to-image exports only the selected
active layer; inpainting separately exports the current Selection mask cropped
to the layer. Originals are not flattened or saved. Missing mask data fails before
source upload. Source precedes mask; either upload failure prevents submission,
although a previously uploaded source remains at the selected service.

Network activity is off GIMP's main thread. GTK state, GIMP exports/imports, and
native insertion return to the main thread. Closing is blocked during active
work. Busy state disables Generate, backend switching, Refresh, history actions,
and controls that could invalidate the attempt. Local Cancel job is always
disabled; Cloud Cancel is available only for an active uncancelled attempt.

A timeout is not terminal execution evidence. An ambiguous submission requires
service inspection before retry because blind resubmission can duplicate work or
Cloud charges.

## 7. Native results, history, and provenance

The adapter accepts one valid bounded PNG and computes exact submitted workflow,
source/mask, and output hashes. Native insertion creates a regular root layer (or
new image when none exists), preserves existing layers/groups, uses source offset
for image inputs and centering for text-to-image, and wraps insertion in one undo
group.

Provenance records backend, owned job ID, workflow/output/source/mask hashes,
prompt/settings, dimensions, placement, and review state without credentials.
Canonical JSON is ASCII-escaped before `Gimp.Parasite.new` to avoid non-ASCII
signed-byte conversion issues.

Dialog history retains at most 8 generated PNGs and 64 MiB, newest first. Entries
support local preview, explicit reinsertion, and exclusive PNG + provenance
export. Selection/preview does not mutate the document. Closing releases history;
no history database or credentials are persisted.

## 8. Security boundaries

- Cloud: HTTPS-only `cloud.comfy.org`, normal certificate validation, API-key
  redaction/removal on redirects, bounded responses.
- Local: explicit loopback HTTP(S) only, loopback-only redirects, no Cloud key,
  bounded JSON/uploads/downloads, validated output path metadata.
- Shared upload limits do not broaden GIMP's PNG policy. Local upload cap is
  50 MiB; output descriptor reads have a caller-selected positive limit up to
  100 MiB.
- Catalog files and downloaded content are untrusted input. Reject malformed
  graphs, unsafe descriptors, oversized data, unsupported PNGs, and destination
  collisions.
- Consent distinguishes external Cloud upload from local processing. No backend
  fallback or automatic model installation is permitted.

## 9. Verification and acceptance boundaries

Recorded offline verification passes **119 GIMP tests**, **54 shared tests**,
**61 Inkscape tests**, and **17 Scribus tests** (**251 total**). GIMP tests cover
lazy clients, backend/catalog isolation, consent reset, no-key local execution,
Refresh and cancellation visibility/sensitivity, adapter/facade behavior, bounded
I/O, provenance/history, and production package contents. These mocks and
fixtures do **not** prove real GTK interaction.

A new live model-free local smoke passed:

| Evidence | Value |
| --- | --- |
| Job | `050523f4-285a-48b5-b433-13726ce97909` |
| Workflow SHA-256 | `c808f613d4270f2eff3a4d260b3b479df8572554ecdb4ead6b0c4003f48b60cd` |
| Output SHA-256 | `003d06aae50780da5e94ecbb6da5e74abb5c8a8e53684cc4ee6cc457ba9edc29` |
| Output | `Exports/ComfyUI/local-solid-image-smoke-v2/solid-image/outputs/AIWorkspaceLocalSmoke_00001.png` |
| Visual review | Uniform 64 × 64 dark-blue PNG |

The smoke validates local execution plumbing. Separately, SDXL Turbo live adapter
validation passed with owned job `9ea2d401-b157-46cf-b1a2-8afac4839e03`, catalog
`local-gimp-sdxl-turbo-text-to-image` version `local-v1`, and reviewed output
`Exports/ComfyUI/local-sdxl-turbo-gimp-v1/GimpComfyCloud_00001_.png` (SHA-256
`10ee8d4cfd039b4bd0d1df542802382947425b2c0473b603efb2cd634a79cb3b`).
The checkpoint digest matched the published value; workflow validation returned
zero errors/warnings. The single 7.027-second adapter observation is not a
benchmark. Real GTK backend switching/local Generate/insertion remains unverified;
no production acceptance, general model ranking, or Cloud equivalence is claimed.
Exact graph, checkpoint, settings, and evidence-file details are in the
[local integration record](../Development/local-comfyui-integration.md).

## 10. Change constraints

Future changes must preserve explicit backend selection, no-constructor-network
behavior, no Cloud fallback, separate catalogs, consent reset, lazy construction,
Cloud-only Refresh/cancellation, bounded I/O, single submission, native-document
preservation, and backend-specific provenance. Adding arbitrary graph conversion,
server-wide interrupt, or implicit local model installation is outside the
current contract.

See [usage/installation](../../Scripts/GIMP/gimp-comfy-cloud/README.md) and
[local integration status](../Development/local-comfyui-integration.md).
