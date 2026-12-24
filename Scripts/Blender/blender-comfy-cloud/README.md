# Comfy Cloud GLB Bridge for Blender (MVP)

A Blender **4.2+** add-on that submits a local ComfyUI **API-format** workflow once, downloads completed outputs, and imports valid GLB files into a new `AI Generated` collection. Network activity runs in one worker thread. Blender imports, selection restoration, collections, and text blocks are handled by a timer on the main thread.

No Cloud request is made by installation, registration, or the offline tests. There is no automatic retry or resubmission.

## Requirements

- Blender 4.2 or newer with its built-in glTF importer available.
- The shared client installed at `$AI_WORKSPACE/Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`.
- `AI_WORKSPACE` set to an existing workspace directory **in Blender's process environment**.
- `COMFY_API_KEY` set **in Blender's process environment**.

The client must provide `ComfyCloudClient(api_key)` with `upload_file`, `submit`, `wait_for_job`, and `download_outputs`. This add-on uses those separate operations so the submitted job ID is retained for provenance.

On Linux/macOS, one way to provide both variables is:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
export COMFY_API_KEY="your-key"
blender
```

On Windows, configure the same variables for the process that launches Blender. Do not put credentials in the workflow, options file, Python source, or `.blend`.

## Install

1. Keep `__init__.py` and `comfy_cloud_bridge.py` together in a folder named `blender-comfy-cloud`.
2. In Blender, open **Edit > Preferences > Add-ons**. Either install a ZIP containing that folder with **Install from Disk**, or copy the folder into Blender's user `scripts/addons/` directory.
3. Enable **Comfy Cloud GLB Bridge**.
4. Open **3D View > Sidebar (N) > Comfy Cloud**.

If Blender reports that the shared client or `AI_WORKSPACE` is missing, correct the indicated path/environment and restart Blender. The add-on does not silently copy a client or guess a workspace.

## Prepare and run a workflow

1. In the Comfy Cloud web UI, create/edit a workflow that produces a **GLB**. Upload it manually through the Cloud UI if required by your account/workflow. This add-on does not list Cloud workflows, convert editor graphs, or provide an in-Blender workflow editor.
2. Export/download the workflow in **API (JSON) format**, not the editor/canvas format. API JSON is an object keyed by node ID; each node has `class_type` and `inputs`.
3. Choose the local JSON file in the panel.
4. Optionally choose a PNG, JPEG, or WEBP source image. Uploading it sends that file to Comfy Cloud.
5. Choose an output directory. When `AI_WORKSPACE` is available, the default is `$AI_WORKSPACE/Exports/Blender`.
6. Optionally enable **Set seed** and enter an integer from 0 through 2^63 - 1.
7. Select **Run Workflow**. Check the status and job ID. Completed outputs are queued for the main-thread timer.
8. **Cancel Job** is cooperative. Before submission it prevents submission; after submission the shared client requests cancellation once and waits for a terminal Cloud response. A timeout, connection loss, or cancellation-request failure does not prove the remote job stopped. Inspect Cloud before manually running again.

## Companion options file

For `my-model.json`, place `my-model.options.json` beside it. Versioned editor and API workflows deliberately use different companions: `my-model.workflow.v1.json` uses `my-model.options.v1.json`, while `my-model.api.v1.json` uses `my-model.api.options.v1.json`. For example, `hunyuan3d-3-6-image-to-model.api.v1.json` uses `hunyuan3d-3-6-image-to-model.api.options.v1.json`.

Mappings are exact: the add-on does not search for a sampler or guess a `LoadImage` node.

```json
{
  "source_image": {"node_id": "12", "input": "image"},
  "seed": {"node_id": "7", "input": "seed"}
}
```

`node_id` may be a string or integer and is converted to the string key used by API JSON. `source_image` is required when a source image is selected. `seed` is required when **Set seed** is enabled. Unused entries may be omitted. The target node and its `inputs` object must exist.

Example input node and sampler fragments:

```json
{
  "12": {"class_type": "LoadImage", "inputs": {"image": "placeholder.png"}},
  "7": {"class_type": "KSampler", "inputs": {"seed": 0}}
}
```

Your graph must also contain the appropriate model-saving/output nodes for Cloud and produce GLB output metadata. Non-GLB downloads are retained but not imported.

## Import and provenance behavior

- Downloads must have a `.glb` suffix, be non-empty, no larger than 100 MB, and have a consistent glTF 2 binary header.
- Each valid file is imported with `bpy.ops.import_scene.gltf` into a newly created collection named `AI Generated` (Blender may suffix the name to keep it unique).
- Existing objects are not deleted or replaced. The prior selected objects and active object are restored, including after an importer exception.
- If the importer fails or creates no objects, the status/provenance reports it. Any partially imported objects are deliberately left for inspection; the add-on does not attempt destructive cleanup.
- A new `Comfy Cloud - <job ID>` text block records the workflow path, SHA256 of the original workflow bytes, job ID, downloaded paths, and per-file import outcome. The API key is never recorded.
- Download success is not presented as import success, and an import operator returning `FINISHED` is not presented as proof of production-ready geometry.

## Security and privacy

- Credentials are read only from `COMFY_API_KEY`; no API-key UI field or Blender property exists. Do not save keys in `.blend`, JSON, logs, or source.
- Running a workflow sends its JSON and any selected source image to Comfy Cloud. Use only content you are authorized to disclose.
- Use trusted local workflows. Workflow mappings determine exactly which nodes receive uploaded filenames and seed values.
- The shared client enforces HTTPS to Cloud, strips credentials on redirects, limits response/download sizes, and avoids overwriting existing downloads.
- The add-on does not execute Python embedded in assets. Nevertheless, only import GLBs from sources and workflows you trust.

## Production caveats

Generated GLBs are starting assets, not automatically production-ready:

- Inspect scale, axis orientation, pivots, normals, non-manifold geometry, self-intersections, degenerate faces, and excessive polygon counts.
- Generated topology may be triangular, dense, uneven, or unsuitable for deformation/subdivision. Retopology may be required.
- Check UV seams, overlaps, distortion, texel density, texture resolution, and missing/external textures. Unique baking may require a new non-overlapping UV set.
- glTF PBR materials do not preserve arbitrary Blender shader networks, modifiers, Geometry Nodes, rigs, constraints, or procedural construction. Inspect imported materials and animation rather than assuming parity.
- For fabrication, independently verify watertightness, wall thickness, units, and structural requirements.
- Preserve your editable `.blend` source and save it explicitly; the add-on never auto-saves the project.

## Offline verification

From this directory, with ordinary Python (no Blender or credentials required):

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q __init__.py comfy_cloud_bridge.py tests
```

Tests mock the shared client and, where needed, `bpy`. They exercise configuration, exact mappings, validation, worker job-ID propagation, and cancellation/no-resubmission behavior. They do not contact Cloud, install the add-on, or validate a specific Blender UI/import session.
