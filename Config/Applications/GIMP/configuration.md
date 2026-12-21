# GIMP Configuration

## 1. Purpose

This document describes the GIMP installation and launch configuration for the AI Workspace, independently of the AI agent or MCP client.

Task-oriented design procedures belong in `Shared-Skills/gimp-design/SKILL.md`. Shared execution, path, and safety rules belong in `Config/Common/`.

## 2. Windows 11

The expected GIMP executable is:

`C:\Program Files\GIMP 3\bin\gimp-3.exe`

Check the installation with PowerShell:

```powershell
Test-Path 'C:\Program Files\GIMP 3\bin\gimp-3.exe'
```

Launch GIMP only when no suitable running instance is available:

```powershell
Start-Process -FilePath 'C:\Program Files\GIMP 3\bin\gimp-3.exe'
```

Do not infer that GIMP is unavailable merely because a `gimp` command is not on `PATH`.

## 3. Linux with Flatpak

The expected Flatpak application identifier is `org.gimp.GIMP`.

Check the installation:

```bash
flatpak info org.gimp.GIMP
```

Launch GIMP only when no suitable running instance is available:

```bash
flatpak run org.gimp.GIMP
```

A Flatpak installation does not necessarily expose a conventional GIMP executable on `PATH`.

## 4. Launch and Integration Rules

- Determine the operating system before choosing a launch command.
- Inspect the available process-execution mechanism; do not assume that a shell is available.
- Do not launch another instance unnecessarily when GIMP is already running and accessible.
- Treat application installation, process execution, MCP server availability, and MCP tool availability as separate capabilities.
- Do not automatically install, reinstall, restart, or reconfigure GIMP, Flatpak, or the MCP server.
- If the expected installation or execution mechanism is unavailable, report the actual limitation rather than trying guessed commands.

Launching GIMP does not itself establish an MCP connection. An MCP connection does not prove that the agent can launch GIMP independently.

## 5. Workspace Resources

Resolve workspace resources from `AI_WORKSPACE`, not from the application's or agent's working directory. Do not assume that GIMP, an MCP server, and a subprocess inherit the same environment or filesystem view.

See `Config/Common/environment.md` and `Config/Common/automation.md` for the shared rules.
