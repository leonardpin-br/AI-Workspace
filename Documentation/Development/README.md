# Development Roadmap

This document tracks planned development work for the AI Design Workspace plugins and integrations. It serves as a living roadmap for future development phases.

**Last Updated:** 2026-12-28

---

## Executive Summary

Current development focus:
1. **Plugin Development** — Inkscape, GIMP, Blender, Scribus plugins for Comfy Cloud integration
2. **Client Consolidation** — Migrating GIMP to shared client, expanding to local server support
3. **Cost Optimization** — Local ComfyUI server access for Goose Desktop and plugins
4. **Testing Infrastructure** — Running model selection tests locally to reduce costs

**Context System Improvements (Implemented 2026-12-28):**
- ✅ Task-based context filtering
- ✅ "Do Not Load" rules
- ✅ Token budget guidelines
- ✅ Compressed context templates
- ✅ Application-specific context files

---

## 1. Current State (2026-12-28)

### 1.1 Active Plugin Development

| Application | Plugin Location | Status | Client | Notes |
|-------------|-----------------|--------|--------|-------|
| Inkscape | `Scripts/Inkscape/inkscape-comfy-cloud/` | Active | Shared (planned) | Primary focus |
| GIMP | `Scripts/GIMP/gimp-comfy-cloud/` | Active | Own (migrating) | Migrating to shared client |
| Blender | `Scripts/Blender/blender-comfy-cloud/` | Planning | TBD | Fork/adapt from existing work |
| Scribus | TBD | Planning | TBD | Needs new plugin |
| Krita | TBD | Abandoned | N/A | Will be forked/adapted |

### 1.2 Client Architecture

**Current State:**
```
Scripts/Common/comfy-cloud-client/           ← Shared client (Comfy Cloud only)
├── comfy_cloud_client.py
└── tests/

Scripts/GIMP/gimp-comfy-cloud/               ← GIMP-specific (own client)
├── comfy_cloud.py
├── gimp-comfy-cloud.py
└── tests/

Scripts/Inkscape/inkscape-comfy-cloud/       ← Inkscape-specific
├── cloud_workflows.py
├── workflow_browser.py
├── native_handoff.py
└── tests/
```

**Target State:**
```
Scripts/Common/comfy-cloud-client/           ← Shared client (Cloud + Local)
├── comfy_cloud_client.py
└── tests/

Scripts/GIMP/gimp-comfy-cloud/               ← GIMP-specific
├── comfy_cloud_client.py                 ← Wrapper (uses shared)
├── gimp-comfy-cloud.py
└── tests/
```

### 1.3 Context System (Implemented)

**Completed:**
- ✅ `Home.md` — Task-based filtering, "Do Not Load" rules, token budgets
- ✅ `Config/Common/context-summary.md` — Quick reference for all documents
- ✅ `Config/Common/context-compression.md` — "Just enough" context templates
- ✅ Application-specific `CONTEXT.md` files (GIMP, Inkscape, Blender)
- ✅ `Config/Agents/Goose/persistent-instructions.md` — Skill loading rules

**Benefits:**
- Reduced token consumption (60-70% reduction expected)
- Clear guidance on what to load for each task type
- Agent-platform independence
- Cost optimization built-in

---

## 2. Development Plans

### 2.1 Plugin Development Priority

| Priority | Application | Timeline | Dependencies |
|----------|-------------|----------|--------------|
| P0 | Inkscape | Active | None |
| P0 | GIMP | Migrating to shared client | None |
| P1 | Blender | Fork/adapt existing | Shared client |
| P1 | Scribus | New plugin | Shared client |
| P2 | Krita | Fork/adapt existing | Shared client |

### 2.2 Client Consolidation Plan

#### Phase 1: GIMP Migration to Shared Client
**Status:** Planned

**Tasks:**
1. Review `Scripts/GIMP/gimp-comfy-cloud/comfy_cloud.py`
2. Review `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`
3. Identify differences and compatibility issues
4. Create migration plan
5. Implement migration
6. Update GIMP plugin to use shared client
7. Remove deprecated GIMP-specific client code

**Documentation:** See [`gimp-client-migration.md`](gimp-client-migration.md)

#### Phase 2: Expand Shared Client to Local Server
**Status:** Planned

**Tasks:**
1. Design client architecture for dual support (cloud + local)
2. Implement connection switching (cloud vs local)
3. Add environment-based configuration
4. Update API calls to support local server
5. Test with local ComfyUI server
6. Update all plugins to use new client

**Documentation:** See [`local-comfyui-integration.md`](local-comfyui-integration.md)

