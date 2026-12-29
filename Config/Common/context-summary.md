# Context Document Summaries

This document provides quick reference for understanding what each key document contains. Use this to decide which documents to load for a given task.

---

## Policy Documents (Always Scoped)

### `Config/Common/workspace.md` (110 lines)
**Contains:** Directory responsibilities, file placement rules, project/export separation
**Load when:** Determining where to save files, organizing workspace structure
**Summary:** Defines that native projects go in `Projects/<app>/`, exports go in `Exports/<app>/`, scripts in `Scripts/<app>/`

### `Config/Common/environment.md` (70 lines)
**Contains:** AI_WORKSPACE environment variable requirements, cross-platform path handling
**Load when:** Writing scripts that access workspace files, setting up new agent integrations
**Summary:** Workspace must be accessed via `AI_WORKSPACE` env variable; never hardcode paths

### `Config/Common/automation.md` (201 lines)
**Contains:** MCP operation rules, failure handling, retry budgets, verification procedures
**Load when:** Writing automation scripts, creating workflows, performing batch operations
**Summary:** Defines retry limits (max 2 document-modifying attempts), verification requirements, batch processing rules

### `Config/Common/design-principles.md` (179 lines)
**Contains:** Shared design philosophy across all applications, composition rules
**Load when:** Creating visual designs, evaluating design decisions
**Summary:** Universal principles for composition, layer management, visual hierarchy

### `Config/Common/asset-management.md` (158 lines)
**Contains:** Asset organization, versioning, reference material handling
**Load when:** Managing project assets, organizing images/textures/fonts
**Summary:** Assets in `Assets/`, preserve original sources, version exports

### `Config/Common/interoperability.md` (173 lines)
**Contains:** Cross-application handoff procedures, format conversion rules
**Load when:** Moving work between applications (e.g., design in GIMP, export in Inkscape)
**Summary:** Defines how to transfer work between apps while preserving quality

---

## Application-Specific Policies (Task-Dependent)

### `Config/Applications/<app>/file-formats.md`
**Contains:** Supported file types, import/export formats, format limitations
**Load when:** Determining what file formats are supported, planning exports
**Example sizes:**
- Inkscape: 162 lines
- GIMP: 36 lines
- Blender: 125 lines

### `Config/Applications/<app>/configuration.md`
**Contains:** Installation requirements, MCP tool setup, environment variables
**Load when:** Configuring application, setting up plugin development environment
**Example sizes:**
- Inkscape: 91 lines
- GIMP: 62 lines
- Blender: 67 lines

### `Config/Applications/<app>/compatibility.md`
**Contains:** OS support, version requirements, known issues
**Load when:** Checking platform compatibility, troubleshooting
**Example sizes:**
- Inkscape: 47 lines
- GIMP: 34 lines
- Blender: 35 lines

---

## Skills (Load Only When Task Requires)

### `Shared-Skills/professional-code/SKILL.md` (483 lines)
**Contains:** Coding standards, best practices, workspace path conventions, script safety
**Load when:** ANY coding task (plugin development, automation, workflow creation)
**Key sections:**
- Script safety and validation
- Workspace-relative paths
- Idempotent operations
- Failure handling
- Verification procedures

### `Shared-Skills/gimp-design/SKILL.md` (731 lines)
**Contains:** GIMP MCP operations, layer handling, image inspection, troubleshooting
**Load when:** GIMP plugin development, GIMP design tasks
**Key sections:**
- MCP tool schemas and operations
- Layer management rules
- Image inspection procedures
- Failure handling for GIMP operations

### `Shared-Skills/inkscape-design/SKILL.md` (2000+ lines)
**Contains:** Inkscape MCP operations, SVG editing, vector manipulation, live document editing
**Load when:** Inkscape plugin development, SVG design tasks
**Key sections:**
- `inkscape_mcp__inkscape_live` operations
- `inkscape_mcp__inkscape_extension` for running extensions
- `inkscape_mcp__inkscape_file` for file operations
- Gradient and color management

### `Shared-Skills/blender-design/SKILL.md` (1000+ lines)
**Contains:** Blender MCP operations, bpy API usage, scene management, 3D modeling
**Load when:** Blender plugin development, 3D modeling tasks
**Key sections:**
- Blender MCP tool schemas
- bpy API best practices
- Scene preservation rules
- Non-destructive operations

