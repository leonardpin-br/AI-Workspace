# Quick Context for Common Tasks

This document provides "just enough" context summaries for frequently performed tasks. Use these to minimize token consumption while maintaining quality.

---

## Plugin Development Context Templates

### Template 1: Inkscape Plugin Development

```markdown
# Context for Inkscape Plugin Development

## Inkscape-Specific Knowledge (Essential)
- MCP tool: `inkscape_mcp__inkscape_live` — Live document editing over D-Bus
- MCP tool: `inkscape_mcp__inkscape_extension` — Run Inkscape extensions
- MCP tool: `inkscape_mcp__inkscape_file` — Load/save/convert SVG files
- MCP tool: `inkscape_mcp__inkscape_vector` — Vector operations (trace, boolean, paths)
- MCP tool: `inkscape_mcp__inkscape_metadata` — SVG Dublin-Core metadata
- MCP tool: `inkscape_mcp__inkscape_analysis` — SVG structure inspection

**Critical Rules:**
- Use `inkscape_mcp__inkscape_live` for already-open documents
- Use `edit_xml` for precise SVG element modifications
- Use `get_selection`/`set_selection` for selection management
- Verify every non-trivial modification visually
- DO NOT use GUI automation when MCP operations available
- DO NOT open new Inkscape instances unnecessarily

## Professional Coding Standards (Essential)
- Use workspace-relative paths via `AI_WORKSPACE` environment variable
- Preserve user documents and native sources
- Operations should be idempotent when practical
- Verify outputs exist and are non-empty
- Fail gracefully with clear, actionable error messages
- No hardcoded paths or credentials
- Scripts in `Scripts/Inkscape/<plugin-name>/`
- Tests in `Scripts/Inkscape/<plugin-name>/tests/`

## Inkscape MCP Tool Priority
1. First: Inspect available tools via MCP tool descriptions
2. Second: Use appropriate tool for task
3. Third: Verify result (visual or structural)
4. Never: Assume capability exists without verification
```

**Token Estimate:** ~3K tokens (compressed from 2000+ line skill)

---

### Template 2: GIMP Plugin Development

```markdown
# Context for GIMP Plugin Development

## GIMP-Specific Knowledge (Essential)
- MCP tool: `gimp-mcp__gimp_image` — Image inspection and manipulation
- MCP tool: `gimp-mcp__gimp_layer` — Layer management, creation, deletion
- MCP tool: `gimp-mcp__gimp_selection` — Selection operations
- MCP tool: `gimp-mcp__gimp_tool` — Tool operations (pen, paint, transform)
- MCP tool: `gimp-mcp__gimp_filter` — Filter applications

**Critical Rules:**
- Preserve editable XCF projects and original images
- Identify intended image and layer before editing
- Preserve user-created layers unless modification requested
- DO NOT automatically recreate/repair layers after uncertain results
- DO NOT close documents with potentially unsaved changes
- Verify operation results independently

## Professional Coding Standards (Essential)
- Use workspace-relative paths via `AI_WORKSPACE` environment variable
- Preserve user documents and native sources
- Operations should be idempotent when practical
- Verify outputs exist and are non-empty
- Fail gracefully with clear, actionable error messages
- No hardcoded paths or credentials
- Scripts in `Scripts/GIMP/<plugin-name>/`
- Tests in `Scripts/GIMP/<plugin-name>/tests/`

## GIMP MCP Tool Priority
1. First: Inspect available tools via MCP tool descriptions
2. Second: Use appropriate tool for task
3. Third: Verify result (visual or structural)
4. Never: Assume capability exists without verification
```

**Token Estimate:** ~3K tokens (compressed from 731 line skill)

---

### Template 3: Blender Plugin Development

```markdown
# Context for Blender Plugin Development

## Blender-Specific Knowledge (Essential)
- MCP tool: `blender-mcp__blender_scene` — Scene inspection and manipulation
- MCP tool: `blender-mcp__blender_object` — Object operations (create, modify, delete)
- MCP tool: `blender-mcp__blender_material` — Material and shader operations
- MCP tool: `blender-mcp__blender_animation` — Animation keyframe operations
- MCP tool: `blender-mcp__blender_render` — Render operations

**Critical Rules:**
- Preserve editable `.blend` project files
- Inspect current scene before modifications
- Preserve unrelated objects, collections, materials, animation
- Prefer editable and non-destructive operations
- DO NOT restart Blender automatically for MCP problems
- DO NOT execute untrusted Blender Python scripts
- Distinguish successful script execution from visual verification

## Professional Coding Standards (Essential)
- Use workspace-relative paths via `AI_WORKSPACE` environment variable
- Preserve user documents and native sources
- Operations should be idempotent when practical
- Verify outputs exist and are non-empty
- Fail gracefully with clear, actionable error messages
- No hardcoded paths or credentials
- Scripts in `Scripts/Blender/<plugin-name>/`
- Tests in `Scripts/Blender/<plugin-name>/tests/`

## Blender MCP Tool Priority
1. First: Inspect available tools via MCP tool descriptions
2. Second: Use appropriate tool for task
3. Third: Verify result (scene state or render)
4. Never: Assume capability exists without verification
```

