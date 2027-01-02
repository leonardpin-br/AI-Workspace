# AI Design Workspace Development Plan

**Document Type:** Plan
**Status:** Active
**Created:** 2026-12-28
**Last Updated:** 2027-01-02
**Author:** Workspace Developer

---

## Executive Summary

This document outlines the development roadmap for the AI Design Workspace, focusing on:

1. **Plugin Development** — Maintain existing integrations, build our own dual-backend Blender plugin in three stages, and develop Scribus support
2. **Client Consolidation** — Require the explicit shared execution facade over separate Comfy Cloud and ComfyUI Local clients across the target plugin set
3. **Cost Optimization** — Measure Cloud usage, local operating costs, and output quality before claiming savings
4. **Testing Infrastructure** — Expand controlled local model testing and validation beyond the completed smoke and first adapter acceptance
5. **Asset Reuse** — Plan a provenance-rich 2D/3D library that distinguishes generated starting points from reviewed, refined assets

**Primary Goal:** Build a sustainable, cost-effective AI-assisted design workflow that balances excellence with cost efficiency.

---

## 1. Current State (2027-01-02)

### 1.1 Active Plugins

| Application | Plugin Location | Status | Client | Notes |
|-------------|-----------------|--------|--------|-------|
| Inkscape | `Scripts/Inkscape/inkscape-comfy-cloud/` | Active | Cloud workflows; shared facade not integrated | Development focus |
| GIMP | `Scripts/GIMP/gimp-comfy-cloud/` | Active | Explicit Cloud/local facade | Dual backend implemented; Cloud UI acceptance and local adapter execution verified; real local GTK acceptance remains open |
| Blender | `Scripts/Blender/blender-comfy-cloud/` | Source foundation; unaccepted | Packaged explicit Cloud/local facade with synchronized shared-client copies | Version 0.2.1 source exists; runtime integration, Blender UI, backends, and GLB acceptance remain open |
| Scribus | TBD | Planning | TBD | Needs new plugin |
| Krita | TBD | Abandoned | N/A | Will be forked/adapted |

### 1.2 Client Architecture

```
Implemented shared execution layer:
├── Scripts/Common/comfy-cloud-client/
│   ├── comfy_execution_client.py             ← Explicit Cloud/local facade; no fallback
│   ├── comfy_cloud_client.py                 ← Authenticated Comfy Cloud client
│   ├── local_comfyui_client.py               ← Loopback-only local ComfyUI client
│   ├── local_test_runner.py                  ← Declarative local test suites
│   └── tests/                                ← Offline contract and safety coverage
├── Scripts/GIMP/gimp-comfy-cloud/
│   ├── comfy_cloud.py                        ← Dual-backend application adapter
│   └── gimp-comfy-cloud.py                   ← Explicit backend selector and isolated catalogs
└── Scripts/Inkscape/inkscape-comfy-cloud/
    └── cloud_workflows.py                    ← Existing Cloud workflow integration

Agent access (implemented independently of application plugins):
Goose Desktop → existing Comfy MCP Local connection → http://127.0.0.1:8188
```

The facade requires an explicit backend and performs no constructor network access.
Cloud and local failures remain distinct; local execution never falls back to paid
Cloud execution. `Documentation/Architecture/comfy-cloud-integration.md` is the
current architecture reference.

### 1.3 Context System (Implemented)

**Completed:**
- ✅ `Home.md` — Updated with task-based filtering, "Do Not Load" rules
- ✅ `Config/Common/context-summary.md` — Quick reference for all documents
- ✅ `Config/Common/context-compression.md` — "Just enough" context templates
- ✅ Application-specific `CONTEXT.md` files were added for GIMP, Inkscape, and Blender; all three have since been superseded by their consolidated project README files and central documentation described in section 5.1
- ✅ `Config/Agents/Goose/persistent-instructions.md` — Updated with skill loading rules

**Benefits:**
- Intended reduction in token consumption; actual savings require measurement
- Clear guidance on what to load for each task type
- Agent-platform independence
- Cost optimization built-in

---

## 2. Development Roadmap

### 2.1 Phase 1: Foundation (Immediate — 1-2 weeks)

**Goal:** Establish context system and start client consolidation

