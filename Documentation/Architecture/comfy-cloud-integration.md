# Comfy execution integration architecture

**Status:** explicit Cloud/local facade implemented; GIMP dual-backend UI implemented
**Reviewed:** 2027-01-02
**Scope:** execution and asset handoff; native application projects remain the creative system of record.

## Responsibilities and boundaries

The agent or desktop plugin is the control plane: it selects a reviewed workflow,
prepares authorized inputs, submits once, tracks asynchronous state, retrieves
outputs, and records provenance. `.xcf`, `.svg`, `.blend`, and `.sla` projects
remain authoritative and are never implicitly replaced by generated output.

```text
User / application adapter
        |
        | explicit backend + reviewed workflow + consent
        v
ComfyExecutionClient
        |-- cloud --> ComfyCloudClient --> https://cloud.comfy.org
        |
        +-- local --> LocalComfyUIClient --> loopback ComfyUI
                         |
                         v
              output descriptor --> bounded download
                         |
                         v
             application adapter / reviewed native handoff
```

## Explicit facade, separate backends

`Scripts/Common/comfy-cloud-client/comfy_execution_client.py` is the canonical
execution facade. It requires `backend="cloud"` or `backend="local"`; it does
not turn `ComfyCloudClient` into a mode-switching client. The separate
`ComfyCloudClient` and `LocalComfyUIClient` own provider-specific transport,
validation, and errors.

Construction performs no network access. There is no server autodetection,
runtime mode switching, or fallback between backends. Local failure must be
reported as local failure, never converted into an unapproved Cloud submission.

The Blender add-on vendors synchronized copies of the facade and both transports
into its installable package so its ZIP has no runtime dependency on this shared
directory. Its facade uses package-relative imports. The shared originals remain
canonical for other applications; Blender packaging and host-side checks do not
extend the shared/GIMP evidence below to Blender runtime acceptance.

| Contract member | Common behavior |
| --- | --- |
| `backend` | Stable selected backend identifier. |
| `supports_uploads` | True for both backends. |
| `supports_cancellation` | True for Cloud, false for local. |
| `upload_bytes` | Bounded PNG/JPEG/WEBP in-memory input upload. |
| `submit` | One API-graph submission; return owned job/prompt ID. |
| `wait_for_job` | Bounded status/history polling with optional callbacks. |
| `download_output_bytes` | Bounded retrieval of one validated output descriptor. |
| `cancel_job` | Cloud job cancellation or explicit local unsupported error. |

Local cancellation never calls `/interrupt`, because that endpoint interrupts
server-wide work rather than one owned job. Capability flags must drive UI state;
a common method signature does not imply equivalent provider semantics.

Cloud saved-workflow discovery remains a Cloud-only adapter capability. Local
workflow discovery uses separate, validated workspace manifests. Application
adapters may impose stricter limits than the common transport: GIMP uses PNG
inputs and outputs even though shared upload_bytes accepts PNG/JPEG/WEBP.

## Workflow and catalog separation

Cloud and local graphs are independent execution candidates. A hosted partner
node or model name is not assumed to exist locally; local API graphs must be
validated against installed local nodes/models. Catalog identity, workflow hash,
job ID, usage/cost, and provenance always identify the backend.

GIMP's implemented boundary is:

- **Cloud:** saved Cloud workflows after explicit Refresh, the optional
  `Workflows/Comfy-Cloud` GIMP/Shared catalogs, and bundled workflows.
- **Local:** only the optional `Workflows/ComfyUI-Local` GIMP/Shared catalogs.
- No Cloud Refresh in local mode, no Cloud bundled fallback, and no local API key
  requirement.

The reviewed/adapted SDXL Turbo local graph and catalog are live
adapter-validated. The checkpoint was verified and one controlled GIMP adapter
generation passed technical and visual review. This does not establish real GTK
interaction, production acceptance, or Cloud equivalence.

## Security, privacy, and spending

- Cloud credentials come from the supported secret/environment path and are never
  persisted in workflows, manifests, provenance, logs, or source control.
- Local execution requires no Cloud key and accepts only explicit loopback URLs.
  It does not make arbitrary remote ComfyUI servers trusted.
- Image input still requires explicit per-selection consent. Local consent means
  processing at the named loopback server; Cloud consent means external upload.
  Backend or workflow changes clear consent.
- Submission has no blind retry. After an ambiguous response, inspect the selected
  service before manually retrying. Paid Cloud execution always requires its own
  authorization; local execution is never a Cloud fallback.
- Parse workflows and outputs as untrusted data. Enforce format, descriptor,
  response-size, and destination-collision rules before native import.

## Job lifecycle and provenance

Use `draft -> authorized -> submitted -> queued/running -> succeeded|failed ->
retrieved -> reviewed`. Cancellation is a Cloud capability only. Timeout or a
closed dialog does not prove remote/local execution stopped.

Record at least backend, owned job ID, exact workflow SHA-256, workflow/catalog
version, prompt/settings and seeds where supported, input hashes, output
descriptor/hash, timing, and review decision. Keep Cloud usage records separate
from local hardware/server evidence. A downloaded file is not accepted design
work until technical and visual review.

Native handoffs preserve source documents: GIMP inserts a new layer or image;
Inkscape inserts reviewed editable content; Blender uses a new collection;
Scribus places an asset without replacing the publication. Unsupported
automation is a documented manual handoff, not simulated GUI activity.

## Validation status

Recorded offline verification passes **251 tests**: 54 shared, 119 GIMP,
61 Inkscape, and 17 Scribus. These tests do not claim real GTK interaction.

Live local model-free smoke job
`050523f4-285a-48b5-b433-13726ce97909` passed with workflow SHA-256
`c808f613d4270f2eff3a4d260b3b479df8572554ecdb4ead6b0c4003f48b60cd`, output SHA-256
`003d06aae50780da5e94ecbb6da5e74abb5c8a8e53684cc4ee6cc457ba9edc29`, and output
`Exports/ComfyUI/local-solid-image-smoke-v2/solid-image/outputs/AIWorkspaceLocalSmoke_00001.png`.
The output was visually reviewed as a uniform 64 × 64 dark-blue PNG.

That smoke verifies local plumbing only. Separately, live GIMP adapter job
`9ea2d401-b157-46cf-b1a2-8afac4839e03` validated SDXL Turbo with reviewed output
`Exports/ComfyUI/local-sdxl-turbo-gimp-v1/GimpComfyCloud_00001_.png`. Real GTK
interaction remains unverified; no production acceptance, general model ranking,
or Cloud equivalence is claimed. See
[local integration status](../Development/local-comfyui-integration.md) and
[GIMP plugin architecture](gimp-comfy-cloud-plugin.md).
