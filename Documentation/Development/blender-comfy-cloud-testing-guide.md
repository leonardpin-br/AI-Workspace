---
type: procedure
status: active
updated: 2027-01-02
---

# Blender Comfy Cloud testing guide

## Evidence levels

Use these procedures for `Scripts/Blender/blender-comfy-cloud/`. Checklists are procedures, not results. Record the date, source version/commit, environment, exact command or steps, observed outcome, and evidence location.

Keep these levels separate:

1. Static source, package-content, and host-side import checks.
2. Offline automated tests with `bpy` and transports replaced by test doubles.
3. Interactive Blender UI, installation, and import acceptance.
4. Real Cloud or local backend execution.
5. Security, performance, and user acceptance.

A pass at one level does not establish the next. Cloud execution may incur charges and requires separate authorization.

## Setup

Use Blender 4.2 or newer and a clean profile for installation acceptance. Resolve repository paths through `AI_WORKSPACE`:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
cd "$AI_WORKSPACE/Scripts/Blender/blender-comfy-cloud"
```

Set `COMFY_CLOUD_API_KEY` only for an authorized Cloud check. For local checks, start the intended ComfyUI independently and use a trusted loopback URL. Use a reviewed, connected API-format workflow compatible with the selected backend and expected output. No accepted Blender workflow catalog substitutes for this prerequisite.

## Host-side checks

### Runner and shell syntax

```bash
bash -n test_addon.sh
bash test_addon.sh
```

The runner checks:

- The exact six-file `blender_comfy_cloud/` payload and the project/package READMEs.
- Python syntax for every packaged module without creating bytecode caches.
- Package-local facade imports and bridge bootstrap behavior.
- Host-side import of the bridge, facade, and transports without executing `__init__.py` or requiring `bpy`.
- Cloud/local facade construction without network requests and selected source contracts.

The runner exposes failures and returns a nonzero status. It does **not** run unit tests, register the add-on, contact a backend, build a ZIP, or prove GLB import.

### Direct syntax check

The runner already performs this check. To run it independently without cache files:

```bash
python3 - <<'PY'
from pathlib import Path

package = Path("blender_comfy_cloud")
for source in sorted(package.glob("*.py")):
    compile(source.read_text(encoding="utf-8"), str(source), "exec")
    print(f"Syntax OK: {source}")
PY
```

### Vendored-client synchronization

Run the comparison commands in the [development guide](blender-comfy-cloud-development-guide.md#vendored-client-synchronization) from the workspace root. Cloud and local transports must match their canonical shared originals; only the facade's two relative imports may differ.

### ZIP manifest validation

After deliberately building an archive with the packaged README's procedure, inspect it without extracting executable content:

```bash
python3 - <<'PY'
from zipfile import ZipFile

expected = {
    f"blender_comfy_cloud/{name}"
    for name in (
        "__init__.py",
        "comfy_cloud_bridge.py",
        "comfy_cloud_client.py",
        "comfy_execution_client.py",
        "local_comfyui_client.py",
        "README.md",
    )
}
with ZipFile("blender-comfy-cloud-0.2.1.zip") as archive:
    assert set(archive.namelist()) == expected
    assert archive.testzip() is None
print("Archive manifest and CRC checks passed.")
PY
```

This validates archive structure only. Installation and runtime acceptance remain separate. No distributable ZIP is produced by the static runner.

### Automated tests

No maintained `tests/` directory currently exists. Do not report a passing discovery run or coverage percentage. If a suite is introduced, run:

```bash
python3 -m unittest discover -s tests -v
```

With `coverage` intentionally installed:

```bash
python3 -m coverage run -m unittest discover -s tests
python3 -m coverage report
```

Tests should cover backend/operator/facade argument agreement, worker result events, workflow rejection, loopback validation on every request path, credential isolation, companion mappings, cancellation, binary GLB parsing, and credential-free provenance. They must not make network requests.

## Interactive Blender acceptance

### Installation and controls

1. Build the six-file ZIP, install it in a clean Blender profile, and enable **Comfy Cloud Dual-Backend**.
2. Open **3D View → Sidebar (N) → Comfy Cloud** and confirm registration without errors.
3. Switch between **Comfy Cloud** and **Local**. Verify through a later authorized submission that the selected backend is actually used.
4. Confirm backend and local URL controls remain visible in version 0.2.1; only connection testing is disabled for Cloud.
5. Close and reopen Blender to observe persistence rather than assuming it.

Test URL validation without submitting jobs:

| Case | Expected result |
|---|---|
| `http://127.0.0.1:8188` | Accepted by validation; connectivity depends on the server |
| `http://localhost:<configured-port>` | Accepted by validation |
| Trusted `https://127.0.0.1:<configured-port>` | Accepted by validation; TLS determines connectivity |
| Non-loopback host | Rejected before connection |
| Credentials, query, or fragment | Rejected |
| Malformed URL or unsupported scheme | Rejected |

Verify that the direct `/system_stats` connection-test operator applies the same loopback validation as the packaged local client. Do not treat URL acceptance as a successful connection.

### Workflow and input selection

1. Select a reviewed, connected API-format workflow intended for the chosen backend; confirm editor-format JSON is rejected.
2. Select a valid required PNG, JPEG, or WEBP input; verify unsupported and missing inputs are rejected.
3. Enable seed mapping only with a valid companion and confirm the exact mapped node/input receives the requested value.
4. Select a writable output directory and confirm downloads go only there.

API-shaped or disconnected JSON is not a generation fixture. Validate nodes, models, mappings, and outputs against the selected backend.

## Backend execution acceptance

Run Cloud and local separately. Preserve backend, workflow hash, job ID, output paths, timestamps, and sanitized errors.

### Cloud

With explicit authorization:

1. Submit once and confirm the returned job ID and selected backend.
2. Observe status updates while Blender remains interactive.
3. Retrieve the expected output and inspect provenance.
4. Separately request cancellation and record the actual response.
5. Exercise a controlled failure; confirm no local fallback or blind retry.

### Local

1. Test the configured validated loopback server and submit a local-compatible workflow.
2. Verify the local URL reaches the worker and the returned prompt/job ID is displayed.
3. Retrieve output using the facade's actual output-descriptor API and inspect provenance.
4. Confirm local cancellation is reported unsupported and no server-wide `/interrupt` or Cloud fallback occurs.
5. Stop or misconfigure the server and confirm the failure remains local without blind retry.

## GLB import and scene preservation

1. Create marker objects and record selection and active object.
2. Import a trusted GLB and confirm a new **AI Generated** collection is used without deliberately deleting existing objects.
3. Verify prior selection and active object restoration.
4. Inspect geometry, scale, orientation, topology, UVs, materials, textures, and visual quality.
5. Confirm the `.blend` file is not auto-saved.
6. Test malformed headers, binary version fields, empty/oversized/non-GLB files, and importer failures. Record partial objects left for inspection.

## Acceptance record

```text
Date:
Source version/commit:
Blender and Python versions:
Backend and server/model scope:
Workflow path and SHA-256:
Authorization (for paid execution):
Check or procedure:
Observed result:
Job ID/output/evidence path:
Reviewer:
Remaining limitations:
```

Create a dated record only for executed checks. Track current gaps in the [status summary](blender-comfy-cloud-status.md) and future work in the [application plan](../Workflows/blender-development-plan.md).
