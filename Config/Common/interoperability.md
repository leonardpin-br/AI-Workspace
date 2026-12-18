# Cross-Application Interoperability

## 1. Purpose

This document defines common rules for transferring assets and deliverables between Blender, GIMP, Inkscape, and Scribus.

It supplements each application's skill and `file-formats.md` policy.

## 2. When to Apply This Document

Read this document before:

- Exporting an asset for use in another design application.
- Importing an asset produced by another design application.
- Performing a multi-application design workflow.
- Converting an editable source into an interchange format.
- Verifying a cross-application handoff.

Read it once per multi-application task and reuse its rules for subsequent handoffs in that task.

## 3. Application Roles

Use each application for its appropriate role:

- Blender: 3D modeling, materials, lighting, cameras, animation, rendering, and spatial visualization.
- GIMP: raster editing, photographic retouching, pixel-level compositing, texture preparation, and raster post-processing.
- Inkscape: vector illustration, logos, SVG artwork, diagrams, vector typography, and scalable graphic elements.
- Scribus: page layout, publication typography, master pages, multi-page documents, prepress, and print production.

Do not force an application to perform work for which another available application is clearly more appropriate merely to avoid a handoff.

## 4. Native Source Preservation

Preserve each application's native editable source:

- Blender: `.blend`.
- GIMP: `.xcf`.
- Inkscape: editable `.svg`, retaining Inkscape-specific information when required.
- Scribus: `.sla`.

An exported image, PDF, geometry file, or interchange document does not replace its native source.

Preserve the source when creating renders, raster derivatives, outlined text, flattened content, geometry exports, or publication outputs.

## 5. Handoff Planning

Before transferring content:

1. Identify the source application and document.
2. Identify the target application and intended use.
3. Load the relevant application skills when available.
4. Read the relevant application format policies.
5. Select an appropriate interchange or delivery format.
6. Identify scale, units, dimensions, orientation, color, transparency, fonts, and dependency requirements.
7. Choose a destination.
8. Check for existing files.
9. Determine how the result will be verified in the target application.

Do not assume that a format supported by the source application is interpreted identically by the target application.

## 6. Destinations

Unless the user explicitly authorizes another destination outside the established workspace convention:

- Keep native projects in `Projects/<Application>/`.
- Keep assets exported by an application in `Exports/<Application>/`.
- Keep reusable shared resources in the appropriate `Assets/` directory.

The producing application's `Exports/<Application>/` directory is the default location for its handoff exports. Project-specific subdirectories may be used beneath that directory.

Do not silently save handoff files to another location.

## 7. Feature Compatibility

Inspect features that may not transfer intact:

- Editable text and font dependencies.
- Vector effects and strokes.
- Gradients, patterns, clipping paths, and masks.
- Linked or embedded images.
- Transparency and blending.
- Color profiles and color spaces.
- Modifiers and procedural systems.
- Materials and shader networks.
- Rigs, constraints, and animation.
- Page, layer, group, and object structure.
- Scale, units, coordinate systems, and orientation.

Use conversion, outlining, baking, flattening, or rasterization only when explicitly requested or technically necessary for the delivery workflow.

Preserve an editable source before destructive conversion.

Explain significant compatibility limitations.

## 8. Common Handoffs

### Blender and GIMP

Use Blender for 3D rendering and GIMP for raster post-processing, compositing, retouching, and texture preparation.

Preserve both the `.blend` scene and any editable `.xcf` project.

### Blender and Inkscape

Use Inkscape for vector artwork and Blender for supported 3D use of imported graphics.

Inspect SVG feature support, scale, orientation, and conversion requirements before import.

Preserve the editable SVG source.

### Blender and Scribus

Use Blender to produce visualization assets and Scribus to place them in publications.

Confirm image dimensions, resolution, color requirements, and intended layout use.

Preserve both the `.blend` scene and `.sla` publication.

### GIMP and Inkscape

Use Inkscape for editable vector sources and GIMP for raster editing.

When transferring vector artwork to GIMP, select export area, pixel dimensions, resolution, and transparency deliberately.

Placing a raster image in Inkscape does not convert it into editable vector artwork.

Preserve both SVG and XCF sources when both applications are used.

### GIMP and Scribus

Use GIMP to prepare raster images and Scribus for publication layout.

Confirm pixel dimensions, effective print resolution, color requirements, and image dependencies.

Preserve both XCF and SLA sources.

### Inkscape and Scribus

Use Inkscape for vector illustrations, logos, and diagrams, and Scribus for publication layout.

Inspect fonts, linked images, vector effects, transparency, and supported import behavior.

Preserve editable text when practical and retain the editable SVG source when outlining is required.

## 9. Handoff Verification

Distinguish between:

- Export from the source application.
- File existence and structural validity.
- Import into the target application.
- Target-application structure and editability.
- Visual rendering in the target application.
- Final delivery output.

One state does not prove another.

Verify each required handoff using available tools.

Inspect the imported result for missing content, altered scale, clipping, substitution, lost dependencies, unexpected rasterization, and visual differences.

## 10. General Rules

- Load only the skills relevant to the current handoff.
- Preserve native editable sources and original assets.
- Do not overwrite important files without authorization.
- Use descriptive filenames that identify the derivative and its purpose.
- Avoid unnecessary duplicate assets.
- Respect licensing and usage rights.
- Resolve workspace-relative paths using `AI_WORKSPACE`.
- Do not claim successful interoperability based solely on export success.
- Report which application produced each deliverable.
- Report conversions, lost editability, substitutions, missing dependencies, and unresolved limitations.