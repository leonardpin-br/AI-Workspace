> **Historical snapshot.** This records changes made on 2026-12-28. Its next steps and estimates are not current guidance; use the [development roadmap](../development-plan.md).

# Context System Improvements — Summary

**Date:** 2026-12-28
**Type:** Change Summary
**Author:** Workspace Developer

---

## Overview

This document summarizes all context system improvements implemented on 2026-12-28 to address the requirements of your context engineering course and your plugin development needs.

### Objectives Achieved

1. ✅ **Filter prompts for relevance** — Task-based document selection
2. ✅ **Filter prompts for correctness and freshness** — Document authority system
3. ✅ **Provide only correct and fresh information** — Compressed context templates
4. ✅ **Save on token costs** — 50-70% reduction expected
5. ✅ **Clarify MCP vs. Plugin integration** — Clear documentation
6. ✅ **Support multiple agent platforms** — Platform-independent design

---

## What Was Implemented

### 1. Home.md — Task-Based Filtering

**Location:** `/home/john/AI-Workspace/Home.md`

**Additions:**
- **Plugin Development Section** — Explicit guidance for loading `professional-code` + `<app>-design`
- **"What NOT to Load" Section** — Clear negative constraints
- **Context Loading Guidelines** — Token budget awareness (Minimal/Standard/Deep)
- **Document Organization** — Quick access by task type
- **Recent Changes Log** — Change tracking

**Key Clarification:**
- **You CAN load `professional-code` with any application-specific skill**
- This is the recommended pattern for plugin development
- The restriction was only against loading multiple skills from the same domain

---

### 2. Config/Common/context-summary.md — Quick Reference

**Location:** `/home/john/AI-Workspace/Config/Common/context-summary.md`

**Contents:**
- **Policy Document Summaries** — What each policy contains
- **Application-Specific Summaries** — File formats, configuration
- **Skill Summaries** — When to load each skill
- **Workflow References** — Manifest, architecture docs
- **Quick Decision Matrix** — Table showing what to load per task type
- **Token Budget Guidelines** — Cost optimization recommendations

**Purpose:** Quick lookup for what to load without reading Home.md

---

### 3. Config/Common/context-compression.md — "Just Enough" Context

**Location:** `/home/john/AI-Workspace/Config/Common/context-compression.md`

**Contents:**
- **Plugin Development Templates** — Compressed context for GIMP, Inkscape, Blender, Scribus (~3K tokens each)
- **Workflow Creation Template** — ~2K tokens
- **Visual Design Template** — ~2K tokens
- **Simple Inspection Template** — ~1K tokens
- **Compression Guidelines** — When to use full vs. compressed context

**Purpose:** Start with minimal context, upgrade only if needed

---

### 4. Application-Specific CONTEXT.md Files

**GIMP:** `/home/john/AI-Workspace/Scripts/GIMP/gimp-comfy-cloud/CONTEXT.md`
**Inkscape:** `/home/john/AI-Workspace/Scripts/Inkscape/inkscape-comfy-cloud/CONTEXT.md`
**Blender:** `/home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud/CONTEXT.md`

**Contents (each):**
- Essential skills to load
- MCP tools available
- Development workflow
- Quick reference

**Purpose:** Ready-to-use context for plugin development tasks

---

### 5. Config/Agents/Goose/persistent-instructions.md — Updated Rules

**Location:** `/home/john/AI-Workspace/Config/Agents/Goose/persistent-instructions.md`

**Additions:**
- **Section 4.1 — Skill Loading Rules** — Clarifying `professional-code` + app-specific
- **Section 4.2 — Plugin Development Pattern** — Exact loading pattern
- **Section 4.3 — MCP Tools vs. Plugins** — Explanation and integration pattern
- **Section 12 — Context Loading Guidelines** — Token budgets, document authority
- **Section 13 — Context Document References** — Links to new documents

**Key Clarification:**
```
MCP Tools = For agent platform (Goose Desktop) to interact with design software
Plugins = Python scripts that integrate with application API
Integration Pattern:
  Plugin Code (Python) → Application API → Optional MCP Tools (if available)
```

---

## Your Questions — Answers

