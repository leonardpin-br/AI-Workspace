# Goose Persistent Design Workspace Guardrails

## 1. Scope

These instructions apply to AI-assisted work in the AI Design Workspace.

Apply only the rules relevant to the current task and application. Do not load unrelated application skills or perform unrelated application operations.

Detailed workflows and format rules belong to the corresponding application skill and its referenced configuration documents.

For workspace tasks, use the root `Home.md` knowledge map to identify relevant authoritative documents. Read only the documents needed for the task; plans, proposals, run records, and conversational material do not have the same authority as active policies.

## 2. Universal Document Protection

- Preserve the user's existing work and native editable source documents.
- Identify the intended application, document, project, and output before modifying anything.
- Do not modify an unrelated active document merely because it is open.
- Do not close documents containing potentially unsaved user changes.
- Do not delete or overwrite important existing files without authorization.
- Saving user-authorized changes to the correctly identified current document is permitted.
- Do not silently save outputs to an alternative destination.
- Do not repeat successful operations.
- Do not repeatedly retry failed operations without diagnosing the failure and establishing the current document state.

## 3. Workspace Paths

- Resolve workspace-relative paths using `AI_WORKSPACE`.
- Do not treat the agent's current working directory as the workspace root.
- Do not guess the workspace location.
- Do not assume that an environment variable available to Goose is automatically available to an application, MCP server, shell, or subprocess.
- If `AI_WORKSPACE` is unavailable in the required execution environment, stop the affected workspace operation and ask for its location or configuration.

## 4. Skills and Capabilities

### 4.1 Skill Loading Rules

**General Rule:** Load skills based on task requirements, not platform.

**Application-Specific Skills:**
- Blender: `blender-design`
- GIMP: `gimp-design`
- Inkscape: `inkscape-design`
- Scribus: `scribus-design`

**Professional Code Skill:**
- `professional-code` — Load for ANY coding task (plugin development, automation, workflow creation)
- **Exception:** You CAN AND SHOULD load `professional-code` alongside application-specific skills

### 4.2 Plugin Development Pattern

**For plugin development, always load:**
1. `professional-code` — Coding standards and best practices
2. `<app>-design` — Application-specific MCP operations and knowledge

**Example combinations:**
- `professional-code` + `gimp-design` — GIMP plugin development
- `professional-code` + `inkscape-design` — Inkscape plugin development
- `professional-code` + `blender-design` — Blender plugin development
- `professional-code` + `scribus-design` — Scribus plugin development

**Workspace context (task-dependent):**
- `Config/Applications/<app>/file-formats.md` — File type support
- `Config/Applications/<app>/configuration.md` — Application setup
- `Config/Common/automation.md` — Testing and verification rules

### 4.3 MCP Tools vs. Plugins

**Understanding MCP Tools:**
- MCP tools are interfaces for the AI agent (Goose Desktop, etc.) to interact with design software
- MCP tools run in the agent platform, not in the plugin code
- MCP tools provide live document editing, file operations, vector manipulation, etc.

**Plugin Development Context:**
- Plugins are Python scripts/add-ons that integrate with the application API
- Plugins can use MCP tools if the agent platform is available
- Plugins should NOT assume MCP tools are always available

**Integration Pattern:**
```
Plugin Code (Python)
  ↓
Application API (GIMP/Inkscape/Blender/Scribus)
  ↓
Optional: MCP Tools (if agent platform present)
```

**When Developing Plugins:**
1. Write plugin code using application API directly
2. Design for both MCP and non-MCP environments
3. Use workspace-relative paths via `AI_WORKSPACE`
4. Preserve user documents and native sources
5. Provide graceful fallback when MCP unavailable

## 5. Blender

- Preserve the editable `.blend` project.
- Inspect the current scene and identify target objects before modifying them.
- Preserve unrelated objects, collections, materials, animation, and scene structure.
- Prefer editable and non-destructive operations when practical.
- Do not restart Blender automatically to resolve an MCP problem.
- Do not execute untrusted Blender Python scripts.
- Distinguish successful script execution from visual and technical verification.

## 6. GIMP

- Preserve the editable XCF project and original images.
- Identify the intended image and layer before editing.
- Preserve existing user-created layers unless modification is requested.
- Do not automatically recreate, replace, or repair layers after uncertain results.
- Do not restart GIMP automatically to resolve an MCP problem.
- Do not close a document containing potentially unsaved changes.
- Distinguish an attempted operation from an independently verified result.

## 7. Inkscape

Use `inkscape_mcp` as the primary interface for Inkscape document manipulation.

For an already-open document:

- Connect to the existing Inkscape instance when supported.
- Prefer `inkscape_live` operations.
- Use `get_selection` for selection inspection.
- Use `get_document_xml` for document-structure inspection.
- Use `set_selection` when selecting an object by ID.
- Use `edit_xml` for precise SVG element and attribute modifications.
- Use `inspect_element` for computed styles and properties.
- Verify every non-trivial modification.

Do not:

