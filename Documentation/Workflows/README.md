# Cross-application workflow plans

These plans govern local-first adoption of Comfy Cloud assets. They are development and implementation guidance, not records of completed integration or paid model evaluation.

## Reading order

1. [Cross-project development roadmap](../Development/README.md) for current priorities, client consolidation, local execution, and testing-infrastructure plans
2. [Shared roadmap, milestones, and acceptance gates](shared-roadmap.md)
3. [Comfy Cloud integration architecture](../Architecture/comfy-cloud-integration.md)
4. [Model selection and benchmark policy](../Guidelines/comfy-cloud-model-selection.md)
5. Application plans:
   - [GIMP](gimp-development-implementation-plan.md)
   - [Krita](krita-development-implementation-plan.md)
   - [Inkscape](inkscape-development-implementation-plan.md)
   - [Blender](blender-development-implementation-plan.md)
   - [Scribus](scribus-development-implementation-plan.md)
6. [Versioned workflow library](../../Workflows/Comfy-Cloud/README.md) and [schema/manifest rules](../../Workflows/Comfy-Cloud/Schema/README.md)

The development roadmap coordinates implementation work; the application plans below retain their own P0–P4 acceptance gates. A roadmap phase or completed client refactor does not by itself complete an application's generation, native-handoff, or benchmark milestone.

## Common phased priorities

- **P0 — Safety and inventory:** preserve native projects, define destinations/collision policy, inventory actual client capabilities, pin source snapshots, and prohibit secrets or unapproved paid runs.
- **P1 — Manual thin slice:** import one official workflow in Cloud UI, obtain per-run approval, generate an authorized test asset, download it, and perform a non-destructive application handoff with provenance.
- **P2 — Repeatable adapter:** automate only verified application operations; add async job tracking, hashes, output validation, and app-specific technical review.
- **P3 — Benchmark and harden:** compare task candidates, test failure/ambiguous-submission paths, measure cost per accepted output, and document rollback.
- **P4 — Optional production automation:** add reusable presets and batch work only after P0–P3 pass. Never auto-publish or auto-overwrite.

## Universal acceptance tests

A workflow is accepted only when all applicable checks pass:

- Source JSON is nonempty, valid, versioned, hashed, and accompanied by source/options sidecars; no secret is present.
- The exact job and charge were authorized; an owned job ID reached verified success before output was claimed.
- Original native documents and unrelated objects/layers/pages remain unchanged.
- Output exists, is nonempty, opens in the target application, and receives visual plus technical review.
- Model/template, settings, input/output hashes, dates, and reviewer disposition are traceable.
- Failure, timeout, cancellation, and duplicate-submission handling do not cause blind paid retries.
- Exports land in the authorized destination and native editable sources remain available.

The existing [GIMP Comfy Cloud plugin architecture](../Architecture/gimp-comfy-cloud-plugin.md) is owned separately; these documents reference rather than modify it.
