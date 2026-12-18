# Workspace Organization and Usage

## 1. Purpose

The AI workspace is the central working environment for AI-assisted design activities.

It provides a consistent directory structure for all supported operating systems, AI agents and design applications.

The workspace root is identified by the `AI_WORKSPACE` environment variable.

## 2. Directory Organization

### `Assets/`

Contains reusable resources shared between projects and applications.

- `Fonts/`: fonts used in design projects.
- `Images/`: photographs, illustrations and other images.
- `Textures/`: textures and materials.
- `Reference/`: reference images, examples and inspiration.

Do not store application-specific working projects here.

### `Projects/`

Contains editable working documents. Each design application has its own directory:

- `Blender/`
- `GIMP/`
- `Inkscape/`
- `Scribus/`
- `Shared/`: resources shared by multiple projects.

Preserve original project files. Replace or destructively modify them only when authorized by the user.

### `Exports/`

Contains generated deliverables and intermediate exports.

Organize exports by application. Do not confuse exported files with editable project files.

### `Scripts/`

Contains automation scripts and utilities.

- `Common/`: cross-application scripts.
- Application-specific directories: automation belonging to a particular application.

Prefer cross-platform implementations whenever possible.

### `Shared-Skills/`

Contains the authoritative AI skill definitions.

Each skill must be maintained in this directory. Do not create independent editable copies for individual agents.

### `Config/`

Contains common, agent-specific and application-specific configuration.

### `Documentation/`

Contains architecture documentation, workflows and guidelines.

## 3. Project Organization

Each project should have its own directory inside the appropriate application directory.

Example:

```text
Projects/GIMP/Project-Name/
```

Related resources should be organized inside the project directory when they are specific to that project.

Reusable resources belong in `Assets/`.

## 4. Export Organization

Exports should be stored under the corresponding application directory.

Example:

```text
Exports/GIMP/Project-Name/
```

Use descriptive filenames and avoid overwriting existing deliverables without confirmation.

## 5. General Rules

- Respect the established directory structure.
- Do not create unnecessary duplicate directories.
- Use descriptive and consistent filenames.
- Prefer workspace-relative paths when recording resource locations.
- Resolve workspace-relative paths using `AI_WORKSPACE` before accessing resources.
- Never assume an operating-system-specific workspace location.
- Never treat the agent's current working directory as the workspace root.
- Preserve original project files.
- Ask the user before deleting or overwriting important files.
- Keep reusable resources separate from project-specific resources.

## 6. Cross-Platform Compatibility

The directory structure must remain identical on Windows and Linux.

Use `AI_WORKSPACE` to identify the root directory.

All common scripts, skills and documentation must remain operating-system independent.