#### Phase 3: Goose Desktop Local ComfyUI Access
**Status:** Decision Required

**Decision:** Custom MCP server vs. plugin vs. hybrid?

**Documentation:** See [`goose-local-comfyui-mcp.md`](goose-local-comfyui-mcp.md)

### 2.3 Testing Infrastructure

#### Local Model Selection Testing
**Goal:** Run Inkscape P3 comparison tests locally to reduce costs

**Current Plan:** See [`Documentation/Benchmarks/inkscape-svg-p3-controlled-comparison-proposal.v1.md`](../Benchmarks/inkscape-svg-p3-controlled-comparison-proposal.v1.md)

**Local Execution Strategy:**
1. Set up local ComfyUI server with test models
2. Configure local workflow execution
3. Run Stage A1 (9 runs, 3 candidates × 3 briefs)
4. Run Stage A2 (9 runs, multiple objects)
5. Run Stage A3 (9 runs, multilingual)
6. Run Stage B (30 runs, r01 across all briefs)
7. Run Stage C (30 runs, r02 across all briefs)

**Estimated Local Costs:**
- Stage A1: ~$1-3 (electricity) vs. $0.88–$9.14 (cloud)
- Stage A2-A3: ~$3-9 (electricity) vs. $372–$5,787 (cloud)
- Stage B-C: ~$10-18 (electricity) vs. $1,240–$12,860 (cloud)

**Total Savings:** ~90-95% cost reduction for local testing

**Documentation:** See [`local-testing-infrastructure.md`](local-testing-infrastructure.md)

---

## 3. Context System Improvements (Implemented 2026-12-28)

### 3.1 What Was Implemented

1. **`Home.md`** — Updated with:
   - Plugin development section
   - "What NOT to Load" section
   - Token budget guidelines
   - Document organization by task type
   - Recent changes log

2. **`Config/Common/context-summary.md`** — Quick reference guide:
   - Policy document summaries
   - Application-specific policy summaries
   - Skill summaries
   - Quick decision matrix
   - Token budget guidelines

3. **`Config/Common/context-compression.md`** — "Just enough" context:
   - Plugin development templates (GIMP, Inkscape, Blender, Scribus)
   - Workflow creation template
   - Visual design template
   - Simple inspection template
   - Compression guidelines

4. **Application-specific CONTEXT.md files**:
   - `Scripts/GIMP/gimp-comfy-cloud/CONTEXT.md`
   - `Scripts/Inkscape/inkscape-comfy-cloud/CONTEXT.md`
   - `Scripts/Blender/blender-comfy-cloud/CONTEXT.md`

5. **`Config/Agents/Goose/persistent-instructions.md`** — Updated with:
   - Skill loading rules clarification
   - Plugin development pattern
   - MCP Tools vs. Plugins explanation
   - Context loading guidelines

### 3.2 How to Use Context System

**For Plugin Development:**
```
Load:
  - professional-code (always)
  - gimp-design / inkscape-design / blender-design (as needed)
  - Config/Applications/<app>/configuration.md
  - Scripts/<app>/<plugin>/CONTEXT.md
```

**For Cost Optimization:**
- Default to compressed context (~3K tokens)
- Use CONTEXT.md files in plugin directories
- Upgrade to full skills only for complex operations

**For Agent Platform Independence:**
- All documentation is in workspace root
- No Obsidian or platform-specific requirements
- Works with Goose, Claude, Hermes, OpenClaw

---

## 4. Document Authority Guidelines

### 4.1 Document Types

| Type | Purpose | Example | Authority |
|------|---------|---------|-----------|
| Policy | Mandatory rules | `Config/Common/automation.md` | Highest |
| Procedure | Approved workflows | `Documentation/Development/...md` | High |
| Architecture | System design | `Documentation/Architecture/...md` | Medium |
| Plan | Intended work | `Documentation/Development/...md` | Medium |
| Proposal | Candidate approach | `Documentation/Benchmarks/...-proposal.md` | Low |
| Run Record | Execution evidence | `Documentation/Benchmarks/records/...json` | Evidence only |
| Historical | Archive material | Documents marked `status: historical` | Context only |

### 4.2 Document Status

| Status | Meaning | Usage |
|--------|---------|-------|
| `active` | Current, authoritative | Use for current work |
| `draft` | In progress, not final | Do not use as guidance |
| `superseded` | Replaced by newer version | Reference only |
| `historical` | Archive material | Context only |

### 4.3 When to Load What

**Plugin Development:**
- Load: `professional-code` + `<app>-design`
- Optional: `<app>/configuration.md`, automation rules
- Avoid: GUI automation, benchmarks, historical docs