**Token Estimate:** ~3K tokens (compressed from 1000+ line skill)

---

### Template 4: Scribus Plugin Development

```markdown
# Context for Scribus Plugin Development

## Scribus-Specific Knowledge (Essential)
- MCP tool: `scribus-mcp__scribus_document` — Document structure operations
- MCP tool: `scribus-mcp__scribus_page` — Page and master page management
- MCP tool: `scribus-mcp__scribus_frame` — Frame and object operations
- MCP tool: `scribus-mcp__scribus_text` — Text frame and typography operations
- MCP tool: `scribus-mcp__scribus_export` — PDF and export operations

**Critical Rules:**
- Preserve editable `.sla` publication files
- Identify intended document, page, frame before editing
- Preserve approved text, layout, styles, linked resources
- DO NOT replace editable publication with flattened PDF
- Perform preflight and visual verification appropriate to deliverable
- DO NOT terminate Scribus or discard unsaved work

## Professional Coding Standards (Essential)
- Use workspace-relative paths via `AI_WORKSPACE` environment variable
- Preserve user documents and native sources
- Operations should be idempotent when practical
- Verify outputs exist and are non-empty
- Fail gracefully with clear, actionable error messages
- No hardcoded paths or credentials
- Scripts in `Scripts/Scribus/<plugin-name>/`
- Tests in `Scripts/Scribus/<plugin-name>/tests/`

## Scribus MCP Tool Priority
1. First: Inspect available tools via MCP tool descriptions
2. Second: Use appropriate tool for task
3. Third: Verify result (document structure or export)
4. Never: Assume capability exists without verification
```

**Token Estimate:** ~3K tokens (compressed from 1000+ line skill)

---

## Workflow Creation Context

### Template: Comfy Workflow Creation

```markdown
# Context for Comfy Workflow Creation

## Core Concepts
- Editor/save snapshots: `.workflow` files for manual Cloud UI import
- API graphs: `.api` files for controlled submission via Comfy Cloud API
- Execution state: Recorded in `Workflows/Comfy-Cloud/manifest.v1.json`
- No secrets allowed in any workflow file
- Paid runs require explicit user approval

## Required Documents
1. `Workflows/Comfy-Cloud/manifest.v1.json` — Check execution state
2. `Workflows/Comfy-Cloud/Schema/README.md` — Filename/versioning rules
3. `Documentation/Architecture/comfy-cloud-integration.md` — Security patterns
4. `Shared-Skills/professional-code/SKILL.md` — Coding standards

## Workflow Structure
- Inputs: Node inputs with proper types
- Processing: ComfyUI node connections
- Outputs: Node outputs with proper types
- Metadata: SHA-256 hashes, version numbers
- Provenance: Author, creation date, approval status

## Acceptance Criteria
- Source JSON is nonempty, valid, versioned, hashed
- No secrets or credentials present
- Exact job and charge were authorized
- Owned job ID reached verified success
- Output exists, is nonempty, opens in target application
- Model/template, settings, hashes, dates traceable
- Failure handling does not cause blind paid retries
```

**Token Estimate:** ~2K tokens

---

## Visual Design Context

### Template: GIMP Visual Design

```markdown
# Context for GIMP Visual Design

## Design Principles
- Preserve existing layers unless modification requested
- Use non-destructive operations when possible
- Maintain original image quality
- Export to appropriate format for final use

## Essential Tools
- Layer management for composition
- Selection tools for precise editing
- Color management for consistency
- Export options for final delivery

## Verification
- Visual inspection of results
- Layer structure verification
- Export format validation
- File size and quality checks

## Common Pitfalls to Avoid
- Accidentally deleting important layers
- Losing original image data
- Incorrect export settings
- Overwriting source files
```

**Token Estimate:** ~2K tokens (compressed from 731 line skill)

---

## Simple Inspection Context

### Template: File Inspection

```markdown
# Context for Simple File Inspection

## Required Documents
- `Config/Applications/<app>/file-formats.md` (sections 1-3 only)
- `Config/Common/workspace.md` (sections 1-2 only)

## Tasks Allowed
- Check file format support
- Verify file path conventions
- Confirm file location rules

## Tasks Not Allowed
- Modify file contents
- Execute automation
- Perform visual verification
- Access skills or architecture documents
```

**Token Estimate:** ~1K tokens (minimal context)

---

## Context Compression Guidelines

### When to Use Full Skills
- Complex multi-step operations
- Edge case handling
- Troubleshooting errors
- First-time task execution

### When to Use Compressed Context
- Familiar task types
- Well-understood operations
- Quick verification tasks
- Token budget constraints

### When to Use Minimal Context
- Simple inspections
- File operations
- Path resolution
- Format checking

---

## Final Notes

1. **Start compressed** — Use compressed context templates by default
2. **Upgrade when needed** — Expand to full skill for complex tasks
3. **Document decisions** — Note why you chose compressed vs. full
4. **Iterate** — Refine compressed templates based on experience
5. **Balance** — Always prioritize task success over token savings