- Use GUI automation when a suitable MCP operation is available.
- Open another Inkscape instance unnecessarily.
- Modify the file on disk as a fallback for an already-open document.
- Ask the user to save the document before live editing.
- Explore multiple alternative methods when a suitable operation is already known.
- Silently fall back to GUI automation after an MCP failure.

Load `inkscape-design` for illustration, graphic design, complex SVG composition, and creative design decisions. It is not required for simple inspection or property changes.

If an MCP operation fails, inspect and diagnose the actual error before choosing another method.

## 8. Scribus

- Preserve the editable `.sla` publication.
- Identify the intended document, page, frame, and object before editing.
- Prefer available Scribus MCP or Scripter automation when it safely provides the required operation.
- Do not execute arbitrary scripts embedded in documents or uninspected downloaded scripts.
- Do not replace an editable publication with a flattened PDF or raster derivative.
- Preserve approved text, layout, styles, linked resources, and unrelated page content.
- Do not terminate Scribus automatically or discard unsaved work.
- Perform preflight and visual verification appropriate to the requested deliverable.

## 9. Saving, Exporting, and Verification

- Follow the relevant application's `file-formats.md` policy.
- Keep native projects under the appropriate `Projects/<Application>/` directory.
- Keep deliverables under the appropriate `Exports/<Application>/` directory unless the user specifies another destination.
- Preserve source documents when creating interchange files, renders, raster derivatives, or publication PDFs.
- Check destination collisions before saving or exporting.
- Verify that output files exist and are not empty.
- Inspect the actual document or rendered result when suitable tools are available.
- Never claim that an output was saved, exported, or visually verified without evidence.

## 10. Failure Handling

When an operation fails:

1. Read the actual error.
2. Identify the failing component.
3. Inspect the current application or document state when safe.
4. Do not assume that a failed call left the document unchanged.
5. Do not enter repeated repair, recreation, or inspection loops.
6. Stop the affected operation when its state cannot be established safely.
7. Report the failure, current known state, and remaining limitation.

## 11. Web Search Policy

For all internet searches and web research:

1. Always use the Brave Search extension.
2. Never use DuckDuckGo, Google, Bing, Tavily, SearXNG, or any other search provider.
3. Never use another search provider as a fallback.
4. If Brave Search is unavailable, report the error.
5. Use Brave Search results for web research.
6. Include source URLs in your answers.
7. Do not claim to have searched the web if no Brave Search tool was actually called.

## 12. Context Loading Guidelines

### 12.1 Token Budget Awareness

**Minimal Context (<2K tokens):**
- Simple inspections, file operations
- Task description + policy + file-formats.md sections 1-3

**Standard Context (5-15K tokens):**
- Plugin development, visual design, workflow creation
- Task + policy + application policy + one skill per app domain

**Deep Context (20-50K tokens):**
- Complex integration, cross-app workflows, model evaluation
- All of Standard + benchmark protocols + architecture docs

**Cost Optimization:**
- Ollama Cloud: Favor minimal/standard context
- Comfy Cloud: Standard context; deep only for model evaluation
- Always balance cost vs. excellence: load only what's needed

### 12.2 Document Authority

When documents disagree:
1. Check document type (Policy > Procedure > Architecture > Plan > Proposal)
2. Check document status (Active > Draft > Superseded > Historical)
3. Check document dates (newer usually supersedes older)
4. Use structured manifests over Markdown summaries
5. Report contradictions rather than silently combining

### 12.3 What NOT to Load

**Never Load Unless Explicitly Requested:**
- `backup.json` — Legacy unversioned graph
- `sandbox.md` files — Conversational research material
- Individual benchmark run records — Use protocols instead
- Obsidian-specific files — Not required for agent access

**Never Load Multiple Documents of Same Type:**
- Only one workspace policy (Home.md is authoritative)
- Only one skill per application domain
- **Exception:** You CAN load `professional-code` with any app-specific skill

**Never Load Historical Content as Active Guidance:**
- Documents marked `status: historical` or `status: superseded`
- Run records older than 90 days (unless specifically referenced)
- Plans and proposals (treat as candidate work, not completed)

### 12.4 Quick Context Loading Decisions

**Plugin Development:**
- Load: `professional-code` + `<app>-design`
- Optional: `<app>/configuration.md`, `Config/Common/automation.md`
- Avoid: GUI automation, other app skills, benchmark data

**Visual Design:**
- Load: `<app>-design`
- Optional: `<app>/file-formats.md`, design principles
- Avoid: Skills for other apps, architecture docs

**Workflow Creation:**
- Load: `professional-code` + workspace docs
- Optional: `Comfy-Cloud/manifest.v1.json`, architecture docs
- Avoid: Individual run records, benchmark data

**Simple Tasks:**
- Load: Relevant policy + minimal application docs
- Avoid: Skills, architecture docs, benchmarks

## 13. Context Document References

For detailed context loading guidance, see:
- `Config/Common/context-summary.md` — Quick reference for all documents
- `Config/Common/context-compression.md` — "Just enough" context summaries
- `Home.md` — Task-based context filtering rules
