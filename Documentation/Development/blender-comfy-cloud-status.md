---
type: status
status: active
updated: 2027-01-02
---

# Blender Comfy Cloud add-on status

## Scope

This is the current source snapshot for **Comfy Cloud Dual-Backend 0.2.1** in `Scripts/Blender/blender-comfy-cloud/`. It is not production acceptance, evidence of an available workflow catalog, or a release announcement.

## Source and packaging foundation

Source review establishes the following intended and structural scope:

- Explicit **Comfy Cloud** or **Local** selection; no designed autodetection, automatic fallback, runtime backend switching, or blind retry.
- A self-contained six-file `blender_comfy_cloud/` package containing UI/bridge code, the facade, both standard-library transports, and the user README.
- Package-relative facade imports and a bridge bootstrap that returns the packaged facade without dynamic external-file loading or constructor networking.
- Vendored Cloud/local transports synchronized with their canonical shared originals; the packaged facade differs only in its two relative transport imports.
- API-format workflow validation, optional source-image upload, companion-file seed mapping, and separate Cloud/local workflow responsibilities.
- Configurable loopback-only local URL support in the packaged client, defaulting to `http://127.0.0.1:8188`.
- Intended threaded submission/polling/download, GLB import into a new **AI Generated** collection, selection restoration, and credential-free provenance.
- Cloud cancellation support and deliberately unsupported local job-scoped cancellation; server-wide `/interrupt` is not a substitute.

The backend selector and local-server controls remain visible for both backends in 0.2.1; only the connection-test control is disabled for Cloud. `AI_WORKSPACE` supplies default output paths, not a packaged-client import dependency. The planned local Blender catalog and bundled workflow availability are not established.

## Open source concerns

A fresh source review found unresolved interface and validation discrepancies. They must not be hidden by packaging or static-check success:

- `__init__.py` passes transport class references through the bridge even though the bridge exposes the packaged execution facade.
- Worker backend selection and local URL propagation do not consistently use the current property/facade contracts.
- The worker's output-download call does not match the facade's `download_output_bytes` interface.
- The worker result event and `_handle_result` disagree about the required `request` payload.
- GLB validation uses an invalid `Path.read_bytes` call and decodes the binary version field as text.
- The direct local `/system_stats` connection-test operator does not apply the packaged client's loopback URL validation before constructing its request.

These are reviewed source findings, not reproduced runtime failures. Correct them with focused regression coverage before claiming end-to-end execution.

## Evidence boundary

The repository has `test_addon.sh` for static and host-side package checks, but no maintained `tests/` directory. Historical documents and planned test cases are not evidence of a passing unit suite or coverage.

The following remain unaccepted:

- Full add-on import/registration and interactive installation in Blender.
- Backend switching, session persistence, conditional controls, and connection testing.
- Real Comfy Cloud submission, cancellation, failure handling, and retrieval.
- Real local ComfyUI submission and retrieval.
- Real generated GLB import, scene preservation, selection restoration, and provenance review.
- Security, large-workflow performance, and user acceptance.
- Reviewed image-to-3D, text-to-3D, multi-view, texture, and material workflows.

No real backend submission, distributable ZIP build, clean-profile installation, GLB generation/import, or production-readiness assessment is claimed by this documentation consolidation.

## Document responsibilities

| Document | Authority |
|---|---|
| [Project README](../../Scripts/Blender/blender-comfy-cloud/README.md) | Repository layout and distribution boundary |
| [Add-on user guide](../../Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/README.md) | Installation and operation |
| [Architecture](../Architecture/blender-comfy-cloud-plugin.md) | Components and contracts |
| [Development guide](blender-comfy-cloud-development-guide.md) | Maintenance and vendoring procedures |
| [Testing guide](blender-comfy-cloud-testing-guide.md) | Checks and acceptance procedures |
| [Changelog](blender-comfy-cloud-changelog.md) | Release chronology |
| [Application plan](../Workflows/blender-development-plan.md) | Future milestones |

## Next gates

1. Reconcile the open source concerns and add maintainable offline regression tests.
2. Run host-side package and synchronization checks, then build and inspect the fixed-manifest archive.
3. Accept installation and UI behavior in a clean Blender profile.
4. Run separately authorized Cloud/local checks with reviewed workflows and preserve job/output evidence.
5. Complete GLB, security, performance, and user acceptance before any production-readiness claim.
