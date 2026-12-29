# Local ComfyUI integration

**Status:** explicit shared facade and GIMP dual-backend UI implemented; local
model-free smoke and SDXL Turbo live adapter validation passed
**Reviewed:** 2026-12-29

## Current implementation

The integration is no longer a proposal to make `ComfyCloudClient` switch modes
or autodetect a server. Three modules have separate responsibilities:

- `comfy_execution_client.py`: canonical `ComfyExecutionClient` facade; callers
  explicitly select exactly `cloud` or `local`.
- `comfy_cloud_client.py`: existing authenticated `ComfyCloudClient`, including
  Cloud saved-workflow discovery and job-scoped cancellation.
- `local_comfyui_client.py`: unauthenticated `LocalComfyUIClient` for an explicit
  loopback ComfyUI URL.

Facade construction performs no network request. Backend selection is stable,
there is no autodetection, and failures never trigger fallback to the other
backend. In particular, a local failure cannot silently create a paid Cloud job.
Only the selected backend's credential/configuration is required.

The GIMP package includes `comfy_execution_client.py` and
`comfy_local_client.py`; its production packager includes both plus
`comfy_cloud_shared.py`. The local client is byte-equivalent to the canonical
source. The packaged facade differs only in its two import names, resolving the
packaged Cloud/local modules. Source-tree adapters retain the canonical shared
modules under `Scripts/Common/comfy-cloud-client/`.

## Common contract and deliberate differences

`ComfyExecutionClient` exposes `backend`, `supports_uploads`,
`supports_cancellation`, `upload_bytes`, `submit`, `wait_for_job`,
`download_output_bytes`, and `cancel_job`.

Both backends support bounded PNG/JPEG/WEBP in-memory uploads and bounded output
retrieval by `(filename, subfolder, type)` descriptor. Local uploads are at most
50 MiB; local descriptor downloads have a positive caller-selected limit no
greater than 100 MiB. GIMP continues to enforce its narrower PNG-only input and
output policy.

Local job cancellation is unsupported: `supports_cancellation` is false,
`cancel_job()` reports the limitation, and neither it nor `wait_for_job()` sends
ComfyUI's server-wide `/interrupt` endpoint. A local timeout likewise does not
mean the server stopped work.

Cloud saved-workflow Refresh is not part of this execution contract. Local
catalogs are manifest-driven workspace files, not a remote library API.

## GIMP integration

The dialog title is exactly **Comfy Cloud / ComfyUI Local**. A noneditable
**Execution backend** combo above **Workflow** offers **Comfy Cloud** and
**ComfyUI Local**, with Cloud selected by default. Backend switching is allowed
only while idle.

Clients are created lazily on first actual use and cached separately. Choosing a
backend or opening the dialog does not contact that backend. Local generation
needs no `COMFY_CLOUD_API_KEY`; Cloud generation still does.

Catalogs cannot mix across backends:

- Cloud uses saved workflows loaded by explicit Refresh, optional
  `Workflows/Comfy-Cloud/GIMP` and `Shared` manifests, and bundled workflows.
- Local uses only `Workflows/ComfyUI-Local/GIMP` and `Shared` manifests. It does
  not show saved Cloud entries or Cloud bundled fallbacks.

Cloud Refresh is hidden and disabled for local. Changing backend resets image
upload/processing consent, reapplies workflow defaults, and preserves prompt text.
Local status text identifies the loopback destination and never describes input
as Cloud-uploaded. Local Cancel job remains disabled because safe job-scoped
cancellation is unavailable.

## Local workflow catalog status

`Workflows/ComfyUI-Local/GIMP/` contains a reviewed/adapted SDXL Turbo
text-to-image API graph, its source editor snapshot, and a schema-version-1
catalog entry. The graph targets
`sd_xl_turbo_1.0_fp16.safetensors` and uses locally supported checkpoint/sampler
nodes.

