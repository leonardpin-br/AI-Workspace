# Blender Comfy Cloud Dual-Backend Plugin

**Version:** 0.2.1  
**Blender:** 4.2+  
**Status:** Backend Selection Fix Complete

A Blender 4.2+ add-on that generates 3D assets via either **Comfy Cloud** (hosted API) or **local ComfyUI** (loopback server), with explicit backend selection and no automatic fallback.

---

## Overview

This plugin provides:

- **Dual backend support**: Choose Comfy Cloud or local ComfyUI explicitly
- **No automatic fallback**: Local failures are reported as local failures, never converted to paid Cloud submissions
- **Non-destructive workflow**: Generated assets are imported into a new "AI Generated" collection; existing scene content is preserved
- **Provenance tracking**: Records workflow hash, job ID, backend, and output paths in Blender text blocks
- **Threaded execution**: Job submission and polling runs in a background thread; Blender UI remains responsive

### Production Principle

Generated 3D assets are **starting materials only**, not production-ready geometry. This plugin preserves Blender's conventional geometry, materials, lighting, and rendering pipeline. Professional modeling, retopology, UV mapping, rigging, materials, and rendering remain explicit review/refinement steps.

### What to Review

After importing generated assets:
- **Topology**: Check for non-manifold edges, degenerate faces, excessive polygon counts
- **Scale**: Verify object scale, axis orientation, and pivot points
- **UVs**: Inspect seams, overlaps, distortion, and texture resolution
- **Materials**: Review glTF PBR material compatibility with Blender shaders
- **Deformation**: Assess suitability for rigging and subdivision
- **Visual quality**: Render with your production lighting setup

---

## Requirements

