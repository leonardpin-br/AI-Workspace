# GIMP Compatibility

## 1. Purpose

This document records agent-independent compatibility considerations for GIMP automation in the AI Workspace. It does not define design procedures or replace the safeguards in the GIMP skill.

## 2. Client and Tool Naming

MCP clients can expose equivalent GIMP operations under different names or namespaces. For example, a name observed with a `gimp__` prefix in one client is not a universal tool name.

At the start of each GIMP task:

1. Inspect the operations and argument schemas exposed by the current client.
2. Identify operations by their functionality rather than by remembered names.
3. Use the smallest supported operation sequence needed for the task.
4. Do not invent a missing operation, argument, or capability.
5. If no safe supported operation exists, report the limitation and stop that part of the task.

Tool availability observed in an earlier session does not establish current availability.

## 3. Versions and Platform Differences

- Verify behavior against the running GIMP and MCP server versions rather than assuming parity across installations.
- Treat plugin or server version-mismatch warnings as diagnostic information and communicate them to the user.
- Do not assume that a warning caused a failure, or that it is harmless, without evidence.
- Do not upgrade, downgrade, reinstall, or change integration configuration without authorization.
- Do not assume equivalent filesystem access, environment variables, GUI availability, or scripting support across Windows, Linux Flatpak, MCP, and subprocess contexts.
- Check whether an operation requires a running GUI before relying on it in background execution.

## 4. Failure Diagnosis

When an operation fails, retain the actual operation name, non-sensitive arguments, and complete error. Distinguish tool unavailability, schema rejection, application errors, filesystem failures, connection failures, timeouts, and uncertain or partial results.

Inspect current document state when safe before considering an alternative. An error or timeout does not prove that the document was unchanged. Follow the retry and document-protection limits in `Shared-Skills/gimp-design/SKILL.md` and `Config/Common/automation.md`.
