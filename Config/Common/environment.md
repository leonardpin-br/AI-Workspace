# Environment Configuration

## 1. Purpose

The AI workstation uses the `AI_WORKSPACE` environment variable to identify the root directory of the shared AI workspace.

All workspace-relative paths must be resolved using this variable.

This allows the same skills, scripts and configuration files to work on different operating systems without modification.

## 2. Environment Variable

Variable name:

```text
AI_WORKSPACE
```

Expected locations:

```text
Windows: %USERPROFILE%\AI-Workspace
Linux: $HOME/AI-Workspace
```

These are expected examples, not paths to assume. Always retrieve the actual workspace location from `AI_WORKSPACE`.

## 3. Usage

Applications, scripts and AI agents should retrieve the workspace location from the environment variable.

Example in Python:

```python
import os
from pathlib import Path

workspace = Path(os.environ["AI_WORKSPACE"])

assets = workspace / "Assets"
projects = workspace / "Projects"
exports = workspace / "Exports"
scripts = workspace / "Scripts"
skills = workspace / "Shared-Skills"
```

## 4. Path Conventions

- Prefer workspace-relative paths when recording or communicating resource locations.
- Use `AI_WORKSPACE` to resolve workspace-relative paths when accessing resources.
- Do not hardcode Windows drive letters.
- Do not hardcode Linux home directories.
- Do not treat the agent's current working directory as the workspace root.
- Use cross-platform path handling whenever possible.

## 5. Missing Environment Variable

If `AI_WORKSPACE` is not defined:

- Do not assume a workspace location.
- Do not create a new workspace automatically.
- Do not fall back to a guessed absolute path.
- Inform the user that the environment variable is missing.
- Ask the user to configure it or provide the workspace location.

## 6. Operating-System Independence

All common skills, scripts and documentation must avoid depending on a specific operating system.

Operating-system-specific paths and commands belong in their respective integration configurations.