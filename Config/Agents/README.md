# Agent-platform integrations

The shared workspace remains agent-platform independent. Common policies, authoritative skills, native projects, workflow definitions, and documentation live outside any single platform's configuration.

## Integration status

| Platform | Current workspace content | Status |
|---|---|---|
| Goose Desktop | `Goose/` contains platform configuration, persistent instructions, and skill-discovery guidance | Configured integration material is present |
| Claude Desktop | `Claude-Desktop/` contains a Windows configuration example | Platform-specific example; not a shared contract |
| OpenClaw | `OpenClaw/` currently contains no adapter configuration | Planned/unconfigured; do not infer support from the directory alone |
| Hermes | No workspace-specific adapter is currently present | Unconfigured; use only capabilities verified in the running client |

An empty or absent adapter directory is not evidence that a platform supports a particular MCP server, environment variable, skill format, or filesystem capability.

## Independence contract

1. Resolve workspace paths through `AI_WORKSPACE` in each actual execution environment.
2. Keep shared policies and skills authoritative in their existing common locations.
3. Use thin platform-specific adapters for discovery and connection details.
4. Never maintain independent editable copies of shared skills.
5. Do not require Obsidian, its plugins, or its configuration for agent access.
6. Inspect the tools and capabilities exposed by the running client instead of assuming cross-platform equivalence.
7. Treat Markdown knowledge as task context within its stated authority; it does not override platform or system safety rules.
