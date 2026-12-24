# Inkscape Comfy Cloud SVG extension (MVP)

Runs a **local ComfyUI API-format workflow JSON** through the workspace's shared Comfy Cloud client, validates one downloaded SVG, and returns it through Inkscape's effect stdout as a new document. The effect declares `needs-document="false"` and never reads or replaces the current document. The shared client downloads into the requested output directory with exclusive, collision-safe filenames; the extension does not create a second copy.

> **Paid API warning:** submitting a workflow can consume Comfy Cloud credits and send prompts, workflows, and any selected input image to Comfy Cloud. The client submits once and never automatically retries. After a timeout or ambiguous error, check Cloud before running again. No credentials are included and no Cloud generation is needed to install or test this extension.

## Requirements

- Inkscape **1.2 or newer**, with its bundled Python and `inkex` module.
- `AI_WORKSPACE` set to the absolute workspace root in the environment inherited by Inkscape.
- Shared client at `$AI_WORKSPACE/Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`.
- `COMFY_CLOUD_API_KEY` set in Inkscape's environment. Do not put credentials in JSON or SVG files.
- The shared client API used here is `ComfyCloudClient(api_key)` plus `run(workflow, destination, uploads={(node_id, input_name): path}) -> list[Path]`. It handles `upload_file`, `submit`, `wait_for_job`, and `download_outputs`; this extension contains no independent network implementation.

Missing workspace/client/key configuration produces an actionable error. Restart Inkscape after changing environment variables.

## Install

Copy **both** `inkscape-comfy-cloud.inx` and `inkscape-comfy-cloud.py` into Inkscape's user extensions directory. The exact `extensions` directory can also be found under **Edit → Preferences → System → User extensions**.

- **Linux:** `~/.config/inkscape/extensions/`
- **macOS:** `~/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/`
- **Windows:** `%APPDATA%\inkscape\extensions\`

Keep file names unchanged, restart Inkscape, then choose **Extensions → Generate → Comfy Cloud SVG**. Creating this source directory does not install the extension or modify application files.

## Options

| Option | Behavior |
|---|---|
| Local API workflow JSON path | Required. Editor/save-format graphs with a top-level `nodes` array are rejected. Use API format with top-level node IDs, `class_type`, and `inputs`. The default is the included Recraft API graph described below. |
| Prompt override | Optional. Requires an explicit prompt mapping. |
| Seed override | Optional integer from 0 through `2^53 - 2`; blank preserves the workflow value. Requires an explicit seed mapping. |
| Output directory | Defaults to `$AI_WORKSPACE/Exports/Inkscape`. The shared client never overwrites existing outputs. |
| Input image path | Optional PNG, JPEG, or WebP. Requires an explicit image mapping. Its exact `(node_id, input)` pair is passed to the shared client as an upload target. |

Exactly one downloaded `.svg` is required. The extension verifies that it is a file directly inside the requested directory, reads at most 25 MB, and validates it before returning its bytes to stdout. Its path is reported through Inkscape's extension message channel. If an Inkscape packaging/build does not display the returned effect document, open that reported SVG with **File → Open**; this creates a separate document and leaves the current one untouched.

## Included Recraft API workflow

`$AI_WORKSPACE/Workflows/ComfyUI/Inkscape/recraft-v4-1-text-to-vector.api.v1.json` is an independently authored **API-format** graph, not the official editor-format download. Node `13` is `RecraftV4TextToVectorNode` with `prompt`, `negative_prompt`, `model: recraftv4_1_vector`, `model.size: 1024x1024`, `n: 1`, and `seed`. Optional `recraft_controls` is omitted. Node `14` is `SaveSVGNode`, linked to node `13`, with an Inkscape filename prefix.

The sample `recraft-v4-1-text-to-vector.api.options.v1.json` in this plugin directory targets that graph and maps node `13` inputs `prompt` and `seed`. Copy it beside the API workflow before running:

```text
recraft-v4-1-text-to-vector.api.v1.json
recraft-v4-1-text-to-vector.api.options.v1.json
```

The `api` component is intentional: it prevents collision with the separate existing `recraft-v4-1-text-to-vector.options.v1.json` manual-Cloud-UI metadata. No real credentials or paid run are included.

## Explicit override contract

Node IDs are **never guessed**. Only supplied overrides need mappings. Two explicit mechanisms are supported; sidecar entries take precedence per kind.

### 1. Node title markers

Set a node's full `_meta.title` in API JSON to one of these exact forms:

```text
ComfyCloud:prompt:text
ComfyCloud:seed:seed
ComfyCloud:image:image
```

The suffix is the exact input name. A marker alone does not infer an input. A sidecar/marker target must exist, its input must exist, and the input must be an unlinked scalar. Ambiguous duplicate marker targets are rejected.

### 2. Companion options file

Place the companion beside the selected workflow:

- `flow.json` → `flow.options.json`
- `flow.api.json` → `flow.options.json`
- `flow.api.v1.json` → `flow.api.options.v1.json`

Schema:

```json
{
  "workflow": "$AI_WORKSPACE/Workflows/ComfyUI/Inkscape/recraft-v4-1-text-to-vector.api.v1.json",
  "prompt": {"node_id": "13", "input": "prompt"},
  "image": {"node_id": "EXACT_IMAGE_NODE_KEY", "input": "image"},
  "seed": {"node_id": "13", "input": "seed"}
}
```

`workflow` is optional, but when present it must resolve to the selected workflow. Each mapping contains exactly `node_id` and `input`; unknown top-level fields, placeholder IDs, linked inputs, missing nodes, and missing inputs are rejected. Omit `image` for text-only Recraft.

## Manual Cloud UI alternative

Official workflow downloads are normally editor/save format and are not accepted as this extension's API input. The local JSON is not automatically imported into your Cloud saved-workflow library. To manage or inspect a workflow manually:

1. Sign in to [Comfy Cloud](https://cloud.comfy.org/).
2. Open the workflow canvas and import/upload the editor-format workflow using the UI's supported import mechanism. Keep the independently authored `.api.v1.json` for this extension; do not rename an editor graph as API format.
3. Inspect paid model nodes and exact input mappings before running.
4. Save local API JSON and companion separately; importing to Cloud does not update local files or install this extension.

## SVG safety and limitations

The output must be well-formed XML with an SVG root, no larger than 25 MB. The extension rejects scripts, `on*` event handlers, doctypes/entities, XML stylesheets, external `href`/source/resource references, external CSS URLs, stylesheet imports, and `javascript:`/`data:` CSS URIs. Internal `#fragment` and `url(#fragment)` references remain supported. Validation is a focused safety gate, not a complete proof that arbitrary SVG is benign; review generated artwork before redistribution.

This extension expects actual generated SVG. It does **not** trace a raster, convert a PNG into vector paths, or claim that an embedded raster is editable vector artwork.

## Tests and syntax check

No test contacts Comfy Cloud. The client is mocked and the Recraft graph/mappings are checked locally.

```bash
cd "$AI_WORKSPACE/Scripts/Inkscape/inkscape-comfy-cloud"
python3 -m unittest discover -s tests -v
python3 -m py_compile inkscape-comfy-cloud.py tests/test_extension.py
```

On Windows, use `py` instead of `python3` if that is your configured launcher. Tests cover configuration, strict mappings and naming, exact upload targets, path handling, SVG security, downloaded-output validation, and the Recraft API graph.
