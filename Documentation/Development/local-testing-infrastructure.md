# Local Testing Infrastructure

**Document Type:** Plan and implementation record
**Status:** Active — facade, model-free smoke, and one reviewed SDXL Turbo GIMP-adapter execution verified
**Created:** 2026-12-28
**Last Updated:** 2026-12-29

## 1. Verified environment

The existing local server was retained; no installation, restart, or network-listen change was performed. The initial preflight preceded the later explicitly authorized SDXL Turbo checkpoint download.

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
| Diffusion weights at initial preflight | no checkpoints or diffusion-model files installed |
| Diffusion weights after reviewed setup | `sd_xl_turbo_1.0_fp16.safetensors`, 6,938,081,905 bytes; published SHA-256 matched |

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

The local client also supports bounded PNG/JPEG/WEBP in-memory uploads and bounded descriptor-based in-memory output retrieval. GIMP applies its narrower PNG-only, 50 MiB policy through the shared facade.

This slice deliberately has no Cloud credentials, editor-to-API conversion, automatic model selection, automatic paid fallback, or supported cancellation method. ComfyUI's running-job `/interrupt` is server-wide and must not be presented as job-scoped cancellation.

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

The facade implementation was subsequently smoke-tested once as job `050523f4-285a-48b5-b433-13726ce97909`. It used the same workflow hash and produced the same 489-byte output hash under `Exports/ComfyUI/local-solid-image-smoke-v2/`; separate `review.v1.json` records the passed 64×64 dark-blue visual review.

This establishes local API submission/history/retrieval/provenance plumbing only. By itself it does not establish a diffusion model, a local GIMP adapter, model quality, benchmark equivalence, performance, electricity cost, or production readiness.

## 5. Live SDXL Turbo GIMP-adapter acceptance

The first reviewed local model candidate was adapted separately from the official `sdxlturbo_example` template. Its license, checkpoint size/hash, built-in nodes, and 8 GiB resource route were reviewed before execution. The editor/API companions and local catalog are under `Workflows/ComfyUI-Local/GIMP/`; the source template is preserved separately.

| Field | Evidence |
|---|---|
| Model | `sd_xl_turbo_1.0_fp16.safetensors` |
| Model SHA-256 | `e869ac7d6942cb327d68d5ed83a40447aadf20e0c3358d98b2cc9e270db0da26` |
| Live graph validation | valid; zero errors/warnings; no partner nodes or credit spend |
| Owned job ID | `9ea2d401-b157-46cf-b1a2-8afac4839e03` |
| Independent status | completed via Comfy MCP Local |
| Source graph SHA-256 | `626af95bacf2ef1904bed29b25a65d07947e479a07afdd1d614d19155b2ae6c3` |
| Prepared graph SHA-256 | `515edb9be2453585747c0a4b6e2317b1436b5b2f13cdae3289c012b18c73e07f` |
| Output | `Exports/ComfyUI/local-sdxl-turbo-gimp-v1/GimpComfyCloud_00001_.png` |
| Output SHA-256 | `10ee8d4cfd039b4bd0d1df542802382947425b2c0473b603efb2cd634a79cb3b` |
| Technical review | PNG integrity/full decode passed; 512×512 RGB, 263,136 bytes |
| Visual review | Recognizable blue ceramic cup on a wooden table with soft daylight; passed |
| Runtime observation | 7.027 seconds through the adapter; one observation, not a benchmark |

The exact prompt/settings, prepared graph, run record, and separate technical/visual review are preserved in that output directory. This establishes one controlled local execution through GIMP's `ComfyExecutionAdapter`: catalog loading, preparation, loopback submission, history, bounded retrieval, and provenance. It does not establish real GTK interaction, Cloud equivalence, production acceptance, or a general model ranking.

## 6. Remaining implementation gates

1. Exercise the installed GIMP dialog with real GTK interaction, including backend switching, catalog isolation, consent reset, local Generate, output insertion, and disabled local cancellation.
2. Review each additional model independently for license, exact files/hashes, installed nodes, resource feasibility, and user authorization before download. Hosted partner-node graphs are not local candidates and must not be converted into supposed equivalents silently.
3. Validate independently authored/versioned local graphs against live nodes and models before each controlled run; keep technical and visual acceptance separate.
4. For authorized local image-input tests, preserve input classification, source-before-mask ordering, path confinement, output safety, and exact hashes.
5. Add job-scoped queued-job deletion only if needed. Do not add running-job cancellation until safe coordination with other local jobs is designed and tested.
6. Add interrupted-run recovery that reads existing owned IDs instead of resubmitting. The current intentionally new-directory runner does not resume suites.
7. Do not infer electricity savings, model rankings, or production readiness from the smoke fixture or the single SDXL Turbo observation.

The local-infrastructure foundation and first model-adapter acceptance are complete; broader model suites and the Inkscape P3 evaluation remain open.
