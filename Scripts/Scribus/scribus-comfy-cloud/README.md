# Scribus Comfy Cloud MVP

A single-purpose **legacy Scribus 1.6/1.7 Scripter** script. It chooses a local
Comfy **API-format workflow JSON**, optionally applies exact node/input overrides,
submits one explicitly confirmed Comfy Cloud generation, downloads one PNG, and
places that raster in an image frame. It uses only Scribus `valueDialog`,
`fileDialog`, and `messageBox` for interaction—no GTK, Qt, Tk, or other GUI toolkit.

The script does **not** rasterize pages, modify text/vector objects, save or overwrite
an `.sla`, export PDFs, retry submissions, or guess workflow node IDs.

## Requirements

- Scribus 1.6 or 1.7 with the legacy Python Scripter console.
- The shared workspace client at exactly:

  ```text
  $AI_WORKSPACE/Scripts/Common/comfy-cloud-client/comfy_cloud_client.py
  ```

  The integration uses its actual `ComfyCloudClient(api_key)` API:
  `upload_file(path)`, `submit(workflow)`, `wait_for_job(prompt_id)`, and
  `download_outputs(job, destination)`. It deliberately does not use `run(...)`, so
  the prompt ID returned by `submit` remains available for provenance.
- `AI_WORKSPACE` and `COMFY_API_KEY` present in the **Scribus process environment**.
  Variables available to a terminal or agent are not automatically available to
  Scribus. Restart Scribus after changing its launch environment.
- A Comfy Cloud account, subscription/credits, and access to every model/node used
  by the workflow. Local model files are not uploaded by this script.

No third-party Python packages are needed by this wrapper. Do not put the API key in
the script, workflow, options, sidecar, or shell history. Use a dedicated revocable key.

## Installation

The files already occupy the intended workspace location:

```text
$AI_WORKSPACE/Scripts/Scribus/scribus-comfy-cloud/
├── scribus-comfy-cloud.py
├── README.md
└── tests/test_scribus_comfy_cloud.py
```

Install the shared client separately at its mandated path if it is absent. This MVP
intentionally does not copy or embed a second HTTP client.

