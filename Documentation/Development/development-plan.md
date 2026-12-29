# AI Design Workspace Development Plan

**Document Type:** Plan
**Status:** Active
**Created:** 2026-12-28
**Last Updated:** 2026-12-29
**Author:** Workspace Developer

---

## Executive Summary

This document outlines the development roadmap for the AI Design Workspace, focusing on:

1. **Plugin Development** — Inkscape, GIMP, Blender, Scribus plugins for Comfy Cloud integration
2. **Client Consolidation** — Migrating to shared client with local server support
3. **Cost Optimization** — Local execution infrastructure to reduce costs by 90-95%
4. **Testing Infrastructure** — Automated testing for model selection and validation

**Primary Goal:** Build a sustainable, cost-effective AI-assisted design workflow that balances excellence with cost efficiency.

---

## 1. Current State (2026-12-29)

### 1.1 Active Plugins

| Application | Plugin Location | Status | Client | Notes |
|-------------|-----------------|--------|--------|-------|
| Inkscape | `Scripts/Inkscape/inkscape-comfy-cloud/` | Active | Shared (planned) | Primary focus |
| GIMP | `Scripts/GIMP/gimp-comfy-cloud/` | Active | Shared adapter | Migration complete; Refresh and Cloud text-to-image verified |
| Blender | `Scripts/Blender/blender-comfy-cloud/` | Planning | TBD | Fork/adapt existing |
| Scribus | TBD | Planning | TBD | Needs new plugin |
| Krita | TBD | Abandoned | N/A | Will be forked/adapted |

### 1.2 Client Architecture

```
Current State:
├── Scripts/Common/comfy-cloud-client/         ← Separate backend implementations
│   ├── comfy_cloud_client.py                 ← Authenticated Comfy Cloud
│   ├── local_comfyui_client.py               ← Loopback-only local ComfyUI
│   └── local_test_runner.py                  ← Declarative local test suites
├── Scripts/GIMP/gimp-comfy-cloud/            ← GIMP-specific
│   ├── comfy_cloud.py                        ← Compatibility adapter using shared Cloud client
│   └── gimp-comfy-cloud.py
└── Scripts/Inkscape/inkscape-comfy-cloud/    ← Inkscape-specific
    └── cloud_workflows.py

Target State:
├── Scripts/Common/comfy-cloud-client/         ← Shared clients
│   ├── comfy_cloud_client.py                 ← Authenticated Cloud client
│   ├── local_comfyui_client.py               ← Separate loopback-only local client
│   └── tests/
├── Scripts/GIMP/gimp-comfy-cloud/            ← GIMP-specific
│   ├── comfy_cloud.py                        ← Compatibility adapter (uses shared Cloud client)
│   └── gimp-comfy-cloud.py
└── Scripts/Inkscape/inkscape-comfy-cloud/    ← Inkscape-specific
    └── cloud_workflows.py
```

### 1.3 Context System (Implemented)

**Completed:**
- ✅ `Home.md` — Updated with task-based filtering, "Do Not Load" rules
- ✅ `Config/Common/context-summary.md` — Quick reference for all documents
- ✅ `Config/Common/context-compression.md` — "Just enough" context templates
- ✅ Application-specific `CONTEXT.md` files (GIMP, Inkscape, Blender)
- ✅ `Config/Agents/Goose/persistent-instructions.md` — Updated with skill loading rules

**Benefits:**
- Reduced token consumption (60-70% reduction expected)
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
- [x] Review and analyze shared client vs. GIMP client (2026-12-29; see `gimp-client-migration.md`)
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

**Goal:** Migrate all plugins to shared client with local support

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
- [ ] **Local Backend Expansion** (1-2 weeks)
  - [x] Add separate local server client with loopback-only access (foundation complete)
  - [ ] Add explicitly selected backend configuration where application adapters require it
  - [x] Test model-free local execution and record provenance
  - [x] Document implemented local infrastructure and remaining model-test gates

**Deliverables:**
- GIMP plugin using shared client
- Shared client supporting both cloud and local
- Updated client architecture
- Testing validation

**Dependencies:**
- Phase 1 complete
- Local ComfyUI server setup

**Timeline:** 2-4 weeks

### 2.3 Phase 3: Plugin Development (4-8 weeks)

**Goal:** Develop or fork plugins for remaining applications

**Tasks:**
- [ ] **Blender Plugin** (2-3 weeks)
  - [ ] Fork/adapt existing Blender plugin
  - [ ] Integrate with shared client
  - [ ] Add tests
  - [ ] Validate with workflows
