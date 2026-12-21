# GIMP Comfy Cloud Plugin Architecture

## 1. Document Purpose

This document describes the implemented architecture, important design decisions,
security boundaries, and validation status of the GIMP Comfy Cloud plugin.

It supplements the installation and usage instructions in the plugin's `README.md`.
It does not define general workspace engineering policy or replace GIMP's official
plugin documentation.

## 2. Status and Scope

The initial implementation provides a minimal text-to-image workflow:

1. The user enters a positive prompt in GIMP.
2. The plugin prepares a bundled ComfyUI API-format workflow.
3. The workflow is submitted to Comfy Cloud over authenticated HTTPS.
4. The plugin polls the resulting Cloud job.
5. The generated PNG is downloaded and validated.
6. The image is inserted into the original GIMP image as a new layer. If no image
   was active, it opens as a new GIMP image.

The plugin does not currently provide image upload, image-to-image generation,
inpainting, workflow selection, generation history, persistent settings, local
ComfyUI support, or Cloud job cancellation.

The implementation is independent of AI agent platforms and MCP clients. Its runtime
dependencies are GIMP 3 with Python and GTK support, a Comfy Cloud account, and the
Python standard library.

## 3. Source Layout

The authoritative source directory is:

`Scripts/GIMP/gimp-comfy-cloud/`

| File | Responsibility |
| --- | --- |
| `gimp-comfy-cloud.py` | GIMP procedure registration, GTK dialog, thread coordination, and image import |
| `comfy_cloud.py` | Workflow preparation, HTTPS transport, job polling, output extraction, and PNG validation |
| `workflow.json` | Self-contained copy of the user-provided API-format workflow |
| `tests/test_comfy_cloud.py` | Offline unit tests that do not contact Comfy Cloud |
| `README.md` | Installation, configuration, privacy, usage, and testing instructions |

A copy under GIMP's plug-ins directory is an installation artifact, not the
authoritative workspace source. Changes should be made in the source directory and
then deliberately installed. The installed copy and source must not be assumed to
be synchronized without verification.

The bundled workflow was copied from `Assets/Reference/Krita_Test.json`. The original
reference asset remains unchanged.

## 4. Component Responsibilities

### 4.1 GIMP procedure

`ComfyCloudPlugin` registers the interactive `ai-workspace-comfy-cloud` image
procedure and its menu entry. The procedure creates the Cloud client and dialog.
Non-interactive invocation is rejected because the current workflow requires user
input and interactive document handling.

### 4.2 GTK dialog

`ComfyCloudDialog` owns the prompt, status display, Generate button, and generation
state for one invocation. It prevents duplicate submissions by disabling Generate
and the prompt while a request is active.

Generate is intentionally an ordinary GTK button connected to the `clicked` signal.
It must not be implemented as a dialog-response button. A response would end
`GimpUi.Dialog.run()`, close the dialog, and terminate the plugin procedure while
the background generation was still in progress. This defect occurred during initial
testing and was corrected.

Close is the dialog-closing action. Closing is blocked while generation is active
so that the plugin process remains alive and the result does not arrive without its
intended dialog and document context.

### 4.3 Cloud client

`ComfyCloudClient` is independent of GIMP and GTK. It performs one workflow
submission, polls the corresponding job, extracts the first output filename, and
downloads one PNG. It has no document-modification responsibility.

### 4.4 Workflow preparation

`prepare_workflow` deep-copies the bundled workflow before every generation. It:

- Validates that the prompt is non-empty and within the accepted length.
- Requires exactly one `KSampler` node.
- Locates the positive `CLIPTextEncode` node through the sampler's positive input.
- Sets the positive prompt without modifying the source workflow.
- Replaces an existing seed with a random seed.
- Converts `SaveImageWebsocket` output nodes to `SaveImage` and sets a filename prefix.

The output conversion allows the result to be retrieved through the Cloud job and
file APIs without a WebSocket connection.

## 5. Execution and Threading Model

Only GIMP's main thread may perform GTK operations or modify GIMP images.

```text
Main thread                         Worker thread
-----------                         -------------
Open dialog
Click Generate
Prepare workflow
Disable controls
Start worker ---------------------> Submit POST /api/prompt
                                    Poll GET /api/jobs/{job_id}
Display status <------------------- GLib.idle_add status callback
                                    Download GET /api/view
Schedule completion <-------------- GLib.idle_add completion callback
Import PNG
Insert layer or open image
Enable controls
```

The worker catches failures and schedules a main-thread failure callback. Successful
completion schedules a main-thread import callback. The completion callbacks return
`False` so GLib does not repeat them.

The network worker is a daemon thread because it must not outlive the plugin process.
The busy-dialog protection is therefore part of the execution model, not merely a
visual preference. Future cancellation or persistent-background execution would
require an explicit lifecycle redesign rather than simply allowing the dialog to
close.

## 6. Comfy Cloud Interface

The fixed Cloud origin is `https://cloud.comfy.org`.

| Operation | Interface |
| --- | --- |
| Submit workflow | `POST /api/prompt` |
| Retrieve job state and outputs | `GET /api/jobs/{job_id}` |
| Download generated PNG | `GET /api/view?filename=...&type=output` |

