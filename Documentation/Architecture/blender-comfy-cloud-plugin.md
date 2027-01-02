---
type: architecture
status: active
updated: 2027-01-02
---

# Blender Comfy Cloud add-on architecture

## Purpose and evidence boundary

The **Comfy Cloud Dual-Backend** add-on is intended to submit reviewed API-format workflows to an explicitly selected Comfy Cloud or loopback ComfyUI backend, download outputs, and import GLB assets into a new Blender collection. Source version **0.2.1** targets Blender 4.2 or newer.

This document describes the source and its intended contracts. It is not evidence of Blender installation, backend execution, GLB import, or production acceptance. The [status summary](../Development/blender-comfy-cloud-status.md) records unresolved implementation and acceptance gaps.

## Distribution boundary

`Scripts/Blender/blender-comfy-cloud/` is the development project. Its `blender_comfy_cloud/` child is the complete importable Python package and the only ZIP source. The distributable archive contains exactly:

```text
blender_comfy_cloud/
├── __init__.py
├── comfy_cloud_bridge.py
├── comfy_cloud_client.py
├── comfy_execution_client.py
├── local_comfyui_client.py
└── README.md
```

Development plans, status records, caches, credentials, generated assets, and validation scripts are not package payload. The outer project README is the repository and distribution index; the packaged README is the user guide.

### Packaged execution clients

The three transport/facade modules are vendored into the add-on so a ZIP installation has no runtime dependency on `Scripts/Common`. `comfy_execution_client.py` uses package-relative imports, and `bootstrap_client()` returns that packaged facade without network access or dynamic external-file loading.

The originals under `Scripts/Common/comfy-cloud-client/` remain canonical for other applications. The Cloud and local transports must remain byte-identical to those originals. The packaged facade may differ only in its two package-relative transport imports. Synchronization is a maintenance obligation, not permission to diverge silently; see the [development guide](../Development/blender-comfy-cloud-development-guide.md).

## Component responsibilities

| Component | Responsibility |
|---|---|
| `__init__.py` | Registration, preferences, properties, operators, panel, and main-thread result handling |
| `comfy_cloud_bridge.py` | Workflow/input validation, worker execution, output download, GLB validation/import, and provenance |
| `comfy_execution_client.py` | Explicit backend selection and common execution operations |
| `comfy_cloud_client.py` | Standard-library HTTPS transport for Comfy Cloud |
| `local_comfyui_client.py` | Standard-library transport and URL validation for loopback ComfyUI |
| `README.md` | Installation, configuration, operation, security, and troubleshooting |

## Execution facade

Construct the selected facade explicitly. Construction performs no network request:

```python
from blender_comfy_cloud.comfy_execution_client import ComfyExecutionClient

cloud = ComfyExecutionClient(backend="cloud", api_key="...")
local = ComfyExecutionClient(
    backend="local",
    local_base_url="http://127.0.0.1:8188",
)
```

| Member | Common contract |
|---|---|
| `backend` | Stable `cloud` or `local` identifier |
| `supports_uploads` | PNG, JPEG, and WEBP input upload |
| `supports_cancellation` | Cloud only |
| `upload_bytes` | Upload bounded in-memory image data |
| `submit` | Submit one API graph and return its owned job/prompt ID |
| `wait_for_job` | Bounded status/history polling |
| `download_output_bytes` | Retrieve one validated output descriptor |
| `cancel_job` | Cloud job cancellation; explicit unsupported error for local |

There is no autodetection, automatic fallback, runtime backend switching, or blind retry. Cloud and local workflow responsibilities remain separate. Local cancellation must not silently call server-wide `/interrupt`.

## UI and worker boundaries

`ComfyCloudProperties` holds backend, loopback URL, workflow and source paths, output directory, seed settings, status, and job ID. The backend selector and local-server controls remain visible for both backends in version 0.2.1; only the local connection-test control is disabled for Cloud.

The worker owns submission, polling, and download. UI changes and Blender data operations belong on Blender's main thread through queued events and the timer. A timeout, dialog closure, or cancellation request does not prove remote execution stopped.

The current source review found unresolved mismatches between the operator, bridge worker, and facade interfaces. In particular, backend construction, selected-backend state, local URL propagation, output-download method naming, and result-event payload must be reconciled and tested before an end-to-end execution claim. GLB header parsing and the direct local connection-test path also require correction and security review. See the status summary rather than treating the threading design as accepted behavior.

## Workflow and input contracts

- Accept API-format JSON only; reject editor-format JSON.
- API-shaped JSON is not proof of a connected, runnable, backend-compatible, or GLB-producing graph.
- Review exact node/input mappings before enabling optional seed or source-image mapping.
- Use backend-specific workflows and catalogs. No accepted Blender workflow catalog is currently established, and no bundled workflow is promised by the package.
- Restrict source images to supported PNG, JPEG, or WEBP inputs and enforce size limits.
- Submit only after the required consent. Paid Cloud execution requires separate authorization.

Cloud workflow candidates belong under `Workflows/Comfy-Cloud/Blender/` when maintained. Local candidates belong under `Workflows/ComfyUI-Local/Blender/`; that catalog is planned, not established. Neither location supplies an implicit fallback.

## Security and provenance

- Read the Cloud key from `COMFY_CLOUD_API_KEY` only for Cloud execution. Never place it in UI state, source, workflow JSON, logs, or provenance.
- `AI_WORKSPACE` supplies default output locations; it is not needed to import the packaged clients.
- Local URLs must use HTTP or HTTPS with a loopback host and no credentials, query string, or fragment. HTTPS can be valid for a trusted, correctly configured loopback server.
- Treat workflows, responses, output descriptors, and generated assets as untrusted input.
- Record backend, job ID, workflow SHA-256, output paths, and import outcome without credentials.

## Native Blender handoff

Only `.glb` outputs are imported; other downloaded formats require separate handling. Import into a new **AI Generated** collection without deliberately replacing existing scene objects. Restore pre-import selection and active object, and do not auto-save the `.blend` project.

A successful download or importer call is not production acceptance. Inspect geometry, scale, orientation, topology, UVs, materials, textures, and intended deformation. Preserve the editable native project and save changes explicitly.

## Validation responsibilities

Run the host-side static/package checks in the [testing guide](../Development/blender-comfy-cloud-testing-guide.md). There is no maintained `tests/` suite at present. Interactive Blender installation, UI behavior, real Cloud/local execution, real GLB import, security, performance, and user acceptance remain separate evidence levels.

## Related documents

- [Shared integration architecture](comfy-cloud-integration.md)
- [Add-on user guide](../../Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/README.md)
- [Development guide](../Development/blender-comfy-cloud-development-guide.md)
- [Current status](../Development/blender-comfy-cloud-status.md)
- [Application plan](../Workflows/blender-development-plan.md)
