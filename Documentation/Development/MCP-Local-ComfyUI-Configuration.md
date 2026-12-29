# Local ComfyUI MCP Configuration Implementation

## Executive Summary

**Answer to your question: YES, you should add a second MCP entry for local ComfyUI.**

The official Comfy MCP documentation confirms: **"You can connect both at once."** This means Goose Desktop can have:
1. One MCP entry for Comfy Cloud (streamable_http, OAuth/API key)
2. One MCP entry for local ComfyUI (stdio, no API key needed)

## Current State

### ComfyUI Status
- ✅ **Running**: ComfyUI is currently running locally on port 8188
- ✅ **comfy-mcp installed**: `/home/john/.pyenv/shims/comfy-mcp`
- ✅ **Config file location**: `/home/john/.config/goose/config.yaml`

### Current Configuration
```yaml
comfy-mcp:
  enabled: true
  type: streamable_http
  name: comfy-mcp
  description: Connect Goose to Comfy Cloud workspace through Comfy MCP
  uri: https://cloud.comfy.org/mcp
  env_keys:
  - COMFY_API_KEY
  headers:
    X-API-Key: ${COMFY_API_KEY}
```

## Recommended Implementation

### Option A: Single MCP Entry with Environment Variable (Recommended)

**Approach**: Keep one MCP entry but add a mode selection environment variable to switch between Cloud and Local.

**Pros**:
- Minimal config changes
- Clean, simple setup
- Single MCP configuration to maintain

**Cons**:
- Requires environment variable management
- Less explicit about what's connected

**Implementation**:

1. **Update config.yaml** - Keep existing entry, rename for clarity:
```yaml
comfy-mcp:
  enabled: true
  type: streamable_http
  name: comfy-mcp
  description: Connect Goose to Comfy Cloud workspace through Comfy MCP
  uri: https://cloud.comfy.org/mcp
  env_keys:
  - COMFY_API_KEY
  - COMFY_MODE  # NEW: 'cloud' or 'local'
  headers:
    X-API-Key: ${COMFY_API_KEY}
```

2. **Update start_goose.sh**:
```bash
#!/usr/bin/env bash

set -euo pipefail

# ... existing code ...

# Determine Comfy mode (default: cloud)
COMFY_MODE="${COMFY_MODE:-cloud}"

if [[ "$COMFY_MODE" == "local" ]]; then
    # For local mode, we still need the API key entry (for consistency)
    # but it won't be used. Consider using a placeholder or disabling retrieval.
    COMFY_API_KEY="$(secret-tool lookup service comfyui application goose key api 2>/dev/null)"
    # Optionally export a dummy value if not needed for local
    if [[ -z "$COMFY_API_KEY" ]]; then
        export COMFY_API_KEY="local_mode_active"
    else
        export COMFY_API_KEY="$COMFY_API_KEY"
    fi
fi

export COMFY_MODE
export COMFY_API_KEY

exec /usr/lib/Goose/Goose "$@"
```

**Note**: Goose Desktop likely supports multiple MCP servers with the same name but different configurations. You may need to check Goose's documentation for the exact syntax.

---

### Option B: Two Separate MCP Entries (More Explicit)

**Approach**: Add a second MCP entry specifically for local ComfyUI.

**Pros**:
- Explicit separation of Cloud vs Local
- No environment variable needed for mode switching
- Clearer configuration

**Cons**:
- More config to maintain
- Two entries for "comfy-mcp"

**Implementation**:

1. **Update config.yaml** - Add second entry:
```yaml
extensions:
  comfy-mcp-cloud:
    enabled: true
    type: streamable_http
    name: comfy-mcp
    description: Connect Goose to Comfy Cloud workspace through Comfy MCP
    uri: https://cloud.comfy.org/mcp
    env_keys:
    - COMFY_API_KEY
    headers:
      X-API-Key: ${COMFY_API_KEY}
    timeout: 300

  comfy-mcp-local:
    enabled: true
    type: stdio
    name: comfy-mcp-local
    description: Connect Goose to local ComfyUI instance through comfy-mcp
    cmd: comfy-mcp
    env_keys: []
    envs: {}
    timeout: 300
```