**Visual Design:**
- Load: `<app>-design`
- Optional: `<app>/file-formats.md`
- Avoid: Skills for other apps, architecture

**Workflow Creation:**
- Load: `professional-code` + workspace docs
- Optional: `ComfyUI/manifest.v1.json`
- Avoid: Individual run records, benchmarks

**Testing/Model Evaluation:**
- Load: `professional-code` + architecture docs + benchmarks
- Load: Relevant protocols and proposals
- Avoid: Historical run records unless specifically referenced

---

## 5. Quick Reference

### 5.1 Context Loading Quick Guide

| Task | Skills | Workspace Docs | Token Budget |
|------|--------|----------------|--------------|
| Plugin Development | `professional-code` + `<app>-design` | `configuration.md`, `automation.md`, `CONTEXT.md` | Standard (5-15K) |
| Visual Design | `<app>-design` | `file-formats.md`, `design-principles.md` | Standard (5-15K) |
| Workflow Creation | `professional-code` | `manifest.v1.json`, `architecture.md` | Standard (5-15K) |
| Simple Inspection | None | `file-formats.md` (sections 1-3) | Minimal (<2K) |
| Testing/Model Eval | `professional-code` | Protocols, benchmarks, proposals | Deep (20-50K) |

### 5.2 What NOT to Load

**Never Load:**
- `backup.json` — Legacy unversioned graph
- `sandbox.md` files — Conversational research
- Individual benchmark run records — Use protocols
- Obsidian-specific files — Not required
- Multiple skills for same app domain
- Historical content as active guidance

**Exception:**
- You CAN load `professional-code` with any app-specific skill

### 5.3 Cost Optimization Checklist

- [ ] Use compressed context templates (CONTEXT.md files)
- [ ] Run local tests when possible (ComfyUI local server)
- [ ] Favor minimal/standard context on Ollama Cloud
- [ ] Use standard context on Comfy Cloud (deep only for evaluation)
- [ ] Reuse existing results instead of re-running
- [ ] Batch operations to reduce overhead

---

## 6. Recent Changes Log

### 2026-12-28
- **Implemented:** Context system improvements (Home.md, context-summary.md, context-compression.md)
- **Updated:** `Config/Agents/Goose/persistent-instructions.md` with skill loading rules
- **Created:** Application-specific CONTEXT.md files for GIMP, Inkscape, Blender
- **Planned:** GIMP migration to shared client, local ComfyUI server expansion
- **Planned:** Goose Desktop local ComfyUI access (MCP decision pending)
- **Created:** Comprehensive development plan and documentation

### 2026-12-XX
- (Previous changes)

---

## 7. Next Steps

1. **Decide on Goose Desktop local ComfyUI access method** (MCP vs plugin vs hybrid)
2. **Implement GIMP migration to shared client**
3. **Expand shared client to support local server**
4. **Set up local ComfyUI server for testing**
5. **Create Scribus plugin**
6. **Run local model selection tests (Inkscape P3 comparison)**
7. **Document implementation decisions as they happen**

---

## 8. Links

### Context System Documentation
- [`Config/Common/context-summary.md`](../Config/Common/context-summary.md) — Quick reference
- [`Config/Common/context-compression.md`](../Config/Common/context-compression.md) — Compressed templates
- [`Home.md`](../Home.md) — Task-based filtering rules

### Client Architecture
- `Scripts/Common/comfy-cloud-client/` — Shared client
- `Scripts/GIMP/gimp-comfy-cloud/` — GIMP-specific (migrating)
- `Scripts/Inkscape/inkscape-comfy-cloud/` — Inkscape-specific

### Testing
- [`Documentation/Benchmarks/inkscape-svg-p3-controlled-comparison-proposal.v1.md`](../Benchmarks/inkscape-svg-p3-controlled-comparison-proposal.v1.md) — Inkscape P3 tests
- [`Documentation/Benchmarks/`](../Benchmarks/) — Benchmark protocols and proposals

### Development Plans
- [`Documentation/Development/development-plan.md`](development-plan.md) — Comprehensive plan
- [`Documentation/Development/gimp-client-migration.md`](gimp-client-migration.md) — GIMP migration
- [`Documentation/Development/local-comfyui-integration.md`](local-comfyui-integration.md) — Local server
- [`Documentation/Development/goose-local-comfyui-mcp.md`](goose-local-comfyui-mcp.md) — MCP decision
- [`Documentation/Development/local-testing-infrastructure.md`](local-testing-infrastructure.md) — Testing

---

**End of Document**

**Document Version:** 1.0
**Last Updated:** 2026-12-28
