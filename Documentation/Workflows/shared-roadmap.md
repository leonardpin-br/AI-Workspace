# Shared development and implementation roadmap

## Milestones

| Milestone | Deliverable | Exit evidence | Priority |
|---|---|---|---|
| M0 Library contract | Snapshot naming, source/options sidecars, schemas, manifest, secret exclusion | Validation passes; no execution | P0 |
| M1 Handoff contract | Input classification, destination rules, native-source preservation, provenance fields | One reviewed manual checklist per app | P0 |
| M2 Manual pilot | User imports snapshot in Cloud UI and authorizes a specific run | Owned successful job, verified output, app review | P1 |
| M3 Adapter pilot | Minimal safe import into a copy/new collection/layer/frame | Before/after inspection and reopened native project | P2 |
| M4 Reliability | Async state ledger, output readiness checks, idempotent recovery | Timeout/failure/cancel test matrix | P2 |
| M5 Model evaluation | Paired task benchmarks and cost-per-accepted-result | Scored report with failures and recommendations | P3 |
| M6 Production presets | Approved versioned presets, rollback, change review | Regression pass and signed-off release note | P4 |

## Coordinated implementation workstreams

The [cross-project development roadmap](../Development/README.md) adds three enabling workstreams without changing the M0–M6 evidence gates above:

1. **Client consolidation:** analyze the existing GIMP and shared Cloud clients before introducing a compatibility wrapper. Preserve each plugin's supported behavior and tests; migration is not complete merely because a wrapper file exists. See [GIMP client migration](../Development/gimp-client-migration.md).
2. **Local ComfyUI support:** design and test Cloud/local transport as separate backend contracts. Do not assume identical workflow conversion, upload, job, history, output, authentication, or error behavior. Cloud remains the supported execution path until local integration is implemented and validated. See [local client integration](../Development/local-comfyui-integration.md).
3. **Agent access and local evaluation:** keep the hosted Cloud MCP and local ComfyUI MCP as separately named connections when both are configured; the current [dual-MCP configuration](../Development/MCP-Local-ComfyUI-Configuration.md) is a proposal until its installed configuration and tool behavior are verified. Local model testing requires compatible local graphs and models, not reuse of hosted partner-node graphs. See [local testing infrastructure](../Development/local-testing-infrastructure.md).

These workstreams can proceed in parallel with application P0 safety work. Client consolidation precedes shared local-client migration; agent MCP access is independent of plugin-client migration. Neither workstream waives explicit paid-run approval, source preservation, native review, or benchmark controls.

## Shared implementation sequence

1. Resolve `AI_WORKSPACE`; never infer it from a process working directory.
2. Identify the application, project, source assets, requested deliverable, and authorized destination.
3. Validate the workflow and sidecars locally. Editor/save JSON is imported manually, not submitted as API JSON.
4. Review current template inputs and pricing in Cloud UI; request explicit run approval.
5. Track one owned async job through terminal status, retrieve only available outputs, and hash them.
6. Stage the asset without replacing originals. Perform application-specific import and review.
7. Save the native project only when authorized; export the deliverable, reopen it, and append provenance.
8. Promote a preset only after its application acceptance tests and shared benchmark gate pass.

## Shared test matrix

- **Static:** malformed/empty JSON rejection; missing sidecar; hash mismatch; unsupported format; path collision; secret-pattern scan.
- **Job:** queue wait, wait timeout, terminal failure, cancellation, output-not-ready, dropped submission response, expired output URL.
- **Data:** unauthorized input blocked, wrong aspect ratio/color profile, missing texture/link, oversized file, duplicate output name.
- **Preservation:** original project hash unchanged until authorized save; unrelated content remains; native file reopens.
- **Acceptance:** visual result plus measurable app-specific checks; reviewer can reject without destructive cleanup.

## Dependencies and rollback

Cloud availability, current account entitlements, template node support, and application MCP capabilities are explicit prerequisites. No adapter may invent missing operations. Rollback means retain the prior workflow/options version and original native project, stop new submissions, and mark affected outputs unaccepted; it does not mean deleting evidence or repeatedly repairing an uncertain document.
