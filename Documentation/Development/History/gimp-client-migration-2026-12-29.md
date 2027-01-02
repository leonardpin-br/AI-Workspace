> **Scoped historical completion record.** Acceptance covers only the checks recorded here; it does not establish live img2img, inpainting, cancellation, local runtime, or existing-XCF preservation.

# GIMP Client Migration Plan

**Document Type:** Plan
**Status:** Complete — shared-client migration accepted for installed Refresh and live Cloud text-to-image; image-input behavior remains offline-tested
**Created:** 2026-12-28
**Last Updated:** 2026-12-29
**Author:** Workspace Developer

---

## 1. Decision and current evidence

Migrate GIMP's **transport and job lifecycle** to the shared Cloud client while retaining
GIMP-specific workflow preparation, PNG/provenance policy, and catalog conversion in the
GIMP adapter. Do not move GIMP concepts into the generic shared client.

The review covered the complete current implementations and their offline tests:

- `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py` — 728 lines, 25 tests.
- `Scripts/GIMP/gimp-comfy-cloud/comfy_cloud.py` — 705 lines, including workflow
  preparation and generation result contracts; the complete GIMP suite has 103 tests.
- `Scripts/GIMP/gimp-comfy-cloud/gimp-comfy-cloud.py` imports `ComfyCloudClient`,
  `ComfyCloudError`, `GenerationResult`, and `GenerationSettings` from `comfy_cloud.py`;
  it calls `load_saved_workflows()` and `generate_result()`.

Both baselines passed on 2026-12-29. No Cloud generation, GIMP document mutation, plugin
installation, or package rebuild was performed during this analysis.

**Complexity: medium.** The public GIMP API can remain stable, but byte uploads, text
progress messages, first-PNG-only retrieval, exact provenance hashes, and self-contained
packaging need explicit compatibility work. A file-existence wrapper is not migration.

## 2. Responsibility boundary

| Concern | Destination after migration | Reason |
|---|---|---|
| Saved Cloud listing and UUID content GET | Shared client | Generic, paginated, read-only Cloud behavior |
| HTTPS origin and credential stripping | Shared client | Common security boundary |
| File and in-memory PNG upload | Shared transport; GIMP retains 50 MiB/signature checks | Generic multipart transport plus stricter GIMP input contract |
| Single-attempt submission | Shared client | No blind paid retry |
| Polling, terminal states, timeout, cancellation | Shared client; GIMP maps progress text | Generic lifecycle, existing GTK-facing wording |
| Output descriptor safety and bounded download | Shared client | Common retrieval and path defenses |
| `GenerationSettings`, `prepare_workflow()` | GIMP adapter | KSampler, image/mask, dimension and control policy |
| `load_saved_workflows()` conversion | GIMP adapter | Uses `workflows.workflow_from_cloud_document()` |
| `GenerationResult` and exact SHA-256 fields | GIMP adapter | Native-layer provenance contract |
| First PNG selection and 50 MiB PNG validation | GIMP adapter, using a shared bounded byte download | Current plugin accepts exactly one PNG result |
| GTK and GIMP image/layer operations | Existing plugin/native-result modules | Not client responsibilities |

## 3. Compatibility gaps found

1. **Upload input:** shared `upload_file()` accepts paths; GIMP exports source and mask
   PNGs to memory and calls `upload_image(png_bytes)`. Add a shared in-memory upload
   primitive rather than forcing temporary files.
2. **Submission payload:** shared submits `extra_data.api_key_comfy_org`, required by its
   partner-node contract; legacy GIMP sends only `prompt`. Keep the shared behavior and
   retain credentials outside the reusable graph. Add explicit `node_errors` rejection
   while retaining the owned ID.
3. **Progress:** shared callbacks receive job mappings; GIMP callbacks receive user-facing
   strings for upload, queue, running, cancellation, and download stages. Adapt them.
4. **Result shape:** shared `run()` downloads every output to paths; GIMP returns the first
   output PNG as bytes plus job/workflow/source/mask/output hashes. Add a bounded shared
   single-output byte retrieval operation and construct `GenerationResult` in GIMP.
5. **Errors:** shared constructor uses `ValueError`; GIMP reports a missing environment key
   as `ComfyCloudError`. Preserve the GIMP-facing exception and safe messages at the
   adapter boundary. Preserve owned job IDs in failures and timeouts.
6. **Cloud content validation:** shared saved content requires a `nodes` list; legacy GIMP
   only checks `workflow_json`. The stricter shared check is desirable but must be covered
   by the existing malformed-Cloud regression tests.
7. **Limits:** shared generic upload/download ceiling is 100 MiB; GIMP's public contract is
   50 MiB and valid PNG signatures. Do not loosen GIMP behavior.
8. **Deployment:** a source-only import from `Scripts/Common` will not work in the installed
   plug-in folder, and `AI_WORKSPACE` is not guaranteed in GIMP's process. The package must
   include the shared runtime under a non-conflicting name or package path.

## 4. Implementation design

Keep `comfy_cloud.py` as the GIMP public compatibility adapter so the GTK plugin and other
callers do not change imports. Replace only its duplicate HTTP/job implementation with
calls to the shared client. Keep workflow preparation, catalog conversion, data classes,
hashing, PNG checks, and progress mapping there.

Use a package-local shared runtime name such as `comfy_cloud_shared.py` in the installable
ZIP, generated byte-for-byte from `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`.
The source adapter may use the canonical workspace module for development tests, but the
installed package must not depend on workspace discovery. Update
`Scripts/GIMP/package_comfy_cloud.py` with an explicit source-to-destination mapping and a
test that verifies byte identity. Do not create two independently edited copies.

### Compatibility contract

