# Blender Comfy Cloud Dual-Backend Plugin Architecture

**Status:** Stage 1 Foundation Complete  
**Reviewed:** 2027-01-01  
**Scope:** Dual-backend execution and 3D asset handoff

---

## 1. Purpose and Scope

The Blender 3 plugin generates 3D assets via either Comfy Cloud (hosted API) or local ComfyUI (loopback server), with explicit backend selection. Generated GLB assets are imported into Blender's scene without replacing existing content.

### Key Principles

1. **Explicit backend selection**: Users choose between Cloud and local execution
2. **No automatic fallback**: Local failures remain local; never convert to Cloud
3. **Non-destructive**: Existing scene content is preserved
4. **Shared facade**: Uses `ComfyExecutionClient` for common execution operations
5. **Provenance tracking**: Records job details without credentials

---

## 2. Runtime Components

| Component | Responsibility |
|-----------|----------------|
| `__init__.py` | Blender add-on registration, UI panel, property groups, operators |
| `comfy_cloud_bridge.py` | Execution bridge, workflow validation, GLB import, provenance tracking |
| `comfy_execution_client.py` | Shared facade for Cloud and local execution operations |
| `comfy_cloud_client.py` | Hosted API client (packaged separately) |
| `local_comfyui_client.py` | Local server client (packaged separately) |

### Component Responsibilities

- **`__init__.py`**: 
  - Registers Blender addon classes
  - Creates UI panel in 3D View sidebar
  - Manages property groups for user configuration
  - Handles operator execution

- **`comfy_cloud_bridge.py`**:
  - Builds API requests for Cloud and local backends
  - Validates workflow format (API format only)
  - Submits jobs via shared facade
  - Polls job status
  - Downloads outputs
  - Validates GLB files
  - Imports into new collection
  - Creates provenance text blocks

- **`comfy_execution_client.py`**:
  - Provides unified interface for both backends
  - Validates backend configuration
  - Manages upload, submit, wait, download, cancel operations
  - Enforces backend-specific limitations

---

## 3. Execution Facade Contract

The `ComfyExecutionClient` requires explicit backend selection:

```python
client = ComfyExecutionClient(backend="cloud", api_key="...")
# OR
client = ComfyExecutionClient(backend="local", url="http://127.0.0.1:8188")
```

### Common Surface

| Method | Description | Cloud | Local |
|--------|-------------|-------|-------|
| `backend` | Selected backend identifier | `cloud` | `local` |
| `supports_uploads` | PNG/JPEG/WEBP upload support | ✓ | ✓ |
| `supports_cancellation` | Job-scoped cancellation | ✓ | ✗ |
| `upload_bytes` | Upload image data | Yes | Yes |
| `submit` | Submit workflow graph | Yes | Yes |
| `wait_for_job` | Poll job status | Yes | Yes |
| `download_output_bytes` | Retrieve output | Yes | Yes |
| `cancel_job` | Cancel job | Yes | Raises error |

### Backend-Specific Behavior

**Cloud:**
- Uses `ComfyCloudClient` for transport
- HTTPS connection to `cloud.comfy.org`
- Job-scoped cancellation via API
- Requires API key from environment variable

**Local:**
- Uses `LocalComfyUIClient` for transport
- HTTP connection to loopback URL
- No job-scoped cancellation (server-wide `/interrupt`)
- No API key required
- URL configurable by user

---

## 4. Dialog State Management

### Property Groups

**`ComfyCloudProperties`** stores:
- `backend`: EnumProperty (`cloud` or `local`)
- `local_base_url`: StringProperty (default: `http://127.0.0.1:8188`)
- `workflow_path`: StringProperty (FILE_PATH subtype)
- `source_image`: StringProperty (FILE_PATH subtype)
- `output_directory`: StringProperty (DIR_PATH subtype)
- `use_seed`: BoolProperty
- `seed`: IntProperty (0 to 2^31-1)
- `status`: StringProperty
- `job_id`: StringProperty

### UI Operators

**`COMFY_OT_run`**:
- Validates configuration
- Submits job via backend-specific client
- Starts threaded worker
- Updates status

**`COMFY_OT_cancel`**:
- Requests cooperative cancellation
- Cloud: Calls `client.cancel_job()`
- Local: Reports unsupported

**`COMFY_OT_test_local_url`**:
- Tests local server connectivity
- Sends GET request to `/system_stats` endpoint
- Validates response contains expected data
- Reports success/failure

---

## 5. Workflow and Catalog Separation

### Cloud Workflows

Cloud workflow selection includes:
- Saved Cloud workflows (if available)
- Workspace catalogs (`Workflows/Comfy-Cloud/Blender/`)
- Bundled workflows
- Shared manifests

### Local Workflows

Local workflow selection includes:
- Workspace catalogs (`Workflows/ComfyUI-Local/Blender/`)
- Bundled workflows
- Shared manifests

**No cross-contamination**: Cloud workflows are not available for local execution and vice versa.

---

## 6. Job Lifecycle

```
draft → authorized → submitted → queued/running → succeeded|failed → retrieved → reviewed
```

### State Transitions

- **draft**: Initial state after workflow selection
- **authorized**: Inputs validated, consent obtained
- **submitted**: Job submitted to backend
- **queued/running**: Job executing on backend
- **succeeded/failed**: Job completed
- **retrieved**: Output downloaded
- **reviewed**: User inspected and approved

### Cancellation

- **Cloud**: Job-scoped cancellation supported
- **Local**: Not supported; server-wide interrupt only

---

## 7. Import Behavior

### Collection Management

