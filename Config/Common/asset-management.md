# Shared Asset Management

## 1. Purpose

This document defines common rules for importing, organizing, reusing, linking, embedding, packaging, and preserving assets in the AI Workspace.

It supplements application-specific skills and format policies.

## 2. When to Apply This Document

Read this document before:

- Importing external resources into a project.
- Creating or modifying shared assets.
- Linking, embedding, packing, or relocating resources.
- Copying assets between projects or applications.
- Using fonts, textures, images, references, or other external dependencies.
- Preparing a project for transfer, archiving, or delivery.

Read it once per task and reuse its rules for subsequent asset operations in that task.

## 3. Asset Categories

Use the established workspace directories:

- `Assets/Images/`: reusable raster images and illustrations.
- `Assets/Textures/`: reusable texture and material resources.
- `Assets/Fonts/`: reusable font resources.
- `Assets/Reference/`: reference images, examples, and inspiration.
- `Projects/Shared/`: resources shared by multiple projects when appropriate.

Project-specific resources may remain inside the relevant project directory.

Do not place application-specific working projects in `Assets/`.

## 4. Reuse and Duplication

Prefer reusable shared resources over unnecessary duplicate copies.

Before creating a duplicate:

1. Check whether a suitable asset already exists.
2. Determine whether the existing asset can be referenced directly.
3. Determine whether a working derivative is necessary.
4. Preserve the original asset.
5. Use a descriptive name for any derivative.
6. Record important relationships between source and derivative when useful.

Do not create duplicate directories or assets merely because their existing location was not inspected.

## 5. Source Preservation

Preserve original assets whenever practical.

Do not overwrite, delete, destructively resize, recompress, recolor, or otherwise modify an original shared asset without authorization.

Create derivatives separately from their sources.

Keep editable native documents in their appropriate `Projects/<Application>/` directories. Do not treat exports or interchange files as replacements for editable sources.

## 6. Paths and Portability

Resolve workspace-relative paths using `AI_WORKSPACE`.

Do not hardcode workstation-specific absolute paths in shared documentation or reusable scripts.

When an application requires an absolute path, construct it from the resolved workspace root.

Before transferring a project:

1. Identify its external dependencies.
2. Inspect whether paths are absolute, relative, linked, embedded, or packed.
3. Choose a portability strategy appropriate to the application and delivery requirements.
4. Verify that the recipient environment can access the required resources.

Do not assume that the agent, application, MCP server, and recipient environment share the same filesystem view.

## 7. Linking, Embedding, and Packing

Choose deliberately between external references and self-contained resources.

External linking can:

- Reduce duplication.
- Preserve a single reusable source.
- Require dependency management during transfer.

Embedding or packing can:

- Improve portability.
- Increase project size.
- Create project-specific copies that no longer track external changes.

Use the method supported by the application and appropriate to the requested result.

Do not pack, embed, or redistribute resources when licensing or user instructions prohibit it.

## 8. Fonts

Before using or delivering fonts:

1. Verify availability in the relevant application environment.
2. Inspect font dependencies.
3. Respect font licensing and redistribution restrictions.
4. Report substitutions or missing fonts.
5. Preserve editable text when required.

Do not copy fonts into project or delivery directories when their licenses prohibit redistribution.

## 9. Images and Textures

Inspect relevant properties before use:

- File existence and format.
- Pixel dimensions.
- Resolution metadata when relevant.
- Color mode and color space.
- Transparency.
- Compression and quality.
- Intended tiling or mapping behavior.

Distinguish color images from non-color data textures when the target application requires that distinction.

Do not assume that every image uses sRGB or that resolution metadata determines pixel dimensions.

## 10. Licensing and Usage Rights

Confirm that assets may be used, modified, packed, and redistributed as required by the task.

Do not assume that an accessible asset is licensed for every intended use.

Record attribution or licensing information when required.

Do not expose private assets to external services without authorization.

## 11. Import and Handoff Verification

After importing or referencing an asset:

1. Confirm that the correct resource was used.
2. Inspect dimensions, scale, orientation, and placement.
3. Inspect color and transparency when relevant.
4. Check for missing dependencies.
5. Verify that the application interpreted the asset correctly.
6. Preserve the source asset.

A successful import operation does not prove visual or technical correctness.

## 12. General Rules

- Use descriptive and consistent filenames.
- Keep reusable resources separate from project-specific resources.
- Check destination collisions before copying or exporting.
- Ask before overwriting or deleting important assets.
- Do not silently substitute missing assets.
- Do not silently save to another location.
- Verify transferred and packaged projects when suitable tools are available.
- Report missing dependencies, substitutions, and licensing limitations.