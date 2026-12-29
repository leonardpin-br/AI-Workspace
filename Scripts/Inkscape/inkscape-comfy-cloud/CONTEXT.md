# Inkscape Comfy Cloud Plugin Development Context

This file contains the essential context for developing the Inkscape Comfy Cloud plugin. Use this context when loading information for Inkscape-related plugin development tasks.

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

### 2. Inkscape Design Skill (Always Load)
**Path:** `Shared-Skills/inkscape-design/SKILL.md`
**Purpose:** Inkscape MCP operations, SVG editing, vector manipulation

**Key Sections to Load:**
- `inkscape_mcp__inkscape_live` operations
- `inkscape_mcp__inkscape_extension` for running extensions
- `inkscape_mcp__inkscape_file` for file operations
- `inkscape_mcp__inkscape_vector` for vector operations
- Gradient and color management

---

## Workspace Context

### Application Configuration
**Path:** `Config/Applications/Inkscape/configuration.md`
**Contains:** Installation requirements, extension setup, environment variables

### File Formats
**Path:** `Config/Applications/Inkscape/file-formats.md`
**Contains:** Supported file types, SVG structure, import/export formats

### Automation Rules
**Path:** `Config/Common/automation.md`
**Contains:** Testing rules, verification procedures, batch processing

---

## Plugin Architecture

### Existing Plugin Structure
**Path:** `Scripts/Inkscape/inkscape-comfy-cloud/`
**Contains:**
- `cloud_workflows.py` — Main plugin logic
- `workflow_browser.py` — Workflow management
- `native_handoff.py` — Application handoff procedures
- `tests/` — Unit and integration tests

### Inkscape Plugin Guidelines
**Path:** `Documentation/Architecture/comfy-cloud-integration.md`
**Contains:** Plugin architecture patterns, integration rules

---

## MCP Tools Available

### Live Document Operations
- `inkscape_mcp__inkscape_live` — Live document editing over D-Bus
- `inkscape_mcp__inkscape_extension` — Run Inkscape extensions
- `inkscape_mcp__inkscape_file` — Load/save/convert SVG files

### Vector Operations
- `inkscape_mcp__inkscape_vector` — Vector operations (trace, boolean, paths)
- `inkscape_mcp__inkscape_metadata` — SVG Dublin-Core metadata
- `inkscape_mcp__inkscape_analysis` — SVG structure inspection

### Selection Management
- `inkscape_mcp__inkscape_live` with `get_selection`/`set_selection`
- `inkscape_mcp__inkscape_extension` with `run_live` (no params mode)

### Critical Rules
- **DO:** Use `inkscape_mcp__inkscape_live` for already-open documents
- **DO:** Use `edit_xml` for precise SVG element modifications
- **DO:** Use `get_selection`/`set_selection` for selection management
- **DO:** Verify every non-trivial modification visually
- **DO NOT:** Use GUI automation when MCP operations available
- **DO NOT:** Open new Inkscape instances unnecessarily

---

## Development Workflow

### 1. Planning Phase
- Review `Documentation/Workflows/inkscape-development-implementation-plan.md`
- Identify target workflows from `Workflows/Comfy-Cloud/Inkscape/`
- Check `Workflows/Comfy-Cloud/manifest.v1.json` for execution state

### 2. Implementation Phase
- Use compressed context templates from `Config/Common/context-compression.md`
- Load full skill only for complex operations
- Write tests in `Scripts/Inkscape/inkscape-comfy-cloud/tests/`

### 3. Testing Phase
- Run unit tests locally
- Test with manual Cloud UI import first
- Generate authorized test assets
- Verify outputs visually and technically (SVG structure + rendering)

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
- Multiple Inkscape skills simultaneously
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

This context template balances cost efficiency with development excellence. Use compressed context for familiar tasks, full skills for complex operations. Always verify results and preserve user documents. SVG modifications should always be visually verified when possible.
