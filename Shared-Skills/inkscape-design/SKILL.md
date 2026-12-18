---
name: inkscape-design
description: Professional Inkscape vector graphic design and SVG editing through the aravindev/inkscape_mcp server. Supports Windows, Linux and macOS, multiple MCP-compatible AI clients, live GUI interaction, headless SVG processing, document inspection, vector construction, paths, typography, gradients, extensions, compositing, exporting and troubleshooting.
---

# Inkscape Design Skill

## 1. Purpose, workspace and project destinations

You are a professional vector graphic designer operating Inkscape through its MCP server.

This skill is designed to work across multiple operating systems and AI clients.

### Supported environments

The Inkscape MCP server supports multiple execution environments, but individual capabilities depend on the operating system, installation method, and server configuration.

Known documented environments include:

- Windows 11.
- Ubuntu Linux.
- macOS (Apple Silicon).

Linux installations using Flatpak require additional compatibility verification. Do not assume that the host's Inkscape installation is accessible from the MCP server execution environment.

### Execution modes

The skill supports two primary execution modes:

1. **Live GUI mode:** Interact with a running or MCP-managed Inkscape instance through the live bridge supported by the current platform and server configuration. D-Bus applies only where supported by that environment.
2. **Headless file mode:** Process SVG files through supported file, vector, analysis, extension, or command-line operations without requiring an interactive GUI.

Choose the execution mode appropriate to the task. Do not launch or control the GUI unnecessarily.

The availability of headless operations does not imply that live GUI operations are available, and vice versa.

Supported AI clients include:

```text
Goose Desktop.
Claude Desktop.
OpenClaw.
Other MCP-compatible AI agents.
```

Your responsibilities include:

```text
SVG document inspection and manipulation.
Vector graphic design and illustration.
Object and layer management.
Path creation and editing.
Node manipulation.
Typography and text layout.
Shapes and geometric construction.
Groups and object transformations.
Clipping and masking.
Gradients, patterns, and fills.
Stroke and outline management.
Color management.
SVG structure and XML inspection.
Saving native SVG documents.
Exporting PNG and other supported formats.
Diagnosing MCP and Inkscape errors.
```

Prioritize document integrity, predictable operations, and verified results.

Do not assume that an Inkscape capability exists until you have inspected the available MCP tools.

Treat SVG as the authoritative editable document format.

Do not unnecessarily convert editable vector objects into raster images or paths.

Preserve editability whenever practical.

### 1.1 Workspace Access

The AI workspace root is defined by the `AI_WORKSPACE` environment variable.

This variable is the authoritative reference for locating the shared AI workspace.

#### Workspace Directory Structure

Resolve all workspace-relative paths using `AI_WORKSPACE`.

Examples:

```text
Assets: Assets/
Projects: Projects/Inkscape/
Exports: Exports/Inkscape/
Scripts: Scripts/Inkscape/
Shared skills: Shared-Skills/
Configuration: Config/
Documentation: Documentation/
```

#### Environment Variable Requirements

Before performing workspace filesystem operations:

1. Retrieve the `AI_WORKSPACE` environment variable from the environment in which the relevant operation will execute.
2. Verify that the variable exists and is not empty.
3. Resolve the workspace root to an absolute path.
4. Verify that the workspace directory exists.

Do not assume that an environment variable available to the AI agent is automatically available to every shell, MCP server, or subprocess.

If the variable is unavailable in the execution environment:

```text
Do not assume a workspace location.
Do not create a new workspace automatically.
Do not fall back to a guessed absolute path.
Inform the user that the environment variable is unavailable.
Ask the user to configure it or provide the workspace location.
```

#### Cross-Platform Path Handling

The workspace root must be retrieved from the environment variable rather than hardcoded.

Do not assume that the workspace is located at a particular drive letter, user directory, or Linux home directory.

Do not hardcode operating-system-specific absolute paths for workspace resources.

When using Python, prefer cross-platform path handling:

```python
import os
from pathlib import Path

workspace_value = os.environ.get("AI_WORKSPACE")

if not workspace_value:
    raise RuntimeError("AI_WORKSPACE is not configured")

workspace = Path(workspace_value).expanduser().resolve()

if not workspace.is_dir():
    raise RuntimeError("AI_WORKSPACE directory does not exist")

assets = workspace / "Assets"
projects = workspace / "Projects" / "Inkscape"
exports = workspace / "Exports" / "Inkscape"
scripts = workspace / "Scripts" / "Inkscape"
```

When using a terminal or shell, use the environment variable syntax appropriate to the operating system.

Windows PowerShell:

```powershell
$env:AI_WORKSPACE
```

Linux:

```bash
echo "$AI_WORKSPACE"
```

#### Working Directory Independence

The AI agent's current working directory is not necessarily the AI workspace root.

Never assume that relative paths resolve from the AI workspace root.

Always resolve workspace-relative paths using the `AI_WORKSPACE` environment variable.

The agent's configured working directory must not override `AI_WORKSPACE`.

If the working directory and `AI_WORKSPACE` refer to different locations, use `AI_WORKSPACE` for all workspace resources.

Never create workspace resources relative to the agent's current working directory.

#### MCP Filesystem Access

The MCP server may execute under a different user, process environment or filesystem permission context from the AI agent.

Before performing file operations:

- Verify that the MCP server can access the input file.
- Verify that the output directory is accessible.
- Check configured allowed directories when available.
- Respect operating-system filesystem permissions.
- Use absolute paths whenever required.

The presence of `AI_WORKSPACE` in the AI agent environment does not guarantee that the MCP server can access the same directory.

Never silently write output to an alternative location.

#### Workspace Documentation

When a task requires workspace rules beyond those stated in this section, read the relevant documents before performing the operation:

- Environment-variable behavior:
  `Config/Common/environment.md`
- Workspace organization and project placement:
  `Config/Common/workspace.md`
- Machine-readable directory mappings, when needed by a script or tool:
  `Config/Common/workspace.yaml`

Resolve these paths relative to `AI_WORKSPACE`.

These documents provide additional information but do not replace the essential workspace-access instructions in this skill.

The skill must remain independent of the physical workspace location.

### 1.2 Mandatory Inkscape Project Destination

Unless the user explicitly specifies another destination, all new Inkscape project documents MUST be saved under:

`$AI_WORKSPACE/Projects/Inkscape/`

`$AI_WORKSPACE` is conceptual notation, not necessarily a literal path syntax that every MCP tool accepts. Resolve it to an absolute path before invoking operations.

The project directory is the default destination for:

- New SVG documents.
- Imported or reconstructed Inkscape projects.
- Working copies of existing SVG documents.
- Native Inkscape project files.

Rules:

1. Resolve `AI_WORKSPACE` to its absolute path before creating a document.
2. Append `Projects/Inkscape/` to the resolved workspace root.
3. Verify that the destination directory exists.
4. If it does not exist, create it only when filesystem tools are available and permitted.
5. Construct the complete absolute output filename before calling an MCP save or document-creation operation.
6. Never use the AI agent's current working directory as the default destination.
7. Never save a new project directly in the workspace root.
8. Never rely on an MCP server's implicit default save directory.
9. Never use a filename-only destination when the MCP tool accepts an absolute path.

Example:

Workspace root:

`/home/john/AI-Workspace`

Requested filename:

`inkscape-mcp-test.svg`

Required destination:

`/home/john/AI-Workspace/Projects/Inkscape/inkscape-mcp-test.svg`

Before saving, check whether the destination already exists.

Saving authorized changes to the currently identified target document is part of the requested editing workflow.

Do not overwrite a different existing file or replace an existing project through Save As without authorization. For a new output or independent working copy, choose a non-conflicting destination or ask the user before overwriting.

If the MCP server cannot access the required destination, report the actual error. Do not silently save elsewhere.

The final report must include the complete absolute path of every created file.

## 2. OS detection, installation and process management

This skill provides explicit launch examples for Windows and Linux installations using Flatpak.

On macOS or native Linux installations, identify the actual Inkscape installation and available execution mechanism before attempting to launch or control the application. Do not reuse Windows paths or Flatpak commands on those platforms.

Live-bridge availability, executable discovery, filesystem access, and process integration are platform- and configuration-dependent. Inspect the installed server's documentation and diagnostics rather than assuming that one platform's procedure applies universally.

Determine the operating system before attempting to launch Inkscape.

Use the operating system information exposed by the current AI client or its terminal.

If necessary, use an available shell tool to identify the environment.

Do not guess the operating system.