- **Blender**: 4.2 or newer with built-in glTF/glTF-IO importer
- **Shared client**: `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py` at `$AI_WORKSPACE/Scripts/Common/comfy-cloud-client/`
- **Environment variables** (set in Blender's process):
  - `AI_WORKSPACE`: Path to AI workspace directory
  - `COMFY_CLOUD_API_KEY`: Comfy Cloud API key (required for Cloud backend only)

### Setting Environment Variables

**Linux/macOS:**
```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
export COMFY_CLOUD_API_KEY="your-key"
```

**Windows:**
```cmd
set AI_WORKSPACE=C:\path\to\AI-Workspace
set COMFY_CLOUD_API_KEY=your-key
```

---

## Backend Selection Fix (v0.2.1)

### Issue Fixed

**Problem:** When selecting the Comfy Cloud backend, the entire UI appeared broken because the Local ComfyUI Server section was hidden, causing most interface elements to disappear.

**Solution:** All UI elements are now always visible regardless of backend selection. Only the "Test Local Server" button is disabled when Cloud backend is selected.

### UI Behavior

**With Cloud Backend (Default):**
- Backend dropdown shows "Comfy Cloud"
- Local server URL field is visible (shows default value)
- Test button is disabled (grayed out)
- All workflow fields are accessible

**With Local Backend:**
- Backend dropdown shows "Local"
- Local server URL field is visible and editable
- Test button is enabled
- All workflow fields are accessible

### Quick Test

1. Open Blender and enable the add-on
2. Open the sidebar (N) and click "Comfy Cloud"
3. Verify you see:
   - Backend dropdown with both options
   - Local server URL field (always visible)
   - All workflow fields (workflow, images, output directory, seed)
   - Run and Cancel buttons
4. Switch between backends to verify the UI remains intact

For detailed instructions, see [`Documentation/FIXES/backend-selection-fix.md`](../../Documentation/FIXES/backend-selection-fix.md).

---
blender
```

**Windows:** Configure the same variables for the process that launches Blender (e.g., in batch file or system environment variables).

---

## Installation

1. Keep `__init__.py`, `comfy_cloud_bridge.py`, and this directory together
2. In Blender: **Edit > Preferences > Add-ons > Install**
3. Select the `blender-comfy-cloud` directory or ZIP file
4. Enable **Comfy Cloud Dual-Backend** in the add-ons list
5. Open **3D View > Sidebar (press N) > Comfy Cloud**

---

## Execution Backend Selection

The plugin requires explicit backend choice via a dropdown menu in the sidebar panel:

| Backend | Description | Requirements |
|---------|-------------|--------------|
| **Comfy Cloud** | Hosted Comfy Cloud API | `COMFY_CLOUD_API_KEY` environment variable |
| **ComfyUI Local** | Loopback ComfyUI server | Running ComfyUI at configurable URL |

**No automatic fallback occurs.** Local execution failures remain local failures and are never converted to Cloud submissions.

---

## Local ComfyUI Server Configuration

The plugin allows you to configure and test your local ComfyUI server:

### Configuration Steps

1. **Open the Comfy Cloud panel** in Blender's 3D View sidebar
2. **Find the "Local ComfyUI Server" section** at the top of the panel
3. **Configure the URL** (default: `http://127.0.0.1:8188`)
4. **Test the connection** by clicking the checkmark button

### Supported URL Formats

- Default: `http://127.0.0.1:8188`
- With hostname: `http://localhost:8188`
- Different port: `http://127.0.0.1:3000`
- With custom path: `http://127.0.0.1:8188/comfyui`

### Connection Testing

Click the checkmark button to test your local server connection. The button will show:
- Success message with ComfyUI version (if available)
- Error message if connection fails

---

## Workflow Preparation

1. **Create/edit a workflow** in Comfy Cloud web UI or local ComfyUI
2. **Export in API format** (not editor/canvas format):
   - API format: Object keyed by node ID, each node has `class_type` and `inputs`
   - Editor format: Array of nodes with metadata (rejected)
3. **Save as JSON file** in your workspace
4. **Optional**: Create companion file for seed mapping (see below)

### Companion File Format

For `my-model.json`, place `my-model.options.json` beside it:

```json
{
  "source_image": {"node_id": "12", "input": "image"},
  "seed": {"node_id": "7", "input": "seed"}
}
```

- `node_id`: String or integer (converted to string key in API JSON)
- `input`: The input field name on the target node
- `source_image` required when **Source Image** is selected in the panel
- `seed` required when **Set seed** is enabled

Example workflow fragments:
```json
{
  "12": {"class_type": "LoadImage", "inputs": {"image": "placeholder.png"}},
  "7": {"class_type": "KSampler", "inputs": {"seed": 0}}
}
```

---

## Usage

1. **Choose backend**: Select execution backend in the dropdown:
   - **Comfy Cloud**: Uses hosted API (requires `COMFY_CLOUD_API_KEY`)
   - **ComfyUI Local**: Uses local loopback server (no API key needed)
2. **Select workflow JSON**: Browse to your API-format workflow file
3. **Optional source image**: Choose PNG/JPEG/WEBP image file
4. **Optional output directory**: Defaults to `$AI_WORKSPACE/Exports/Blender`
5. **Optional seed**: Enable "Set seed" and enter integer (0 to 2^31-1)
6. **Click "Run Workflow"**: Submit once; completed GLBs import through the timer
7. **Monitor status**: Check job ID and status in the panel
8. **Cancel (optional)**: Cooperative cancellation (Cloud only; local reports unsupported)

### Cancel Behavior

- **Before submission**: Prevents submission
- **After submission**: Requests cooperative cancellation
  - Cloud: Waits for Cloud confirmation
  - Local: Reports unsupported (no job-scoped cancellation in ComfyUI)
- **Timeout/connection loss**: Does not prove job stopped; inspect backend before manual retry

---

## Import Behavior

### GLB Validation

- Must have `.glb` suffix
- Must be non-empty
- Must have consistent glTF 2 binary header
- Maximum size: 100 MB

### Import Process

1. Valid GLBs are imported with `bpy.ops.import_scene.gltf`
2. Imported into a newly created collection named "AI Generated"
3. Existing objects are **not deleted or replaced**
4. Prior selected objects and active object are **restored**
5. Import failures are reported; partially imported objects remain for inspection

### Provenance Text Block

A new text block records:
- Backend type (Cloud/Local)
- Job ID
- Workflow path
- Workflow SHA-256 hash
- Downloaded output paths
- Per-file import outcome

**Credentials are never recorded.**

---

## UI Panel Layout

```
┌─────────────────────────────────────────┐
│ Comfy Cloud                             │
│                                          │
│ Local ComfyUI Server:                   │
│ http://127.0.0.1:8188  [✓ Test]        │
│                                          │
│ Execution backend: [cloud ▼]            │
│                                          │
│ Workflow JSON: [Browse...]              │
│ Source image: [Browse...]               │
│ Output directory: [/Exports/Blender]    │
│ Set seed: [ ] Seed: [0]                 │
│                                          │
│ [▶ Run Job]  [⏹ Cancel]                 │
│                                          │
│ Status: Ready; no job submitted.        │
│ Job:                                    │
└─────────────────────────────────────────┘
```

---

## Security and Privacy

- **Credentials**: Read only from `COMFY_CLOUD_API_KEY` environment variable
- **No UI fields**: API key is never exposed in UI or properties
- **No persistence**: Keys are never saved in `.blend`, JSON, logs, or source
- **Workflow data**: Submitting sends workflow JSON and source images to the backend
- **Trusted sources**: Only import GLBs from sources and workflows you trust

---

## Output Directory

By default, outputs go to `$AI_WORKSPACE/Exports/Blender/`. You can customize this in the panel.

---

## Offline Verification

Run unit tests without Blender or credentials:

```bash
cd /home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud
python3 -m unittest discover -s tests -v
python3 -m compileall -q blender_comfy_cloud/__init__.py comfy_cloud_bridge.py
```

Tests mock the shared client and `bpy`, exercising configuration, validation, worker lifecycle, and cancellation behavior.

---

## Architecture

```text
Blender UI (Sidebar)
        |
        v
ComfyCloudProperties (workflow, image, seed, backend)
        |
        v
COMFY_OT_run (Operator)
        |
        v
BridgeController (threaded worker)
        |
        v
ComfyExecutionClient (shared facade)
        |-- cloud --> ComfyCloudClient --> https://cloud.comfy.org
        |
        +-- local --> LocalComfyUIClient --> configurable URL
```

- **Explicit backend**: Selected at runtime; no autodetection
- **Separate catalogs**: Cloud and local workflows are independent
- **No fallback**: Local failure is reported as local failure
- **Provenance**: Backend, job ID, workflow hash, outputs always recorded

---

## Limitations

- **GLB-only output**: Only `.glb` files are imported; other formats are downloaded but not imported
- **No auto-save**: The add-on never auto-saves your `.blend` project
- **No local cancellation**: ComfyUI's `/interrupt` is server-wide, not job-scoped
- **Editor format rejected**: Only API-format workflows are accepted
- **Threaded execution**: Job status updates via timer; not real-time

---

## Troubleshooting

### "AI_WORKSPACE is not set"
Set the `AI_WORKSPACE` environment variable in Blender's process and restart.

### "COMFY_CLOUD_API_KEY is not set"
Set the `COMFY_CLOUD_API_KEY` environment variable for Cloud backend usage.

### "Workflow is editor format, not API format"
Export your workflow in API format from Comfy Cloud or ComfyUI.

### "Failed to load shared client"
Ensure `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py` exists and is accessible from `AI_WORKSPACE`.

### "Job timed out"
Check the backend status before retrying. Local timeouts may indicate the server is unresponsive.

### "Connection test failed"
- Verify your local ComfyUI server is running
- Check that the URL is correct and accessible
- Ensure no firewall is blocking the connection

---

## Production Workflow

1. **Generate starting assets** with this plugin
2. **Review** topology, scale, UVs, materials
3. **Refine** using Blender's conventional tools
4. **Save** your edited `.blend` project explicitly
5. **Preserve** generated originals for future reference

---

## Development

See `DEVELOPMENT_PLAN.md` for the full development roadmap and implementation details.

---

## License

This plugin is part of the AI Design Workspace. See the workspace LICENSE file for terms.

---

## Support

For issues, questions, or contributions, please refer to the workspace documentation or contact the AI Workspace development team.