**Tasks:**
- [x] Implement context system improvements (DONE)
- [x] Create context summary and compression documents (DONE)
- [x] Document skill loading patterns (DONE)
- [x] Review and analyze shared client vs. GIMP client (2026-12-29; see [migration record](History/gimp-client-migration-2026-12-29.md))
- [x] Plan GIMP migration to shared client (2026-12-29; implementation remains in Phase 2)
- [x] Set up local ComfyUI server for testing (existing server retained and verified at `http://127.0.0.1:8188`)
- [x] Create local testing infrastructure (loopback client, declarative suite runner, offline tests, and successful model-free live smoke test)

**Deliverables:**
- Updated `Home.md` with context rules
- `Config/Common/context-summary.md`
- `Config/Common/context-compression.md`
- GIMP client migration plan
- Local ComfyUI server running
- Test framework for local execution

**Dependencies:**
- None (foundation work)

**Timeline:** 1-2 weeks

### 2.2 Phase 2: Client Consolidation (2-4 weeks)

**Goal:** Establish the explicit shared Cloud/local execution facade and complete GIMP's migration; other application integrations remain in Phase 3

**Tasks:**
- [x] **GIMP Migration** (complete 2026-12-29; live acceptance scoped to Refresh and text-to-image)
  - [x] Analyze GIMP client vs. shared client
  - [x] Create GIMP compatibility adapter for the shared client
  - [x] Migrate GIMP transport/job lifecycle to the shared client
  - [x] Update tests and package the canonical shared runtime byte-for-byte
  - [x] Validate offline migration: 110 GIMP tests, 43 shared/local tests, compilation, and archive checks
  - [x] Validate installed-plugin Refresh and one separately authorized live Cloud text-to-image run
    (`fb7f3b7e-9f81-471c-bc92-09553bd4176e`), including its downloaded PNG, new layer, and provenance.
    Image-to-image/inpainting and pre-existing-XCF preservation remain covered by prior or offline evidence,
    not by this new text-to-image run.
- [x] **Local Backend Expansion** (implemented 2026-12-29)
  - [x] Add separate local server client with loopback-only access
  - [x] Add canonical `ComfyExecutionClient` facade with explicit backend selection and no automatic fallback
  - [x] Add GIMP backend selection, isolated Cloud/local catalogs, capability-aware controls, and local provenance
  - [x] Test model-free local execution and record provenance
  - [x] Add and independently review one SDXL Turbo local workflow through the GIMP adapter
  - [x] Update production packaging and reconcile canonical/package runtime modules
  - [x] Document implemented local infrastructure and remaining model-test gates

**Validation scope:**
- 251 offline tests passed: 54 shared, 119 GIMP, 61 Inkscape, and 17 Scribus.
- Local model-free smoke passed through the facade; one local SDXL Turbo GIMP-adapter generation passed independent status, technical, and visual checks.
- Real installed-dialog GTK interaction for local mode, additional models, and production acceptance remain open.

**Deliverables:**
- GIMP plugin using the shared facade with explicit Cloud/local selection
- Shared execution contract supporting both backends without implying identical capabilities
- Separate Cloud/local catalogs and updated client architecture
- Offline regression, model-free smoke, and scoped local adapter acceptance evidence

**Dependencies:**
- Phase 1 complete
- Local ComfyUI server setup

**Timeline:** 2-4 weeks

### 2.3 Phase 3: Plugin Development (4-8 weeks)

**Goal:** Develop the remaining application integrations, with a purpose-built, three-stage Blender plugin as a major workstream

**Shared application requirements:**
- [ ] Use the shared execution facade and its common capability contract for GIMP, Inkscape, Scribus, Krita (if reopened), and the new Blender plugin rather than creating independent backend transports. Existing per-application migration status remains unchanged.
- [ ] Support explicit **Comfy Cloud** and **ComfyUI Local** backend selection where required, including Blender. Do not autodetect, mix catalogs, or fall back automatically from local execution to paid Cloud execution.
- [ ] Preserve native source projects and unrelated user content. Use non-destructive handoffs appropriate to each application; do not replace an editable project with generated output.
- [ ] Support transparent PNG output where appropriate, preserve original dimensions/aspect ratio when required, and transmit reviewed selections/masks where supported.
- [ ] Expose generation strength, seed/reproducibility, input/output resolution, and multiple results where the selected workflow supports them.
- [ ] Provide clear progress and error states, respect backend capability differences, and automatically record workflow/version, model, parameters, seeds, backend, owned job ID, input/output hashes, and review provenance.

#### 2.3.1 Blender: purpose-built dual-backend plugin