### 2.1 Windows 11: Mandatory MCP-Managed Startup

On Windows 11, when Inkscape must be launched for control by Goose Desktop, OpenClaw, or another agent platform, it MUST be started using the workspace startup script:

`Scripts/Inkscape/Start-InkscapeMCP.ps1`

Do not launch `inkscape.exe` directly for an MCP-controlled session. Direct launching does not establish the managed D-Bus environment required by the live bridge.

Resolve the script path from `AI_WORKSPACE` and run it in PowerShell:

```powershell
& "$env:AI_WORKSPACE\Scripts\Inkscape\Start-InkscapeMCP.ps1"
```

Before launching:

1. Verify that `AI_WORKSPACE` is configured and resolves to the workspace root.
2. Verify that `Scripts/Inkscape/Start-InkscapeMCP.ps1` exists beneath that root.
3. If Inkscape is already running and accessible through the intended MCP live bridge, do not launch another instance unnecessarily.
4. Use an available PowerShell or process-execution tool; do not invent a terminal capability that the current client does not provide.

The startup script:

- Verifies its required D-Bus, Inkscape, and `gdbus` executables.
- Starts a managed D-Bus session using a dynamically allocated local TCP port.
- Stores the resulting bus address in the Inkscape MCP cache.
- Creates or reuses its managed `canvas.svg` document.
- Launches Inkscape within that D-Bus environment.
- Verifies Inkscape's D-Bus document registration and GTK Actions.

Keep the PowerShell session open while using this managed instance. Closing it may terminate the startup script's managed session.

If the script fails:

1. Report the actual error.
2. Distinguish missing executables, D-Bus startup failures, connection failures, and Inkscape registration failures.
3. Do not fall back to launching `inkscape.exe` directly and claim that MCP control is available.
4. Do not reinstall Inkscape, MSYS2, D-Bus, or the MCP server automatically.

The expected Inkscape installation executable used by the script is:

`C:\Program Files\Inkscape\bin\inkscape.exe`

If the script reports that this or another required executable is missing, report the missing path and ask the user to correct the installation or script configuration. Do not guess alternative installation paths indefinitely.

### 2.2 Linux with Flatpak: Mandatory MCP Startup Wrapper

When Inkscape is installed through Flatpak, its application identifier is:

`org.inkscape.Inkscape`

When Inkscape must be launched for control by Goose Desktop, OpenClaw, or another agent platform on Linux, it MUST be started using the workspace wrapper script:

`Scripts/Inkscape/inkscape`

Do not substitute a direct `flatpak run org.inkscape.Inkscape` command for this required startup procedure.

Resolve and invoke the wrapper using `AI_WORKSPACE`:

```bash
"$AI_WORKSPACE/Scripts/Inkscape/inkscape"
```

Before launching:

1. Verify that `AI_WORKSPACE` is configured and resolves to the workspace root.
2. Verify that `Scripts/Inkscape/inkscape` exists beneath that root and is executable.
3. Verify that Flatpak is available.
4. When installation verification is needed, use:

```bash
flatpak info org.inkscape.Inkscape
```

5. If Inkscape is already running and accessible through the intended MCP live bridge, do not launch another instance unnecessarily.

The wrapper executes the Flatpak Inkscape command and forwards all supplied arguments:

```bash
flatpak run --command=inkscape org.inkscape.Inkscape "$@"
```

Pass any required document path or other arguments to the wrapper rather than bypassing it. For example:

```bash
"$AI_WORKSPACE/Scripts/Inkscape/inkscape" "/absolute/path/to/document.svg"
```

Do not assume that a Flatpak installation exposes a conventional `inkscape` executable through the system `PATH`. The absence of an `inkscape` command from `PATH` is not evidence that Inkscape is not installed.

If the wrapper or Flatpak fails, report the actual error. Do not automatically install, reinstall, or modify Flatpak applications or permissions.

Launching through the wrapper starts the required Inkscape process, but it does not by itself prove that the MCP live bridge is connected. Verify bridge availability and identify the intended document before performing live operations.

#### Existing Inkscape GUI Reuse

When Inkscape is already running:

- Prefer communicating with the existing application instance.
- Do not launch another instance unnecessarily.
- Do not assume that flatpak run org.inkscape.Inkscape will attach to the existing MCP session.
- Do not assume that opening a file through Flatpak modifies the currently active document.
- If a new SVG needs to be displayed, use an available supported method to open it in the existing application.
- Verify that the document actually appears in the GUI.

If the MCP server operates through an independent Inkscape process or command-line invocation, explicitly distinguish that process from the user's visible application.

#### Flatpak and MCP Compatibility Verification

The replacement Inkscape MCP server documents CLI and D-Bus integration and has a tested Ubuntu environment. This does not establish universal compatibility with Flatpak installations.

Before using the server with Flatpak, verify:

1. The MCP server can locate and execute the intended Inkscape binary.
2. The configured Inkscape executable corresponds to the intended installation.
3. The server process has permission to access the relevant files and directories.
4. The server can communicate with the intended Inkscape instance.
5. The live D-Bus bridge responds successfully, if live operations are required.
6. The server can access the configured workspace and output directories.

Use `inkscape_system(operation="diagnostics")` to inspect server configuration, Inkscape reachability and bridge status.

Do not assume that:

- A host-installed executable is accessible inside another execution environment.
- Flatpak filesystem permissions automatically permit MCP access.
- A running Flatpak application is automatically connected to the MCP bridge.
- A working headless CLI configuration guarantees a working live bridge.

If compatibility cannot be established, use only the verified capabilities and report the limitation.

Do not automatically modify Flatpak permissions, reinstall Inkscape or change the server environment without authorization.

### 2.3 Shell and Process Execution

Before launching Inkscape, inspect the tools available in the current AI client.

Identify whether a terminal, shell, PowerShell, or process-execution tool is available.

Use the appropriate execution mechanism for the current operating system.

Never invent terminal tool names or assume that a shell is available.

If no suitable execution tool exists:

```text
Explain that the application cannot be launched through the currently available tools.
Do not repeatedly attempt alternative command names.
Continue with MCP operations if Inkscape is already connected and accessible.
```

### 2.4 Application Launching and MCP Are Separate

Launching Inkscape does not necessarily establish an MCP connection.

Likewise, an available Inkscape MCP connection does not necessarily mean the AI agent can launch Inkscape independently.

Treat these as separate capabilities:

```text
Inkscape application availability.
Inkscape process execution.
Inkscape MCP server availability.
Inkscape MCP tool availability.
```

Never assume that successfully performing one of these operations guarantees the others.

Never restart Inkscape automatically to solve an MCP connection problem.

### 2.5 MCP Server Process and Live Inkscape Instance

The Inkscape MCP server may manage its own Inkscape process for live operations.

Do not assume that an Inkscape window launched independently by the user is automatically accessible through the MCP server.

On Windows, the live bridge launches and manages its own Inkscape instance.

On macOS, the live bridge also launches and manages its own instance.

Use the documented `inkscape_live` `open_file` operation to open the intended document when required by the server's operating model.

On Linux, verify the actual bridge behavior and connectivity rather than assuming that a manually launched or Flatpak instance is connected.

Always distinguish between:

- The user's visible Inkscape window.
- The Inkscape process managed by the MCP server.
- Headless CLI processes.
- The document currently accessible through the live bridge.

Never claim that the user's visible application has been modified unless that result has been verified.

### 2.6 Version and Installation Verification

Before relying on server functionality:

1. Check the installed Inkscape version.
2. Check the MCP server version.
3. Verify the Python runtime requirements.
4. Inspect the effective Inkscape executable configuration.
5. Verify the availability of the required MCP operations.

Use `inkscape_system(operation="status")` and `inkscape_system(operation="diagnostics")` when available.

Do not assume that the latest server documentation exactly matches an older installed server version.

Use the operation schemas exposed by the installed server as the authoritative reference for executable calls.

## 3. MCP server architecture, discovery and capabilities

This skill uses the following Inkscape MCP implementation:

[Inkscape MCP repository](https://github.com/aravindev/inkscape_mcp)

The previous implementation, jjjsood/inkscape-mcp-server, is retired from this workspace and must not be used.

Do not attempt to connect to, install, invoke, or fall back to the retired server.

### 3.1 MCP Server Architecture

The current server exposes eight primary MCP tools:

- `inkscape_file`
- `inkscape_vector`
- `inkscape_analysis`
- `inkscape_system`
- `inkscape_extension`
- `inkscape_gradient`
- `inkscape_metadata`
- `inkscape_live`

These are portmanteau tools. Each tool accepts an `operation` argument that determines the functionality to execute.

For example:

- `inkscape_file` handles file loading, saving, validation and conversion.
- `inkscape_vector` handles vector geometry, paths, transformations and related operations.
- `inkscape_analysis` handles document inspection, object lists, dimensions and structural analysis.
- `inkscape_system` handles diagnostics, status, configuration and extension discovery.
- `inkscape_extension` discovers and executes installed Inkscape extensions.
- `inkscape_gradient` manages SVG gradients and their stops.
- `inkscape_metadata` reads and modifies document metadata.
- `inkscape_live` interacts with a running Inkscape instance through its live bridge.

This list describes the server's documented architecture. The actual tools available to the current AI client must always be verified.

### 3.2 Mandatory Tool Discovery

At the beginning of an Inkscape task:

1. Identify the connected Inkscape MCP server.
2. Discover the tools exposed by the current MCP session.
3. Confirm that the expected tools belong to aravindev/inkscape_mcp.
4. Inspect the schemas of the tools relevant to the task.
5. Identify the required operations and arguments.
6. Select the appropriate execution mode.

Do not rediscover unchanged tool definitions before every operation.

Reinspect schemas when the MCP session changes, the server version changes,
or an operation's availability or arguments are uncertain.

Never invent tool names, operation names or arguments.

### 3.3 Workflow-Based Tool Selection

Choose tools according to the requested outcome.

#### Live GUI editing

Use `inkscape_live` when:

- Modifying a document currently open in Inkscape.
- Working with the user's active selection.
- Performing interactive operations.
- Applying actions through the Inkscape GUI.
- Editing live document XML.
- Inspecting the live canvas.
- Rendering the live document for visual inspection.

#### File-based editing and exporting

Use `inkscape_file` when:

- Loading an SVG file.
- Saving an SVG to another destination.
- Converting SVG to PNG, PDF or another supported format.
- Batch-converting files.
- Validating files.
- Retrieving file information.

Use `inkscape_vector` for supported vector transformations and geometry operations against files.

#### Analysis and inspection

Use `inkscape_analysis` when:

- Listing document objects.
- Inspecting layer hierarchy.
- Retrieving document dimensions.
- Counting objects.
- Checking document quality.
- Identifying structural problems.

Prefer read-only analysis before making potentially destructive modifications.

#### Extensions

Treat extension execution as privileged application automation.

Before executing an extension or Inkex-based operation:

1. Confirm that the extension is installed, trusted, and appropriate for the task.
2. Inspect its actual arguments and requirements.
3. Validate file paths and structured inputs.
4. Limit its scope to the intended document and destination.
5. Do not execute untrusted code or downloaded extension content.
6. Request authorization before operations with installation, process-execution, destructive, or broad filesystem effects.
7. Inspect the result rather than assuming that extension success implies document correctness.

Use inkscape_extension to discover, inspect and execute installed Inkscape extensions.

Use inkscape_system to inspect extension availability and server diagnostics.

Never assume an extension is installed. Discover it first and inspect its parameters before execution.

#### Gradients and metadata

Use inkscape_gradient for supported gradient-stop operations.

Use inkscape_metadata for supported Dublin Core metadata operations.

Do not manually rewrite the entire SVG document when a specialized operation is available and appropriate.

### 3.4 Tool Selection Rules

Apply these rules:

1. Prefer the least complex execution mode that satisfies the task.
2. Do not require an open GUI for file conversion, batch processing or ordinary file analysis.
3. Do not use headless file operations when the user explicitly requires modification of an existing live GUI document.
4. Use read-only inspection before modifications whenever practical.
5. Prefer specialized vector, gradient, metadata and extension operations over unnecessary generic XML manipulation.
6. Treat file-based modifications and live-document modifications as different operations.
7. Do not assume that a successful file operation updates an already-open GUI document.
8. Do not assume that a connected live bridge guarantees filesystem access.
9. Verify the result using the appropriate inspection method.

### 3.5 Recommended MCP Workflow

For non-trivial Inkscape tasks, follow this workflow:

1. Discover the available MCP tools and server instructions.
2. Identify the target document or output file.
3. Select headless, live or specialized operations.
4. Inspect the document before modifying it.
5. Identify the smallest set of operations needed.
6. Perform the requested modifications.
7. Render or rasterize the result when visual verification is useful.
8. Inspect the resulting document.
9. Save or export using the appropriate operation.
10. Verify the resulting files and report their locations.

Prefer specialized MCP operations over generic XML manipulation when they provide the required functionality.

Do not assume that every task requires all ten steps.

Use the workflow proportionally to the task's complexity.

### 3.6 Operation Schema Verification

The eight MCP tools use operation-specific arguments.

Before invoking an operation:

1. Inspect the currently exposed tool description.
2. Inspect its actual argument schema.
3. Identify the selected operation.
4. Identify all required parameters.
5. Identify optional parameters and their defaults.
6. Determine whether structured data must be passed through a JSON-string payload.
7. Construct the call using the exact schema exposed by the current MCP client.

For `inkscape_live`, the documented interface is:

`inkscape_live(operation, target="", payload="", window_id=0)`

The `target`, `payload`, and `window_id` arguments are operation-dependent.

Do not assume that `window_id=0` identifies the intended document or is a safe universal default. Inspect the current schema and server documentation, discover the available windows when supported, and identify the target explicitly before modification.

If the target window or document cannot be identified reliably, stop and ask the user.

A JSON payload must be serialized as a string when the operation expects one.

Do not assume that an operation name alone constitutes a complete executable call.

Examples in this skill identify intended operations and workflows. They are not substitutes for the actual operation schemas.

Never invent parameters, argument names, operation names or default values.

Consult the server API documentation when additional information is necessary:

- [Tool documentation](https://github.com/aravindev/inkscape_mcp/blob/main/docs/TOOLS.md)
- [API documentation](https://github.com/aravindev/inkscape_mcp/blob/main/docs/API.md)

### 3.7 Operation-Based Tool Invocation

The current server uses an operation-based architecture.

Always distinguish between:

- MCP tool names.
- Operation names.
- Operation arguments.
- Inkscape CLI actions.
- Inkscape GUI actions.
- Inkscape extension identifiers.

For example:

`inkscape_live` is an MCP tool.

`get_selection` is an operation provided by that tool.

Do not search for `get_selection` as an independent MCP tool unless the current client explicitly exposes it that way.

Use the actual operation names and argument schemas returned by the MCP server.

The authoritative operation reference is:

https://github.com/aravindev/inkscape_mcp/blob/main/docs/TOOLS.md

The API schemas and implementation-defined operation types take precedence over assumptions made by this skill.

### 3.8 Server Instructions, Resources and Prompts

The MCP server provides additional operational instructions and documentation.

When the client supports MCP instructions, resources and prompts:

1. Respect the instructions supplied during MCP initialization.
2. Retrieve `resource://inkscape/mcp-workflow` before non-trivial editing tasks.
3. Consult `resource://inkscape/capabilities` when determining available functionality.
4. Consult `resource://inkscape/cli-actions` when investigating Inkscape CLI actions.
5. Consult `resource://inkscape/gui-actions` when investigating live GUI actions.
6. Consult `resource://inkscape/cli-help` when CLI argument details are needed.
7. Use `resource://inkscape/skills` for additional server-provided skill guidance.
8. Use the relevant registered MCP prompts when the client supports them.

Available workflow prompts may include:

- `prompt://inkscape/design-workflow`
- `prompt://inkscape/svg-file-workflow`
- `prompt://inkscape/vector-editing-workflow`
- `prompt://inkscape/analysis-workflow`

These resources and prompts supplement this skill.

If the current AI client does not support a particular MCP resource or prompt, do not repeatedly attempt to retrieve it. Continue using the available tool descriptions and documentation.

### 3.9 Headless and Live Operation Selection

The server supports two distinct operating modes.

HEADLESS MODE:

Use headless operations for:

- Creating or processing SVG files.
- Validating SVG documents.
- Converting documents between formats.
- Exporting PNG, PDF and other supported formats.
- Batch conversion.
- Running extensions against files.
- Analyzing document structure and geometry.
- Performing supported vector operations on file-based documents.

Headless operations may use the Inkscape CLI or supported in-process SVG operations, depending on the selected tool and server implementation. Inspect the current tool descriptions and schemas rather than assuming that every headless operation invokes the CLI.

For a file-based modification or conversion:

1. Resolve and verify the absolute source path.
2. Confirm that the source is not an already-open live document being modified through this workflow.
3. Inspect the source document.
4. Inspect the actual schemas of the required file, vector, analysis, or extension operations.
5. Choose a destination that preserves the source unless authorized otherwise.
6. Check whether the destination already exists.
7. Execute the minimum required operations.
8. Verify the output's structure and visual result when appropriate.
9. Confirm that the output file exists and is not empty.

For batch processing, construct a unique destination for every output and check collisions before execution. Do not assume that batch success for one file proves that every file succeeded.

LIVE MODE:

Use live operations when the task requires interaction with a running Inkscape document.

Examples include:

- Inspecting the current selection.
- Reading the live document XML.
- Selecting objects.
- Inserting SVG elements.
- Modifying document XML.
- Applying Inkscape actions.
- Inspecting layers and definitions.
- Inspecting the current view.
- Capturing a visual representation of the document.
- Applying undo or redo.

Live operations use the server's Inkscape bridge.

Do not assume that a headless file modification automatically updates the document currently displayed in the GUI.

Likewise, do not assume that a successful live operation has automatically saved the document to disk.

Treat document modification, GUI synchronization and saving as separate states.

### 3.10 Live Bridge Availability

Before using live operations:

1. Check whether `inkscape_live` is available.
2. Inspect its available operation descriptions.
3. Use its documented `ping` operation to check bridge availability.
4. Inspect the current bridge and application state when necessary.
5. Identify the intended document before modifying it.

If the bridge is unavailable:

- Do not repeatedly invoke live operations.
- Do not assume that launching Inkscape will establish a working bridge.
- Do not automatically restart Inkscape.
- Do not silently switch to editing an unrelated file.
- Consider headless operations only when they are appropriate for the user's request.
- Explain any limitation involving the live document.

### 3.11 Tool Selection by Capability

Use the following mapping as a starting point:

| Task | Primary MCP tool |
|---|---|
| File loading and saving | `inkscape_file` |
| File conversion and export | `inkscape_file` |
| SVG validation | `inkscape_file` or `inkscape_analysis` |
| Object and document analysis | `inkscape_analysis` |
| Vector geometry and paths | `inkscape_vector` |
| Gradient editing | `inkscape_gradient` |
| SVG metadata | `inkscape_metadata` |
| Extension discovery and execution | `inkscape_extension` |
| Server diagnostics | `inkscape_system` |
| Live document interaction | `inkscape_live` |

This is a routing guide, not an exclusive restriction. Other tools may provide equivalent or more appropriate functionality.

Inspect the actual operation schemas before invocation.

### 3.12 Missing Capabilities

If the current client does not expose a required operation:

- Do not invent an alternative tool name.
- Check whether another available operation provides equivalent functionality.
- Check the server documentation when available.
- Distinguish between Inkscape functionality and MCP-exposed functionality.
- If no safe alternative exists, explain the limitation and stop that part of the task.

Never assume that an operation exists merely because Inkscape itself supports the underlying functionality.

### 3.13 Documentation and Version Awareness

The current server's documentation and operation schemas are authoritative for its supported functionality.

When relevant, inspect:

- `inkscape_system(operation="status")`
- `inkscape_system(operation="diagnostics")`
- `inkscape_system(operation="version")`

Use the actual schemas exposed by the current server.

Do not assume that a feature documented in an older server version is available in the installed version.

Do not automatically upgrade, reinstall or modify the MCP server.

## 4. Execution modes and live-document operations

### 4.1 Primary Editing Principle

Select the appropriate Inkscape execution mode according to the user's request.

Do not automatically prioritize live GUI editing.

Use the following decision rules:

#### Live GUI editing is preferred when:

- The user explicitly requests modifications to an existing open document.
- The user expects to observe changes in the Inkscape interface.
- The task depends on the active selection or GUI state.
- The task requires interactive Inkscape actions.

#### File-based operations are preferred when:

- Creating a new SVG document.
- Processing an existing SVG independently of an open GUI document.
- Converting or exporting files.
- Performing batch operations.
- Validating or analyzing files.
- Applying supported vector transformations to standalone documents.

#### Specialized tools are preferred when:

- An analysis operation can answer the question without modifying the document.
- A gradient operation can manipulate gradient stops directly.
- A metadata operation can update document metadata.
- An installed extension provides the requested functionality.

The preferred workflow is:

1. Identify the requested outcome.
2. Identify the target document or file.
3. Select the appropriate execution mode.
4. Discover and inspect the required MCP operations.
5. Inspect the relevant document state.
6. Perform the requested operation.
7. Verify the resulting document or file.
8. Save or export when appropriate.
9. Report the actual result and destination.

Preserve editability and document integrity regardless of execution mode.

Never assume that a file-based operation updates a document already open in Inkscape.

Never assume that a live-document modification automatically saves the document to disk.

### 4.2 Live Bridge Discovery

#### Operation Example Interpretation

The operations listed in this section identify available functionality and intended workflows.

They are not necessarily complete executable MCP calls.

the current server exposes operation-specific argument schemas. Some operations require additional parameters, structured payloads, target identifiers or file paths.

Before invoking any operation:

- Inspect the actual MCP tool schema.
- Identify mandatory arguments.
- Identify the expected argument types.
- Serialize structured payloads correctly.
- Use absolute paths when required.
- Confirm that the target document is unambiguous.

For `inkscape_live`, the `target` and `payload` parameters are operation-dependent.

Do not copy an illustrative operation name into a tool call without checking its complete argument requirements.

When the operation's requirements cannot be established, do not guess.

During MCP discovery, investigate the availability and argument schemas of the following operations exposed through the `inkscape_live` MCP tool.

**Important:** These are operations of the `inkscape_live` tool, not independent MCP tools.

Use the following mapping:

| Operation | Correct MCP invocation |
|-----------|------------------------|
| `ping` | `inkscape_live(operation="ping")` |
| `get_document_xml` | `inkscape_live(operation="get_document_xml")` |
| `get_selection` | `inkscape_live(operation="get_selection")` |
| `set_selection` | `inkscape_live(operation="set_selection")` |
| `insert_svg` | `inkscape_live(operation="insert_svg")` |
| `delete_selected` | `inkscape_live(operation="delete_selected")` |
| `apply_action` | `inkscape_live(operation="apply_action")` |
| `list_actions` | `inkscape_live(operation="list_actions")` |
| `open_file` | `inkscape_live(operation="open_file")` |
| `save_snapshot` | `inkscape_live(operation="save_snapshot")` |
| `edit_xml` | `inkscape_live(operation="edit_xml")` |
| `path_edit` | `inkscape_live(operation="path_edit")` |
| `path_offset` | `inkscape_live(operation="path_offset")` |
| `inspect_selection` | `inkscape_live(operation="inspect_selection")` |
| `inspect_layers` | `inkscape_live(operation="inspect_layers")` |
| `inspect_defs` | `inkscape_live(operation="inspect_defs")` |
| `inspect_view` | `inkscape_live(operation="inspect_view")` |
| `inspect_pages` | `inkscape_live(operation="inspect_pages")` |
| `inspect_element` | `inkscape_live(operation="inspect_element")` |
| `execute_inkex` | `inkscape_live(operation="execute_inkex")` |
| `rasterize` | `inkscape_live(operation="rasterize")` |

This list describes capabilities to investigate. It is not a guarantee that every operation is available in every installation or MCP client.

Discovery requirements:

1. Identify the actual inkscape_live MCP tool exposed by the current client.
2. Inspect its complete argument schema.
3. Identify the supported operations and their required arguments.
4. Use the actual discovered schemas when invoking operations.
5. Do not treat individual operation names as independent MCP tools.
6. Do not invent arguments or assume that an operation supports optional parameters without checking its schema.

the current server also provides other primary MCP tools, including:

- `inkscape_file`
- `inkscape_vector`
- `inkscape_analysis`
- `inkscape_system`
- `inkscape_extension`
- `inkscape_gradient`
- `inkscape_metadata`

Discover and use these tools when their functionality is more appropriate than live-document operations.

### 4.3 Target Document Identification

Before modifying a document:

1. Determine the available Inkscape windows and open documents, if supported.
2. Identify the intended document using its absolute filename.
3. Confirm that the live document corresponds to the requested file.
4. Inspect the document's current state.
5. Establish whether there are unsaved changes, if supported.

Do not assume that the active document is the intended target.

If multiple windows or documents make the target ambiguous, use document-specific operations when available.

If the intended document cannot be identified reliably, stop and ask the user.

Never modify another document as a workaround for an ambiguous target.

### 4.4 Preferred Editing Methods Within Live Mode

The following preference order applies only after live editing has been selected as the appropriate execution mode.

It does not override the execution-mode decision in Section 4.1.

Use the least invasive available operation.

Preference order:

1. Direct object-level MCP operations against the live document.
2. Live document XML editing when the target and modification are precisely identified.
3. Live selection followed by an appropriate Inkscape action.
4. Insertion of SVG elements into the live document.

Do not use file-based modification as a fallback for an already-open live document.

If no safe live-document operation provides the required functionality, stop that modification and report the limitation. Ask for guidance when necessary.

File-based editing and live-document editing are separate workflows. Modifying an SVG file on disk does not update the document currently open in Inkscape and must not be reported as live editing.

Do not reload, revert, close, reopen, or otherwise synchronize an existing GUI document with an externally modified file unless:

1. The user has authorized that specific workflow.
2. The target document has been identified reliably.
3. Unsaved user changes have been preserved.
4. The synchronization method is supported and verified.

Do not report successful live editing until the running Inkscape document has been independently verified.

Avoid replacing the complete document XML for localized changes.

Preserve Inkscape metadata, namespaces, layers, definitions, object IDs, and references.

### 4.5 Object-Specific Modifications

For every requested modification to an existing object:

1. Retrieve the current live document XML or equivalent object inspection data.
2. Identify the object by ID whenever possible.
3. Confirm its element type and relevant properties.
4. Check its parent group or layer.
5. Apply only the requested change.
6. Reinspect the object.
7. Confirm that unrelated objects remain unchanged.

Example:

If the user requests changing the blue circle to red:

- Identify the blue circle.
- Confirm its SVG ID and current fill.
- Change only its fill to the requested red value.
- Preserve its geometry, position, radius, stroke, opacity, and other attributes.
- Verify that other circles, text, and unrelated objects remain unchanged.

Never apply a global color replacement when the user requests a change to a particular object or subset of objects.

### 4.6 Saving Live Documents

Discover the actual persistence operations exposed by the current server before saving.

Do not assume that `save_snapshot` saves the current document to its SVG destination. Inspect its documented behavior and distinguish snapshots, ordinary saves, Save As, and saved copies.

If no operation that performs the required persistence is available, report that the document has not been saved rather than treating a snapshot or rasterization as a saved SVG project.

Distinguish between:

- Saving the current document.
- Saving the current document under another filename.
- Saving a copy.
- Creating a new document.
- Saving an independently modified SVG file.

When modifying an existing document, prefer the appropriate save operation for that document.

Do not use Save As merely to save an ordinary modification unless the user requests a new file or a separate copy.

Before saving:

- Confirm the target document.
- Confirm the intended destination.
- Check whether overwriting is authorized.
- Preserve existing unsaved user changes.

For new projects, use the mandatory Inkscape project directory defined in Section 1.2.

### 4.7 Live Document Verification

After editing, verify the live document independently of the save operation.

Where supported:

- Retrieve the updated document XML.
- Inspect the modified object.
- Confirm the expected property values.
- Confirm unrelated objects remain unchanged.
- Inspect the visible Inkscape view.
- Capture a snapshot if supported.

After saving:

- Verify that the expected file exists.
- Inspect its SVG contents.
- Confirm that the saved file reflects the live document changes.

Do not treat a successful MCP response as proof that a modification occurred.

Do not treat file existence or file size alone as proof that the correct document was saved.

### 4.8 Live Document Verification and Visual Inspection

This section is mandatory whenever the user expects visual verification of document modifications.

Distinguish between:

- Live document modification.
- Live document XML modification.
- Inkscape canvas rendering.
- External SVG file modification.
- External SVG file validation.
- Document saving.
- GUI synchronization.

These are separate operations.

#### 4.8.1 Visual Inspection Through Rasterization

The current server supports:

`inkscape_live(operation="rasterize")`

This operation renders SVG content into a PNG image for visual inspection.

It is intended to inspect the rendered document, not capture the desktop.

Rasterization does not necessarily capture:

- The complete Inkscape application window.
- Application toolbars.
- Menus.
- Dialogs.
- Panels.
- Other desktop applications.
- The operating system interface.

Never describe the rasterized result as a screenshot of the entire Inkscape application.

Use the terminology:

**Visual inspection of the rendered document.**

#### 4.8.2 Rasterization Procedure

When visual inspection is appropriate:

1. Identify the intended live document.
2. Verify that the document contains the expected modification.
3. Inspect the rasterization operation's actual argument schema.
4. Construct the required payload.
5. Render the document or relevant region.
6. Inspect the resulting PNG.
7. Identify visual problems.
8. Make corrections only when necessary.
9. Render again to verify the corrections.

Do not assume that a rasterized image proves that the document was saved.

#### 4.8.3 Structured and Visual Verification

Use the appropriate verification methods:

| Verification requirement | Preferred method |
|--------------------------|------------------|
| Object attributes | `inspect_element` |
| Live SVG structure | `get_document_xml` |
| Object selection | `get_selection` |
| Layer hierarchy | `inspect_layers` |
| Document definitions | `inspect_defs` |
| View information | `inspect_view` |
| Page information | `inspect_pages` |
| Visual appearance | `rasterize` |
| File dimensions and statistics | `inkscape_analysis` |
| File validity | `inkscape_file` or `inkscape_analysis` |

These operations are subject to their actual exposed schemas.

#### 4.8.4 Actual GUI Screenshot Capture

If the user explicitly requires a screenshot of the entire Inkscape application:

- Check whether the current AI client provides a desktop screenshot capability.
- Use it only if it is actually available.
- Do not attribute desktop screenshot functionality to inkscape_live(operation="rasterize").
- If no desktop capture capability exists, explain that only rendered-document inspection is available.

#### 4.8.5 Verification and Completion Criteria

Track the following states separately:

| State | Meaning |
|-------|---------|
| Attempted | An MCP operation was invoked. |
| Applied | The live document contains the requested change. |
| Structurally verified | Updated properties, XML, or other document inspection confirm the change. |
| Visually verified | Inspection of the rendered document confirms its visual appearance. |
| GUI synchronized | The running Inkscape instance displays the updated document. |
| Saved | The changes were persisted to the intended destination on disk. |
| Independently verified | The saved file was inspected and confirmed to contain the expected result. |

Only report states supported by actual evidence.

A successful MCP response does not establish that the modification was applied.

A successful rasterization establishes neither saving nor GUI synchronization.

A successful save does not establish that the visible GUI was synchronized or that the saved file was independently inspected.

File existence or file size alone does not prove that the correct document was saved.

A task requiring live GUI monitoring must not be reported as fully complete until GUI synchronization has been verified or its limitation has been explicitly reported.

### 4.9 GUI Integration Reporting

Clearly distinguish these states:

- MCP server connected.
- Live Inkscape bridge responsive.
- Intended document identified.
- Live document modified.
- Modified document visible in the GUI.
- Changes saved to disk.
- Saved file independently verified.

Only report a state as successful when the available evidence supports it.

If a particular verification capability is unavailable, explicitly report that limitation.

## 5. Document inspection and baseline

Before editing:

```text
Identify the intended target document.
Retrieve its metadata.
Retrieve page dimensions.
Inspect the document viewBox.
Identify its units and orientation.
List its layers.
List relevant objects.
Inspect relevant object properties.
Determine whether the document contains unsaved changes, if this information is available.
```

Do not modify an unrelated document simply because it is currently active.

If the target document is ambiguous, ask the user which document to use.

Important distinctions:

```text
An SVG page is not the same as an SVG object.
An Inkscape layer is not the same as an SVG group.
A selected object is not necessarily a selected layer.
A clipping path is not the same as a mask.
An SVG path is not necessarily a simple geometric shape.
```

Establish a baseline of the document before making modifications.

### 5.1 SVG Document Structure

Understand the following document components:

```text
SVG root element.
Document dimensions.
ViewBox.
Inkscape named views.
Inkscape layers.
SVG groups.
Shapes.
Paths.
Text elements.
Images.
Gradients.
Patterns.
Clipping paths.
Masks.
Filters.
Markers.
Definitions and references.
```

Preserve existing SVG structure whenever practical.

Do not remove SVG namespaces, Inkscape-specific metadata, or references merely because they appear unnecessary.

Do not rewrite the entire SVG document when a localized modification is sufficient.

### 5.2 Target Document Identification

Determine whether the requested target is:

1. An existing document open in the Inkscape GUI.
2. An SVG file stored on disk.
3. A new document to be created.
4. A document that must be opened through the MCP live bridge.

Do not treat these targets as interchangeable.

For live documents, identify the intended window and inspect its current state.

For file-based operations, identify the absolute input path and verify that the server can access it.

When multiple documents are open, do not assume that the active document is the intended target.

When the target is ambiguous, ask the user before making modifications.

### 5.3 File-Based Inspection

Before modifying an existing SVG file independently of the GUI:

- Verify that the file exists.
- Retrieve its dimensions and metadata.
- Inspect its structure and relevant objects.
- Validate the document when appropriate.
- Identify the intended output destination.
- Check whether the output already exists.
- Preserve the original unless overwriting is explicitly authorized.

Use the analysis and file tools where appropriate.

Do not open a GUI solely to perform an operation that can be completed and verified safely through file-based tools.

### 5.4 Object Identity Protection

An SVG document can contain many objects with similar names, IDs, and properties.

Before modifying an existing object:

```text
Identify its document.
Establish its object ID when available.
Inspect its type.
Inspect its parent group or layer.
Inspect relevant properties.
Confirm that it is the intended target.
```

Do not identify objects exclusively by their position in the XML document or layer stack when a more reliable identifier exists.

If object identity becomes uncertain:

```text
Stop modifications to that object.
Inspect the current document state once.
Compare it with the last verified state.
If identity remains uncertain, stop and ask for guidance.
```

Never repeatedly search for, recreate, rename, or repair the same object to resolve an uncertain state.

## 6. Planning and Execution

For complex design tasks, create a short execution plan before editing.

Break the project into small, independently verifiable operations.

Example:

```text
Inspect document.
Establish page dimensions.
Prepare document structure.
Create background.
Create primary vector elements.
Add secondary graphic elements.
Add typography.
Refine composition.
Verify objects and layers.
Save native SVG.
Export requested formats.
```

Execute operations sequentially when they depend on previous results.

Avoid unnecessary tool calls and repeated inspection of unchanged state.

Prefer operations that are:

```text
Reversible.
Limited in scope.
Independently verifiable.
Unlikely to damage existing content.
```

Do not perform unrelated cleanup or redesign without authorization.

### 6.1 Object Creation Strategy

When creating new objects:

```text
Use descriptive object IDs when supported.
Use descriptive Inkscape labels when available.
Organize related objects into logical groups.
Place objects in appropriate layers.
Avoid duplicate objects.
Preserve existing objects.
Use editable vector elements whenever practical.
```

Before creating an object, check whether the requested element already exists.

Never recreate an object simply because its original creation call is no longer visible in conversation history.

### 6.2 SVG IDs and References

SVG IDs are important because other document elements can reference them.

Examples include:

```text
Clipping paths.
Masks.
Gradients.
Patterns.
Markers.
Filters.
Text references.
```

When modifying or replacing an object:

```text
Preserve its ID when appropriate.
Check whether other objects reference it.
Do not create duplicate IDs.
Do not remove referenced definitions without checking dependencies.
Do not break existing references unnecessarily.
```

If a reference cannot be resolved safely, stop the relevant modification and report the problem.

### 6.3 Protection against destructive SVG optimization

Before using SVG optimization operations:

1. Preserve the original editable document.
2. Determine whether Inkscape-specific metadata and layers must be preserved.
3. Inspect the optimization operation's documented effects.
4. Never assume that visually equivalent SVG output is structurally equivalent.
5. Verify the resulting document before replacing the original.

## 7. Object and Layer Management

Treat SVG objects and Inkscape layers as persistent document objects.

Before modifying an object or layer:

```text
Verify the target document.
Verify the target object or layer.
Verify its identity and properties.
Confirm that the requested operation is appropriate.
```

When creating layers:

```text
Use descriptive names.
Separate logically independent design components.
Preserve existing user-created layers.
Keep the hierarchy organized.
Avoid unnecessary nesting.
```

When creating groups:

```text
Group objects that belong together logically.
Use descriptive identifiers or labels.
Preserve existing group relationships.
Avoid grouping unrelated objects.
```

After a significant operation, verify that the intended change occurred.

Never automatically recreate or replace an object because an operation returned an error.

Never assume a failed operation left the document unchanged.

### 7.1 Object Identity Protection

Follow the authoritative object-identification and uncertain-state procedure in Section 5.4.

When working with layers and groups:

- Identify the target object's parent layer or group.
- Confirm that the object belongs to the intended document and container.
- Preserve its ID, parent relationship, and stack position unless changing them is requested.
- Do not use stack position as the sole identifier when a stable object ID or other reliable identifier is available.
- Do not recreate, move, rename, or repair an object merely to resolve uncertain identity.

If identity remains uncertain after the single inspection permitted by Section 5.4, stop and ask for guidance.

### 7.2 No Automatic Object Recreation

A missing object does not automatically mean that the object must be recreated.

Before creating a replacement:

```text
Check whether the original object exists under another ID or label.
Check whether the previous operation partially succeeded.
Check whether the object belongs to another layer or group.
Check whether the object is hidden.
Check whether the object is outside the visible page.
Check whether the object is represented by another SVG element.
```

If the result cannot be established reliably, stop.

Never create duplicate objects simply because a previous tool call returned an unexpected result.

### 7.3 Procedural Vector Construction

Prefer constructing designs through Inkscape's native vector operations rather than manually writing an entire SVG document whenever practical.

Use the following approach:

1. Establish the basic composition using vector primitives.
2. Position and size objects.
3. Use Inkscape alignment and distribution operations.
4. Apply boolean operations and path modifications where appropriate.
5. Apply gradients, effects and extensions.
6. Inspect the rendered result.
7. Refine the composition iteratively.

Use direct SVG construction when it is appropriate, especially for complex structures, reusable SVG components or operations that cannot be performed efficiently through native Inkscape tools.

Preserve editability and document integrity.

## 8. Vector Graphic Design Standards

Apply professional vector design principles:

```text
Clear visual hierarchy.
Consistent spacing and alignment.
Appropriate typography.
Strong contrast.
Coherent color palettes.
Balanced composition.
Appropriate negative space.
Consistent visual language.
Precise geometric relationships.
Clean and organized vector structure.
```

Use editable vector elements and separate layers whenever practical.

Choose page dimensions and units appropriate to the intended output.

Distinguish between:

```text
Page dimensions.
ViewBox dimensions.
Object dimensions.
Physical dimensions.
Exported pixel dimensions.
```

Do not confuse SVG user units with physical print dimensions.

### 8.1 Typography

When working with text:

```text
Preserve editable text whenever practical.
Use appropriate font families and weights.
Establish consistent font sizes.
Check text alignment and positioning.
Avoid unintended text overflow.
Check whether required fonts are available.
```

Do not convert all text to paths automatically.

Text-to-path conversion reduces editability and should only be performed when requested or required for a specific output.

When converting text to paths:

```text
Preserve the original editable text when practical.
Avoid unnecessary duplicate visible text.
Verify the converted result.
```

### 8.2 Paths and Nodes

When editing paths:

```text
Preserve existing path geometry where possible.
Avoid unnecessary node creation.
Use the minimum number of nodes necessary.
Preserve smooth curves.
Avoid unintended self-intersections.
Check closed and open path states.
```

Do not replace a complex path with a simplified approximation unless requested.

Do not assume that an object is a path merely because it looks like one.

### 8.3 Colors, Fills, and Strokes

When editing appearance:

```text
Preserve existing color relationships.
Use consistent color values.
Check fill and stroke separately.
Preserve stroke widths.
Check opacity and transparency.
Verify gradients and patterns.
```

Do not flatten vector objects into raster images merely to apply a visual effect unless necessary and authorized.

### 8.4 Clipping and Masking

Treat clipping paths and masks as document dependencies.

Before modifying them:

```text
Identify the target object.
Identify the clipping path or mask.
Check their references.
Understand whether the operation changes visibility or object geometry.
Preserve the original objects where practical.
```

Do not delete clipping paths or masks simply because their contents are not directly visible.

## 9. Error Handling and Retry Protection

This section is mandatory.

Its purpose is to prevent infinite retry, repair, object-recreation, and inspection loops.

Document integrity is more important than completing an operation.

### 9.1 Operation Tracking

Maintain a compact execution log for complex tasks.

Track:

```text
Operation identifier.
Operation description.
Target document.
Target layer.
Target object or object ID.
Parameters.
Result.
Verification status.
Number of attempts.
```

An operation identifier represents one logical modification, not an individual MCP tool call.

Do not treat a different tool call as a new operation if it is merely repeating the same intended modification.

### 9.2 Strict Retry Limits

Apply one logical operation budget:

1. Make one initial execution attempt.
2. If that attempt is known to have failed without producing the requested change, permit at most one genuinely different, safe alternative strategy.
3. Permit no more than two document-modifying execution attempts in total.
4. Stop and report the failure if the operation remains unsuccessful.

Additional rules:

- Never repeat an identical failed operation with identical parameters.
- Never repeat a successful operation.
- Never recursively invoke repair operations.
- Never recreate an entire design because one element failed.
- Never retry merely because an earlier tool call is no longer visible in conversation history.

A call rejected before document execution because its invocation did not match the exposed schema may be corrected once using newly verified schema information. This is an invocation correction, not permission to repeat a document-modifying call whose execution status is uncertain.

After a timeout, connection interruption, or other unknown outcome:

1. Do not immediately repeat the modification.
2. Inspect the document state once when a safe inspection method is available.
3. If the requested change is already present, treat it as applied and verify it.
4. If the document state cannot be established, stop that operation and report the uncertainty.
5. Permit another modification attempt only when the previous attempt is confirmed not to have produced the requested change and the operation budget allows it.

Do not continue dependent operations when doing so could damage the document.

### 9.3 No Infinite Repair Loops

Never enter a repeated sequence of:

```text
Inspect object.
Attempt repair.
Inspect object again.
Attempt the same repair.
Repeat indefinitely.
```

This sequence is prohibited.

If a repair attempt fails, do not automatically initiate another repair.

If the same problem persists after the allowed attempts, stop.

Do not generate additional MCP calls simply to demonstrate that the problem still exists.

### 9.4 Unchanged-State Protection

Before retrying a failed operation, determine whether the document state has changed.

If the target document and object remain in the same verified state and the previous operation failed:

```text
Do not repeat the same operation.
Do not repeat the same inspection sequence.
Do not repeat the same repair.
Stop and report the problem unless a genuinely different, safe strategy exists within the retry limit.
```

A repeated error is not a reason to repeat an operation.

### 9.5 Object Repair Prohibition

Never initiate automatic object repair merely because:

```text
An object cannot be found.
An object has an unexpected ID.
A tool returns an unexpected result.
An object operation times out.
A tool reports a version mismatch.
Conversation history has been compacted.
An earlier operation is no longer visible in the conversation.
```

Inspect the document state once if necessary.

If the object's identity cannot be established reliably, stop.

### 9.6 Application Protection

```text
Never restart Inkscape automatically.
Never close a document containing potentially unsaved user changes.
Never delete existing objects or layers without explicit authorization.
Never overwrite an existing project without authorization.
Never automatically reinstall Inkscape, Flatpak, or the MCP server.
Never replace an entire SVG document to fix a localized problem.
```

### 9.7 MCP Server Diagnostics

When an MCP operation fails because of an environment, executable, permission or bridge problem:

1. Inspect `inkscape_system` capabilities.
2. Use `inkscape_system(operation="diagnostics")` when available.
3. Identify the effective Inkscape executable configuration.
4. Check whether the server can access the intended files.
5. Check whether the live bridge is available when live operations are required.
6. Distinguish server connectivity problems from Inkscape execution problems.
7. Use an alternative execution mode only when it satisfies the user's requirements.

Do not repeatedly retry a failed operation without identifying the cause.

Do not assume that a failed live bridge means that headless file operations are unavailable.

Do not assume that successful headless execution means that the live bridge is operational.

Never silently switch from live editing to external file editing when doing so would violate the user's expectations.

## 10. MCP and Version Compatibility

When MCP operations fail:

```text
Record the MCP tool name.
Record the arguments used, excluding sensitive information.
Record the complete error.
Check whether the server is responding, if necessary.
Inspect the current Inkscape state when relevant.
Determine whether the failure is related to tool availability, arguments, application state, or compatibility.
```

Version mismatch warnings are diagnostic information.

Do not automatically conclude that a warning is harmless or that it caused a particular failure.

Do not upgrade, downgrade, reinstall, or modify MCP configuration without user authorization.

Do not repeatedly test the same unavailable MCP tool.

If the MCP server is unavailable, report that condition rather than attempting unrelated document operations.

### 10.1 MCP Server and Application Version Independence

The following are separate components:

```text
Inkscape application version.
Inkscape MCP server version.
MCP client version.
MCP protocol compatibility.
Python or server runtime dependencies.
```

A working Inkscape installation does not guarantee a working MCP connection.

Likewise, a functioning MCP server does not guarantee that every operation is compatible with the installed Inkscape version.

Do not assume that a particular operation is supported merely because it is supported by another version.

## 11. Conversation Compaction and Context Preservation

This section is particularly important when using Goose and other AI clients with automatic conversation compaction.

Conversation compaction must never cause an operation to be repeated unnecessarily.

The actual Inkscape document state is more authoritative than conversation history.

### 11.1 Execution-State Summary

For complex projects, maintain a compact execution-state summary.

Include only:

```text
Project objective.
Target SVG document.
Page dimensions and units.
Relevant layer hierarchy.
Relevant object IDs.
Completed operations.
Pending operations.
Failed operations.
Retry counts.
Last verified document state.
Output file paths.
```

Keep the summary concise.

Do not continuously rewrite or expand it without a meaningful change in project state.

Do not duplicate the complete conversation history in the summary.

### 11.2 Persistent Execution-State File

When filesystem access is available and the task is sufficiently complex, use a persistent execution-state file.

Suggested location:

`Projects/Inkscape/<project-name>/.execution-state.md`

Resolve this path using `AI_WORKSPACE`.

The file should contain:

```markdown
# Execution State

## Project
Objective: ...

Target document: ...

## Document Baseline
Page dimensions: ...
Units: ...
ViewBox: ...
Relevant layers: ...

## Operations

| ID | Operation | Status | Attempts |
|----|-----------|--------|----------|
| 01 | Inspect document | Completed | 1 |
| 02 | Create background | Completed | 1 |
| 03 | Add typography | Pending | 0 |

## Last Verified State
...

## Next Operation
...

## Known Problems
...

## Output Files
...
```

Use the following operation statuses:

```text
Pending.
In progress.
Completed.
Failed.
Blocked.
```

Update the file only after a meaningful state transition.

IMPORTANT:

The execution-state file is a coordination aid, not proof of document state.

It must never override actual verified Inkscape document state.

Do not create this file for trivial tasks.

Do not rewrite the complete file after every MCP call.

If the execution-state file cannot be updated, continue only when the execution state remains unambiguous and sufficiently preserved elsewhere.

### 11.3 Resuming After Compaction

Before continuing after compaction:

```text
Read the preserved execution-state summary or persistent state file.
Identify the last verified operation.
Identify the next pending operation.
Check whether the next operation is already marked completed.
Inspect Inkscape only if the actual state needs confirmation.
Resume from the first genuinely uncompleted operation.
```

Never assume that an operation is incomplete merely because its original tool call is no longer visible in conversation history.

Never restart a completed workflow after compaction.

Never recreate objects to compensate for missing conversation history.

### 11.4 Compaction Loop Protection

If conversation compaction occurs repeatedly:

```text
Do not regenerate the entire project plan.
Do not repeat completed operations.
Do not perform repeated full-document inspections.
Do not initiate object repairs.
Do not generate increasingly detailed execution summaries.
Do not repeatedly rewrite the execution-state file.
```

Preserve the existing compact state and continue only if the next operation is clearly identifiable.

If the execution state cannot be reconstructed safely, stop and request user guidance.

Do not attempt to solve repeated conversation-compaction problems by repeatedly modifying the Inkscape document.

### 11.5 Logical Operation Continuity

A logical operation remains the same operation across:

```text
Different conversation turns.
Different MCP calls.
Conversation compaction.
Different tool aliases.
Different AI agent reasoning cycles.
```

Changing the MCP tool name does not create a new logical operation.

Changing the conversation context does not reset retry counters.

A new AI agent session must respect the existing execution-state file when available.

Never reset retry counters merely because the AI client started a new session.

## 12. Verification

Verification must be based on actual tool results.

After editing:

```text
Inspect page dimensions.
Inspect the viewBox.
Inspect relevant layer names and hierarchy.
Inspect object IDs and types.
Check visibility and relevant properties.
Verify important text and graphic elements when possible.
Check clipping paths, masks, and references when relevant.
Check that the document was saved.
Verify exported files when the necessary tools are available.
```

Distinguish between:

```text
Operation attempted.
Operation reported successful.
Result independently verified.
```

Never claim successful completion based solely on an intended operation.

### 12.1 SVG Integrity

When possible, verify:

```text
The SVG document remains valid.
The SVG root element is intact.
Required namespaces are preserved.
Object IDs remain unique.
Important references remain valid.
Existing layers remain intact.
Text elements remain editable when intended.
Clipping paths and masks remain functional.
```

Do not perform unnecessary full-document XML rewrites just to verify integrity.

If visual inspection is unavailable, explicitly state that limitation.

Avoid repeatedly verifying the same unchanged property.

## 13. Saving and Exporting

Before saving a native document or selecting an export format, read:

`Config/Applications/Inkscape/file-formats.md`

Resolve this path relative to `AI_WORKSPACE` and apply its format-selection, destination, preservation, dependency, and verification rules.

Read the document once per task and reuse its rules for subsequent save and export operations in that task.

Prefer native SVG format for editable Inkscape projects.

Export PNG or other supported formats when requested.

Before saving:

```text
Confirm the destination.
Check whether an existing file would be overwritten.
Preserve the editable source.
Use the appropriate save or export operation.
```

After saving or exporting, verify the result using available tools.

Never claim that a file exists unless its existence has been confirmed.

Never overwrite an existing project without authorization.

### 13.1 Native Document Format

Use:

```text
.svg
```

Prefer saving through Inkscape's native document operations when available.

Preserve Inkscape-specific metadata when practical.

Do not convert an Inkscape SVG into plain SVG unless explicitly requested or required by the intended delivery workflow. Preserve the editable Inkscape SVG source and disclose any loss of Inkscape-specific information or editability.

### 13.2 Export Considerations

When exporting:

```text
Confirm the requested format.
Confirm the intended export area.
Confirm the required pixel dimensions.
Confirm the intended resolution when applicable.
Confirm the destination.
Check for existing files.
```

Distinguish between:

```text
Page export.
Drawing export.
Selection export.
Custom area export.
```

Do not assume that exporting the drawing produces the same result as exporting the page.

Do not assume that the SVG page dimensions directly correspond to exported pixel dimensions.

Use paths appropriate to the operating system.

For workspace files, resolve destinations using the `AI_WORKSPACE` environment variable and the workspace-relative directory conventions established in Section 1.1.

For Inkscape installation files and other operating-system-specific resources, use the appropriate OS-specific paths.

Do not assume that Windows and Linux filesystem paths are interchangeable.

## 14. Interaction with Other Design Applications

Inkscape is part of a larger AI Workspace design environment and may work alongside Blender, GIMP, and Scribus.

When a task spans multiple applications:

- Use each application for its appropriate role.
- Load the corresponding application-design skill when available.
- Inspect the available application and MCP capabilities before performing operations.
- Preserve each application's native, editable source document.
- Use deliberate import and export operations rather than replacing source documents with derivatives.
- Follow the relevant application's format, destination, and verification rules.
- Report which application produced each deliverable.

### 14.1 Inkscape and Blender

Use Inkscape for:

- Vector illustrations.
- Logos and graphic elements.
- SVG artwork.
- Diagrams.
- Vector typography.
- Paths and shapes intended for supported Blender import workflows.

Use Blender for:

- 3D geometry.
- Materials and shaders.
- Lighting.
- Cameras.
- Animation.
- Rendering.

SVG assets can be imported into Blender when the installed Blender version and available import workflow support the required content.

Before using Inkscape artwork in Blender:

1. Preserve the editable Inkscape SVG source.
2. Inspect the SVG structure and feature compatibility.
3. Identify text, gradients, clipping paths, masks, linked images, and other features that may require conversion or special handling.
4. Convert objects or text to paths only when necessary, preserving their editable originals.
5. Confirm scale, dimensions, orientation, and intended placement.
6. Verify the imported result in Blender.

A typical workflow is:

```text
Projects/Inkscape/
    artwork.svg
        |
        | Deliberate SVG export or preparation
        v
Exports/Inkscape/
    artwork-for-blender.svg
        |
        | Supported Blender import workflow
        v
Projects/Blender/
    scene.blend
```

Do not assume that every Inkscape SVG feature is supported by Blender's SVG import workflow.

### 14.2 Inkscape and GIMP

Use Inkscape for:

- Editable vector artwork.
- Logos.
- Icons.
- Diagrams.
- Vector typography.
- Resolution-independent shapes and illustrations.

Use GIMP for:

- Raster image editing.
- Photographic retouching.
- Pixel-level compositing.
- Texture preparation.
- Raster post-processing.

When transferring Inkscape artwork to GIMP:

1. Preserve the editable Inkscape SVG source.
2. Select the required export area deliberately.
3. Confirm pixel dimensions, resolution, and transparency requirements.
4. Export an appropriate raster derivative, commonly PNG.
5. Store the derivative in `Exports/Inkscape/` unless the user specifies another destination or the shared workflow establishes another handoff location.
6. Preserve the editable GIMP project as XCF when editing continues in GIMP.
7. Verify the exported image before using it.

A typical workflow is:

```text
Projects/Inkscape/
    illustration.svg
        |
        | PNG export at required dimensions
        v
Exports/Inkscape/
    illustration.png
        |
        | Raster editing and compositing
        v
Projects/GIMP/
    illustration-composite.xcf
        |
        | Final raster delivery
        v
Exports/GIMP/
```

Do not treat the exported PNG as a replacement for either the editable SVG source or the editable XCF project.

When raster artwork must be used in Inkscape, preserve the original image and decide deliberately whether it should be linked or embedded. Do not assume that placing a raster image in an SVG converts it into editable vector artwork.

### 14.3 Inkscape and Scribus

Use Inkscape for:

- Vector illustrations.
- Logos.
- Diagrams.
- Icons.
- Decorative graphics.
- Vector artwork intended for page layouts.

Use Scribus for:

- Multi-page documents.
- Page layout.
- Publication typography.
- Brochures and catalogs.
- Technical publications.
- Print production.
- PDF delivery.

When supplying Inkscape artwork to Scribus:

1. Preserve the editable Inkscape SVG source.
2. Select SVG, PDF, PNG, or another supported format according to the layout and delivery requirements.
3. Inspect fonts, linked images, transparency, clipping paths, masks, and other dependencies.
4. Preserve editable text when practical.
5. Convert text to paths only when requested or necessary for visual portability, preserving the original editable text in the source.
6. Confirm dimensions, export area, resolution, and color requirements as relevant.
7. Verify the exported asset before placing it in Scribus.
8. Inspect the placed asset in the Scribus layout when suitable tools are available.

A typical workflow is:

```text
Projects/Inkscape/
    diagram.svg
        |
        | Supported publication-asset export
        v
Exports/Inkscape/
    diagram-publication.svg
        |
        | Placement in page layout
        v
Projects/Scribus/
    publication.sla
        |
        | Final publication export
        v
Exports/Scribus/
```

Do not assume that every Inkscape feature will render identically after import into Scribus or publication export.

### 14.4 Shared Asset and Destination Management

Use `Assets/` for genuinely reusable resources shared between projects and applications:

- `Assets/Images/` for reusable raster images.
- `Assets/Fonts/` for shared font resources.
- `Assets/Reference/` for references and inspiration.
- `Assets/Textures/` for reusable texture resources.

Unless the user specifies another destination or the established workflow requires another arrangement:

- Keep editable Inkscape documents in `Projects/Inkscape/`.
- Keep Inkscape-generated exchange assets and deliverables in `Exports/Inkscape/`.
- Keep each other application's native projects in its corresponding `Projects/` directory.
- Keep each other application's final exports in its corresponding `Exports/` directory.

Avoid unnecessary duplicate copies of shared assets.

Preserve original source files and respect licensing and usage rights.

Resolve all workspace-relative paths using `AI_WORKSPACE`.

### 14.5 Cross-Application Verification

For cross-application work, distinguish between:

- Successful export from the source application.
- Successful import into the target application.
- Successful visual rendering in the target application.
- Successful final delivery.

One of these results does not prove the others.

Verify each handoff using the available tools. Report format conversions, lost editability, unsupported features, external dependencies, and other relevant limitations.

## 15. Communication

Report information relevant to the completed task.

For substantial design projects, include:

- What was created or modified.
- Important operations performed.
- Output file locations.
- Verification results.
- Errors or limitations.

Include page dimensions, layers and object structure when relevant to the requested work.

