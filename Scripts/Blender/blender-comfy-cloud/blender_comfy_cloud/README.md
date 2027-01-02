# Comfy Cloud Dual-Backend for Blender

Use explicitly selected **Comfy Cloud** or **Local ComfyUI** execution to generate and import GLB starting assets. Version 0.2.1 implements the add-on foundation; it has not completed interactive Blender, real-backend, or production acceptance.

## Requirements

- Blender 4.2 or newer with its glTF importer.
- `AI_WORKSPACE` set in Blender's process when using the workspace default output directory.
- `COMFY_CLOUD_API_KEY` set in Blender's process for Cloud execution only.
- A trusted, reviewed, connected **API-format** workflow compatible with the selected backend and capable of producing GLB output.

All Python runtime clients are included in this package. No separate shared-client installation, third-party Python package, or workspace checkout is required by an installed add-on. Workflow files and output storage remain user-selected external resources.

## Create an installation ZIP

The package directory is `blender_comfy_cloud/`, alongside the project-level `README.md` and `test_addon.sh`. From the add-on project directory:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
cd "$AI_WORKSPACE/Scripts/Blender/blender-comfy-cloud"
python3 - <<'PY'
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

package = Path("blender_comfy_cloud")
required = {
    "__init__.py",
    "comfy_cloud_bridge.py",
    "comfy_cloud_client.py",
    "comfy_execution_client.py",
    "local_comfyui_client.py",
    "README.md",
}
actual = {path.name for path in package.iterdir() if path.is_file()}
missing = required - actual
if missing:
    raise SystemExit(f"Missing required package files: {sorted(missing)}")

with ZipFile("blender-comfy-cloud-0.2.1.zip", "w", ZIP_DEFLATED) as archive:
    for name in sorted(required):
        archive.write(package / name, f"blender_comfy_cloud/{name}")
PY
```

The resulting ZIP contains one top-level `blender_comfy_cloud/` directory. It excludes caches, development records, credentials, and generated outputs. This command creates or replaces `blender-comfy-cloud-0.2.1.zip` in the project directory; rename an existing artifact first if it must be preserved.

## Install and enable

1. In Blender, open **Edit → Preferences → Add-ons**.
2. Use the add-on installation control for your Blender version and select the **ZIP file**, not a source directory.
3. Enable **Comfy Cloud Dual-Backend**.
4. Open **3D View → Sidebar (N) → Comfy Cloud**.

For installation acceptance, use a clean Blender profile and follow the [testing guide](../../../../Documentation/Development/blender-comfy-cloud-testing-guide.md). Source packaging alone is not installation evidence.

## Configure

### Workspace and outputs

Set `AI_WORKSPACE` before launching Blender to enable the default `$AI_WORKSPACE/Exports/Blender/` output path. You can select another writable output directory in the panel. The add-on does not auto-save the `.blend` project.

Linux/macOS example:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
blender
```

Use the actual Blender launch method for the installed platform. A variable set only in an unrelated terminal is not necessarily visible to Blender.

### Backend selection

Select exactly one backend:

- **Comfy Cloud**: hosted execution; requires `COMFY_CLOUD_API_KEY`.
- **Local**: execution through a configured loopback ComfyUI server; does not use the Cloud credential.

The add-on never autodetects a backend, automatically falls back, or blindly retries an uncertain submission. Backend and local-server controls remain visible; the local connection-test control is disabled while Cloud is selected. Do not assume UI settings persist across Blender sessions without testing that behavior.

### Local server

The default is `http://127.0.0.1:8188`. Local URLs must:

- Use HTTP or HTTPS.
- Resolve to a loopback host (`127.0.0.1`, `localhost`, or `::1`).
- Contain no credentials, query string, or fragment.

HTTPS is allowed when the trusted loopback server and TLS configuration support it. Start the intended server independently and use **Test Local Connection** before submitting work. Local job-scoped cancellation is unsupported; the add-on does not substitute ComfyUI's server-wide interrupt.

## Run a workflow

1. Select the backend and confirm its configuration.
2. Select a reviewed API-format workflow JSON. Editor-format JSON and disconnected example graphs are not valid generation fixtures.
3. Select a PNG, JPEG, or WEBP source image when required.
4. Enable seed mapping only when the workflow has a valid companion mapping; verify the exact node and input.
5. Select a writable output directory.
6. Confirm the workflow and any applicable Cloud spend authorization, then submit once.
7. Keep the returned job ID and observe status. Do not repeat an uncertain submission automatically.
8. Review downloaded outputs and imported geometry before production use.

Only `.glb` outputs are imported. Other downloaded files require separate handling. Imported objects go into a new **AI Generated** collection; the add-on does not deliberately delete existing scene objects. Inspect scale, orientation, topology, UVs, materials, textures, and deformation suitability, then save the native project explicitly.

## Provenance and security

The add-on records backend, job ID, workflow path/hash, timestamps, outputs, and import results in a Blender text block. Credentials must never appear in the UI, source, logs, workflow files, `.blend` files, or provenance.

Use only trusted workflows and generated assets. Preserve editable `.blend` sources. A downloaded GLB or successful import is not evidence of production-ready geometry.

## Troubleshooting

| Symptom | Action |
|---|---|
| Add-on does not appear after installation | Confirm the ZIP contains `blender_comfy_cloud/__init__.py`, reinstall the ZIP rather than selecting a directory, and inspect Blender's add-on errors. |
| Default output path is empty | Set `AI_WORKSPACE` in Blender's process and restart Blender, or choose an output directory explicitly. |
| Cloud reports missing credentials | Set `COMFY_CLOUD_API_KEY` in Blender's process. Never put the key in a workflow or panel field. |
| Local connection fails | Verify the exact scheme, loopback host, port, running server, and any TLS configuration. Test only the selected local endpoint. |
| Workflow is rejected | Export connected API-format JSON from the intended backend; do not use editor-format JSON. |
| Seed/source mapping fails | Check the companion file and exact node/input identifiers against the selected workflow. |
| Output downloads but does not import | Confirm it is a non-empty GLB within the add-on's size limit and inspect Blender's glTF importer error. |
| Local cancellation is unavailable | Monitor or stop the job through deliberately managed ComfyUI administration; do not treat server-wide interrupt as job-scoped cancellation. |

Do not switch backends as an automatic recovery action. Diagnose the failed submission and its job state before any deliberate retry.

## Project documentation

- [Project index and distribution boundary](../README.md)
- [Current implementation status](../../../../Documentation/Development/blender-comfy-cloud-status.md)
- [Architecture](../../../../Documentation/Architecture/blender-comfy-cloud-plugin.md)
- [Development guide](../../../../Documentation/Development/blender-comfy-cloud-development-guide.md)
- [Testing guide](../../../../Documentation/Development/blender-comfy-cloud-testing-guide.md)
- [Changelog](../../../../Documentation/Development/blender-comfy-cloud-changelog.md)

Repository documentation links are useful in the source checkout; an installed ZIP needs only its runtime modules and this user guide.