### `Shared-Skills/scribus-design/SKILL.md` (1000+ lines)
**Contains:** Scribus MCP operations, publication layout, text frames, PDF export
**Load when:** Scribus plugin development, desktop publishing tasks
**Key sections:**
- Scribus MCP tool schemas
- Page and master page management
- Text frame and typography
- PDF production rules

---

## Workflow References (Load Only for Workflow Tasks)

### `Workflows/Comfy-Cloud/manifest.v1.json`
**Contains:** Execution state for every workflow, SHA-256 hashes, approval status
**Load when:** Creating/modifying workflows, checking workflow status
**Key info:** Which workflows are ready, which have been executed, which are pending

### `Workflows/Comfy-Cloud/README.md` (31 lines)
**Contains:** Cloud workflow library navigation, file naming conventions, execution state locations
**Load when:** Browsing the Cloud workflow library, understanding workflow structure
**Summary:** Cloud editor/save snapshots in `.workflow`, Cloud API graphs in `.api`, state in manifest

### `Documentation/Architecture/comfy-cloud-integration.md` (117 lines)
**Contains:** Cloud integration architecture, security patterns, async job handling
**Load when:** Creating cloud-integrated workflows, designing system architecture
**Summary:** How local workflows connect to Comfy Cloud, authentication, job tracking

---

## Agent Platform Integration (Platform-Specific)

### `Config/Agents/README.md`
**Contains:** Agent integration status across platforms, independence contract
**Load when:** Setting up agent access, understanding platform-specific configurations
**Summary:** Goose Desktop, Claude Desktop, OpenClaw, Hermes support status

### `Config/Agents/Goose/persistent-instructions.md` (140 lines)
**Contains:** Goose-specific guardrails, universal document protection, failure handling
**Load when:** Working with Goose Desktop, configuring Goose agents
**Key rules:** Document protection, workspace path resolution, skill loading

### `Config/Agents/Goose/skills.md` (39 lines)
**Contains:** Skill discovery mechanism, symbolic link setup
**Load when:** Configuring Goose skill discovery, understanding skill location
**Summary:** Skills in `Shared-Skills/`, symlinked to `~/.agents/skills/`

---

## Documentation Authority (Classification Reference)

### `Documentation/README.md`
**Contains:** Document authority classifications, reading order, metadata conventions
**Load when:** Understanding document types, evaluating document freshness
**Classifications:**
- Policy (mandatory)
- Procedure (approved)
- Architecture (current implementation)
- Plan (intended)
- Proposal (candidate)
- Run record (evidence)
- Benchmark report (evaluation)
- Historical (context only)

---

## Quick Decision Matrix

| Task Type | Must Load | Optional | Avoid |
|-----------|-----------|----------|-------|
| **Plugin Development** | `professional-code` + `<app>-design` | `<app>/configuration.md` | GUI automation, other app skills |
| **Visual Design** | `<app>-design` | `<app>/file-formats.md` | Benchmark data, architecture docs |
| **Workflow Creation** | `professional-code` | `Comfy-Cloud/manifest.v1.json` | Individual run records |
| **Simple Inspection** | Policy doc + `file-formats.md` | None | Skills, architecture docs |
| **Agent Setup** | `Config/Agents/README.md` | `<agent>/persistent-instructions.md` | Workflow libraries, benchmarks |

---

## Token Budget Guidelines

| Context Level | Token Target | Use Case |
|---------------|--------------|----------|
| Minimal | <2K | Simple inspections, file operations |
| Standard | 5-15K | Plugin development, visual design, most tasks |
| Deep | 20-50K | Complex integration, explicitly requested |

**Cost Optimization:**
- Ollama Cloud: Favor minimal/standard context
- Comfy Cloud: Standard context; deep only for model evaluation
- Always balance cost vs. excellence: load only what's needed

---

## Document Freshness

### Recent Changes (2026-12-28)
- `Home.md` — Added context filtering, "Do Not Load" lists, token guidelines
- `Config/Agents/Goose/persistent-instructions.md` — Web search policy
- `Config/Common/context-summary.md` — This file
- `Config/Common/context-compression.md` — "Just enough" summaries

### Review Recommendation
- Review policy documents quarterly
- Review architecture documents biannually
- Keep run records <90 days unless specifically referenced
- Mark superseded documents with clear replacement references

---

## Final Notes

1. **Start with Home.md** — It's your navigation map
2. **Use this summary** — To quickly identify what to load
3. **Follow the decision matrix** — For consistent context loading
4. **Respect authority** — Policies > procedures > architecture > plans
5. **Balance cost & quality** — Load only what's necessary for excellence