Authentication uses the `X-API-Key` header. Accepted job states are `pending`,
`in_progress`, `completed`, `failed`, and `cancelled`. Unknown states are treated as
errors rather than ignored.

The implementation deliberately uses HTTPS polling instead of the WebSocket output
mechanism used by the Krita reference. This avoids a WebSocket dependency and avoids
placing the API token in a WebSocket URL query parameter.

## 7. Privacy and Security Boundaries

### 7.1 Data sent externally

The current plugin sends the positive prompt and workflow to Comfy Cloud. It does
not upload the active GIMP document, its layers, its selection, or its XCF project.

The UI communicates this boundary to the user. Any future image-to-image or
inpainting feature changes that boundary and requires a new explicit privacy review.

### 7.2 Credential handling

The API key is read from `COMFY_CLOUD_API_KEY`. It is not written to the workflow,
source code, workspace configuration, or plugin settings.

The key must be configured in the environment from which GIMP is launched. An agent,
terminal, desktop launcher, Flatpak, and GIMP process do not necessarily share an
environment.

A dedicated, revocable Cloud API key is recommended. Environment variables are not
a general-purpose secret vault; they are the simplest initial mechanism that avoids
plaintext workspace storage.

### 7.3 Transport and downloads

- Only HTTPS is accepted, including redirects.
- Standard TLS certificate verification is retained.
- The API key header is removed from redirected requests, including redirects to
  signed download URLs.
- Requests have individual timeouts, and generation has a total timeout.
- JSON responses are limited to 2 MiB.
- Image downloads are limited to 50 MiB.
- Only PNG output with a valid PNG signature is accepted.
- Downloaded content remains external content and is decoded by GIMP during import.

## 8. Document Integrity

For an existing image, the plugin retains the image reference captured when the
dialog opens. The result is loaded with `Gimp.file_load_layer`, named `Comfy Cloud`,
centered on the canvas, and inserted at the top of the layer stack. Existing layers
are not replaced or flattened. Insertion is enclosed in one GIMP undo group.

If no image was active, the downloaded PNG is loaded as a new image, its layer is
named `Comfy Cloud`, and a new display is created.

The plugin does not save the XCF project automatically. Temporary downloaded PNG
files are removed after the import attempt. If import fails after Cloud generation,
the UI reports that distinction; it does not claim that the document was changed.

## 9. Failure and Retry Policy

Workflow submission is never automatically retried. An uncertain submission may
have created a billable remote job, so repeating it could create duplicates.

Polling or download failures end the current attempt. A total timeout does not prove
that the remote job stopped. The user is instructed to check Comfy Cloud before
submitting again.

Errors are presented in the dialog when it remains open. Failures are distinguished
from successful generation and successful document import. No automatic document
repair or layer recreation is attempted.

## 10. Validation Status

The following checks have been completed:

- Six offline unit tests pass.
- Python compilation checks pass for the plugin and Cloud client.
- The packaged workflow was verified to match the reference JSON.
- The Generate dialog-response defect was corrected, and the source was checked to
  ensure that Generate no longer uses that response.
- The installed corrected plugin file was compared with the corrected source.
- The user verified that a real Comfy Cloud generation appeared in a new GIMP layer.

The real integration was exercised in GIMP 3.2.8 in the Linux environment. This does
not establish compatibility with every GIMP 3 release, operating system, workflow,
or Comfy Cloud response. Windows compatibility and repeated real-world generation
remain separate validation activities.

Offline tests cover prompt validation, source-workflow preservation, output-node
conversion, seed generation, output extraction, HTTPS authentication headers, and
API-key exclusion from a tested HTTP error. They do not replace end-to-end testing.

## 11. Design Constraints for Future Changes

Future changes should preserve these constraints unless an explicit architecture
revision says otherwise:

1. Keep network work off GIMP's main thread.
2. Keep GTK and GIMP document operations on the main thread.
3. Do not turn Generate into a dialog-response action while background work is used.
4. Do not automatically retry workflow submission.
5. Do not log, persist, or forward credentials to another origin.
6. Do not upload image data without clearly changing the documented privacy boundary.
7. Preserve existing layers and the editable XCF source.
8. Keep the Cloud client testable without GIMP or real credentials.
9. Keep the plugin independent of AI agent platforms and MCP integrations.
10. Prefer small, verified increments over a broad plugin framework.

Potential enhancements include generation controls, workflow selection, explicit
Cloud cancellation, and image-editing workflows. Each requires corresponding tests,
privacy analysis, and lifecycle review; none is implied by the current scope.

## 12. References

- [GIMP Python plug-in tutorial](https://developer.gimp.org/resource/writing-a-plug-in/tutorial-python/)
- [Comfy Cloud API overview](https://docs.comfy.org/development/cloud/api-reference)
- [Comfy Cloud workflow submission](https://docs.comfy.org/api-reference/cloud/workflow/submit-a-workflow-for-execution)
- [Comfy Cloud job details](https://docs.comfy.org/api-reference/cloud/job/get-full-job-details)
- [Comfy Cloud file download](https://docs.comfy.org/api-reference/cloud/file/view-a-file)
- [Krita ComfyUI reference project](https://github.com/dacert/krita-comfyui)
- [GIMP Comfy Tools reference project](https://github.com/nchenevey1/gimp-comfy-tools)
