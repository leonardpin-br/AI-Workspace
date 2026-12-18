# Inkscape File Formats

## 1. Purpose

This document defines format-selection, destination, preservation, dependency, and verification rules for Inkscape documents, imported assets, and exported deliverables.

It supplements the `inkscape-design` skill. It does not replace inspection of the formats and capabilities supported by the installed Inkscape version, available extensions, and MCP server.

Resolve all workspace-relative paths using the `AI_WORKSPACE` environment variable.

## 2. Native Editable Document

- Format: Inkscape SVG.
- Filename extension: `.svg`.
- Purpose: editable vector objects, paths, layers, groups, text, gradients, clipping paths, masks, and Inkscape-specific document information.
- Project directory: `Projects/Inkscape/`.

Treat the editable SVG document as the authoritative source.

Preserve Inkscape-specific elements, attributes, metadata, and namespaces when practical.

Do not convert an Inkscape SVG document into plain SVG unless requested or required by the intended delivery workflow. When plain SVG is required, preserve the editable Inkscape SVG source.

Do not replace the editable SVG source with a PNG, PDF, or other exported derivative.

## 3. SVG Delivery

SVG is appropriate when the recipient or downstream application requires editable or scalable vector artwork.

Before delivering SVG:

1. Determine whether Inkscape SVG or plain SVG is required.
2. Preserve the editable Inkscape SVG source.
3. Inspect linked images and other external dependencies.
4. Check font and text requirements.
5. Preserve editable text unless conversion is requested or required.
6. Preserve object IDs, references, layers, and document structure when relevant.
7. Verify that the resulting SVG opens and renders correctly when suitable tools are available.

Do not unnecessarily convert editable vector objects or text into paths.

When text must be converted to paths for compatibility, preserve an editable source containing the original text.

## 4. PNG Export

PNG is appropriate for lossless raster delivery, raster compositing, web graphics, and images requiring transparency.

Before exporting PNG:

1. Confirm the intended export area.
2. Confirm the required pixel dimensions.
3. Confirm the intended resolution when applicable.
4. Confirm whether transparency must be preserved.
5. Confirm the destination.
6. Check whether the destination already exists.

Distinguish between:

- Page export.
- Drawing export.
- Selection export.
- Custom-area export.

Do not assume that these export areas produce identical results.

Do not assume that SVG page dimensions directly determine exported pixel dimensions.

Preserve the editable SVG source after exporting PNG.

## 5. PDF Export

PDF is appropriate for vector delivery, document exchange, publication, and print-oriented workflows.

Before exporting PDF:

1. Confirm the intended page or export area.
2. Confirm the required page dimensions.
3. Inspect fonts, text, linked images, transparency, clipping paths, masks, and other relevant features.
4. Determine whether text must remain editable or may be converted to paths.
5. Confirm the required compatibility with the downstream application or print workflow.
6. Confirm the destination and check for existing files.

Do not assume that every SVG or Inkscape feature is preserved identically in PDF.

Preserve the editable SVG source. Verify the PDF visually and structurally when suitable tools are available.

## 6. Other Export Formats

Other formats, such as JPEG, WebP, EPS, or application-specific vector formats, may be available depending on the installed Inkscape version, extensions, and workflow.

Before using another format:

1. Verify that the installed workflow supports it.
2. Confirm that it is appropriate for the requested deliverable.
3. Inspect its treatment of transparency, vector data, text, color, resolution, and metadata.
4. Preserve the editable SVG source.
5. Explain important compatibility limitations.
6. Verify the exported result.

Do not assume that a format is available merely because Inkscape or another application supports it in a different installation.

## 7. Imported Assets

Before importing an external asset:

1. Verify that the source file exists.
2. Verify that Inkscape and the MCP execution environment can access it.
3. Confirm that the format is supported.
4. Inspect dimensions, resolution, color, linked resources, and other relevant properties.
5. Confirm licensing and usage permissions.
6. Preserve the original source asset.

Reusable resources should be stored in the appropriate directory:

- Images: `Assets/Images/`.
- Fonts: `Assets/Fonts/`.
- Reference material: `Assets/Reference/`.
- Shared resources: `Assets/`.

Do not create unnecessary duplicate copies of shared assets.

## 8. Fonts and Linked Resources

Inspect font and linked-resource dependencies when they affect delivery.

Do not assume that fonts available on the authoring workstation will be available to the recipient.

When editable text is required, report relevant font dependencies.

When visual appearance must be preserved without depending on recipient fonts, convert text to paths only when requested or technically necessary for the delivery workflow, and preserve the original editable text in the source document.

For linked images, determine whether links must remain portable or resources must be embedded. Verify that the chosen approach works in the intended delivery environment.

## 9. Destination Rules

Unless the user explicitly specifies another destination:

- Save editable Inkscape projects in `Projects/Inkscape/`.
- Save exported deliverables in `Exports/Inkscape/`.
- Save reusable automation scripts in `Scripts/Inkscape/`.
- Reference genuinely shared resources from `Assets/`.

Use separate project subdirectories when they improve organization.

Do not silently save to another location when the intended destination is unavailable.

## 10. General Rules

- Preserve the editable SVG source.
- Preserve original source assets.
- Do not overwrite an existing project, source asset, or deliverable without authorization.
- Use descriptive filenames.
- Check whether the destination exists before saving or exporting.
- Select the export area deliberately.
- Confirm pixel dimensions and resolution when applicable.
- Preserve vector editability and editable text whenever practical.
- Inspect fonts, linked images, and other dependencies.
- Explain important format limitations.
- Verify that saved and exported files exist and are not empty.
- Inspect the saved or exported result when suitable tools are available.
- Report complete output paths and unresolved limitations.
- Resolve workspace-relative paths using `AI_WORKSPACE`.