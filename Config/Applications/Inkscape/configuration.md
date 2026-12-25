# Inkscape Configuration

## 1. Purpose

This document describes the AI Workspace's Inkscape installation and managed startup profiles, independently of the AI agent.

Task-oriented design procedures belong in `Shared-Skills/inkscape-design/SKILL.md`. Shared execution, path, and safety rules belong in `Config/Common/`.

## 2. Installation and Execution Contexts

Determine the operating system, installation method, and available process-execution mechanism before launching Inkscape. On macOS or native Linux installations, identify the actual installation rather than reusing Windows paths or Flatpak commands.

Treat application availability, process execution, live-bridge connectivity, headless operation, MCP tool availability, and filesystem access as separate capabilities. Launching Inkscape does not establish an MCP connection.

Do not launch another instance unnecessarily when the intended Inkscape instance is already running and accessible. Do not automatically install, reinstall, restart, or change Inkscape, Flatpak, D-Bus, or MCP configuration.

## 3. Windows 11 Managed MCP Startup

When the AI Workspace managed live-control profile is required, start Inkscape with:

`Scripts/Inkscape/Start-InkscapeMCP.ps1`

Resolve the script from `AI_WORKSPACE` and invoke it in PowerShell:

```powershell
& "$env:AI_WORKSPACE\Scripts\Inkscape\Start-InkscapeMCP.ps1"
```

Do not launch `inkscape.exe` directly for this managed profile. Direct launching does not establish its managed D-Bus environment.

The script:

- Verifies its configured D-Bus, Inkscape, and `gdbus` executables.
- Starts a managed D-Bus session using a dynamically allocated local TCP port.
- Stores the bus address in the Inkscape MCP cache.
- Creates or reuses its managed `canvas.svg` document.
- Launches Inkscape within that D-Bus environment.
- Verifies Inkscape's D-Bus document registration and GTK Actions.

The configured Inkscape executable is:

`C:\Program Files\Inkscape\bin\inkscape.exe`

Keep the launching PowerShell session open while using the managed instance. If the script fails, report its actual error and distinguish missing executables, D-Bus startup failures, connection failures, and Inkscape registration failures. Do not claim MCP control after a direct-launch fallback.

## 4. Linux Flatpak Managed Startup Wrapper

The Flatpak application identifier is `org.inkscape.Inkscape`.

When the workspace wrapper profile is required, invoke:

```bash
"$AI_WORKSPACE/Scripts/Inkscape/start_inkscape.sh"
```

Verify that the wrapper exists and is executable and that Flatpak, `secret-tool`, and `readlink` are available. When installation verification is needed:

```bash
flatpak info org.inkscape.Inkscape
```

The wrapper resolves its own path, including the `/home/john/bin/inkscape` symbolic link, and derives `AI_WORKSPACE` from the resulting `Scripts/Inkscape` location. It retrieves `COMFY_CLOUD_API_KEY` from the same GNOME Keyring entry used by GIMP:

```bash
secret-tool lookup service comfy-cloud key api
```

It then passes both values explicitly into the Flatpak sandbox:

```bash
flatpak run \
    --env=AI_WORKSPACE="$AI_WORKSPACE" \
    --env=COMFY_CLOUD_API_KEY="$COMFY_CLOUD_API_KEY" \
    --command=inkscape org.inkscape.Inkscape "$@"
```

`AI_WORKSPACE` is derived workspace configuration, not a keyring secret. The wrapper does not print the API key or store it in a file. A missing key, unavailable keyring, or missing required command stops launch with a terminal error and, when `notify-send` is available, a desktop notification. Restart Inkscape through this wrapper after installing or changing it; an already-running process does not acquire the new environment.

Pass document paths and other arguments to the wrapper:

```bash
"$AI_WORKSPACE/Scripts/Inkscape/start_inkscape.sh" "/absolute/path/to/document.svg"
```

The wrapper starts the required Inkscape process but does not itself prove live-bridge connectivity. Do not interpret the absence of an `inkscape` command from `PATH` as evidence that Inkscape is unavailable.

## 5. Existing Instances and Workspace Resources

Prefer the intended existing instance when it is accessible. Distinguish the user's visible Inkscape window, an MCP-managed process, headless CLI processes, and the document available through the live bridge. Never claim that the visible application was modified without verification.

Resolve workspace resources from `AI_WORKSPACE`. Verify that the application and MCP server can access the same required paths; do not assume shared environment variables, permissions, or filesystem visibility. See `Config/Common/environment.md` and `Config/Common/automation.md`.
