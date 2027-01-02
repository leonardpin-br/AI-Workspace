# Development documentation

This index separates current development guidance from dated implementation history. Plans describe intended work; test procedures describe how to verify it; neither is evidence of completion.

## Current documents

| Document | Purpose |
|---|---|
| [Cross-project development plan](development-plan.md) | Priorities, phases, dependencies, and open implementation work |
| [Local ComfyUI integration](local-comfyui-integration.md) | Shared Cloud/local client boundaries and scoped integration status |
| [Local testing infrastructure](local-testing-infrastructure.md) | Environment, reusable test procedures, fixtures, and dated validation evidence |
| [Blender add-on status](blender-comfy-cloud-status.md) | Blender dual-backend implementation scope and outstanding acceptance gates |
| [Blender development guide](blender-comfy-cloud-development-guide.md) | Developer setup, project structure, debugging, and release procedures |
| [Blender testing guide](blender-comfy-cloud-testing-guide.md) | Reusable Blender checks and manual acceptance criteria |
| [Blender changelog](blender-comfy-cloud-changelog.md) | Consolidated Blender release history |

For user installation and operation, use the application add-on's own README rather than duplicating it here. Architecture contracts belong in [Architecture](../Architecture/), and application milestone plans belong in [Workflows](../Workflows/README.md).

## Historical records

[History](History/) preserves dated decisions and scoped evidence:

- [Context-system changes, 2026-12-28](History/context-system-changes-2026-12-28.md)
- [GIMP shared-client migration, 2026-12-29](History/gimp-client-migration-2026-12-29.md)
- [Superseded Goose local-ComfyUI options, 2026-12-28](History/goose-local-comfyui-options-2026-12-28.md)
- [Blender offline validation snapshot, 2027-01-01](History/blender-validation-summary-2027-01-01.md)

Do not use historical next steps, proposals, or readiness statements as current guidance.

## Working rules

- Resolve workspace paths through `AI_WORKSPACE`; avoid machine-specific absolute paths in reusable instructions.
- Keep Cloud and local execution explicit, with no automatic fallback or blind retry.
- Distinguish offline checks, adapter-level execution, interactive application review, and production acceptance.
- Update the roadmap when verified implementation state changes, and link to the evidence instead of copying its full chronology.
- Follow the [documentation naming and organization convention](../README.md#naming-convention).
