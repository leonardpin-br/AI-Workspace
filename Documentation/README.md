# Documentation guide

This directory contains workspace-level architecture, development, evaluation, and workflow documentation. Start with the root [knowledge map](../Home.md), then read only the documents relevant to the task.

## Directory responsibilities

| Directory | Contents |
|---|---|
| [Architecture](Architecture/) | System boundaries, component responsibilities, and implementation contracts |
| [Benchmarks](Benchmarks/) | Versioned protocols, proposals, instructions, reports, and machine-readable evidence |
| [Development](Development/) | Current development roadmap, integration procedures, status, and testing guidance |
| [Development/History](Development/History/) | Dated decisions, migrations, and validation snapshots retained for traceability |
| [Guidelines](Guidelines/) | Durable selection and evaluation rules |
| [Workflows](Workflows/) | Cross-application milestones, application plans, and acceptance gates |

Only directory indexes named `README.md` may sit directly in `Documentation/` or one of its subject directories. Place every other documentation file inside a subject directory. Keep application source, native projects, exports, and workflow assets in their established workspace locations.

## Naming convention

Use descriptive, portable filenames that identify the subject and document purpose.

- **Current Markdown documents:** lowercase `kebab-case`, ending in `.md`; for example, `local-testing-infrastructure.md`.
- **Directory indexes:** exactly `README.md`.
- **Dated historical records:** append `-YYYY-MM-DD.md`; for example, `gimp-client-migration-2026-12-29.md`.
- **Versioned benchmark and evidence documents:** retain the existing artifact-oriented name and append `.vN` before the extension; for example, `inkscape-svg-benchmark-protocol.v1.md`.
- **Machine-readable evidence:** use the corresponding artifact name with `.json`; do not rename evidence solely for visual consistency when identifiers or manifests reference it.
- **Replicate-specific instructions:** include the stage and replicate explicitly, such as `input-generation.r01.manual-instructions.v1.md`.

Do not use generic names such as `CHANGES.md`, `IMPLEMENTATION_SUMMARY.md`, or `Testing-SUMMARY.md`. Avoid spaces, mixed-case conventions, and redundant folder-qualified names in new current documents. A rename requires updating inbound links and any validation scripts that reference the old path.

## Document structure

Current documents should include:

1. YAML metadata with `type`, `status`, and `updated` when the lifecycle is material to interpretation.
2. One concise title and purpose statement.
3. A clearly defined scope and, where applicable, prerequisites.
4. Headings that proceed from concepts to procedures, validation, and limitations.
5. Links to authoritative sources instead of copied policy, status, or evidence.

Use the following metadata values:

```yaml
---
type: policy | procedure | architecture | plan | proposal | run-record | benchmark-report | decision-record | historical
status: active | draft | superseded | historical
updated: YYYY-MM-DD
---
```

Metadata aids navigation; it is not proof of correctness or completion. Do not infer status from a filename. Superseded documents must link to their replacement.

## Authority and evidence

Use documents according to their classification:

| Classification | Use |
|---|---|
| Policy | Apply mandatory rules within the stated scope |
| Procedure | Follow only when prerequisites and scope match |
| Architecture | Use for system contracts while distinguishing implemented and proposed design |
| Plan or proposal | Treat as intended or candidate work, never as completion evidence |
| Run record or benchmark report | Use only for the recorded inputs, scope, and reviewer disposition |
| Historical | Retain for chronology, not current operating guidance |

Structured manifests and native documents remain authoritative within their scopes. For example, `Workflows/Comfy-Cloud/manifest.v1.json` records workflow execution state, while `Config/Common/workspace.yaml` defines canonical paths. When documents disagree, check type, status, date, scope, and structured evidence; correct or report the contradiction deliberately.

Offline tests, adapter execution, interactive application acceptance, and production readiness are separate evidence levels. Never generalize a scoped result into application-wide or model-wide acceptance. Missing charges remain unknown, not zero.

## Reading order

1. [Development index](Development/README.md) for the current roadmap and integration procedures.
2. [Architecture](Architecture/) for component contracts and constraints.
3. [Workflow plans](Workflows/README.md) for application milestones and acceptance gates.
4. [Model-selection guidelines](Guidelines/model-selection-and-evaluation.md) for evaluation rules.
5. [Benchmarks](Benchmarks/) for the applicable versioned protocol and scoped evidence; do not load individual run records unless required.

## Maintenance

- Keep summaries consistent with structured records and verified implementation state.
- Link related documents instead of duplicating them.
- Keep reusable procedures separate from dated outcomes.
- Preserve run evidence and historical chronology; add superseded banners rather than rewriting history.
- Update links, navigation indexes, and path-checking scripts after moving or renaming a document.
- Validate relative Markdown links and check for stale filenames after documentation changes.
