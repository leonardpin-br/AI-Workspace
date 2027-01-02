---
type: procedure
status: active
updated: 2027-01-02
---

# Blender Comfy Cloud development guide

## Purpose

Maintain the add-on in `Scripts/Blender/blender-comfy-cloud/`. Installation and operation belong to the [packaged user guide](../../Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/README.md); component contracts belong to the [architecture](../Architecture/blender-comfy-cloud-plugin.md).

## Project layout

```text
Scripts/Blender/blender-comfy-cloud/
├── README.md                     # Project and distribution index
├── blender_comfy_cloud/          # Complete package and ZIP source
│   ├── __init__.py
│   ├── comfy_cloud_bridge.py
│   ├── comfy_cloud_client.py
│   ├── comfy_execution_client.py
│   ├── local_comfyui_client.py
│   └── README.md
└── test_addon.sh                 # Host-side static and package checks
```

Only the six files inside `blender_comfy_cloud/` belong in the distributable ZIP. Do not install the hyphenated development directory as the Python package. There is currently no `tests/` directory.

## Setup

- Use Blender 4.2 or newer with its glTF importer for target-environment work.
- Use Python 3 for host-side checks. Ordinary Python does not provide `bpy` unless explicitly supplied by the environment.
- Configure `AI_WORKSPACE` in Blender's process for default output paths. Packaged client imports do not depend on it.
- Set `COMFY_CLOUD_API_KEY` only for intentional Cloud execution. Local execution must not consume Cloud credentials.

Resolve repository paths without hardcoding a user or workspace location:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
cd "$AI_WORKSPACE/Scripts/Blender/blender-comfy-cloud"
bash test_addon.sh
```

## Change workflow

1. Read the source, architecture, status, and relevant user documentation before editing.
2. Preserve unrelated work and make the smallest coherent change.
3. Preserve explicit backend selection, separate workflow responsibilities, no constructor networking, no automatic fallback, no runtime switching, and no blind retry.
4. Keep local endpoints restricted to validated loopback HTTP/HTTPS URLs without credentials, query strings, or fragments. Do not bypass that validation in alternate request paths.
5. Keep credentials out of UI state, source, logs, workflow JSON, and provenance. Preserve native Blender source and use a new collection for generated GLB content.
6. Run the applicable checks in the [testing guide](blender-comfy-cloud-testing-guide.md). Add maintainable tests when test infrastructure is introduced; do not describe static checks as a unit suite.
7. Update only the documents affected by verified changes. Record unresolved runtime and acceptance gaps in the status summary.

## Vendored-client synchronization

The add-on packages its own execution clients. The shared originals remain authoritative for other applications:

| Packaged file | Canonical source | Required relationship |
|---|---|---|
| `comfy_cloud_client.py` | `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py` | Byte-identical |
| `local_comfyui_client.py` | `Scripts/Common/comfy-cloud-client/local_comfyui_client.py` | Byte-identical |
| `comfy_execution_client.py` | `Scripts/Common/comfy-cloud-client/comfy_execution_client.py` | Identical except the two transport imports use package-relative form |

When changing a shared client, review compatibility for every consumer and deliberately synchronize the Blender copies. Do not modify shared originals merely to make Blender imports relative. The packaged `bootstrap_client()` must return the packaged facade without dynamically loading files from `Scripts/Common` or making a network request.

Check synchronization from the repository root:

```bash
cmp Scripts/Common/comfy-cloud-client/comfy_cloud_client.py \
  Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/comfy_cloud_client.py
cmp Scripts/Common/comfy-cloud-client/local_comfyui_client.py \
  Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/local_comfyui_client.py
python3 - <<'PY'
from pathlib import Path

root = Path.cwd()
shared = root / "Scripts/Common/comfy-cloud-client/comfy_execution_client.py"
packaged = root / "Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/comfy_execution_client.py"
expected = shared.read_text(encoding="utf-8").replace(
    "from comfy_cloud_client import", "from .comfy_cloud_client import"
).replace(
    "from local_comfyui_client import", "from .local_comfyui_client import"
)
assert packaged.read_text(encoding="utf-8") == expected
PY
```

## Coding standards

- Follow PEP 8, four-space indentation, and Google-style docstrings where they document contracts.
- Use type hints compatible with Blender's supported Python version.
- Use `COMFY_OT_*`, `COMFY_PT_*`, and stable registered property-group identifiers.
- Raise actionable errors at validation and transport boundaries; do not suppress tracebacks or hide programming errors.
- Keep `bpy`-dependent UI/import operations on Blender's main thread and separate from standard-library transport logic.
- Keep worker/operator/facade argument and event contracts consistent. Add regression tests before claiming an execution fix.

## Host-side checks

From the add-on project directory:

```bash
bash -n test_addon.sh
bash test_addon.sh
```

The runner checks the exact package manifest, Python syntax without writing caches, package-local bridge/facade/transport imports with `__init__.py` excluded, basic facade construction without networking, required documentation, and selected source contracts. It does not import or register the full add-on with `bpy`, run unit tests, contact a backend, build a ZIP, or validate GLB import.

## Debugging

- Confirm environment variables in Blender's own process when default paths or Cloud credentials are involved.
- Diagnose import failures from the actual traceback; do not silently fall back to a shared external module.
- Export reviewed API-format workflow JSON for the selected backend. Validate companion mappings and graph connectivity rather than relying on superficial JSON shape.
- Inspect backend state before deliberate retry. Preserve backend, job ID, workflow hash, timestamps, and sanitized errors.
- For local connectivity, test the intended validated loopback endpoint. A connection failure is not proof that another backend should be used.
- For GLB failures, inspect binary header parsing, file size, importer errors, and any partial imported objects. Do not overwrite the user's native project.

## Release procedure

1. Reconcile open source-interface defects and complete the applicable test and acceptance gates.
2. Set the intended version in `bl_info`; update the [changelog](blender-comfy-cloud-changelog.md) and user guide only with verified release facts.
3. Run host-side checks and vendored-client synchronization checks.
4. Build the six-file ZIP with the fixed manifest in the [packaged README](../../Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/README.md). Check destination collisions before overwriting an artifact. The procedure fixes file selection and order; it does not promise byte-reproducible archives across source timestamp changes.
5. Inspect the archive manifest, install it into a clean Blender profile, and run separately authorized Cloud/local and GLB acceptance procedures.
6. Publish only through the authorized release process. Static checks and a valid archive are not production-readiness evidence.

## References

- [Current status](blender-comfy-cloud-status.md)
- [Testing guide](blender-comfy-cloud-testing-guide.md)
- [Application plan](../Workflows/blender-development-plan.md)
- [Blender Python API](https://docs.blender.org/api/current/bpy.html)
