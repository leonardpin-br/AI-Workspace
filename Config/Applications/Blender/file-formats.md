# Blender File Formats

## 1. Purpose

This document defines format-selection, destination, preservation, and verification rules for Blender projects, renders, imports, and exports.

It supplements the `blender-design` skill. It does not replace inspection of the formats and capabilities supported by the installed Blender version and its enabled extensions.

Resolve all workspace-relative paths using the `AI_WORKSPACE` environment variable.

## 2. Native Project Format

- Format: Blender native project.
- Filename extension: `.blend`.
- Purpose: editable scenes, objects, collections, materials, modifiers, Geometry Nodes, cameras, lights, animation, and other native Blender data.
- Project directory: `Projects/Blender/`.

Always preserve the editable `.blend` project when producing renders or interchange exports.

Do not treat a rendered image, video, geometry export, or other derivative as a replacement for the native project.

## 3. Rendered Image Formats

Common rendered-image formats include:

- `PNG`: lossless raster images, general-purpose delivery, and images requiring transparency.
- `JPEG`: compressed photographic images when transparency and lossless output are not required.
- `TIFF`: high-quality raster delivery and production workflows.
- `OpenEXR`: high-dynamic-range images, compositing, and workflows requiring extended color or tonal information.

Select the format according to the requested deliverable, intended downstream application, color-management requirements, and whether transparency or high-dynamic-range data must be preserved.

Store rendered-image deliverables in:

`Exports/Blender/`

## 4. Animation and Video Output

Select animation containers, video codecs, frame rates, resolutions, and related settings according to the user's requirements and the capabilities of the installed Blender version.

Do not assume that a particular video format or codec is available.

When appropriate for the production workflow, consider rendering an image sequence before creating a final video. Preserve the native `.blend` project and any required production intermediates.

Store final animation and video deliverables in:

`Exports/Blender/`

## 5. Geometry and Scene Interchange Formats

Common interchange formats include:

- `OBJ`: static geometry and basic associated material information, with significant limitations for modern materials, rigs, animation, and scene structure.
- `FBX`: geometry, materials, rigs, and animation in supported workflows, with compatibility depending on the source and target applications.
- `glTF` and `GLB`: real-time 3D delivery, web viewers, game engines, and compatible material workflows.
- `USD`: scene and asset interchange in supported production pipelines.
- `Alembic`: baked geometry and animation interchange in supported workflows.
- `PLY`: geometry exchange, commonly for scanned or processed mesh data.

Do not assume that an interchange export preserves all Blender features.

Modifiers, procedural systems, shader networks, materials, constraints, rigs, animation, cameras, lights, and scene organization may be altered, simplified, baked, or omitted depending on the format and exporter.

Before selecting an interchange format, identify the target application or platform and inspect its compatibility requirements.

## 6. Fabrication Formats

Common fabrication formats include:

- `STL`: mesh geometry for compatible 3D-printing workflows.
- `3MF`: manufacturing-oriented mesh delivery where supported by the intended workflow.

A visually correct render does not establish that a model is suitable for fabrication.

Before exporting for fabrication, inspect scale, units, watertightness, non-manifold geometry, face orientation, wall thickness, intersecting geometry, floating components, and mesh integrity as relevant.

Verify the exported mesh independently when appropriate.

## 7. Vector and Image Inputs

Blender workflows may use external images, textures, and supported vector assets.

- Store reusable textures in `Assets/Textures/`.
- Store reusable images in `Assets/Images/`.
- Store reference material in `Assets/Reference/`.
- Use SVG input only when the installed Blender version and available import workflow support the required content.

Before using an external asset:

1. Verify that the source file exists.
2. Verify that Blender can access it.
3. Confirm that the format is supported.
4. Inspect dimensions, color space, scale, orientation, and dependencies as relevant.
5. Confirm that licensing and usage permissions are appropriate.

Preserve portable asset paths when practical. Use Blender's asset-packing functionality when appropriate and authorized.

## 8. Destination Rules

Unless the user explicitly specifies another destination:

- Save editable projects in `Projects/Blender/`.
- Save rendered images, videos, geometry exports, and other final deliverables in `Exports/Blender/`.
- Save reusable automation scripts in `Scripts/Blender/`.
- Reference genuinely shared resources from `Assets/`.

Use a separate project subdirectory when that improves organization.

Do not silently save to another location when the intended destination is unavailable.

## 9. General Rules

- Preserve the native `.blend` project.
- Preserve original source assets.
- Do not overwrite an existing project, source asset, or deliverable without authorization.
- Use descriptive filenames.
- Check whether the destination already exists before saving or exporting.
- Inspect the importers, exporters, and capabilities available in the installed Blender version.
- Identify scale, units, axis conventions, and orientation requirements.
- Inspect material, texture, animation, and other external dependencies as relevant.
- Explain important format limitations when they affect the requested deliverable.
- Verify that saved and exported files exist and are not empty.
- Inspect or reopen the saved project or exported result when possible.
- Report complete output paths and any unresolved limitations.
- Resolve workspace-relative paths using `AI_WORKSPACE`.