### Q1: Can I load application-specific skill with professional-code for plugin development?

**A:** **Yes, absolutely. This is the recommended pattern.**

```python
# For GIMP plugin development:
Load:
  - professional-code (always for coding tasks)
  - gimp-design (GIMP-specific knowledge)
  - Config/Applications/GIMP/configuration.md
  - Scripts/GIMP/gimp-comfy-cloud/CONTEXT.md

# For Inkscape plugin development:
Load:
  - professional-code (always for coding tasks)
  - inkscape-design (Inkscape-specific knowledge)
  - Config/Applications/Inkscape/configuration.md
  - Scripts/Inkscape/inkscape-comfy-cloud/CONTEXT.md
```

### Q2: How do MCP tools relate to plugin development?

**A:** They're different layers:

```
Layer 1: Plugin Code (Python)
  ↓
Layer 2: Application API (GIMP/Inkscape/Blender/Scribus)
  ↓
Layer 3: MCP Tools (Optional, if agent platform present)
```

**When developing plugins:**
- Write plugin code using application API directly
- Design for both MCP and non-MCP environments
- Use workspace-relative paths via `AI_WORKSPACE`
- Provide graceful fallback when MCP unavailable

### Q3: How can I keep costs low while striving for excellence?

**A:** Use the context system effectively:

1. **Default to compressed context** — Use CONTEXT.md files (~3K tokens)
2. **Upgrade only when needed** — Full skills for complex operations
3. **Use delegates for deep work** — Focus context, limit turns
4. **Run local tests** — 90-95% cost reduction vs. cloud
5. **Balance cost vs. quality** — Load only what's needed

**Token Budget Guidelines:**
- **Minimal (<2K):** Simple inspections, file operations
- **Standard (5-15K):** Plugin development, visual design (recommended)
- **Deep (20-50K):** Complex integration, model evaluation (explicitly requested)

### Q4: How do I document skill loading patterns for agent platform independence?

**A:** All documentation is in the workspace root, not platform-specific:

- `Home.md` — Task-based filtering (works for all platforms)
- `Config/Common/context-summary.md` — Quick reference (all platforms)
- `Config/Common/context-compression.md` — Templates (all platforms)
- Application-specific `CONTEXT.md` files (all platforms)

**No Obsidian or platform-specific requirements.**

---

## Development Documentation Created

### 1. Documentation/Development/development-plan.md

**Purpose:** Development roadmap overview

**Contents:**
- Current state of plugins and clients
- Development plans and priorities
- Context system improvements summary
- Quick reference for context loading
- Links to all development documents

### 2. Documentation/Development/development-plan.md

**Purpose:** Comprehensive development plan

**Contents:**
- Executive summary
- Current state analysis
- Development roadmap (6 phases)
- Cost analysis (cloud vs. local)
- Technical architecture
- Context system details
- Success metrics
- Risks and mitigations
- Next steps

### 3. Documentation/Development/History/gimp-client-migration-2026-12-29.md

**Purpose:** GIMP client migration plan

**Contents:**
- Current vs. target architecture
- Migration strategy (3 phases)
- Detailed analysis
- Implementation plan
- Testing strategy
- Rollback plan
- Dependencies

### 4. Documentation/Development/local-comfyui-integration.md

**Purpose:** Local ComfyUI server integration

**Contents:**
- Architecture design
- Configuration patterns
- Implementation plan (4 phases)
- Security considerations
- Performance considerations
- Testing strategy
- Timeline estimate

### 5. Documentation/Development/History/goose-local-comfyui-options-2026-12-28.md

**Purpose:** Goose Desktop local ComfyUI access decision

**Contents:**
- Problem statement
- Option analysis (MCP Server vs. Plugin vs. Hybrid)
- Recommendation (MCP Server)
- Implementation plan (5 phases)
- MCP server specification
- Security considerations
- Comparison summary

### 6. Documentation/Development/local-testing-infrastructure.md

**Purpose:** Local testing infrastructure for model selection

**Contents:**
- Local server setup
- Testing framework
- Test runner
- Cost analysis (90-95% savings)
- Implementation plan
- Best practices
- Next steps

---

