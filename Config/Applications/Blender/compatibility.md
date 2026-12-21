# Blender Compatibility

## 1. Purpose

This document records agent-independent compatibility and security considerations for Blender automation in the AI Workspace. It does not define modeling procedures or replace the safeguards in the Blender skill.

## 2. Application and Automation Versions

Verify behavior against the installed Blender version and the actual automation implementation. Do not assume identical modifiers, Geometry Nodes features, render engines, exporters, Python packages, hardware acceleration, or MCP operations across installations.

Blender's embedded Python environment is separate from ordinary system Python unless Blender is explicitly available as a Python module. Inspect `bpy.app.version_string` and the available API before relying on version-specific functionality.

## 3. MCP Discovery and Naming

MCP clients and Blender MCP implementations can expose different operations, names, namespaces, and argument schemas. Inspect the current session rather than relying on remembered tools or previous sessions.

Do not invent operations, arguments, connection parameters, return values, or capabilities. If no safe supported operation exists, report the limitation and stop that part of the task.

## 4. Safe Mode and Security

An MCP implementation may provide a safe mode. MCP for Blender deployments may use `BLENDER_MCP_SAFE_MODE=1`, but this variable and its restrictions are not universal.

When supported, inspect the effective restrictions. Safe mode does not provide complete security. If an operation is blocked, read the reason, prefer a supported less-privileged alternative, and request authorization when genuinely required. Never bypass safety restrictions.

Prefer local-only communication, do not expose unauthenticated control endpoints to untrusted networks, and do not execute untrusted Python scripts or install arbitrary extensions.

## 5. Execution and Filesystem Differences

Do not assume equivalent environment variables, filesystem visibility, permissions, GUI availability, or scripting support across the agent, Blender, MCP server, subprocesses, and Flatpak. Background success does not establish live-application connectivity, and a live connection does not establish background-execution capability.

## 6. Failure Diagnosis

Retain the actual operation name, non-sensitive arguments, and complete error. Distinguish unavailable tools, schema rejection, Python/API errors, application state, filesystem failures, connection failures, timeouts, and partial or unknown results.

Inspect current scene state when safe before considering an alternative. An error or timeout does not prove that the scene was unchanged. Follow `Shared-Skills/blender-design/SKILL.md` and `Config/Common/automation.md` for retry and document-protection limits. Do not automatically upgrade, reinstall, or change integration configuration.