- `generate()` still returns only PNG bytes.
- `generate_result()` still returns `GenerationResult`. Preserve the current observable
  behavior of writing uploaded remote names into the supplied prepared graph; callers pass
  a prepared copy and tests assert those names.
- Upload order remains active layer then mask; missing masks and pre-upload cancellation
  prevent submission. Failed mask upload never submits or retries the source upload.
- The workflow hash covers the exact submitted graph, including uploaded remote names.
- Cancellation is requested at most once and polling continues until a terminal state or
  timeout. A cancellation request is not proof that execution stopped.
- Only the first valid PNG output is returned; output and source hashes cover exact bytes.
- Existing files, XCF projects, history, and plugin UI behavior are outside transport
  migration and remain unchanged.

## 5. Execution checklist

### Phase 1 — review and plan (complete)

- [x] Review both client implementations and GIMP call sites.
- [x] Identify shared/GIMP behavior differences and deployment constraints.
- [x] Establish the adapter boundary and compatibility contract.
- [x] Establish regression, live-validation, and rollback requirements.

### Phase 2 — shared prerequisites and adapter (complete)

- [x] Add/test shared in-memory upload and bounded single-output byte retrieval.
- [x] Add/test explicit node-error handling with owned prompt IDs.
- [x] Refactor `comfy_cloud.py` transport behind the unchanged GIMP public API.
- [x] Add adapter tests for progress, exception, hash, and first-PNG compatibility.
- [x] Update packaging to include the canonical shared runtime byte-for-byte.

### Phase 3 — validation and cutover (complete)

- [x] Run all shared/local offline tests and the complete GIMP offline suite; add regression coverage.
  On 2026-12-29, 43 shared/local tests and 110 GIMP tests passed. GIMP coverage includes
  37 adapter tests and three archive tests for exact manifest/source bytes, safe paths,
  non-overwriting output, and isolated import of the extracted adapter with `AI_WORKSPACE` absent.
- [x] Build a new, non-overwriting package and verify its manifest, paths, and source hashes.
  `Exports/GIMP/gimp-comfy-cloud-shared-client.v1.zip` is 61,627 bytes with SHA-256
  `d5d988ee07e97188f91cf2d8b3d7fc776505f311997d2f6526cada7de43edc8c`. Independent inspection
  confirmed the exact 11-file manifest, safe relative paths, ZIP integrity, byte identity for
  every source, canonical shared-runtime identity, main plugin mode 0755, and isolated extracted
  import without `AI_WORKSPACE`.
- [x] Perform read-only installed-plugin Cloud Refresh with user authorization; no generation.
  The installed adapter returned three compatible workflows, skipped seven records, and reported
  no truncation. After restarting GIMP, the user clicked the actual Refresh button and confirmed
  that it worked. The failed earlier programmatic button attempt is not counted as evidence.
- [x] Run one explicitly approved Cloud text-to-image generation and independently verify its
  job linkage, first PNG, new-layer insertion, and canonical provenance. The user ran saved Cloud
  workflow `gimp-krita-flux3-klein-text-to-image.workflow.v1`; owned job
  `fb7f3b7e-9f81-471c-bc92-09553bd4176e` completed and produced one job-linked 512×512 layer
  in a new unsaved image. Workflow SHA-256 is
  `59484b7ef7bc0b32f007b103f2e1cfa6706c634968bc09f2ddc004f73068a1b8`; output SHA-256 is
  `17c0c1f2da2c98dd0248b77e5143d6397aff82b01cc62d56fdd394a0b7c52a48`. A separate read-only
  shared-client query matched the Cloud output descriptor. Source/mask hashes are correctly null
  for text-to-image.
- [x] Compare behavior with pre-migration contracts and record discrepancies. No public-API,
  upload-order, hash, progress, first-PNG, cancellation, or provenance regression was found.
  Live coverage is limited to Refresh and text-to-image; no new image-to-image/inpainting run
  or pre-existing-source-XCF preservation test was performed.
- [x] Mark the old duplicate transport retired after acceptance. Preserve history and prior
  package artifacts; no rollback evidence was deleted.

## 6. Test matrix and acceptance

Automated tests must cover authentication headers and redirect stripping, upload order and
size/signature failures, no retry after ambiguous submission, queue/running/cancel/timeout
states, malformed job/output data, first-PNG behavior, exact hashes, and packaging identity.
Existing workflow, native-result, and benchmark tests must remain unchanged in intent.

Migration is accepted only when offline suites and packaging pass, read-only installed
Refresh works, and one separately authorized live Cloud run completes with equivalent GIMP
behavior and verified provenance. Local ComfyUI execution is a different backend and is not
evidence for Cloud migration acceptance.

## 7. Rollback

Stop new submissions and restore the previous adapter/package source through version
control if a regression appears. Do not overwrite prior ZIPs, remove downloaded evidence,
resubmit an ambiguous job, or repair an uncertain GIMP document automatically. Any
already-created Cloud job/output retains its owned ID and provenance.

## 8. Completion scope and retained limits

The migration is complete for its defined acceptance gate: offline suites and self-contained
packaging, actual user-operated Refresh, and one separately authorized Cloud text-to-image run
with matching Cloud/GIMP provenance. The user personally performed the Cloud generation; the
agent did not repeat it or submit another paid job. The generated image remains unsaved, and no
existing GIMP document was saved or modified for finalization.

This does not claim a new live image-to-image or inpainting run, real remote cancellation,
preservation of a pre-existing source XCF from this text-to-image run, a local GIMP runtime
adapter, or diffusion-model testing. Those image-input behaviors retain their offline coverage;
the separate local model-free smoke record is not Cloud acceptance evidence. Existing XCFs,
archives, run records, and rollback artifacts remain preserved.