2. **Update start_goose.sh** - No changes needed for MCP, but you might want to:
   - Log which mode is active
   - Optionally disable one MCP entry based on mode

**Alternative**: Just use different names and enable both:
```yaml
comfy-mcp-cloud:
  enabled: true
  type: streamable_http
  name: comfy-mcp
  description: Comfy Cloud connection
  uri: https://cloud.comfy.org/mcp
  env_keys:
  - COMFY_API_KEY
  headers:
    X-API-Key: ${COMFY_API_KEY}

comfy-mcp-local:
  enabled: true
  type: stdio
  name: comfy-mcp-local
  description: Local ComfyUI connection
  cmd: comfy-mcp
  env_keys: []
```

---

### Option C: Single Entry with Stdio Transport (Simplest)

**Approach**: Replace the cloud entry with a local-only entry, then add a separate cloud entry only when needed.

**Pros**:
- Simplest configuration
- No environment variable juggling

**Cons**:
- Must manually switch between cloud and local
- Not ideal if you want both available simultaneously

---

## My Recommendation

**Use Option B with two separate entries (comfy-mcp-cloud and comfy-mcp-local)**

**Reasoning**:
1. **Clarity**: Explicit separation makes it obvious what's configured
2. **Flexibility**: Both can be active simultaneously for different use cases
3. **Scalability**: Easy to add more entries later (e.g., another local instance)
4. **Documentation**: Matches the official Comfy documentation's distinction between "Comfy Cloud MCP" and "Local Comfy MCP"

**Updated config.yaml snippet**:
```yaml
extensions:
  # Cloud connection (OAuth or API key)
  comfy-mcp-cloud:
    enabled: true
    type: streamable_http
    name: comfy-mcp
    description: Connect Goose to Comfy Cloud workspace through Comfy MCP
    uri: https://cloud.comfy.org/mcp
    env_keys:
    - COMFY_API_KEY
    headers:
      X-API-Key: ${COMFY_API_KEY}
    timeout: 300

  # Local connection (stdio, no API key)
  comfy-mcp-local:
    enabled: true
    type: stdio
    name: comfy-mcp-local
    description: Connect Goose to local ComfyUI instance through comfy-mcp
    cmd: comfy-mcp
    env_keys: []
    timeout: 300
```

## Environment Variable Strategy

**No need for a new API key in GNOME Keyring** for local mode.

- Local ComfyUI doesn't require an API key
- The comfy-mcp server talks directly to your local ComfyUI instance
- You can keep the existing API key entry for consistency, or remove it entirely from the local entry

**Optional environment variable for mode selection** (if you prefer):
```bash
export COMFY_CLOUD_MODE="cloud|local"  # Default: cloud
```

This could be useful for:
- Documentation (knowing which mode is active)
- Logging/telemetry
- Future automation scripts

## Next Steps

1. **Review the options above** and decide which approach you prefer
2. **I can implement your choice** by:
   - Updating `/home/john/.config/goose/config.yaml`
   - Optionally updating `Scripts/Goose/start_goose.sh`
3. **Test the configuration** by:
   - Starting Goose Desktop
   - Checking which MCP servers are available
   - Running a test workflow on local ComfyUI
   - (Optionally) testing Cloud connection separately

## Documentation Update

I'll also update the relevant documentation files to reflect this dual-MCP setup:
- `Documentation/Development/goose-local-comfyui-mcp.md` - Add configuration section
- `Config/Common/context-summary.md` - Update MCP tools reference
- `Home.md` - Add to "What NOT to Load" or relevant section

Would you like me to proceed with **Option B** (two separate MCP entries) or prefer a different approach?
