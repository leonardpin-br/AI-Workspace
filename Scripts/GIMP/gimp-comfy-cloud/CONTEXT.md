# GIMP Comfy Cloud Plugin Development Context

This file contains the essential context for developing the GIMP Comfy Cloud plugin. Use this context when loading information for GIMP-related plugin development tasks.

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

### 2. GIMP Design Skill (Always Load)
**Path:** `Shared-Skills/gimp-design/SKILL.md`
**Purpose:** GIMP MCP operations, layer handling, image inspection

**Key Sections to Load:**
- MCP tool schemas and operations
- Layer management rules
- Image inspection procedures
- Failure handling for GIMP operations

---

## Workspace Context

### Application Configuration
**Path:** `Config/Applications/GIMP/configuration.md`
**Contains:** Installation requirements, MCP tool setup

### File Formats
**Path:** `Config/Applications/GIMP/file-formats.md`
**Contains:** Supported file types, import/export formats

### Automation Rules
**Path:** `Config/Common/automation.md`
**Contains:** Testing rules, verification procedures, batch processing

---

## Plugin Architecture

### Existing Plugin Structure
**Path:** `Scripts/GIMP/gimp-comfy-cloud/`
**Contains:**
- `comfy_cloud.py` — Main plugin logic
- `workflows.json` — ComfyUI workflow definitions
- `tests/` — Unit and integration tests

### GIMP Plugin Guidelines
**Path:** `Documentation/Architecture/gimp-comfy-cloud-plugin.md`
**Contains:** Plugin architecture patterns, integration rules

---

## MCP Tools Available

### Layer Operations
- `gimp-mcp__gimp_layer` — Layer creation, modification, deletion
- `gimp-mcp__gimp_selection` — Selection operations
- `gimp-mcp__gimp_tool` — Tool activation and parameters

### Image Operations
- `gimp-mcp__gimp_image` — Image inspection, manipulation
- `gimp-mcp__gimp_filter` — Filter applications

### Critical Rules
- **DO:** Preserve editable XCF projects
- **DO:** Identify intended image/layer before editing
- **DO:** Preserve user-created layers
- **DO NOT:** Automatically recreate/repair layers
- **DO NOT:** Close documents with unsaved changes

---

## Development Workflow

### 1. Planning Phase
- Review `Documentation/Workflows/gimp-development-implementation-plan.md`
- Identify target workflows from `Workflows/Comfy-Cloud/GIMP/`
- Check `Workflows/Comfy-Cloud/manifest.v1.json` for execution state

### 2. Implementation Phase
- Use compressed context templates from `Config/Common/context-compression.md`
- Load full skill only for complex operations
- Write tests in `Scripts/GIMP/gimp-comfy-cloud/tests/`

### 3. Testing Phase
- Run unit tests locally
- Test with manual Cloud UI import first
- Generate authorized test assets
- Verify outputs visually and technically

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
- Multiple GIMP skills simultaneously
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

This context template balances cost efficiency with development excellence. Use compressed context for familiar tasks, full skills for complex operations. Always verify results and preserve user documents.
