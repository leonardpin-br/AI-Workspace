# Blender Configuration

## 1. Purpose

This document describes Blender launch and execution configuration for the AI Workspace, independently of the AI agent or MCP client.

Task-oriented modeling and design procedures belong in `Shared-Skills/blender-design/SKILL.md`. Shared execution, path, and safety rules belong in `Config/Common/`.

## 2. Installation and Execution Contexts

Identify the operating system, installation method, Blender version, and available execution mechanism before launching or automating Blender. Do not assume an installation path or that a `blender` command is available on `PATH`.

Treat application installation, process execution, GUI availability, Python API availability, MCP connectivity, and filesystem access as separate capabilities. Launching Blender does not establish an MCP connection.

Do not launch another instance unnecessarily when the intended Blender instance is already running and accessible. Do not automatically install, reinstall, restart, or reconfigure Blender, Flatpak, or the MCP integration.

## 3. Linux with Flatpak

The Flatpak application identifier is `org.blender.Blender`. Use these commands only after confirming this installation method.

Check the installation:

```bash
flatpak info org.blender.Blender
```

Launch Blender:

```bash
flatpak run org.blender.Blender
```

Run a script in background mode:

```bash
flatpak run org.blender.Blender --background --python script.py
```

Supply an existing project for background automation:

```bash
flatpak run org.blender.Blender project.blend --background --python script.py
```

Resolve project and script paths to absolute paths before execution and verify that the Flatpak application can access them. Do not assume that the agent, MCP server, and Flatpak sandbox have identical filesystem visibility.

Do not interpret the absence of a `blender` command from `PATH` as evidence that Blender is not installed. Do not modify Flatpak permissions automatically.

## 4. Background Execution

When a conventional Blender executable is available, the general command structures are:

```bash
blender --background --python script.py
```

```bash
blender project.blend --background --python script.py
```

Use the actual executable discovered in the current environment rather than hardcoding its path. Inspect process output and verify generated files. Do not assume that GUI-dependent operations work in background mode.

A background process is distinct from the user's visible Blender instance and does not attach to an existing MCP session. Use live MCP control only with the intended, verified application instance.

## 5. Workspace Resources

Resolve workspace resources from `AI_WORKSPACE`, not from the application's or agent's working directory. See `Config/Common/environment.md` and `Config/Common/automation.md` for shared rules.
