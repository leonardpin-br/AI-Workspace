# AI Design Workspace

Local-first workspace for editable design projects, reviewed exports, and versioned AI workflow references. Native application documents remain the source of truth; generated assets do not overwrite them by default. Separate libraries distinguish Comfy Cloud graphs from local ComfyUI graphs. The Cloud library also distinguishes manual-UI editor/save snapshots (`.workflow`) from controlled-submission API graphs (`.api`); its manifest records per-item execution state.

Start with the [workspace knowledge map](Home.md) for task-oriented navigation and document authority.

## Discover workflows and integration guidance

- [Documentation guide](Documentation/README.md) — reading order, authority classifications, metadata convention, and benchmark selection.
- [Workflow libraries](Workflows/README.md) — backend-specific organization and compatibility boundary.
- [Comfy Cloud workflow library](Workflows/Comfy-Cloud/README.md) — official editor/save snapshots for manual Cloud UI import plus separately inventoried Cloud API graphs; consult the manifest for each item's execution state.
- [ComfyUI Local library](Workflows/ComfyUI-Local/README.md) — separately reviewed and validated local graphs; no local model workflows are currently cataloged.
- [Workflow schemas and manifest](Workflows/Comfy-Cloud/Schema/README.md) — versioned filenames, companion options, provenance, validation, and no-secrets contract.
- [Library manifest](Workflows/Comfy-Cloud/manifest.v1.json) — workflow inventory, SHA-256 digests, and execution state.
- [Comfy Cloud integration architecture](Documentation/Architecture/comfy-cloud-integration.md) — orchestration, adapters, security, async jobs, provenance, and local-first handoffs.
- [Model-selection guideline](Documentation/Guidelines/model-selection-and-evaluation.md) — catalog checkpoint, critical recommendations, task matrix, and benchmark criteria.
- [Cross-application development plans](Documentation/Workflows/README.md) — phased priorities, milestones, and acceptance tests for GIMP, Krita, Inkscape, Blender, and Scribus.
- [Workspace configuration](Config/Common/workspace.yaml) — canonical project/export/script and workflow paths.

## Operating rules

1. Resolve paths from `AI_WORKSPACE`, identify the intended native document and destination, and preserve existing work.
2. Keep native projects in `Projects/<Application>/` and requested deliverables in `Exports/<Application>/` unless the user specifies otherwise.
3. Validate graph JSON, hashes, and format-matched companions. Editor/save JSON remains manual-Cloud-UI-only; API graphs require exact input mappings, an authorized upload where needed, and explicit approval before controlled submission.
4. No credentials or signed URLs in the library. No paid run, upload, publication, or overwrite without the required user authorization.
5. Claim generation only after an owned job reaches verified success; verify downloaded files and inspect the actual application/rendered result.

The existing [GIMP plugin architecture](Documentation/Architecture/gimp-comfy-cloud-plugin.md) is separately owned and referenced without modification.
