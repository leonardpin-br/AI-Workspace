# Blender Comfy Cloud Plugin Development Context

This file contains essential context for developing the Blender Comfy Cloud plugin.

---

## Essential Skills

### 1. Professional Code (Always Load)
**Purpose:** Coding standards, best practices, workspace conventions

**Key Sections:**
- Script safety and validation
- Workspace-relative paths (AI_WORKSPACE)
- Idempotent operations
- Failure handling
- Verification procedures

### 2. Blender Design Skill (Always Load)
**Purpose:** Blender MCP operations, bpy API usage, scene management

**Key Sections:**
- Blender MCP tool schemas
- bpy API best practices
- Scene preservation rules
- Non-destructive operations

---

## Plugin Architecture

### Stage 1: AI-Assisted Asset Creation (Current Focus)

**Goal:** Build the native Blender plugin foundation with dual-backend support

**Tasks:**
- [x] Create plugin foundation with shared facade
- [x] Implement explicit Cloud/local backend selection
- [x] Add workflow validation (API format only)
- [x] Add GLB import into new collection
- [x] Add provenance tracking
- [x] Add offline unit tests
- [ ] Add reviewed image-to-3D and text-to-3D workflows
- [ ] Add multi-view reconstruction with validation
- [ ] Add texture creation and material workflows

**Deliverables:**
- Purpose-built plugin at `Scripts/Blender/blender-comfy-cloud/`
- Shared facade integration using `ComfyExecutionClient`
- Offline test suite
- Stage 1 workflow validation

---

## Development Guidelines

### Workspace Context
- **AI_WORKSPACE**: Set in Blender's environment
- **Exports**: `$AI_WORKSPACE/Exports/Blender/`
- **Client**: `$AI_WORKSPACE/Scripts/Common/comfy-cloud-client/`

### Environment Variables
- **AI_WORKSPACE**: Workspace root directory
- **COMFY_CLOUD_API_KEY**: Required for Cloud backend only

### Backend Selection
- **Cloud**: `ComfyExecutionClient(backend="cloud", api_key=...)`
- **Local**: `ComfyExecutionClient(backend="local")`
- **No autodetection**: Explicit selection required
- **No fallback**: Local failures remain local

### Workflow Format
- **API format only**: Object keyed by node ID
- **Reject editor format**: Arrays with metadata
- **Validate**: Node IDs, class types, inputs, links

### Import Behavior
- **New collection**: "AI Generated"
- **Preserve scene**: No deletion of existing objects
- **Restore selection**: Prior selection and active object
- **GLB only**: `.glb` suffix required

---

## MCP Tools Available

### Scene Operations
- `blender-design__get_scene_info` — Scene inspection
- `blender-design__look` — Visual rendering
- `blender-design__execute_blender_code` — Python API

### Critical Rules
- **DO:** Preserve editable `.blend` project files
- **DO:** Inspect current scene before modifications
- **DO:** Preserve unrelated objects, collections, materials, animation
- **DO:** Prefer editable and non-destructive operations
- **DO NOT:** Restart Blender automatically for MCP problems
- **DO NOT:** Execute untrusted Blender Python scripts

---

## Testing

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

### Live Acceptance
- Manual Cloud UI import first
- Generate authorized test assets
- Visual verification (3D renders)
- Technical verification (scale, topology, UVs)

---

## Token Budget Guidelines

| Task Type | Tokens |
|-----------|--------|
| Simple file operations | <2K |
| Plugin development | 5-15K |
| Complex integration | 20-50K |

---

## Recent Changes

### 2026-12-29
- Implemented dual-backend foundation using `ComfyExecutionClient`
- Added explicit Cloud/local backend selection
- Added workflow validation (API format only)
- Added GLB import into new collection
- Added provenance text block tracking
- Added offline unit tests
- Added comprehensive README documentation

---

## Next Steps

1. **Stage 1 Complete**: Foundation and validation implemented
2. **Stage 2 Planning**: Depth extraction, object segmentation, environment creation
3. **Stage 3 Planning**: Animation, video-to-3D, scene variations

**Dependencies:**
- Phase 2 shared facade complete
- Per-workflow model, node, license, resource, and execution review
- Real application-level acceptance in addition to offline tests
