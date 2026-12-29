# Documentation guide

This guide identifies the purpose and authority of workspace documentation. It is intended for both humans and agent platforms and has no Obsidian dependency.

## Reading order

1. Start with the root [knowledge map](../Home.md).
2. Read only the policies and application skills relevant to the task.
3. Use [Development](Development/README.md) for the current cross-project roadmap and its dated implementation proposals. Check individual document dates and statuses; a newer configuration proposal may refine an earlier roadmap without proving implementation.
4. Use [Architecture](Architecture/) for implemented or proposed system design, checking each document's stated scope.
5. Use [Workflows](Workflows/README.md) for application milestones, implementation handoffs, and acceptance gates.
6. Use [Guidelines](Guidelines/) for current evaluation and selection guidance.
7. Use [Benchmarks](Benchmarks/) for protocols, proposals, run records, reviews, and evidence. Do not treat every file in this directory as an accepted result.

## Authority classifications

Classify a document before relying on it. Existing filenames and content provide this information until metadata is added deliberately.

| Classification | Meaning | How an agent should use it |
|---|---|---|
| Policy | Mandatory operating rule | Apply within its stated scope |
| Procedure | Approved way to perform a task | Follow only when prerequisites and scope match |
| Architecture | System structure and contracts | Distinguish current implementation from proposed design |
| Plan | Intended future work | Never claim the work is complete |
| Proposal | Candidate approach awaiting approval | Do not treat as adopted policy or evidence |
| Run record | Evidence for a particular execution | Do not generalize beyond the recorded inputs and result |
| Benchmark report | Evaluation within a defined protocol | Preserve its scope, reviewer disposition, and limitations |
| Decision record | Rationale for an architectural choice | Use with its date and any superseding decision |
| Historical or conversational | Retained context | Do not use as current operating guidance |

## Optional metadata convention

New or substantially revised documents may use this YAML front matter when it reduces ambiguity:

```yaml
---
type: policy | procedure | architecture | plan | proposal | run-record | benchmark-report | decision-record | historical
status: active | draft | superseded | historical
updated: YYYY-MM-DD
---
```

Metadata is declarative navigation, not proof of correctness or completion. Do not mass-assign statuses by filename or guess the status of historical evidence. Superseded documents should identify their replacement in prose or metadata.

Structured state remains authoritative in its own scope: for example, `Workflows/Comfy-Cloud/manifest.v1.json` records per-workflow execution, while `Config/Common/workspace.yaml` defines canonical paths. Markdown summaries must not contradict those records.

## Benchmark selection

Prefer the applicable versioned protocol and reusable methodology. Treat proposals, manual instructions, ingestion reports, blinded-review keys, individual runs, and final paired reviews as different evidence types. When several versions exist, read the version history and reviewer disposition rather than assuming that the highest filename version is accepted.

## Maintenance

- Keep summaries consistent with structured manifests.
- Keep the [development roadmap](Development/README.md) linked from architecture, workflow, guideline, and benchmark documents when it changes their future scope. Do not mark planned client migration, local execution, or local benchmarking as implemented without code and validation evidence.
- Link related documents instead of duplicating their content.
- Record meaningful status changes and superseding documents.
- Preserve run evidence and historical records; do not rewrite them into apparent current policies.
- Report unresolved contradictions rather than allowing an automated gardener to rewrite authority or status.
