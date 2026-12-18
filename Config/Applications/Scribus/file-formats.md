# Scribus File Formats

## 1. Native Project Format

- Format: Scribus SLA document.
- Filename extension: `.sla`.
- Purpose: editable Scribus publications, including pages, frames, styles, master pages, layers, colors, and other native document information.
- Project directory: `Projects/Scribus/`.

Preserve the editable SLA document when creating PDFs or other exported derivatives.

Saving authorized changes to the currently identified target document is part of the requested editing workflow. Do not overwrite a different existing document or use Save As to replace an existing project without authorization.

## 2. Primary Delivery Format

- Format: PDF.
- Filename extension: `.pdf`.
- Purpose: digital publication, proofing, printing, and final delivery.

Select standard PDF or a supported PDF/X variant according to the requested deliverable, printer specifications, and capabilities of the installed Scribus version.

Do not select PDF/X automatically without understanding the production requirements.

PDF is a delivery format, not a replacement for the editable SLA source.

## 3. Other Export and Exchange Formats

When supported by the installed Scribus version and appropriate to the requested workflow, relevant formats include:

- `SVG`: editable vector exchange for compatible artwork and illustration workflows.
- `EPS`: supported vector or production-exchange workflows.
- `PS`: PostScript output where explicitly required and supported.
- `PNG`: lossless raster output and workflows requiring transparency.
- `JPEG`: compressed photographic raster output without transparency.
- `TIFF`: high-quality raster delivery and production workflows.

Do not assume that every format is available as a whole-document export or that every Scribus feature is preserved by an exchange format. Inspect the actual export operation and its supported settings before use.

Export directory:

`Exports/Scribus/`

Exported documents and exchange assets must not replace the editable SLA source.

## 4. Imported Assets

Scribus publications commonly depend on external resources, including:

- Raster images such as PNG, JPEG, and TIFF.
- Vector artwork such as SVG, EPS, and PDF, where supported.
- Fonts and font dependencies.
- ICC profiles and other color-management resources.

Before importing or placing an asset:

1. Verify that the source file exists and is accessible to Scribus.
2. Inspect its format, dimensions, resolution, and other relevant properties.
3. Preserve the original editable asset.
4. Keep genuinely reusable shared resources under `Assets/`.
5. Keep project-specific resources with the project or in a deliberate workspace location.
6. Check licensing and usage rights.
7. Verify the placed result in the Scribus document.

Do not treat imported raster artwork as editable vector artwork or assume that importing a file embeds every dependency.

When practical, preserve linked resources and verify their availability when moving a project to another location or machine.

## 5. Destination and Preservation Rules

- Save editable Scribus projects under `Projects/Scribus/` unless the user specifies another destination.
- Save exported deliverables under `Exports/Scribus/` by default. A project-specific subdirectory beneath it is allowed; any destination outside this convention requires explicit user authorization.
- Preserve the native SLA document.
- Do not overwrite original images, vector artwork, fonts, or other source assets.
- Use descriptive filenames.
- Use explicit absolute paths when supported.
- Resolve workspace-relative paths using `AI_WORKSPACE`.
- Check whether the destination already exists before saving or exporting.
- Ask the user before overwriting a different existing project or deliverable.
- Never silently save to an alternative location when the requested destination is unavailable.

## 6. Export and Verification Rules

Before exporting:

1. Save and inspect the SLA document.
2. Confirm the requested format and intended use.
3. Confirm the destination.
4. Select the required pages, export area, or document scope.
5. Inspect relevant fonts, images, color settings, bleed, and PDF settings.
6. Run available preflight checks and resolve critical issues.

After saving or exporting:

- Verify that the output file exists and is not empty.
- Reopen or inspect the saved SLA document when possible.
- Inspect the exported document's page count, dimensions, fonts, images, and visual appearance when applicable.
- Verify PDF compatibility, bleed, and production settings when relevant.
- Report the complete absolute path of every created file.
- Disclose any conversion, lost editability, unsupported feature, missing dependency, or unverified result.