**Decision:** Build our own Blender plugin at `Scripts/Blender/blender-comfy-cloud/`; do not fork or adapt an existing Blender plugin. It must use `ComfyExecutionClient` and support both Comfy Cloud and ComfyUI Local through explicit selection, separate catalogs, capability-aware controls, and no automatic fallback.

**Production principle:** AI generates starting assets and supporting visual material, not automatically production-ready 3D. Generated geometry can have topology, edge-flow, UV, scale, material-organization, and deformation problems. Preserve Blender's conventional geometry, materials, lighting, and rendering pipeline; do not replace Blender's rendering engine with generative AI. Professional modeling, retopology, UV mapping, rigging, materials, lighting, and rendering remain explicit review/refinement steps.

**Candidate workflow/model directions for review:**

| Capability | Candidate model/tool or workflow direction | Intended use |
|------------|--------------------------------------------|--------------|
| Image-to-3D | Hunyuan3D 2.1 | Generate a starting mesh from an image |
| Multi-view-to-3D | Hunyuan3D multiview | Reconstruct shape from several views |
| Depth estimation | Depth Anything 3 | Extract depth information from images |
| Object segmentation | SAM 3 | Isolate objects and create masks |
| Image-to-texture | FLUX.2 or suitable texture workflows | Generate or modify surface appearances |
| Texture/material generation | Hunyuan3D 2.1 or dedicated PBR workflows | Develop textured assets and material inputs |
| Image enhancement | SeedVR2 or dedicated upscalers | Improve texture/image resolution where appropriate |

These are candidate directions, not evidence that a model, workflow, license, Cloud endpoint, local node set, or 8 GiB-local route is available or accepted. Review and validate each independently before implementation or execution.

**Stage 1 — AI-assisted asset creation:**
- [ ] Build the native Blender plugin foundation, shared-facade adapter, explicit Cloud/local controls, isolated catalogs, progress/error handling, and provenance.
- [ ] Add reviewed image-to-3D and text-to-3D workflows.
- [ ] Add multi-view reconstruction with explicit ordered view inputs and validation.
- [ ] Add texture creation and material-generation workflows.
- [ ] Import approved meshes into a new collection and textures/materials as new datablocks without destroying existing objects, materials, animation, or scene structure.
- [ ] Validate scale, transforms, file/descriptors, UV/material assignment, topology limitations, and visual results; preserve generated originals for refinement.
- [ ] Add offline tests and controlled Cloud/local acceptance separately; do not treat mocked tests or one adapter run as interactive Blender acceptance.

**Stage 2 — AI-assisted scene production:**
- [ ] Add depth extraction and reviewed object-segmentation/mask workflows.
- [ ] Add environment/background creation, texture variations, and lighting-reference workflows.
- [ ] Evaluate image-based scene reconstruction as an assistive workflow, not an automatic scene-replacement operation.
- [ ] Preserve depth/map dimensions and associations; import supporting content into separately identified collections, images, or materials.
- [ ] Validate scene scale, spatial alignment, mask quality, material organization, and preservation of unrelated scene content.

**Stage 3 — Advanced production:**
- [ ] Evaluate AI-assisted animation and motion generation.
- [ ] Experiment with video-to-3D only through separately reviewed workflows.
- [ ] Add controlled scene variations without mutating the approved source scene.
- [ ] Evaluate rendering enhancement as a supporting post-process while retaining Blender's conventional renderer and editable scene as the production baseline.
- [ ] Require temporal, deformation, visual, technical, licensing, and resource review appropriate to each advanced workflow.

**Blender workflow naming convention:**

```text
Blender / Image-to-3D
Blender / Multi-View-to-3D
Blender / Texture Generation
Blender / Material Generation
Blender / Depth and Normal Maps
```

Keep backend, catalog, version, and execution target explicit beneath these user-facing families; a shared display name does not make Cloud and local graphs interchangeable.

#### 2.3.2 Scribus plugin

- [ ] Create a new Scribus plugin from scratch.
- [ ] Integrate with the shared facade and required backend controls.
- [ ] Add tests and validate with reviewed workflows.

#### 2.3.3 Krita plugin — abandoned unless separately reopened

- [ ] If reopened, define a new implementation/fork decision and integrate with the shared facade.
- [ ] Add tests and validate with reviewed workflows.

#### 2.3.4 Dedicated 2D/3D asset library — planned