1. Create new collection named "AI Generated"
2. Link collection to current scene
3. Import GLB into collection
4. Preserve existing objects

### Selection Restoration

Before import:
- Save selected objects
- Save active object

After import:
- Deselect all objects
- Restore previously selected objects
- Set previously active object as active

### GLB Validation

- File suffix must be `.glb` (case-insensitive)
- File must be non-empty
- Must have valid glTF 2 binary header
- Maximum size: 100 MB

---

## 8. Provenance Tracking

A new text block records:

```text
Comfy [Backend] - [Job ID]
Workflow: [path]
SHA-256: [hash]
Backend: [Cloud/Local]
Submitted: [timestamp]
Downloaded:
  - [path1]
  - [path2]
Imported:
  - [object1]
  - [object2]
Notes:
  - [any notes]
```

**Credentials are never recorded.**

---

## 9. Security Boundaries

### Credential Management

- API key read only from `COMFY_CLOUD_API_KEY` environment variable
- No UI fields for credentials
- No persistence in `.blend`, JSON, logs, or source
- Local backend never uses Cloud API key

### URL Validation

Local URLs must:
- Use HTTP or HTTPS protocol
- Be loopback addresses only (`127.0.0.1`, `localhost`, `::1`)
- Not contain credentials
- Not contain query parameters or fragments

### File Validation

- Workflow JSON: API format only (object keyed by node ID)
- Source images: PNG/JPEG/WEBP only
- Outputs: GLB only for import (others downloaded but not imported)

### Trusted Sources

Only import GLB files from:
- Workflows you trust
- Verified sources
- Reviewed workflows

---

## 10. Threading Model

### Worker Thread

- Runs in background thread
- Handles job submission and polling
- Does not block Blender UI
- Posts status updates to main thread

### Main Thread

- UI updates
- Blender operations (import, etc.)
- User input handling

### Synchronization

- `_STATE` dictionary tracks worker state
- Events posted to worker via `queue_event()`
- Status updates via `event_loop()` timer

---

## 11. File Structure

```
Scripts/Blender/blender-comfy-cloud/
├── __init__.py                    # Plugin UI and operators
├── comfy_cloud_bridge.py         # Shared facade integration
├── README.md                      # User documentation
├── CONTEXT.md                     # Developer context
├── DEVELOPMENT_PLAN.md            # Development roadmap
├── DEVELOPMENT.md                 # Status documentation
└── tests/
    ├── __init__.py               # Test suite loader
    ├── test_addon.py             # Add-on registration tests
    └── test_bridge.py            # Bridge validation tests

Scripts/Common/comfy-cloud-client/
├── comfy_cloud_client.py         # Cloud API client
├── comfy_execution_client.py     # Shared execution facade
└── local_comfyui_client.py       # Local server client
```

---

## 12. Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `AI_WORKSPACE` | Yes | Path to AI workspace directory |
| `COMFY_CLOUD_API_KEY` | No (Cloud only) | Comfy Cloud API key |

### Setting Environment Variables

**Linux/macOS:**
```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
export COMFY_CLOUD_API_KEY="your-key"
blender
```

**Windows:** Set in system environment variables or batch file before launching Blender.

---

## 13. Output Directories

| Directory | Purpose | Default |
|-----------|---------|---------|
| `Exports/Blender/` | Downloaded outputs | `$AI_WORKSPACE/Exports/Blender/` |
| `Scripts/Blender/` | Add-on scripts | `$AI_WORKSPACE/Scripts/Blender/` |
| `Workflows/Comfy-Cloud/Blender/` | Cloud workflow catalogs | `$AI_WORKSPACE/Workflows/Comfy-Cloud/Blender/` |
| `Workflows/ComfyUI-Local/Blender/` | Local workflow catalogs | `$AI_WORKSPACE/Workflows/ComfyUI-Local/Blender/` |

---

## 14. Limitations

1. **GLB-only output**: Only `.glb` files are imported
2. **No auto-save**: Add-on never auto-saves `.blend` projects
3. **No local cancellation**: ComfyUI's `/interrupt` is server-wide
4. **Editor format rejected**: Only API-format workflows accepted
5. **Threaded execution**: Status updates via timer, not real-time
6. **No model selection**: Workflows must include model selection

---

## 15. Testing Strategy

### Offline Tests

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q __init__.py comfy_cloud_bridge.py
```

### Test Coverage

- Configuration validation
- Workflow format validation
- Source image handling
- Companion file mapping
- Worker lifecycle
- Cancellation behavior
- GLB validation
- Provenance tracking

### Live Acceptance

1. Manual Cloud UI import first
2. Generate authorized test assets
3. Visual verification (3D renders)
4. Technical verification (scale, topology, UVs)

---

## 16. Future Enhancements

1. **Workflow presets**: Pre-configured workflows for common tasks
2. **Model library**: Browser for available models
3. **Batch processing**: Generate multiple variations
4. **Texture generation**: Create surface textures
5. **Material generation**: Develop PBR materials
6. **Multi-view reconstruction**: Reconstruct from multiple images
7. **Depth extraction**: Extract depth maps for 3D generation
8. **Object segmentation**: Generate segmented masks

---

## 17. References

- [Comfy Cloud Integration Architecture](comfy-cloud-integration.md)
- [GIMP Plugin Architecture](gimp-comfy-cloud-plugin.md)
- [Local Integration Status](../Development/local-comfyui-integration.md)
- [Local Server Configuration](../Development/COMFY_LOCAL_SERVER_FIX.md)

---

**Document Version:** 1.0  
**Last Updated:** 2027-01-01  
**Next Review:** TBD
