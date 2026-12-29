# Comfy Cloud client

A synchronous Python 3.9+ client for Comfy Cloud, implemented entirely with the
Python standard library. It is suitable for embedding in GIMP, Inkscape, Blender,
Scribus, and other desktop-application plugins.

## Features

- Read-only saved-workflow listing (bounded to 500 records) and editor-content retrieval by UUID. These methods use GET and never submit jobs.
- PNG, JPEG, and WEBP multipart uploads from files or memory, with generated collision-resistant names and an explicit `type=input` form field.
- Single-attempt workflow submission; failed or ambiguous submissions are never
  automatically retried. Partner-node requests include `api_key_comfy_org` in
  `extra_data` as required by Comfy's API-key integration, while reusable workflow
  graphs remain credential-free.
- Job polling, progress callbacks, cooperative cancellation, and bounded timeouts.
- Failed-job errors retain the owned prompt ID and bounded provider/node details,
  including top-level and nested `execution_error` messages, without serializing
  raw inputs or tracebacks.
- Recursive output discovery across varying job schemas, with deduplication.
- Authenticated downloads limited to 100 MB per output. `download_output_bytes()` supports bounded in-memory retrieval of one complete `(filename, subfolder, type)` descriptor; `download_outputs()` writes each result through exclusive file creation.
- Safe local filenames that preserve extensions and never overwrite existing files.
- HTTPS-only requests to `cloud.comfy.org`; credentials are stripped on redirects.
- Bounded API-response reads and errors that do not intentionally expose the key.

## Usage

Keep `comfy_cloud_client.py` on the plugin's Python import path, then:

```python
from comfy_cloud_client import ComfyCloudClient, ComfyCloudError

client = ComfyCloudClient(api_key="your-key", request_timeout=30.0)
try:
    outputs = client.run(
        workflow,
        destination="/path/to/outputs",
        uploads={("12", "image"): "/path/to/input.png"},
    )
except ComfyCloudError as error:
    # Present the safe, actionable message in the host application's UI.
    print(error)
```

`run` deep-copies the supplied workflow. Each uploads key identifies a node's
`inputs` entry, and each value is a local file path. The input is uploaded before
the workflow is submitted exactly once.

For read-only saved-workflow discovery, call `list_saved_workflows()` and then
`get_saved_workflow(workflow_id)`. Validate and adapt returned editor/save JSON
in the application adapter; neither method submits a job.

For finer control, call `upload_file`, `submit`, `wait_for_job`, and
`download_outputs` separately:

```python
remote_name = client.upload_file("input.webp")
workflow["12"]["inputs"]["image"] = remote_name
prompt_id = client.submit(workflow)
job = client.wait_for_job(
    prompt_id,
    progress=lambda current: print(current.get("status")),
    cancel_requested=lambda: False,
)
paths = client.download_outputs(job, "outputs")
```

A cancellation callback returning `True` triggers one `cancel_job()` `POST` request
to the job's cancellation endpoint. The optional `cancel_sent` callback runs only after
that request succeeds, allowing adapters to distinguish transmission from terminal
cancellation. Polling then continues until the service reports a terminal state or the
overall timeout expires. A timeout does **not** imply that the remote job stopped.

For in-memory application inputs, use `upload_bytes(data, "layer.png", "image/png")`.
An adapter can apply stricter content and size checks before delegation; the GIMP adapter
retains its 50 MiB PNG-only contract.

## Error handling and retries

All expected API, response-validation, download, and local I/O failures use
`ComfyCloudError`. Programming errors in constructor or polling arguments use
`ValueError`. Submission has no automatic retry because retrying after an
ambiguous network failure can create and charge for a duplicate job. Check the
job in Comfy Cloud before manually retrying.

## Tests

From this directory:

```sh
python3 -m unittest discover -s tests -v
```

The tests use an in-memory mocked opener and do not access Comfy Cloud or require
an API key.

## Local ComfyUI testing backend

`local_comfyui_client.py` is a separate, unauthenticated loopback backend. It does
not relax the Cloud client's HTTPS or credential rules and does not assume that
Cloud job schemas or cancellation operations apply locally.

Use `local_test_runner.py check` for a read-only server/model/node inventory. To
execute an already-reviewed API-graph suite, use `run --suite ... --results-dir ...
--execute`; the result directory must be new. The runner records owned prompt IDs,
exact workflow and output hashes, and per-test failures without automatic retries.
It does not install models, convert editor JSON, upload inputs, resume suites, or
perform visual/model-quality review.

Run the model-free smoke suite only when local execution is intended:

```sh
python3 local_test_runner.py run \
  --suite tests/fixtures/local-smoke-suite.v1.json \
  --results-dir /path/to/a/new/result-directory \
  --execute
```

See `Documentation/Development/local-testing-infrastructure.md` in the workspace
for the verified environment, live smoke evidence, and remaining limitations.