- [ ] Establish a central library for generated and manually refined assets: characters/references, product images/models, materials/textures, backgrounds/environments, vector illustrations, icons/symbols, patterns/decorative elements, and brand-specific assets.
- [ ] Associate each asset with its source inputs, generated starting version, refined/final version, linked workflow/version, backend, model, generation parameters/seeds, provenance, and licensing information.
- [ ] Distinguish generated candidates from reviewed production assets; do not silently overwrite refined work during regeneration.
- [ ] Reuse approved assets where appropriate to reduce unnecessary regeneration and support a consistent visual identity.
- [ ] Define the library's canonical location and metadata schema before implementation; this plan does not create or populate the library.

**Deliverables:**
- Purpose-built Blender plugin using the shared facade with Comfy Cloud and ComfyUI Local support
- Blender Stage 1 asset-creation workflows, followed by separately accepted Stage 2 and Stage 3 capabilities
- Working Scribus plugin using the shared facade
- Krita work only if explicitly reopened
- Shared non-destructive controls and provenance conventions
- A separately designed and reviewed 2D/3D asset library

**Dependencies:**
- Phase 2 shared facade and local backend foundation complete
- Per-workflow model, node, license, resource, and execution review
- Real application-level acceptance in addition to offline/adapter tests

**Timeline:** Stage-dependent; the previous Blender 2-3-week estimate applies only to an initial foundation/MVP, not the complete three-stage roadmap

### 2.4 Phase 4: Goose Desktop Integration (2-3 weeks) — Complete

**Goal achieved:** Goose Desktop can already connect to and control ComfyUI Local through the existing Comfy MCP Local integration.

**Decision:** Use the existing local MCP integration. No custom MCP server, Goose plugin, or hybrid replacement is required for the current scope. Application plugins and the shared execution facade remain separate control paths; they do not replace or proxy Goose's MCP connection.

**Tasks:**
- [x] **Decision** — Select the existing Comfy MCP Local connection rather than building a custom server
- [x] **Implementation** — Use the installed MCP integration with the existing loopback ComfyUI server
- [x] **Integration** — Connect Goose Desktop to ComfyUI Local at `http://127.0.0.1:8188`
- [x] **Testing** — Confirm local connectivity, inspect capabilities, validate workflows, and independently confirm controlled local execution
- [x] **Documentation** — Record the connection, execution evidence, boundaries, and remaining acceptance work

**Verification:**
- The existing model-free `EmptyImage` → `SaveImage` smoke passed through the shared local execution path and received separate technical/visual review.
- One reviewed SDXL Turbo workflow completed through GIMP's local adapter; Comfy MCP Local independently confirmed the owned job completed, and the downloaded PNG passed technical and visual review.
- These results establish working agent connectivity and scoped local execution. They do not establish all-model compatibility, real GIMP GTK interaction, production readiness, Cloud equivalence, or performance benchmarks.

**Deliverables:**
- Goose Desktop integrated with and able to control local ComfyUI
- Documentation for local execution and explicit backend behavior
- Controlled local smoke and first model-workflow validation evidence

**Dependencies met:**
- Phase 2 shared facade/local backend work complete
- Existing local ComfyUI server running and reachable over loopback

**Completed:** 2026-12-29

**Remaining related work:** Additional model suites and real application-dialog acceptance belong to Phase 5, not a new custom-server implementation. The earlier [Goose local ComfyUI option analysis](History/goose-local-comfyui-options-2026-12-28.md) is retained as superseded decision history; this section records the implemented decision.

### 2.5 Phase 5: Testing & Validation (2-4 weeks)

**Goal:** Run comprehensive model selection tests locally

**Tasks:**
- [x] **Setup Initial Test Infrastructure** (complete 2026-12-29)
  - [x] Retain and verify the existing local ComfyUI server and loopback configuration
  - [x] Review, download, and verify the first SDXL Turbo checkpoint
  - [x] Set up the declarative local test runner and result/provenance records
  - [x] Validate the framework with model-free smoke and one reviewed model workflow
  - [ ] Review and install additional models only when required by an authorized test suite
- [ ] **Run Inkscape P3 Tests** (2-3 weeks)
  - [ ] Stage A1: 9 runs (negative space, symmetry, curves)
  - [ ] Stage A2: 9 runs (multiple objects, palette, typography)
  - [ ] Stage A3: 9 runs (multilingual, diagram, fine detail)
  - [ ] Stage B: 30 runs (r01 across all briefs)
  - [ ] Stage C: 30 runs (r02 across all briefs)
  - [ ] Verify outputs
  - [ ] Record results
