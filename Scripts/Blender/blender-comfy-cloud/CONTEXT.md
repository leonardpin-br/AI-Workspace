# Blender Comfy Cloud Plugin Development Context

This file contains the essential context for developing the Blender Comfy Cloud plugin. Use this context when loading information for Blender-related plugin development tasks.

---

## Essential Skills

### 1. Professional Code (Always Load)
**Path:** `Shared-Skills/professional-code/SKILL.md`
**Purpose:** Coding standards, best practices, workspace conventions

**Key Sections to Load:**
- Script safety and validation
- Workspace-relative paths (AI_WORKSPACE)
- Idempotent operations
- Failure handling
- Verification procedures

### 2. Blender Design Skill (Always Load)
**Path:** `Shared-Skills/blender-design/SKILL.md`
**Purpose:** Blender MCP operations, bpy API usage, scene management

**Key Sections to Load:**
- Blender MCP tool schemas
- bpy API best practices
- Scene preservation rules
- Non-destructive operations

---

## Workspace Context

### Application Configuration
**Path:** `Config/Applications/Blender/configuration.md`
**Contains:** Installation requirements, MCP tool setup, environment variables

### File Formats
**Path:** `Config/Applications/Blender/file-formats.md`
**Contains:** Supported file types, 3D formats, import/export formats

### Automation Rules
**Path:** `Config/Common/automation.md`
**Contains:** Testing rules, verification procedures, batch processing

---

## Plugin Architecture

### Existing Plugin Structure
**Path:** `Scripts/Blender/blender-comfy-cloud/`
**Contains:**
- `comfy_cloud_bridge.py` — Main plugin logic
- `cloud_workflows.py` — Cloud workflow management
- `tests/` — Unit and integration tests

### Blender Plugin Guidelines
**Path:** `Documentation/Architecture/comfy-cloud-integration.md`
**Contains:** Plugin architecture patterns, integration rules

---

## MCP Tools Available

### Scene Operations
- `blender-mcp__blender_scene` — Scene inspection and manipulation
- `blender-mcp__blender_object` — Object operations (create, modify, delete)
- `blender-mcp__blender_material` — Material and shader operations
- `blender-mcp__blender_animation` — Animation keyframe operations

### Rendering Operations
- `blender-mcp__blender_render` — Render operations
- `blender-mcp__blender_export` — Export to various formats

### Critical Rules
- **DO:** Preserve editable `.blend` project files
- **DO:** Inspect current scene before modifications
- **DO:** Preserve unrelated objects, collections, materials, animation
- **DO:** Prefer editable and non-destructive operations
- **DO NOT:** Restart Blender automatically for MCP problems
- **DO NOT:** Execute untrusted Blender Python scripts

---

## Development Workflow

### 1. Planning Phase
- Review `Documentation/Workflows/blender-development-implementation-plan.md`
- Identify target workflows from `Workflows/Comfy-Cloud/Blender/`
- Check `Workflows/Comfy-Cloud/manifest.v1.json` for execution state

### 2. Implementation Phase
- Use compressed context templates from `Config/Common/context-compression.md`
- Load full skill only for complex operations
- Write tests in `Scripts/Blender/blender-comfy-cloud/tests/`

### 3. Testing Phase
- Run unit tests locally
- Test with manual Cloud UI import first
- Generate authorized test assets
- Verify outputs visually (3D renders) and technically

### 4. Documentation Phase
- Record model, settings, input/output hashes
- Document reviewer disposition
- Update workflow manifest with execution state

---

## Quick Reference

### Token Budget Guidelines
- **Minimal (<2K):** Simple file operations, format checking
- **Standard (5-15K):** Plugin development, most tasks
- **Deep (20-50K):** Complex integration, model evaluation

### Cost Optimization
- Ollama Cloud: Favor minimal/standard context
- Comfy Cloud: Standard context; deep only for model evaluation

### Document Authority
1. Policies (mandatory)
2. Procedures (approved)
3. Architecture (current implementation)
4. Plans (intended work)
5. Proposals (candidate)
6. Run records (evidence only)

### What NOT to Load
- GUI automation when MCP operations available
- Multiple Blender skills simultaneously
- Benchmark data unless testing models
- Historical content as active guidance

---

## Recent Changes

### 2026-12-28
- Updated context loading guidelines in Home.md
- Added context-summary.md and context-compression.md
- Updated persistent-instructions.md with web search policy

---

## Notes

This context template balances cost efficiency with development excellence. Use compressed context for familiar tasks, full skills for complex operations. Always verify results and preserve user documents. 3D operations should always be visually verified when possible.
