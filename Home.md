# AI Design Workspace — knowledge map

Start here to identify the authoritative documents for a task. This file is navigation, not a replacement for the linked policies, structured manifests, skills, or native project documents.

All paths are workspace-relative. Resolve them through `AI_WORKSPACE`; do not infer the workspace root from a process working directory. The knowledge layer is ordinary Markdown and remains usable without Obsidian or any particular agent platform.

## 1. Choose the task context

### Workspace and document safety

1. [Workspace organization](Config/Common/workspace.md) — directory responsibilities and source preservation.
2. [Environment and path resolution](Config/Common/environment.md) — required `AI_WORKSPACE` behavior.
3. [Canonical paths](Config/Common/workspace.yaml) — machine-readable application and workflow locations.
4. [Automation and verification](Config/Common/automation.md) — capability discovery, retries, failure handling, and verification.

### Visual design

1. Load only the relevant authoritative skill from [Shared-Skills](Shared-Skills/).
2. Read [shared design principles](Config/Common/design-principles.md).
3. Read the relevant application policy under [Config/Applications](Config/Applications/).
4. For a handoff, read [cross-application interoperability](Config/Common/interoperability.md).
5. For assets, read [asset management](Config/Common/asset-management.md).

### AI workflows and integrations

1. [Documentation guide and authority rules](Documentation/README.md).
2. [Comfy Cloud integration architecture](Documentation/Architecture/comfy-cloud-integration.md).
3. [Implementation reading order](Documentation/Workflows/README.md).
4. [Comfy Cloud workflow library](Workflows/Comfy-Cloud/README.md) and [ComfyUI Local library](Workflows/ComfyUI-Local/README.md) — separate execution backends; stored JSON alone does not establish compatibility.
5. [Cloud workflow manifest](Workflows/Comfy-Cloud/manifest.v1.json) — authoritative per-item Cloud execution state; a stored graph alone is not evidence of generation.
6. [Model-selection guideline](Documentation/Guidelines/model-selection-and-evaluation.md) and [benchmark protocols](Documentation/Benchmarks/) when evaluation is required.

### Agent-platform integration

- [Agent integration status](Config/Agents/README.md) distinguishes shared workspace contracts from platform-specific adapters.
- [Goose persistent instructions](Config/Agents/Goose/persistent-instructions.md) and [Goose skill discovery](Config/Agents/Goose/skills.md) apply only to Goose.
- Do not copy a platform adapter into shared policies or create independent editable copies of shared skills.

### Plugin development tasks

**Load for plugin development:**
1. `Shared-Skills/professional-code/SKILL.md` — coding standards, best practices
2. `Shared-Skills/<app>-design/SKILL.md` — application-specific MCP operations and knowledge

**Example combinations:**
- `professional-code` + `gimp-design` — GIMP plugin development
- `professional-code` + `inkscape-design` — Inkscape plugin development
- `professional-code` + `blender-design` — Blender plugin development
- `professional-code` + `scribus-design` — Scribus plugin development

**Workspace context (task-dependent):**
- `Config/Applications/<app>/file-formats.md` — file type support
- `Config/Applications/<app>/configuration.md` — application setup
- `Config/Common/automation.md` — testing and verification rules

---

## 2. Select information by authority

Use the classifications in [Documentation/README.md](Documentation/README.md):

1. Structured manifests and native documents are authoritative within their respective scopes.
2. Active policies and procedures govern current work.
3. Plans and proposals describe intended or candidate work, not completed capability.
4. Run records and benchmark reports provide evidence only for their recorded scope.
5. Historical and conversational material is context, not current operating guidance.

When documents disagree, do not silently combine them. Check dates, status, scope, and the authoritative structured record; report or correct the contradiction deliberately.

---

## 3. What NOT to Load

### Never Load Unless Explicitly Requested

- `backup.json` — Legacy unversioned ComfyUI editor/save graph retained at root; not part of versioned workflow library
- `sandbox.md` and `sandbox-comfy-suggestions.md` — Conversational research material; not approved policy or architecture
- Individual benchmark run records in `Documentation/Benchmarks/records/` — Use protocols instead
- Obsidian-specific files — Not required for agent access; previews, backlinks, tags are optional navigation aids
- Agent platform adapter files (`.desktop`, `.json`) unless configuring that specific platform