In Scribus, open the intended editable publication and use **Scripter > Console** (or
**Script > Console**, depending on version), then execute `scribus-comfy-cloud.py`
through **Run Script**/**Load Script**. Do not run it with ordinary system Python:
the `scribus` module exists inside Scribus, not in a normal external interpreter.

## Configuration

Choose any local API-format workflow JSON when prompted. Companion discovery follows
the adapter naming convention:

- `poster.api.v1.json` uses `poster.api.options.v1.json`.
- Plain `poster.json` uses `poster.options.json`.

For example, an optional companion controls overrides with exact mappings:

```json
{
  "prompt": {"node": "6", "input": "text"},
  "seed": {"node": "3", "input": "seed"},
  "source_image": {"node": "10", "input": "image"},
  "metadata": {
    "model_family": "Example model",
    "notes": "Production review required"
  }
}
```

- Every mapping is the **exact string node ID and exact input name** in the API JSON.
- `prompt`, `seed`, and `source_image` are independently optional. An omitted mapping
  leaves the workflow's existing value untouched. No heuristic searches for KSampler,
  CLIPTextEncode, LoadImage, or similarly named nodes.
- If `prompt` is mapped, a required prompt dialog appears (maximum 20,000 characters).
- If `seed` is mapped, enter an integer from `0` through `2^53 - 1`.
- If `source_image` is mapped, choose a PNG up to 50 MiB. After paid/upload consent,
  the shared client's `upload_file(path)` uploads it once and the returned Cloud
  filename is assigned only to the mapped input. The source file and Scribus document
  pixels are not modified.
- `metadata` is optional JSON-only provenance context. Do not include secrets.
- Unknown keys, incomplete mappings, missing nodes/inputs, oversized files, malformed
  JSON, and editor-format graphs stop the run before submission.

### Manual Comfy Cloud UI import / API JSON

If the workflow is in the editor/save format (a top-level `nodes` array), this script
rejects it rather than attempting a fragile conversion. Import that JSON manually into
the Comfy Cloud canvas, inspect its nodes/models/links, and save it in the Cloud account.
Then use your ComfyUI/Cloud environment's supported **API-format export** to obtain the
node-ID-keyed JSON required here. Keep the editable graph as the source of truth.

Manual import/saving in the Cloud UI does not run a generation and does not configure
this script's mappings. After export, verify the exact node IDs and input names before
creating `.options.json`. Cloud model availability and pricing remain authoritative.

## Included Scribus example

A ready-to-select, independently authored API graph and companion are available at:

```text
$AI_WORKSPACE/Workflows/Comfy-Cloud/Scribus/
├── nano-banana-3-text-to-image.api.v1.json
└── nano-banana-3-text-to-image.api.options.v1.json
```

The graph uses `GeminiNanoBanana3` node `5` for an editorial 1K image and `SaveImage`
node `2` with prefix `scribus/nano-banana-3`. Its companion maps only `5.prompt` and
`5.seed` (default `42`) and records non-secret model/purpose metadata. Select the
**`.api.v1.json`**, not the options file, when the script asks for a workflow. The
companion is discovered automatically. Model availability, output count/format, and
charges are confirmed only by Cloud at runtime; bundling the JSON is not a generation
or compatibility claim.

## Use

1. Open the correct `.sla` and go to the intended page.
2. To reuse a frame, explicitly select **one existing image frame**. The returned PNG
   is loaded into that frame with `loadImage`; the frame's existing geometry/scaling
   settings are left to Scribus. Selecting a text frame never modifies that text frame.
3. Run the script and choose the local workflow.
4. Complete only the mapped prompt/seed/source dialogs.
5. Read the paid-service warning. It explains whether a source PNG will leave the device
   and identifies the insertion behavior. Choose **No** to stop before client creation,
   upload, or submission. Choosing **Yes** authorizes one job, not an automatic retry.
6. If no image frame was explicitly selected (or selection changed before placement),
   a second confirmation is required. **Yes** creates a clearly named `Comfy Cloud …`
   image frame centered within the current page's available margin area and sized to
   the PNG aspect ratio. **No** leaves the document unchanged; files remain on disk.
7. Inspect the actual placement and manually save the `.sla` only if desired.

Cloud prompts, settings, workflow content, and any selected source PNG become remote
service content. Remote retention/deletion is governed by Comfy Cloud, not this script.
An error after submission may have an unknown remote outcome: check Cloud using the job
ID before deciding whether to run again. The script never automatically resubmits.

## Outputs and provenance

Each successful result uses collision-resistant downloaded filenames under:

```text
$AI_WORKSPACE/Exports/Scribus/
├── <Cloud-output-name>.png
└── <Cloud-output-name>.provenance.json
```

The shared client downloads every declared output without overwriting existing files.
This wrapper then requires **exactly one downloaded PNG**; zero or multiple PNGs cause
an explicit error before document placement. Non-PNG downloads are never placed. The
PNG is fully downloaded and validated before placement so a placement failure does not
discard the result.
The sidecar records:

- original workflow/options absolute paths and SHA-256 hashes;
- `prompt_id` exactly as returned by `submit` (also mirrored as `job_id` for clarity);
- known model/loader input values and optional non-secret options metadata;
- completed-job metadata from `wait_for_job`, source-image SHA-256 when applicable,
  and PNG size;
- selected/new/failed/skipped placement status and frame name;
- `sla_saved_by_script: false`.

Prompt text, API keys, and source pixels are not copied into the sidecar. Existing
output files are never intentionally overwritten. No `.sla` save, Save As, PDF export,
preflight, or document closing is performed.

## Print-production limitations

Cloud output is an ordinary RGB-oriented raster asset, **not a print-ready publication**.
This MVP does not establish or verify ICC profiles, CMYK conversion, total ink coverage,
spot colors, transparency behavior, effective PPI, resampling, cropping, overprint,
bleed, trim/crop marks, fonts, PDF/X compliance, or PDF output settings.

Those remain deliberate Scribus/production tasks. Confirm pixel dimensions and effective
resolution at final placed size, obtain the printer's ICC/bleed/PDF specification, manage
color in Scribus, inspect links and visual output, run preflight, and export/verify the
PDF separately. Do not enlarge a small generated raster blindly. Preserve the editable
SLA; the PNG and any PDF are derivatives, not replacements for it.

## Offline validation

From any working directory, with `AI_WORKSPACE` set:

```bash
python3 -m py_compile \
  "$AI_WORKSPACE/Scripts/Scribus/scribus-comfy-cloud/scribus-comfy-cloud.py" \
  "$AI_WORKSPACE/Scripts/Scribus/scribus-comfy-cloud/tests/test_scribus_comfy_cloud.py"
python3 -m unittest discover \
  -s "$AI_WORKSPACE/Scripts/Scribus/scribus-comfy-cloud/tests" -v
```

Tests use standard-library `unittest`, temporary directories, a minimal fake legacy
Scripter API, and mocked clients. They cover configuration, exact overrides, paid-cancel
behavior, submit/wait/download staging, exactly-one-PNG validation, selected-frame
placement, confirmed new-frame placement, source upload targeting, prompt-ID provenance,
and absence of automatic SLA saving.
They perform no network calls and do not establish live Scribus/Cloud compatibility.
