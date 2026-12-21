# Scribus Configuration

## 1. Purpose

This document describes the AI Workspace's managed Scribus startup profiles, independently of the AI agent.

Task-oriented publication procedures belong in `Shared-Skills/scribus-design/SKILL.md`. Shared execution, path, and safety rules belong in `Config/Common/`.

## 2. Integration Scope

These scripts define the current AI-Workspace managed `scribus-mcp` profile, not a universal requirement for every Scribus installation. Other agents, workspaces, and installations may use different supported integration methods.

Treat Scribus installation, application execution, scripting interfaces, MCP connectivity, MCP tool availability, filesystem access, and PDF export as separate capabilities. A successful window launch does not prove bridge initialization or MCP connectivity.

Do not launch another instance unnecessarily when the intended Scribus instance is already running and accessible. Do not automatically install, reinstall, terminate, restart, or reconfigure Scribus or its integration.

## 3. Windows 11 Managed MCP Startup

Start the managed profile with:

`Scripts/Scribus/Start-Scribus.ps1`

Resolve the script from `AI_WORKSPACE` and invoke it in PowerShell:

```powershell
& "$env:AI_WORKSPACE\Scripts\Scribus\Start-Scribus.ps1"
```

The script verifies its configured Scribus executable and bridge script, then starts Scribus with `--console -py` and the bridge. Within this profile, do not replace those configured paths with an ad-hoc launch command.

Keep the launching PowerShell session open while using the managed instance unless the established procedure explicitly backgrounds it.

## 4. Linux Managed MCP Startup

Start the managed profile with:

`Scripts/Scribus/start_scribus.sh`

Resolve and invoke it using `AI_WORKSPACE`:

```bash
"$AI_WORKSPACE/Scripts/Scribus/start_scribus.sh"
```

Verify that the script exists and is executable. The script:

- Uses its configured `uvx` executable to run `scribus-mcp`.
- Applies the configured `mcp<2` dependency constraint.
- Obtains the bridge path through `--print-bridge-path`.
- Removes conflicting Qt plugin-path environment variables.
- Selects the XCB Qt platform.
- Starts the configured Scribus AppImage with `--console -py` and the discovered bridge.

Within this profile, do not manually substitute the AppImage, bridge, `uvx`, or MCP arguments in an ad-hoc launch command. Keep the launching terminal session open unless the established procedure explicitly backgrounds it.

The absence of a `scribus` command from `PATH` is not evidence that Scribus is unavailable when installed as an AppImage. For native-package, Flatpak, or other Linux installations, identify and configure the intended integration deliberately rather than silently bypassing the selected profile.

## 5. Startup Verification and Failure Handling

After managed startup:

1. Confirm that Scribus started successfully.
2. Inspect the console or launching terminal for bridge errors.
3. Confirm the MCP server connection.
4. Inspect the available Scribus MCP tools.
5. Verify a safe document operation before attempting modifications.

If startup fails, report the actual missing or inaccessible path or other error. Do not silently fall back to a normal Scribus launch and claim that this profile's MCP integration is available. Preserve unsaved user work and never terminate a Scribus process automatically to resolve an integration failure.

## 6. Workspace Resources

Resolve workspace resources from `AI_WORKSPACE`, not from the application's or agent's working directory. See `Config/Common/environment.md` and `Config/Common/automation.md` for shared rules.