**This entry is live adapter-validated.** The checkpoint was fully downloaded
once and its size/digest match the published checkpoint. Live rediscovery and
`validate_workflow` report valid `true` with zero errors/warnings, no partner
nodes, and no spend. One controlled GIMP `ComfyExecutionAdapter` generation
completed independently and passed visual review. This is not real GTK
interaction, production acceptance, a general model ranking, or Cloud equivalence.

## Verification record

Current offline verification passes:

| Suite | Passing tests |
| --- | ---: |
| Shared clients/facade/local runner | 54 |
| GIMP plugin and package | 119 |
| Inkscape regression suite | 61 |
| Scribus regression suite | 17 |
| **Total** | **251** |

These are offline mocked/fixture tests. They do not establish real GTK
interaction, complete menu/dialog acceptance, local model execution, or output
quality.

The new live model-free smoke completed local job
`050523f4-285a-48b5-b433-13726ce97909`:

- workflow SHA-256:
  `c808f613d4270f2eff3a4d260b3b479df8572554ecdb4ead6b0c4003f48b60cd`;
- output SHA-256:
  `003d06aae50780da5e94ecbb6da5e74abb5c8a8e53684cc4ee6cc457ba9edc29`;
- output:
  `Exports/ComfyUI/local-solid-image-smoke-v2/solid-image/outputs/AIWorkspaceLocalSmoke_00001.png`;
- visual review: uniform 64 × 64 dark-blue image.

This establishes the local submit/history/download path only. It does not test a
GIMP generation, upload consent, real GTK controls, cancellation, or a diffusion
model.

### SDXL Turbo live adapter validation: passed

Checkpoint `sd_xl_turbo_1.0_fp16.safetensors` was fully downloaded once:
6,938,081,905 bytes, SHA-256
`e869ac7d6942cb327d68d5ed83a40447aadf20e0c3358d98b2cc9e270db0da26`,
matching the published digest. Live rediscovery and `validate_workflow` returned
valid `true`, zero errors/warnings, no partner nodes, and no spend.

One GIMP `ComfyExecutionAdapter` local generation completed successfully, with
independent status confirmation:

| Evidence | Value |
| --- | --- |
| Owned job | `9ea2d401-b157-46cf-b1a2-8afac4839e03` |
| Catalog | `local-gimp-sdxl-turbo-text-to-image`, `local-v1` |
| Source graph SHA-256 | `626af95bacf2ef1904bed29b25a65d07947e479a07afdd1d614d19155b2ae6c3` |
| Prepared graph SHA-256 | `515edb9be2453585747c0a4b6e2317b1436b5b2f13cdae3289c012b18c73e07f` |
| Output | `Exports/ComfyUI/local-sdxl-turbo-gimp-v1/GimpComfyCloud_00001_.png` |
| Output properties | 512 × 512 RGB PNG; 263,136 bytes |
| Output SHA-256 | `10ee8d4cfd039b4bd0d1df542802382947425b2c0473b603efb2cd634a79cb3b` |
| Prompt | `A simple blue ceramic cup on a wooden table, soft daylight` |
| Settings | Seed 20261229; 1 step; CFG 1; `euler_ancestral`; `normal` |
| Visual review | Recognizable blue ceramic cup on wooden table with soft daylight; passed |

The adapter elapsed time was 7.027 seconds, a single observation and **not a
benchmark**. Evidence files `run.json`, `prepared.api.json`, and `review.v1.json`
are retained in the output directory. Real GTK interaction, production acceptance,
general model ranking, and Cloud equivalence remain unclaimed.

## Remaining acceptance work

1. Exercise the installed GIMP 3 dialog with real GTK interaction: backend
   switching, catalog isolation, consent reset, local Generate, disabled Refresh
   and Cancel job, insertion, and provenance.
2. Test authorized local image-to-image/inpainting separately if corresponding
   reviewed local graphs are added.
3. Keep Cloud and local evidence separate. No automatic fallback, implicit model
   installation, or local cancellation claim should be introduced.

See also [shared client README](../../Scripts/Common/comfy-cloud-client/README.md),
[GIMP architecture](../Architecture/gimp-comfy-cloud-plugin.md), and
[local testing infrastructure](local-testing-infrastructure.md).