- [ ] **Run Additional Tests** (1-2 weeks)
  - [ ] Test new plugins
  - [ ] Exercise the installed GIMP dialog with real GTK interaction: backend switching, catalog isolation, consent reset, local Generate, insertion, provenance, and disabled local Refresh/Cancel
  - [ ] Review and test additional local model workflows independently
  - [ ] Test edge cases
  - [ ] Performance testing
  - [ ] Error handling validation, including explicit local failure without Cloud fallback

**Deliverables:**
- Complete Inkscape P3 test results
- Validation reports
- Performance metrics
- Lessons learned

**Dependencies:**
- Phase 3 complete
- Phase 4 complete
- Local testing infrastructure

**Timeline:** 2-4 weeks

### 2.6 Phase 6: Production & Optimization (Ongoing)

**Goal:** Continuous improvement and maintenance

**Tasks:**
- [ ] Monitor plugin performance
- [ ] Update plugins for ComfyUI changes
- [ ] Add new features based on feedback
- [ ] Optimize costs further
- [ ] Document improvements
- [ ] Train users on new capabilities

**Deliverables:**
- Production-ready plugins
- Optimized workflows
- Comprehensive documentation
- User training materials

**Dependencies:**
- Phase 5 complete
- Ongoing maintenance

**Timeline:** Ongoing

---

## 3. Cost Analysis

### 3.1 Measurement Baseline

The earlier monthly-cost, savings-percentage, and break-even figures were planning
assumptions, not measured results. They are withdrawn rather than presented as an
established return on investment. Record actual monthly values before setting a new
cost-reduction target:

| Component | Measurement | Current status |
|-----------|-------------|----------------|
| Agent/API usage | Provider charges and tokens by task type | Baseline not established |
| Comfy Cloud | Credits/charges by owned job and workflow | Track separately from local execution |
| Local electricity | Metered energy for controlled runs and idle operation | Not measured by the smoke or single model run |
| Hardware/maintenance | Actual incremental purchases, repairs, and depreciation | No initial GPU purchase required |

### 3.2 Existing Local Hardware

The verified workstation already has an NVIDIA GeForce RTX 3060 Ti with 8 GiB
nominal VRAM and approximately 62.2 GiB system RAM. No RTX 3060 12 GB purchase or
approximately $480 initial hardware investment is required for the current local
integration. The reviewed SDXL Turbo checkpoint is installed and one scoped adapter
run passed.

The 8 GiB GPU is suitable for the reviewed smaller image-model route, subject to
per-model requirements. It does not establish that larger image or video models will
run, and the single 7.027-second adapter observation is not a performance or energy
benchmark.

### 3.3 Evaluation Rules

- Compare quality and acceptance alongside cost; do not infer savings from avoiding a Cloud job.
- Local execution avoids Cloud execution credits for that job, but still has energy, hardware, maintenance, and review costs.
- Do not assume the GPU runs 24/7 or that local testing is unlimited; enforce model, resource, authorization, and review gates.
- Revisit hardware purchases only after measured workloads demonstrate a need.
- Report Cloud and local costs separately and never use automatic paid Cloud fallback to mask a local failure.

---

## 4. Technical Architecture

### 4.1 Execution and Agent Architecture

```text
Application adapters                         Agent control path
GIMP (implemented dual backend)              Goose Desktop
Inkscape (Cloud; facade integration open)          |
Blender (unaccepted dual-backend source) Comfy MCP Local (existing)
Scribus (planned)
        |                                            |
        | explicit backend selection                 | local tools/control
        v                                            v
ComfyExecutionClient                       Local ComfyUI server
        |                                   http://127.0.0.1:8188
        +-- cloud --> ComfyCloudClient --> Comfy Cloud
        |
        +-- local --> LocalComfyUIClient --> Local ComfyUI server
                                             http://127.0.0.1:8188
```

`ComfyExecutionClient` is a small facade over separate backend clients, not a
mode-switching `ComfyCloudClient`. Backend selection is explicit and stable for
each client instance. Construction performs no network access; there is no
autodetection or fallback. Cloud supports saved-workflow discovery and job-scoped
cancellation; local supports loopback execution, bounded upload/retrieval, and
descriptor-based outputs but deliberately does not support cancellation.

