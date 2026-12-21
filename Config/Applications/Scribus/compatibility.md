# Scribus Compatibility

## 1. Purpose

This document records agent-independent compatibility considerations for Scribus automation in the AI Workspace. It does not define publication procedures or replace the safeguards in the Scribus skill.

## 2. Application and Automation Versions

Verify behavior against the installed Scribus version and actual automation implementation. Do not assume identical MCP operations, Scripter functions, PDF export parameters, command-line options, or document features across versions.

MCP protocol compatibility, the AI client, the MCP server, Scribus, and the Python runtime are separate components. A working Scribus installation does not guarantee a working MCP connection.

## 3. Scripter Environments

Scribus's embedded Python scripting environment is not automatically available to an external Python interpreter. Distinguish scripts executed inside Scribus, external Python processes, agent-installed libraries, and MCP servers communicating with Scribus.

Legacy Scripter and Scripter2 APIs must not be assumed to have identical interfaces. Identify the installed version, inspect relevant documentation and available functions, and validate scripts against that environment before reuse.

## 4. Tool and Client Discovery

Different MCP clients and Scribus automation implementations can expose different operations, names, namespaces, and argument schemas. Inspect the current session rather than relying on remembered tools or previous sessions.

Do not invent operations, arguments, connection parameters, return values, or capabilities. If MCP is unavailable, evaluate supported Scripter automation rather than claiming that Scribus cannot be automated. If no safe supported operation exists, report the limitation and stop that part of the task.

## 5. Platform and Resource Differences

Do not assume equivalent environment variables, filesystem visibility, permissions, fonts, linked resources, GUI availability, or scripting support across the agent, Scribus, MCP server, and subprocesses. Native packages, Flatpak, and AppImage installations require installation-specific verification.

Do not assume that valid SLA XML is necessarily a valid Scribus document or that a successful PDF export preserves every editable feature. Inspect the actual document and delivery output using suitable tools.

## 6. Failure Diagnosis

Retain the actual operation name, non-sensitive arguments, and complete error. Distinguish unavailable tools, schema rejection, Scripter/API errors, application state, missing resources, filesystem failures, connection failures, timeouts, and partial or unknown results.

Inspect current document state when safe before considering an alternative. An error or timeout does not prove that the document was unchanged. Follow `Shared-Skills/scribus-design/SKILL.md` and `Config/Common/automation.md` for retry and document-protection limits. Do not automatically upgrade, reinstall, or change integration configuration.
