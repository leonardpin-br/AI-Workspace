# Scribus development and implementation plan

**Goal:** use approved generated images and vectors as linked publication assets while preserving the `.sla`, typography, and prepress controls.

The [development roadmap](../Development/development-plan.md) proposes a future Scribus plugin using the shared client. That plugin and local-backend support remain unimplemented. P0/P1 asset-placement and review work can proceed through supported Scribus MCP/Scripter and manual Cloud handoffs without waiting for client consolidation; later automation must preserve the acceptance gates below.

## Development priorities

- **P0:** Define approved asset folders, link versus embed policy, effective-resolution targets, color/font handling, and page/frame identification. Comfy generates assets, not publication layout decisions.
- **P1:** Manually place one reviewed SVG/PNG into a copy of a publication using available Scribus MCP/Scripter operations. Do not execute document-embedded or uninspected downloaded scripts.
- **P2:** Add repeatable image-frame placement, proportional scaling, captions/alt provenance where appropriate, link checks, and preflight. Keep generated text as a draft until editorial review.
- **P3:** Benchmark poster/image candidates for print usefulness: exact copy, resolution, cropping tolerance, color consistency, and correction cost. Test both vector and high-resolution raster routes.

## Implementation handoff

1. Identify the `.sla`, page, frame, and intended asset; preserve approved copy, styles, master pages, and unrelated objects.
2. Review the generated asset in its native/raster application before placement. Flattening or outlining is a derivative decision, not a replacement for source.
3. Place into the intended image frame, scale proportionally, verify effective DPI and crop, and retain a portable authorized link where required.
4. Inspect overprint/transparency/font/color warnings as applicable; run preflight and render affected pages.
5. Save the authorized `.sla`, export the requested PDF, inspect page images, and record asset/job provenance separately from publication metadata.

## Acceptance tests

- `.sla` reopens with editable layout and intact links/resources; no publication was replaced by a flattened derivative.
- Placed asset has correct frame, crop, aspect ratio, effective resolution, and visual appearance at export.
- Typography remains correct and embedded/outlined according to the delivery policy; AI-generated copy has editorial approval.
- Preflight has no unexplained missing images, fonts, overflow, or relevant color/PDF errors.
- Source snapshot, authorized job, asset hash, page placement, and reviewer disposition are traceable.
