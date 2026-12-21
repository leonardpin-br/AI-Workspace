# Inkscape Compatibility

## 1. Purpose

This document records agent-independent compatibility considerations for Inkscape automation in the AI Workspace. It does not define design procedures or replace the safeguards in the Inkscape skill.

## 2. Supported Server Profile

The current workspace uses [aravindev/inkscape_mcp](https://github.com/aravindev/inkscape_mcp). The retired `jjjsood/inkscape-mcp-server` profile must not be used as a fallback.

The current server exposes operation-based tools, including `inkscape_file`, `inkscape_vector`, `inkscape_analysis`, `inkscape_system`, `inkscape_extension`, `inkscape_gradient`, `inkscape_metadata`, and `inkscape_live`. These are tool names, not independent operation names. The current client's exposed tools and schemas remain authoritative.

## 3. Live and Headless Modes

Live GUI operations and headless file operations are separate capabilities. Availability of one does not establish the other.

- Live operations act on a document accessible through the server's live bridge.
- Headless operations process files without requiring an interactive GUI.
- A file modification does not automatically update an already-open GUI document.
- A live modification does not automatically save the document to disk.
- An independently launched Inkscape window is not necessarily accessible through the MCP server.

On Windows and macOS, the documented live bridge launches and manages its own Inkscape instance. On Linux, verify actual bridge behavior rather than assuming that a manually launched or Flatpak instance is connected.

## 4. Platform and Version Verification

Before relying on server functionality:

1. Check the installed Inkscape and MCP server versions.
2. Inspect Python runtime requirements and the effective Inkscape executable configuration.
3. Verify required MCP operations and their current schemas.
4. Verify application and server access to relevant files and directories.
5. When live operations are required, check bridge availability and identify the intended document.

Use `inkscape_system` status or diagnostics operations when available and supported by the actual schema. Do not assume that current server documentation describes an older installed server, or that a host executable is accessible inside another execution environment.

## 5. Flatpak Compatibility

A tested native Ubuntu environment does not establish universal Flatpak compatibility. Verify executable discovery, filesystem permissions, workspace access, and live D-Bus communication independently. A working headless CLI configuration does not prove a working live bridge.

Do not automatically modify Flatpak permissions, reinstall Inkscape, or change the server environment when compatibility cannot be established.

## 6. Failure Diagnosis

Retain the actual tool and operation names, non-sensitive arguments, and complete error. Distinguish tool availability, schema rejection, executable discovery, permissions, application state, server connectivity, bridge failures, timeouts, and partial or unknown results.

Inspect current document state when safe before considering an alternative. Do not silently switch from live editing to external file editing. Follow `Shared-Skills/inkscape-design/SKILL.md` and `Config/Common/automation.md` for retry and document-protection limits. Do not automatically upgrade, reinstall, or change integration configuration.