Cloud and local catalogs remain separate. Stored Cloud editor graphs are not local
compatibility evidence: local graphs require independent adaptation, installed
node/model validation, resource review, and controlled execution evidence.

### 4.2 Context Loading Flow

```
Task Request
    ↓
Home.md (Task Classification)
    ↓
Context Summary (What to load)
    ↓
Compressed Context (Start with ~3K tokens)
    ↓
Full Skills (If needed for complexity)
    ↓
Execute Task
```

### 4.3 Tool Integration

```
Goose Desktop / Other Agent
    ↓
Loads Context (Home.md + relevant docs)
    ↓
Identifies Task Type
    ↓
Loads Skills (professional-code + <app>-design)
    ↓
Executes Operations via MCP or Plugin API
    ↓
Verifies Results
    ↓
Reports Outcomes
```

---

## 5. Context System Details

### 5.1 What Was Implemented

1. **`Home.md`** — Task-based filtering rules
   - Plugin development section
   - "What NOT to Load" section
   - Token budget guidelines
   - Document organization

2. **`Config/Common/context-summary.md`** — Quick reference
   - Document summaries
   - Quick decision matrix
   - Token budget guidelines

3. **`Config/Common/context-compression.md`** — Compressed templates
   - Plugin development templates
   - Workflow creation template
   - Visual design template
   - Simple inspection template

4. **Application-specific guidance** — Consolidated in each application's project README and scoped central documentation; no application-specific `CONTEXT.md` files remain.

   GIMP uses its project README, plugin architecture, and scoped development and validation documents. Inkscape uses its project README, the shared execution architecture, and its development and evidence record. Blender uses its project and package README files and the central architecture, development, testing, status, and changelog documents.

5. **`Config/Agents/Goose/persistent-instructions.md`** — Updated rules
   - Skill loading clarification
   - MCP vs. plugin explanation
   - Context loading guidelines

### 5.2 Expected Token Savings

| Task Type | Before | After | Savings |
|-----------|--------|-------|---------|
| Plugin Development | 15-20K | 5-8K | 60-70% |
| Visual Design | 10-15K | 5-7K | 50-60% |
| Workflow Creation | 10-15K | 5-7K | 50-60% |
| Simple Tasks | 5-10K | 1-2K | 80-85% |

**Overall Savings:** 50-70% reduction in token consumption

### 5.3 Agent Platform Independence

All documentation:
- ✅ Works with Goose Desktop
- ✅ Works with Claude Desktop
- ✅ Works with Hermes
- ✅ Works with OpenClaw
- ✅ No Obsidian required
- ✅ No platform-specific dependencies

---

## 6. Documentation Structure

### 6.1 Documentation Hierarchy

```
AI-Workspace/
├── Config/
│   ├── Agents/
│   │   └── Goose/
│   │       ├── persistent-instructions.md  ← Updated
│   │       └── skills.md
│   └── Common/
│       ├── context-summary.md               ← NEW
│       └── context-compression.md           ← NEW
├── Documentation/
│   ├── Architecture/
│   ├── Benchmarks/
│   ├── Guidelines/
│   ├── Workflows/
│   └── Development/
│       ├── README.md
│       ├── development-plan.md
│       ├── local-comfyui-integration.md
│       ├── local-testing-infrastructure.md
│       ├── blender-comfy-cloud-status.md
│       ├── blender-comfy-cloud-development-guide.md
│       ├── blender-comfy-cloud-testing-guide.md
│       ├── blender-comfy-cloud-changelog.md
│       └── History/                         ← Dated decisions and completion records
├── Scripts/
│   ├── GIMP/gimp-comfy-cloud/
│   │   ├── README.md                        ← Project, installation, and validation index
│   │   ├── package_comfy_cloud.py           ← Maintainer-only fixed-manifest packager
│   │   └── start_gimp_comfy.sh              ← Optional GNOME Keyring launcher
│   ├── Inkscape/inkscape-comfy-cloud/
│   │   └── CONTEXT.md                       ← NEW
│   ├── Blender/blender-comfy-cloud/
│   │   ├── README.md                        ← Project and distribution index
│   │   ├── test_addon.sh                    ← Host-side static/package checker
│   │   └── blender_comfy_cloud/             ← Complete six-file ZIP source
│   └── Common/comfy-cloud-client/
└── Home.md                                   ← Updated
```

### 6.2 Document Purposes

