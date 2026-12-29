# Comfy Cloud and ComfyUI Local clients

Synchronous Python 3.9+ execution clients implemented with the standard library.
The shared facade supports **Comfy Cloud** and an explicitly selected **loopback
ComfyUI** server for desktop-application adapters.

## Explicit backend selection

Use `comfy_execution_client.py` for the common execution contract:

```python
from comfy_execution_client import ComfyExecutionClient, ComfyExecutionError

client = ComfyExecutionClient(
    backend="local",  # exactly "cloud" or "local"
    local_base_url="http://127.0.0.1:8188",
)
prompt_id = client.submit(workflow)
job = client.wait_for_job(prompt_id)
png = client.download_output_bytes("result.png", "", "output")
```

Cloud construction instead requires `api_key="..."`. Construction validates only
the selected configuration and creates that backend; it performs **no network
access**. The facade never autodetects a server, changes backend during its
lifetime, or falls back to Cloud after a local failure.

`ComfyCloudClient` in `comfy_cloud_client.py` and `LocalComfyUIClient` in
`local_comfyui_client.py` remain separate implementations. The facade normalizes
their expected execution errors as `ComfyExecutionError`; invalid constructor or
polling arguments use `ValueError`.

## Common execution contract

Every facade instance exposes:

| Member | Meaning |
| --- | --- |
| `backend` | Stable string: `cloud` or `local`. |
| `supports_uploads` | `True` for both backends. |
| `supports_cancellation` | `True` for Cloud; `False` for local. |
| `upload_bytes(data, filename, content_type)` | Upload bounded PNG, JPEG, or WEBP bytes and return the server-assigned image name. |
| `submit(workflow)` | Submit one API graph once and return its owned job/prompt ID. |
| `wait_for_job(prompt_id, ...)` | Poll for terminal state with bounded timing and optional progress/cancellation callbacks. |
| `download_output_bytes(filename, subfolder, output_type, max_bytes=...)` | Retrieve one validated output descriptor into bounded memory. |
| `cancel_job(prompt_id)` | Request Cloud job cancellation; local always reports it as unsupported. |

Submission, upload, download, and cancellation are not automatically retried.
After an ambiguous submission failure, inspect the selected service before a
manual retry. A wait timeout does not prove that execution stopped.

Local cancellation is deliberately unsupported. ComfyUI's `/interrupt` operation
is server-wide rather than job-scoped, so `cancel_job()` and a true local
cancellation callback **never send `/interrupt`**. Applications should disable
their cancellation control when `supports_cancellation` is false.

## Backend-specific behavior

### Comfy Cloud

`ComfyCloudClient` additionally provides `run()`, file uploads, saved-workflow
listing/content retrieval, and non-overwriting multi-output downloads. Saved
workflow discovery is read-only, uses GET, and never submits a job. Cloud job
cancellation uses the owned job's v2 cancellation endpoint.

Cloud requests use HTTPS to `cloud.comfy.org`; credentials are removed on
redirects. Partner-node submission places `api_key_comfy_org` in request
`extra_data`, not in the reusable graph. Expected failures use
`ComfyCloudError`, with bounded diagnostics and credential redaction.

```python
from comfy_cloud_client import ComfyCloudClient

client = ComfyCloudClient(api_key="your-key", request_timeout=30.0)
remote_name = client.upload_file("input.webp")
workflow["12"]["inputs"]["image"] = remote_name
prompt_id = client.submit(workflow)
job = client.wait_for_job(prompt_id)
paths = client.download_outputs(job, "outputs")
```

### ComfyUI Local

`LocalComfyUIClient` accepts only an explicit HTTP(S) loopback URL
(`localhost`, `127.0.0.1`, or `::1`), by default
`http://127.0.0.1:8188`. It is unauthenticated and rejects redirects away from
loopback. It validates API-format graphs and requires at least one `SaveImage`;
editor/save JSON is not submitted directly.

- Uploads are bounded to 50 MiB and support PNG, JPEG, and WEBP, with consistent
  filename/MIME metadata and collision-resistant remote names.
- Output descriptors validate filename, relative subfolder, and output type.
  `download_output_bytes()` has a configurable positive ceiling up to 100 MiB.
- `download_outputs()` writes discovered outputs through exclusive file creation.
- `server_report()` provides explicit read-only server/model/node inventory; it
  is not called by facade construction or normal submission.

A local workflow must reference models and nodes already installed in that
ComfyUI instance. Local execution does not install models, convert arbitrary
editor graphs, upload data to Cloud, or provide Cloud saved-workflow discovery.

## Application limits

The shared byte-level contract does not weaken an application's policy. GIMP,
for example, still exports image inputs as PNG and accepts only PNG output.
Treat local and Cloud catalogs, credentials, job IDs, costs, and provenance as
separate even when the same facade methods are used.

## Offline and live verification

Run the shared suite from this directory:

```sh
python3 -m unittest discover -s tests -v
```

Current recorded offline verification is **54 shared tests passing**. Across the
shared, GIMP, Inkscape, and Scribus suites, **251 tests pass** (54 + 119 + 61 +
17); these tests use mocks/fixtures and do not prove GTK interaction or model
quality.

A new live, model-free local smoke also passed:

| Evidence | Value |
| --- | --- |
| Job | `050523f4-285a-48b5-b433-13726ce97909` |
| Workflow SHA-256 | `c808f613d4270f2eff3a4d260b3b479df8572554ecdb4ead6b0c4003f48b60cd` |
| Output SHA-256 | `003d06aae50780da5e94ecbb6da5e74abb5c8a8e53684cc4ee6cc457ba9edc29` |
| Output | `Exports/ComfyUI/local-solid-image-smoke-v2/solid-image/outputs/AIWorkspaceLocalSmoke_00001.png` |
| Visual review | Uniform 64 × 64 dark-blue PNG |

This smoke verifies local execution, history, and output retrieval without a
diffusion model. SDXL Turbo live adapter validation is also complete: one GIMP
`ComfyExecutionAdapter` generation succeeded and its blue-cup output passed
visual review. This is one controlled observation, not real GTK interaction,
production acceptance, a benchmark, or Cloud equivalence. See the workspace's
`Documentation/Development/local-comfyui-integration.md` for exact evidence.

## Controlled local test runner

`local_test_runner.py check` performs read-only inventory. To execute an
already-reviewed API-graph suite, use `run --suite ... --results-dir ...
--execute`; the result directory must be new. The runner records owned prompt
IDs, exact workflow/output hashes, and failures without automatic retries.

```sh
python3 local_test_runner.py run \
  --suite tests/fixtures/local-smoke-suite.v1.json \
  --results-dir /path/to/a/new/result-directory \
  --execute
```

From the workspace root, see
`Documentation/Development/local-testing-infrastructure.md` for runner details
and `Documentation/Development/local-comfyui-integration.md` for integration
status and remaining acceptance work.
