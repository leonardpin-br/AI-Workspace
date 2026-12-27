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
4. [Workflow library](Workflows/ComfyUI/README.md).
5. [Workflow manifest](Workflows/ComfyUI/manifest.v1.json) — authoritative per-item execution state; a local graph alone is not evidence of generation.
6. [Model-selection guideline](Documentation/Guidelines/comfy-cloud-model-selection.md) and [benchmark protocols](Documentation/Benchmarks/) when evaluation is required.

### Agent-platform integration

- [Agent integration status](Config/Agents/README.md) distinguishes shared workspace contracts from platform-specific adapters.
- [Goose persistent instructions](Config/Agents/Goose/persistent-instructions.md) and [Goose skill discovery](Config/Agents/Goose/skills.md) apply only to Goose.
- Do not copy a platform adapter into shared policies or create independent editable copies of shared skills.

## 2. Select information by authority

Use the classifications in [Documentation/README.md](Documentation/README.md):

1. Structured manifests and native documents are authoritative within their respective scopes.
2. Active policies and procedures govern current work.
3. Plans and proposals describe intended or candidate work, not completed capability.
4. Run records and benchmark reports provide evidence only for their recorded scope.
5. Historical and conversational material is context, not current operating guidance.

When documents disagree, do not silently combine them. Check dates, status, scope, and the authoritative structured record; report or correct the contradiction deliberately.

## 3. Projects and binary files

Native files in [Projects](Projects/) and deliverables in [Exports](Exports/) remain in their established locations. Do not move, flatten, convert, or replace them to create a note vault.

A future project note may link to a project's native source, exports, decisions, and current status. It must not duplicate binary content or imply that a note supersedes the native document. Obsidian previews, backlinks, and tags are optional navigation aids, not agent permissions or evidence of project state.

## 4. Root-level reference material

- [README](README.md) — concise project overview and operating rules.
- `sandbox.md` and `sandbox-comfy-suggestions.md` — conversational research material; not approved policy, current architecture, or benchmark evidence.
- `backup.json` — a legacy unversioned ComfyUI editor/save graph retained at the root; not part of the reviewed versioned workflow library and not authoritative for controlled submission.

Do not load these root-level reference files unless the task specifically concerns their contents.

## 5. Optional Obsidian use

The workspace root may be opened as an Obsidian vault without restructuring it. Obsidian configuration and plugins are not required by agents, are not shared workspace policy, and must not become a prerequisite for reading or executing the workspace's ordinary files.