| Document | Purpose | Audience |
|----------|---------|----------|
| `Home.md` | Task navigation, document filtering | All agents |
| `Config/Common/context-summary.md` | Quick reference for all documents | All agents |
| `Config/Common/context-compression.md` | "Just enough" context templates | Plugin developers |
| `Scripts/*/CONTEXT.md` | Application-specific context where retained; GIMP and Blender use their project README files and central documentation | Plugin developers |
| `Documentation/Development/development-plan.md` | Development roadmap and implementation priorities | All developers |
| `Documentation/Development/History/gimp-client-migration-2026-12-29.md` | GIMP migration plan | Developers |
| `Documentation/Development/local-comfyui-integration.md` | Local server integration | Developers |
| `Documentation/Development/History/goose-local-comfyui-options-2026-12-28.md` | Original Goose MCP options analysis; implemented decision recorded in Phase 4 | Architects |
| `Documentation/Development/local-testing-infrastructure.md` | Local testing setup | Test engineers |

---

## 7. Success Metrics

### 7.1 Cost Measurement

- **Target:** Establish a measured baseline before approving a numerical savings target
- **Metric:** Monthly agent/API charges, Comfy Cloud credits/charges, metered local energy, and incremental hardware costs
- **Baseline:** Not yet established; earlier estimates are not evidence
- **Goal:** Reduce total cost while preserving reviewed output quality and avoiding unauthorized Cloud spend

### 7.2 Token Efficiency

- **Target:** 50-70% reduction in token consumption
- **Metric:** Tokens per task completed
- **Baseline:** Current token usage
- **Goal:** <50% of baseline after implementation

### 7.3 Development Velocity

- **Target:** 20-30% faster development
- **Metric:** Tasks completed per week
- **Baseline:** Current development rate
- **Goal:** >1.3x current rate after implementation

### 7.4 Plugin Quality

- **Target:** No regressions, improved stability
- **Metric:** Bug rate, test coverage
- **Baseline:** Current bug rate
- **Goal:** <5% bug rate, >80% test coverage

### 7.5 Cost-Benefit Balance

- **Target:** Excellence without excessive cost
- **Metric:** Quality vs. cost ratio
- **Baseline:** Current quality/cost
- **Goal:** Maintain or improve quality while reducing cost

---

## 8. Risks and Mitigations

### 8.1 Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Shared facade does not fit all apps | Medium | High | Test per application; retain explicit adapters without changing backend semantics |
| Local server performance or resource limits | Medium | Medium | Review each model against the 8 GiB GPU; optimize or select another reviewed route |
| MCP maintenance or compatibility changes | Medium | Medium | Use the existing supported integration; test after upgrades rather than building a replacement unnecessarily |
| Local execution compatibility | Medium | Medium | Validate local nodes/models and execute reviewed graphs; report local failure with no automatic paid Cloud fallback |
| Generated 3D is mistaken for production-ready geometry | Medium | High | Require topology, UV, scale, material, deformation, and visual review; preserve originals and use Blender refinement workflows |
| Generated assets lose provenance or overwrite refined work | Medium | High | Version source/generated/refined assets separately and record workflow, model, parameters, backend, and license metadata |

### 8.2 Schedule Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Development delays | Medium | High | Buffer time, parallel workstreams |
| Testing issues | Medium | Medium | Automated testing, early validation |
| Resource constraints | Medium | High | Prioritize tasks, focus on MVP |

### 8.3 Cost Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Hardware costs exceed budget | Low | Medium | Phased hardware acquisition |
| Electricity costs higher than expected | Low | Low | Monitor usage, optimize scheduling |
| Unexpected cloud costs | Medium | Medium | Set budget alerts, track usage |

---

## 9. Dependencies

### 9.1 External Dependencies

- **ComfyUI:** Must remain compatible with client code
- **MCP Protocol:** Must support our use case
- **Hardware:** Sufficient GPU for local execution

### 9.2 Internal Dependencies

- **Shared client stability:** Must be robust
- **Context system:** Must be adopted by all agents
- **Testing framework:** Must cover all scenarios

### 9.3 Blockers

- None identified at this time

---

## 10. Questions and Decisions Required

### 10.1 Decisions Resolved