### Never Load Multiple Documents of Same Type

- Only one workspace policy (Home.md is authoritative)
- Only one agent integration guide (platform-specific)
- Only one skill per application domain (not multiple skills for same app)
- **Exception:** You CAN and SHOULD load `professional-code` alongside any application-specific skill

### Never Load Historical Content as Active Guidance

- Documents marked `status: historical` or `status: superseded`
- Run records older than 90 days (unless specifically referenced)
- Plans and proposals (treat as candidate work, not completed capability)
- Individual ingestion reports or manual instructions (use final paired reviews or protocols)

### For Plugin Development: Specific Rules

**Do NOT load:**
- GUI automation when MCP operations are available
- Multiple Inkscape/GIMP/Blender skills simultaneously
- Workspace documentation unrelated to the target application
- Benchmark data unless explicitly testing models

**DO load:**
- `professional-code` skill for all coding tasks
- One application-specific skill matching your plugin target
- Minimal workspace context relevant to the task

---

## 4. Projects and binary files

Native files in [Projects](Projects/) and deliverables in [Exports](Exports/) remain in their established locations. Do not move, flatten, convert, or replace them to create a note vault.

A future project note may link to a project's native source, exports, decisions, and current status. It must not duplicate binary content or imply that a note supersedes the native document. Obsidian previews, backlinks, and tags are optional navigation aids, not agent permissions or evidence of project state.

---

## 5. Optional Obsidian use

The workspace root may be opened as an Obsidian vault without restructuring it. Obsidian configuration and plugins are not required by agents, are not shared workspace policy, and must not become a prerequisite for reading or executing the workspace's ordinary files.

---

## 6. Context Loading Guidelines

### Minimal Context (Simple Tasks)
**Target:** <2K tokens

**Load:**
- Task description
- Relevant policy document
- Application file-formats.md (sections 1-3 only)
- **Use case:** Simple inspections, file operations

### Standard Context (Most Tasks)
**Target:** 5-15K tokens

**Load:**
- Task description
- Relevant policy document
- Application-specific policy
- Relevant skill (one per application domain)
- **Use case:** Plugin development, visual design, workflow creation

### Deep Context (Complex Tasks)
**Target:** 20-50K tokens (explicitly requested)

**Load:**
- All of Standard
- Benchmark protocols (if evaluating)
- Architecture documents (if changing)
- Multiple application skills (for multi-app handoffs)
- **Use case:** Complex integration, cross-application workflows

### Token Budget Awareness

- **Ollama Cloud:** Favor minimal/standard context; avoid deep context unless necessary
- **Comfy Cloud:** Favor standard context; deep context only for model evaluation
- Always balance cost vs. excellence: load only what's needed for the task

---

## 7. Document Organization

### Quick Access by Task Type

**Visual Design:**
- `Config/Common/design-principles.md`
- `Config/Applications/<app>/file-formats.md`
- `Shared-Skills/<app>-design/SKILL.md`

**Plugin Development:**
- `Config/Common/automation.md`
- `Config/Applications/<app>/configuration.md`
- `Shared-Skills/professional-code/SKILL.md`
- `Shared-Skills/<app>-design/SKILL.md`

**Workflow Creation:**
- `Workflows/Comfy-Cloud/manifest.v1.json`
- `Workflows/Comfy-Cloud/README.md`
- `Documentation/Architecture/comfy-cloud-integration.md`
- `Shared-Skills/professional-code/SKILL.md`

**Agent Integration:**
- `Config/Agents/README.md`
- `Config/Agents/<agent>/persistent-instructions.md`
- `Config/Agents/<agent>/skills.md`

---

## 8. Recent Changes

### 2026-12-28
- Updated: `Home.md` — Added task-based context filtering, "Do Not Load" lists, token budget guidelines
- Updated: `Config/Agents/Goose/persistent-instructions.md` — Web search policy
- Added: `Config/Common/context-summary.md` — Quick reference for document purposes
- Added: `Config/Common/context-compression.md` — "Just enough" context summaries

### 2026-12-XX
- (Previous changes)