- [ ] **Scribus Plugin** (2-3 weeks)
  - [ ] Create new Scribus plugin from scratch
  - [ ] Integrate with shared client
  - [ ] Add tests
  - [ ] Validate with workflows
- [ ] **Krita Plugin** (1-2 weeks)
  - [ ] Fork/adapt existing Krita plugin
  - [ ] Integrate with shared client
  - [ ] Add tests
  - [ ] Validate with workflows

**Deliverables:**
- Working Blender plugin
- Working Scribus plugin
- Working Krita plugin (forked)
- All plugins using shared client

**Dependencies:**
- Phase 2 complete
- Shared client with local support

**Timeline:** 4-8 weeks

### 2.4 Phase 4: Goose Desktop Integration (2-3 weeks)

**Goal:** Give Goose Desktop direct access to local ComfyUI

**Decision Required:** Custom MCP server vs. plugin vs. hybrid

**Tasks:**
- [ ] **Decision** — Choose approach (MCP Server recommended)
- [ ] **Implementation** — Develop chosen approach
- [ ] **Integration** — Connect to Goose Desktop
- [ ] **Testing** — Validate local execution
- [ ] **Documentation** — Update user guides

**Deliverables:**
- Goose Desktop integrated with local ComfyUI
- Documentation for local execution
- Testing validation

**Dependencies:**
- Phase 2 complete
- Local ComfyUI server running

**Timeline:** 2-3 weeks

### 2.5 Phase 5: Testing & Validation (2-4 weeks)

**Goal:** Run comprehensive model selection tests locally

**Tasks:**
- [ ] **Setup Test Infrastructure** (1 week)
  - [ ] Configure local ComfyUI server
  - [ ] Download required models
  - [ ] Set up test runner
  - [ ] Validate test framework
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
  - [ ] Test edge cases
  - [ ] Performance testing
  - [ ] Error handling validation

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

### 3.1 Current Costs (Cloud Only)

| Component | Monthly Cost | Notes |
|-----------|--------------|-------|
| Ollama Cloud | $50-100 | API usage |
| Comfy Cloud | $0-100 | Model execution (when needed) |
| **Total** | **$50-200** | Varies by usage |

### 3.2 Projected Costs (After Implementation)

| Component | Monthly Cost | Notes |
|-----------|--------------|-------|
| Ollama Cloud | $20-50 | Favor minimal/standard context |
| Comfy Cloud | $0-20 | Only for final validation |
| Local Server Electricity | $5-15 | GPU running 24/7 |
| Local Server Depreciation | $0-10 | One-time hardware cost amortized |
| **Total** | **$25-75** | 60-80% reduction |

### 3.3 One-Time Costs

| Item | Cost | Notes |
|------|------|-------|
| GPU (RTX 3060 12GB) | $350 | Minimum for local execution |
| RAM (16GB) | $80 | If not already owned |
| SSD (256GB) | $50 | If not already owned |
| **Total** | **~$480** | One-time hardware investment |

### 3.4 ROI Analysis

**Break-even:**
- Hardware cost: $480
- Monthly savings: $50-125 (depending on usage)
- **Break-even:** 4-10 months

**Long-term Value:**
- After break-even: 100% savings
- Enables unlimited local testing
- No cloud credit costs for development
- Full control over data and execution

---

## 4. Technical Architecture

### 4.1 Plugin Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Plugin Layer                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ GIMP     │ │ Inkscape │ │ Blender  │ │ Scribus  │       │
│  │ Plugin   │ │ Plugin   │ │ Plugin   │ │ Plugin   │       │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘       │
│       │            │            │            │              │
│       └────────────┴────────────┴────────────┴─────────────┘
│                           │                                 │
│                    ┌──────▼──────┐                         │
│                    │ Wrapper     │                         │
│                    │ Layer       │                         │
│                    └──────┬──────┘                         │
│                           │                                 │
└───────────────────────────┼─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                   Shared Client Layer                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  ComfyCloudClient (Unified)                          │  │
│  │  - Cloud Mode (Comfy Cloud)                          │  │
│  │  - Local Mode (Local ComfyUI)                        │  │
│  │  - Configuration & Mode Switching                    │  │
│  └──────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                   ComfyUI Layer                             │
│  ┌──────────────────┐     ┌──────────────────────────────┐ │
│  │  Comfy Cloud     │     │  Local ComfyUI Server        │ │
│  │  (Remote)        │     │  (localhost:8188)            │ │
│  └──────────────────┘     └──────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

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

