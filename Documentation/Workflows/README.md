# Cross-application workflow plans

These documents guide adoption of Comfy Cloud and local ComfyUI assets. They are development plans and acceptance criteria, not records of completed integration or paid model evaluation.

## Reading order

1. [Cross-project development plan](../Development/development-plan.md) for priorities and enabling work.
2. [Shared roadmap](shared-roadmap.md) for coordinated milestones and rollback rules.
3. [Comfy integration architecture](../Architecture/comfy-cloud-integration.md) for execution contracts.
4. [Model-selection guidelines](../Guidelines/model-selection-and-evaluation.md) for evaluation and cost accounting.
5. Application plans:
   - [GIMP](gimp-development-plan.md)
   - [Inkscape](inkscape-development-plan.md)
   - [Blender](blender-development-plan.md)
   - [Scribus](scribus-development-plan.md)
   - [Krita](krita-development-plan.md)
6. [Versioned Cloud workflow library](../../Workflows/Comfy-Cloud/README.md) and its [schema rules](../../Workflows/Comfy-Cloud/Schema/README.md).

Application plans contain scoped historical evidence. Use the applicable [benchmark protocol](../Benchmarks/) and its linked reports for current evaluation conclusions.

## Common priorities

- **P0 — Safety and inventory:** preserve native projects, define destinations and collision policy, inventory actual capabilities, pin source snapshots, and prohibit secrets or unapproved paid runs.
- **P1 — Manual thin slice:** authorize one run, verify the owned job and output, then perform a non-destructive application handoff with provenance.
- **P2 — Repeatable adapter:** automate only verified operations; add asynchronous tracking, hashes, output validation, and application-specific review.
- **P3 — Benchmark and harden:** compare candidates, test failure paths, measure cost per accepted output, and document rollback.
- **P4 — Optional production automation:** add presets and batch work only after P0–P3 pass; never auto-publish or auto-overwrite.

A completed roadmap phase or client refactor does not by itself complete an application's generation, native-handoff, or benchmark milestone.

## Universal acceptance tests

A workflow is accepted only when all applicable checks pass:

- Source JSON is valid, nonempty, versioned, hashed, accompanied by required sidecars, and free of secrets.
- The exact job and charge were authorized; an owned job ID reached verified success before output was claimed.
- Original native documents and unrelated objects, layers, and pages remain unchanged.
- Output exists, is nonempty, opens in the target application, and receives visual and technical review.
- Model or template, settings, input/output hashes, dates, and reviewer disposition are traceable.
- Failure, timeout, cancellation, and ambiguous submission do not trigger blind paid retries.
- Exports use the authorized destination and editable native sources remain available.

Architecture documents retain ownership of component contracts; these plans reference rather than redefine them.