1. **Initial local testing infrastructure** — Implemented and verified with model-free smoke and one reviewed SDXL Turbo adapter run.
2. **Initial hardware allocation** — Use the existing RTX 3060 Ti 8 GiB workstation; no initial GPU purchase is required.
3. **GIMP shared-client migration and local facade** — Completed; further acceptance remains scoped separately.
4. **Goose local integration approach** — Use the existing Comfy MCP Local connection; no custom server decision remains.
5. **Blender implementation approach** — Build our own plugin; do not fork/adapt an existing plugin. Use the shared facade with explicit Comfy Cloud and ComfyUI Local support.
6. **Blender production boundary** — Use AI for starting assets and supporting material; retain Blender's conventional geometry, materials, lighting, and rendering pipeline.

### 10.2 Short-Term Decisions (Next Month)

1. **GIMP GTK acceptance** — Schedule real installed-dialog local testing and define its reviewer/sign-off.
2. **Additional local models** — Authorize each candidate only after license, resource, node, and workflow review.
3. **Plugin priorities** — Sequence Inkscape facade evaluation and Scribus development around the prioritized Blender Stage 1 foundation/MVP.
4. **Blender Stage 1 candidates** — Select the first image-to-3D/text-to-3D and texture workflows only after model, license, backend, and resource review.
5. **Asset library design** — Approve a canonical location and metadata schema before creating the library.

### 10.3 Long-Term Decisions (Next Quarter)

1. **Production vs. Development mode** — Default execution mode?
2. **Data privacy policy** — When to use cloud vs. local?
3. **Multi-agent strategy** — Support for other agents?

---

## 11. Next Steps

### 11.1 Immediate Actions (This Week)

1. **Preserve completed integration evidence** — Retain the facade, verified package, local MCP connection, run records, and scoped reviews
2. **Schedule real GIMP GTK acceptance** — Exercise backend controls, local Generate, insertion, provenance, and disabled local Refresh/Cancel in the installed dialog
3. **Plan the next reviewed local test** — Select an authorized candidate and check license, model files/hashes, nodes, and resources before execution
4. **Measure actual usage and cost** — Establish Cloud, agent/API, and local operating baselines without assuming savings
5. **Advance Blender Stage 1 deliberately** — Resolve documented source-integration concerns, establish focused regression coverage, and select reviewed initial asset workflows; keep acceptance and Stages 2 and 3 gated
6. **Prioritize other plugin work** — Confirm Inkscape and Scribus scope and ownership; Krita remains abandoned unless separately reopened

### 11.2 Short-Term Actions (Next Month)

1. **Maintain Phases 1, 2, and 4** — Treat their completed foundations/integration as baselines, not proof of production readiness
2. **Advance Phase 3 deliberately** — Build the native Blender Stage 1 foundation/MVP and develop only the other prioritized application plugins; do not fork an existing Blender plugin
3. **Run scoped Phase 5 tests** — Complete real GTK acceptance and independently reviewed model workflows; do not mark the Inkscape P3 suites complete prematurely
4. **Update documentation** — Keep implementation, adapter evidence, real UI acceptance, and production readiness distinct
5. **Review and adjust** — Refine timelines and cost targets from measured results

### 11.3 Long-Term Actions (Next Quarter)

1. **Complete all phases** — Full implementation
2. **Production deployment** — Roll out to users
3. **Monitor and optimize** — Continuous improvement
4. **Document lessons** — Share knowledge
5. **Plan next iteration** — Future enhancements

---

## 12. Appendix

### 12.1 Glossary

- **MCP:** Model Context Protocol — Standard for agent-tool interaction
- **ComfyUI:** Node-based UI for Stable Diffusion workflows
- **Comfy Cloud:** Cloud-based ComfyUI service
- **Local ComfyUI:** Self-hosted ComfyUI server
- **Context:** Information provided to the AI agent for task completion
- **Token:** Basic unit of text for AI models
- **Plugin:** Software extension that adds functionality to an application

### 12.2 References

- `Home.md` — Task navigation
- `Config/Common/context-summary.md` — Document reference
- `Config/Common/context-compression.md` — Context templates
- `Documentation/Architecture/comfy-cloud-integration.md` — Architecture
- `Documentation/Benchmarks/inkscape-svg-p3-controlled-comparison-proposal.v1.md` — Inkscape tests

### 12.3 Contact

For questions about this development plan, contact:
- **Workspace Developer** — Primary contact
- **Project Manager** — Timeline and budget questions
- **Technical Lead** — Architecture and implementation questions

---

**End of Document**

**Document Version:** 1.4
**Last Updated:** 2027-01-02
**Next Review:** 2027-02-01