4. **Application-specific CONTEXT.md files**:
   - `Scripts/GIMP/gimp-comfy-cloud/CONTEXT.md`
   - `Scripts/Inkscape/inkscape-comfy-cloud/CONTEXT.md`
   - `Scripts/Blender/blender-comfy-cloud/CONTEXT.md`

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
│   └── Development/                         ← NEW
│       ├── README.md                        ← NEW
│       ├── development-plan.md             ← NEW
│       ├── gimp-client-migration.md        ← NEW
│       ├── local-comfyui-integration.md    ← NEW
│       ├── goose-local-comfyui-mcp.md      ← NEW
│       └── local-testing-infrastructure.md ← NEW
├── Scripts/
│   ├── GIMP/gimp-comfy-cloud/
│   │   └── CONTEXT.md                       ← NEW
│   ├── Inkscape/inkscape-comfy-cloud/
│   │   └── CONTEXT.md                       ← NEW
│   ├── Blender/blender-comfy-cloud/
│   │   └── CONTEXT.md                       ← NEW
│   └── Common/comfy-cloud-client/
└── Home.md                                   ← Updated
```

### 6.2 Document Purposes

| Document | Purpose | Audience |
|----------|---------|----------|
| `Home.md` | Task navigation, document filtering | All agents |
| `Config/Common/context-summary.md` | Quick reference for all documents | All agents |
| `Config/Common/context-compression.md` | "Just enough" context templates | Plugin developers |
| `Scripts/*/CONTEXT.md` | Application-specific context | Plugin developers |
| `Documentation/Development/README.md` | Development roadmap overview | All developers |
| `Documentation/Development/development-plan.md` | Comprehensive development plan | Project managers |
| `Documentation/Development/gimp-client-migration.md` | GIMP migration plan | Developers |
| `Documentation/Development/local-comfyui-integration.md` | Local server integration | Developers |
| `Documentation/Development/goose-local-comfyui-mcp.md` | Goose MCP decision doc | Architects |
| `Documentation/Development/local-testing-infrastructure.md` | Local testing setup | Test engineers |

---

## 7. Success Metrics

### 7.1 Cost Reduction

- **Target:** 60-80% reduction in cloud costs
- **Metric:** Monthly Comfy Cloud credits used
- **Baseline:** Current cloud usage
- **Goal:** <20% of baseline after implementation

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
| Shared client doesn't work for all apps | Medium | High | Thorough testing, fallback to app-specific |
| Local server performance issues | Low | Medium | Hardware upgrade, optimization |
| MCP implementation complexity | Medium | High | Start with plugin, upgrade to MCP later |
| Local execution compatibility | Medium | Medium | Comprehensive testing, cloud fallback |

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

### 10.1 Immediate Decisions (This Week)

1. **Approve local testing infrastructure** — Yes/No
2. **Allocate hardware resources** — Budget and equipment
3. **Assign development resources** — Who will implement?
4. **Set completion timeline** — Deadline for Phase 1

### 10.2 Short-Term Decisions (Next Month)

1. **GIMP migration follow-up** — Completed 2026-12-29; schedule any separate live image-input regression only when needed
2. **Local server hardware** — What GPU to purchase?
3. **Goose MCP approach** — MCP Server (A) vs Plugin (B) vs Hybrid (C)?

### 10.3 Long-Term Decisions (Next Quarter)

1. **Production vs. Development mode** — Default execution mode?
2. **Data privacy policy** — When to use cloud vs. local?
3. **Multi-agent strategy** — Support for other agents?

---

## 11. Next Steps

### 11.1 Immediate Actions (This Week)

1. **Review this document** — Understand the plan
2. **Approve Phase 1** — Foundation work
3. **Allocate resources** — Hardware, time, budget
4. **Set up local server** — Install ComfyUI, download models
5. **Preserve the completed GIMP migration** — Retain the shared adapter, verified package, and scoped acceptance evidence

### 11.2 Short-Term Actions (Next Month)

1. **Complete Phase 1** — Foundation work
2. **Begin Phase 2** — Client consolidation
3. **Run local tests** — Validate local execution
4. **Update documentation** — Record progress
5. **Review and adjust** — Refine plan based on learnings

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

**Document Version:** 1.1
**Last Updated:** 2026-12-29
**Next Review:** 2027-01-28