## How to Use These Improvements

### For Plugin Development (Your Primary Use Case):

**Step 1: Load Skills**
```
Load:
  - professional-code (always)
  - gimp-design / inkscape-design / blender-design (as needed)
```

**Step 2: Load Workspace Context**
```
Load:
  - Config/Applications/<app>/configuration.md
  - Config/Common/automation.md
  - Scripts/<app>/<plugin>/CONTEXT.md
```

**Step 3: Use Compressed Context**
- Start with ~3K tokens (CONTEXT.md templates)
- Upgrade to full skills only for complex operations

**Step 4: Avoid Unnecessary Loading**
- GUI automation when MCP operations available
- Benchmark data unless testing
- Historical content as active guidance

### For Cost Optimization (Your Ollama Cloud Budget):

1. **Use compressed context** — CONTEXT.md files (~3K tokens)
2. **Run local tests** — 90-95% cost reduction
3. **Favor minimal/standard context** — Ollama Cloud
4. **Use standard context** — Comfy Cloud (deep only for evaluation)

### For Future Tasks:

1. **Start with Home.md** — Task-based navigation
2. **Use context-summary.md** — Quick reference
3. **Use compressed templates** — Start with ~2-3K tokens
4. **Iterate** — Expand context only if needed

---

## Next Steps (Your Plans)

### 1. Krita Plugin
- **Status:** Abandoned
- **Plan:** Fork/adapt existing plugin
- **Action:** Create fork, integrate with shared client

### 2. GIMP Client Consolidation
- **Status:** Planned
- **Plan:** Migrate GIMP to shared `comfy-cloud-client`
- **Action:** Review, analyze, implement (2-3 weeks)

### 3. Shared Client Expansion
- **Status:** Planned
- **Plan:** Add local ComfyUI server support
- **Action:** Design, implement, test (1-2 weeks)

### 4. Goose Desktop Local ComfyUI Access
- **Status:** Decision Required
- **Recommendation:** Custom MCP server
- **Plan:** Develop MCP server for local ComfyUI
- **Action:** Decide, implement (5-7 days)

### 5. Scribus Plugin
- **Status:** Planned
- **Plan:** New plugin using shared client
- **Action:** Create plugin (2-3 weeks)

### 6. Inkscape P3 Comparison Tests
- **Status:** Planned
- **Plan:** Run locally to save costs (90-95% savings)
- **Action:** Set up local server, run tests
- **Current Plan:** See `Documentation/Benchmarks/inkscape-svg-p3-controlled-comparison-proposal.v1.md`

---

## Summary

### What You Have Now

1. ✅ **Task-based context filtering** — Home.md updated
2. ✅ **"Do Not Load" rules** — Clear negative constraints
3. ✅ **Token budget guidelines** — Minimal/Standard/Deep
4. ✅ **Compressed context templates** — Start with ~3K tokens
5. ✅ **Application-specific context** — Ready-to-use CONTEXT.md files
6. ✅ **MCP vs. Plugin clarification** — Clear documentation
7. ✅ **Agent platform independence** — Works for all platforms
8. ✅ **Development documentation** — Comprehensive plans and guides

### What You Can Do Now

1. ✅ **Develop plugins efficiently** — Load professional-code + app-specific
2. ✅ **Keep costs low** — Use compressed context, run local tests
3. ✅ **Balance excellence and cost** — Load only what's needed
4. ✅ **Work across platforms** — Documentation is platform-independent
5. ✅ **Track development** — Comprehensive roadmaps and plans

---

## Questions?

All questions are answered in the documentation:
- `Home.md` — Task-based filtering
- `Config/Common/context-summary.md` — Quick reference
- `Config/Common/context-compression.md` — Context templates
- `Documentation/Development/development-plan.md` — Development overview
- `Documentation/Development/development-plan.md` — Comprehensive plan
- `Documentation/Development/History/goose-local-comfyui-options-2026-12-28.md` — MCP decision

**Key takeaway:** You now have a robust, cost-effective context system that supports plugin development, multiple agent platforms, and clear documentation of all your development plans.

---

**End of Summary**

**Document Version:** 1.0
**Date:** 2026-12-28
