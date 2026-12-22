# GIMP Comfy Cloud

A deliberately small GIMP 3 plugin for text-to-image generation with Comfy Cloud.
It sends a prompt and the bundled workflow, downloads one PNG, and inserts it as a
new layer. It does not depend on an AI agent, MCP server, or local ComfyUI.

## Architecture

Before reviewing, modifying, debugging, or extending this plugin in AI-Workspace,
read the [plugin architecture document](../../../Documentation/Architecture/gimp-comfy-cloud-plugin.md).
It records the implemented component boundaries, dialog lifecycle, threading model,
security decisions, document safeguards, and validation status. This README remains
the entry point for installation, configuration, and use.

## Privacy and security

- Uses only `https://cloud.comfy.org` and normal TLS certificate verification.
- Reads the API key from `COMFY_CLOUD_API_KEY`; it is not written to disk.
- Sends the API key in the `X-API-Key` header and removes it on redirects.
- Does not upload the current GIMP document or its layers.
- Does not automatically retry submission, avoiding accidental duplicate jobs.
- Limits JSON and image response sizes and accepts only PNG output.
- Keeps network activity off GIMP's main thread and imports on the main thread.
- Preserves existing layers. Existing-image insertion is one GIMP undo group.

The prompt and workflow are sent to Comfy Cloud. Treat generated downloads as
external content. The plugin's API key is intended for a dedicated, revocable key.

## Requirements

- GIMP 3 with Python and GTK support.
- A Comfy Cloud subscription and API key.
- The model referenced by the bundled workflow must be available to the account.

No third-party Python packages are required.

## Installation

1. Copy the complete `gimp-comfy-cloud` directory into a GIMP 3 plug-ins folder.
   Find configured folders in **Edit > Preferences > Folders > Plug-ins**.
2. On Linux, make `gimp-comfy-cloud.py` executable if necessary.
3. Set `COMFY_CLOUD_API_KEY` in the environment from which GIMP is launched.
   Do not put it in the workflow, source code, shell history, or workspace files.
4. Restart GIMP so it discovers the plugin and receives the environment variable.

Flatpak and desktop launchers may not inherit variables from a terminal. Configure
the variable specifically for that launch context; do not assume the agent, shell,
and GIMP share an environment.

## Use

1. Open **Image > Generate > Comfy Cloud…**. The menu path may appear under the
   top-level **Generate** menu depending on the GIMP version.
2. Enter a prompt and select **Generate**.
3. If an image was active, the result is centered in a new `Comfy Cloud` layer.
   Otherwise, the result opens as a new image.
4. Do not close the dialog while generation is active. A timeout does not prove
   that the cloud job stopped; check Comfy Cloud before submitting again.

## Workflow

`workflow.json` is a self-contained copy of the user-provided
`Assets/Reference/Krita_Test.json`. The original reference is unchanged. Before
submission, the plugin:

- Sets the positive `CLIPTextEncode` prompt linked to the single `KSampler`.
- Replaces a zero seed with a random seed.
- Converts `SaveImageWebsocket` to `SaveImage` so the result is available through
  the Cloud job and file APIs.

The initial version intentionally has no image upload, inpainting, workflow picker,
history, cancellation, local-server support, or persistent settings.

## Offline tests

Run from this directory:

```bash
python3 -m unittest discover -s tests -v
```

These tests do not contact Comfy Cloud and require no API key. Real Cloud execution,
GIMP installation, menu behavior, and image insertion require separate local tests.

## API references

- [Cloud API overview](https://docs.comfy.org/development/cloud/api-reference)
- [Submit a workflow](https://docs.comfy.org/api-reference/cloud/workflow/submit-a-workflow-for-execution)
- [Get full job details](https://docs.comfy.org/api-reference/cloud/job/get-full-job-details)
- [View a file](https://docs.comfy.org/api-reference/cloud/file/view-a-file)
