# GIMP File Formats

## 1. Native Project Format

- Format: XCF.
- Filename extension: `.xcf`.
- Purpose: editable GIMP projects, including layers and other native document information.
- Project directory: `Projects/GIMP/`.

Preserve the editable XCF project when creating exported derivatives.

## 2. Common Export Formats

Common deliverable formats include:

- `PNG`: lossless raster images and images requiring transparency.
- `JPEG`: compressed photographic images without transparency.
- `TIFF`: high-quality raster delivery and production workflows.
- `WebP`: web-oriented raster delivery.

Export directory:

`Exports/GIMP/`

Select the format according to the requested deliverable and its intended use. Do not treat an exported image as a replacement for the editable XCF project.

## 3. General Rules

- Preserve editable XCF files.
- Do not overwrite original images.
- Export deliverables to `Exports/GIMP/` unless the user specifies another destination.
- Use descriptive filenames.
- Check whether the destination already exists before saving or exporting.
- Ask the user before overwriting an existing project or deliverable.
- Resolve workspace-relative paths using `AI_WORKSPACE`.
- Verify that saved or exported files exist and are not empty before reporting successful completion.