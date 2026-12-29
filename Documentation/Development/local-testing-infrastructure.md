# Local Testing Infrastructure

**Document Type:** Plan and implementation record
**Status:** Active — foundation implemented and smoke-tested; diffusion-model suites pending
**Created:** 2026-12-28
**Last Updated:** 2026-12-29

## 1. Verified environment

The existing local server was retained; no installation, restart, network-listen change, or
model download was performed.

| Item | Verified value on 2026-12-29 |
|---|---|
| URL | `http://127.0.0.1:8188` |
| ComfyUI | 0.50.0 (`cf82f2ac9`, current against installed-version check) |
| Python / PyTorch | 3.13.15 / 2.14.0+cu130 |
| GPU | NVIDIA GeForce RTX 3060 Ti, 8 GiB nominal VRAM |
| Live VRAM at preflight | 8,240,300,032 bytes total; approximately 6.9 GiB free |
| System RAM | approximately 62.2 GiB total |
| Queue before smoke test | empty |
| Node classes | 1,175 |
| Diffusion weights | no checkpoints or diffusion-model files installed |

Comfy MCP Local connectivity was independently confirmed. The 8 GiB GPU is suitable for
current smaller image models, subject to each model's requirements; it is not evidence that
large image or video benchmark candidates will run. Do not route work from the server merely
because the Cloud and local tools have similar names.

## 2. Implemented foundation

Authoritative source: `Scripts/Common/comfy-cloud-client/`.

### `local_comfyui_client.py`

A Python 3.9+, standard-library local backend separate from the authenticated Cloud client:

- accepts only explicit loopback HTTP(S) origins (`localhost`, `127.0.0.1`, or `::1`);
- performs bounded `/system_stats`, `/object_info`, `/models`, and per-folder model reads;
- validates non-empty API-format graphs, internal links, and a `SaveImage` output;
- submits once to `/prompt`, returns the owned `prompt_id`, and never blindly retries;
- polls `/history/{prompt_id}` until explicit success, failure/interruption, or timeout;
- retrieves descriptors from `/view`, rejects traversal and oversized/empty outputs, and
  never overwrites an existing local file.

The larger `/object_info` inventory has a separate 32 MiB bound; ordinary JSON remains
bounded to 2 MiB. Output downloads are bounded to 100 MiB each.

This slice deliberately has no Cloud credentials, editor-to-API conversion, input upload,
automatic model selection, automatic paid fallback, or cancellation method. ComfyUI's
running-job `/interrupt` is server-wide and must not be presented as job-scoped cancellation.

### `local_test_runner.py`

Two explicit commands:

```bash
cd "$AI_WORKSPACE/Scripts/Common/comfy-cloud-client"

# Read-only live preflight; no jobs submitted.
python3 local_test_runner.py check

# Optionally preserve a new report; parent must exist and file must not exist.
python3 local_test_runner.py check \
  --output "$AI_WORKSPACE/Exports/ComfyUI/local-preflight.v1.json"

# Execute an explicitly reviewed local API-graph suite into a NEW directory.
python3 local_test_runner.py run \
  --suite tests/fixtures/local-smoke-suite.v1.json \
  --results-dir "$AI_WORKSPACE/Exports/ComfyUI/my-new-local-run" \
  --execute
```

A suite contains a safe `id` and a nonempty `tests` list. Each test has a unique `test_id`
and a relative API-workflow path confined to the suite directory tree. The runner validates
every graph before creating results, requires a new result directory, records exact workflow
bytes/SHA-256 and base URL, persists an owned job ID immediately after submission, downloads
nonempty outputs, records output sizes/hashes, and writes per-test and summary JSON.
Independent later tests continue after a failure; no failed or ambiguous submission is
retried. The runner's `visual_review` remains `not-performed` until a separate review record
exists.

The runner executes already-authored API graphs. It does not interpret benchmark prompt
records as graphs, install models, rank models, or establish design acceptance.

## 3. Fixtures and automated coverage

- `tests/fixtures/local-solid-image.api.v1.json`: two-node `EmptyImage` → `SaveImage` graph,
  64×64 RGB color `#00122D`; no model, upload, GPU diffusion, or paid partner node.
- `tests/fixtures/local-smoke-suite.v1.json`: one declared infrastructure test.
- `tests/test_local_comfyui_client.py`: loopback restrictions, graph rejection, submission,
  owned IDs, history success/failure/timeout, output safety/collisions, and read-only preflight.
- `tests/test_local_test_runner.py`: suite validation, path confinement, independent failure,
  result hashes/IDs, and existing-result refusal.

Validation on 2026-12-29:

- Pre-change baselines: 25 shared-client tests and 103 GIMP tests passed.
- After adding local infrastructure: all 38 shared tests passed.
- After the GIMP shared-client migration additions: the combined shared/local suite increased
  to 43 tests, including in-memory upload, owned IDs on node errors, cancellation hooks, and
  bounded descriptor-based byte retrieval. This is Cloud/offline coverage, not additional local
  execution evidence.
- Comfy MCP Local workflow validation: valid, zero errors/warnings, no partner nodes,
  `spends_credits: false`.

## 4. Live smoke evidence

One local smoke job was submitted once through the new runner:

| Field | Evidence |
|---|---|
| Owned job ID | `7b8dc53a-718e-4304-a432-8fc99d72c183` |
| Independent status | Comfy MCP Local reports `completed` |
| Workflow SHA-256 | `c808f613d4270f2eff3a4d260b3b479df8572554ecdb4ead6b0c4003f48b60cd` |
| Output | `Exports/ComfyUI/local-solid-image-smoke-v1/solid-image/outputs/AIWorkspaceLocalSmoke_00001.png` |
| Output SHA-256 | `003d06aae50780da5e94ecbb6da5e74abb5c8a8e53684cc4ee6cc457ba9edc29` |
| Technical review | PNG integrity/full decode passed; 64×64 RGB, 489 bytes |
| Visual review | Uniform expected dark-blue image passed |
| Run records | `summary.json`, `solid-image/run.json`, and `review.v1.json` beside the output |

This establishes local API submission/history/retrieval/provenance plumbing only. It does not
establish a diffusion model, a local GIMP adapter, model quality, benchmark equivalence,
performance, electricity cost, or production readiness.

## 5. Remaining implementation gates

1. Select model candidates from the applicable benchmark protocol and verify their actual
   licenses, files, sizes, node requirements, and 8 GiB VRAM feasibility.
2. Obtain authorization before downloading models; install them in the local ComfyUI
   workspace, then rediscover the files live. Hosted partner-node graphs are not local
   candidates and must not be converted into supposed equivalents silently.
3. Create independently authored/versioned local API graphs and suite declarations. Validate
   against live nodes and models before each controlled run.
4. Add local input upload only when an authorized image-input test requires it; preserve
   input classification, path confinement, output safety, and exact hashes.
5. Add job-scoped queued-job deletion only if needed. Do not add running-job cancellation
   until safe coordination with other local jobs is designed and tested.
6. Add interrupted-run recovery that reads existing owned IDs instead of resubmitting. The
   current intentionally new-directory runner does not resume suites.
7. Run technical and visual review separately and record acceptance, runtime, failures, and
   resource observations. Do not infer electricity savings or model rankings from the smoke
   fixture.

The roadmap's local-infrastructure foundation is complete; the later model-download and
Inkscape P3 evaluation tasks remain open.
