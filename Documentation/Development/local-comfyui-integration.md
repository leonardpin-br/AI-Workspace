# Local ComfyUI Server Integration Plan

**Document Type:** Plan
**Status:** Draft
**Created:** 2026-12-28
**Author:** Workspace Developer

---

## 1. Overview

### Current State

The shared `comfy-cloud-client` only supports Comfy Cloud (remote server):

```python
# Scripts/Common/comfy-cloud-client/comfy_cloud_client.py
class ComfyCloudClient:
    def __init__(self, api_key, cloud_url="..."):
        self.api_key = api_key
        self.base_url = cloud_url  # Comfy Cloud URL
    # ... Comfy Cloud operations
```

### Target State

The shared client will support both Comfy Cloud and local ComfyUI server:

```python
class ComfyCloudClient:
    def __init__(self, config):
        self.config = config
        # Auto-detect or configure:
        # - Comfy Cloud (cloud_url, api_key)
        # - Local server (host, port)
    # ... Operations work for both
```

### Benefits

1. **Cost Reduction:** Run tests locally instead of paying for cloud credits
2. **Speed:** Local server = faster iteration (no network latency)
3. **Privacy:** Keep data local when desired
4. **Flexibility:** Switch between cloud and local as needed
5. **Testing:** Easier to test workflows without cloud dependencies

### Risks

1. **Complexity:** More code to maintain
2. **Configuration:** Users need to configure both options
3. **Security:** Local server access requires careful permissions
4. **Resource Usage:** Local server requires GPU/resources

---

## 2. Architecture Design

### 2.1 Client Configuration

**Environment Variables:**

```bash
# Comfy Cloud
COMFY_CLOUD_API_KEY=your_api_key
COMFY_CLOUD_USE_CLOUD=true    # or false for local

# Local Server
COMFY_LOCAL_HOST=localhost
COMFY_LOCAL_PORT=8188
COMFY_LOCAL_USE_LOCAL=false   # or true for local
```

**Configuration File (Optional):**

```yaml
# comfy-cloud-client-config.yaml
mode: cloud    # or "local"

cloud:
  api_key: ${COMFY_CLOUD_API_KEY}
  url: https://comfy.cloud/api

local:
  host: ${COMFY_LOCAL_HOST}
  port: ${COMFY_LOCAL_PORT}
```

### 2.2 Connection Management

```python
class ComfyCloudClient:
    def __init__(self, config):
        self.config = config
        self.cloud_config = config.get("cloud", {})
        self.local_config = config.get("local", {})
        self.mode = config.get("mode", "cloud")
        
    def get_base_url(self):
        """Return appropriate base URL based on mode"""
        if self.mode == "cloud":
            return self.cloud_config.get("url")
        else:
            return f"http://{self.local_config.get('host')}:{self.local_config.get('port')}"
    
    def upload_graph(self, graph):
        """Upload to Comfy Cloud or local server"""
        url = f"{self.get_base_url()}/prompt"
        # ... upload logic
```

### 2.3 Operation Abstraction

All operations should work identically regardless of mode:

```python
# Same code, different backend
result = client.run_workflow(graph, inputs)  # Works for both

# Under the hood:
# Cloud: POST to cloud API
# Local: POST to localhost
```

### 2.4 Error Handling

```python
class ComfyError(Exception):
    pass

class CloudError(ComfyError):
    """Comfy Cloud specific errors"""
    pass

class LocalError(ComfyError):
    """Local server errors"""
    pass

# Usage:
try:
    result = client.run_workflow(graph)
except CloudError as e:
    # Handle cloud error
    log("Cloud error: retry or switch to local")
except LocalError as e:
    # Handle local error
    log("Local error: check server status")
```

---

## 3. Implementation Plan

### Phase 1: Analysis

**Tasks:**
1. Review current `comfy_cloud_client.py` implementation
2. Identify operations that differ between cloud and local
3. Design configuration schema
4. Plan error handling strategy
5. Create implementation plan

**Deliverables:**
- Analysis document
- Configuration schema
- Implementation plan

### Phase 2: Implementation

**Tasks:**
1. Add configuration parsing
2. Implement `get_base_url()` and mode switching
3. Wrap cloud-specific operations
4. Wrap local-specific operations
5. Add error handling
6. Update documentation

**Deliverables:**
- Updated client code
- Configuration examples
- Error handling implementation

### Phase 3: Testing

**Tasks:**
1. Set up local ComfyUI server
2. Test cloud operations (existing tests)
3. Test local operations (new tests)
4. Test mode switching
5. Test error scenarios
6. Update CI/CD

**Deliverables:**
- Test results
- Updated test suite
- Documentation

### Phase 4: Migration

**Tasks:**
1. Update GIMP plugin to use new client
2. Update Inkscape plugin to use new client
3. Update Blender plugin (when created)
4. Update Scribus plugin (when created)
5. Remove old GIMP client code

**Deliverables:**
- All plugins using shared client
- Updated README files
- Migration notes

---

## 4. Detailed Implementation

### 4.1 Configuration Module

```python
# Scripts/Common/comfy-cloud-client/config.py
import os
import yaml
from pathlib import Path

def load_config(config_path=None):
    """Load configuration from environment or file"""
    config = {
        "mode": _get_mode(),
        "cloud": {
            "api_key": os.getenv("COMFY_CLOUD_API_KEY", ""),
            "url": os.getenv("COMFY_CLOUD_URL", "https://comfy.cloud/api"),
        },
        "local": {
            "host": os.getenv("COMFY_LOCAL_HOST", "localhost"),
            "port": int(os.getenv("COMFY_LOCAL_PORT", "8188")),
        },
    }
    
    # Load from file if provided
    if config_path and Path(config_path).exists():
        with open(config_path) as f:
            file_config = yaml.safe_load(f)
            config.update(file_config)
    
    return config

def _get_mode():
    """Determine mode from environment"""
    cloud_use = os.getenv("COMFY_CLOUD_USE_CLOUD", "true").lower() == "true"
    local_use = os.getenv("COMFY_LOCAL_USE_LOCAL", "false").lower() == "true"
    
    if local_use:
        return "local"
    elif cloud_use:
        return "cloud"
    else:
        return "local"  # Default to local for cost savings
```

### 4.2 Client Update

```python
# Scripts/Common/comfy-cloud-client/comfy_cloud_client.py
import requests
from .config import load_config
from .errors import CloudError, LocalError

class ComfyCloudClient:
    def __init__(self, config=None):
        """Initialize with configuration"""
        if config is None:
            config = load_config()
        self.config = config
        self._validate_config()
    
    def _validate_config(self):
        """Validate configuration"""
        if self.config["mode"] == "cloud":
            if not self.config["cloud"]["api_key"]:
                raise ValueError("COMFY_CLOUD_API_KEY required for cloud mode")
        elif self.config["mode"] == "local":
            if not self.config["local"]["host"]:
                raise ValueError("COMFY_LOCAL_HOST required for local mode")
    
    def get_base_url(self):
        """Get appropriate base URL"""
        if self.config["mode"] == "cloud":
            return self.config["cloud"]["url"]
        else:
            return f"http://{self.config['local']['host']}:{self.config['local']['port']}"
    
    def run_workflow(self, graph, inputs=None):
        """Execute workflow on configured server"""
        url = f"{self.get_base_url()}/prompt"
        payload = {
            "prompt": graph,
            "inputs": inputs or {}
        }
        
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if "cloud" in self.config["mode"]:
                raise CloudError(f"Cloud execution failed: {e}")
            else:
                raise LocalError(f"Local execution failed: {e}")
    
    def get_workflow_status(self, job_id):
        """Get status of running workflow"""
        url = f"{self.get_base_url()}/queue"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
```

### 4.3 Environment Setup Script

```bash
#!/bin/bash
# Scripts/Common/comfy-cloud-client/setup.sh

set -e

echo "=== Comfy Cloud Client Configuration ==="

# Check for existing config
if [ -f "comfy-cloud-client-config.yaml" ]; then
    echo "Existing config found. Use --overwrite to replace."
    exit 1
fi

# Create directories
mkdir -p configs

# Interactive setup
echo "=== Cloud Configuration ==="
read -p "Comfy Cloud API Key: " CLOUD_API_KEY
read -p "Use Comfy Cloud (y/n): " USE_CLOUD

if [ "$USE_CLOUD" = "y" ]; then
    echo "COMFY_CLOUD_USE_CLOUD=true" >> .env
    echo "COMFY_CLOUD_API_KEY=$CLOUD_API_KEY" >> .env
else
    echo "COMFY_CLOUD_USE_CLOUD=false" >> .env
fi

echo ""
echo "=== Local Server Configuration ==="
read -p "Local ComfyUI Host (default: localhost): " LOCAL_HOST
read -p "Local ComfyUI Port (default: 8188): " LOCAL_PORT

echo "COMFY_LOCAL_HOST=${LOCAL_HOST:-localhost}" >> .env
echo "COMFY_LOCAL_PORT=${LOCAL_PORT:-8188}" >> .env
echo "COMFY_LOCAL_USE_LOCAL=false" >> .env

echo ""
echo "=== Configuration Complete ==="
echo "Run 'source .env' to load configuration"
```

---

## 5. Testing Strategy

### 5.1 Local Server Setup

**Requirements:**
- GPU with sufficient VRAM (4GB+)
- Python 3.8+
- ComfyUI installed

**Setup Steps:**
1. Clone ComfyUI repository
2. Install dependencies
3. Start server: `python main.py`
4. Access at http://localhost:8188

### 5.2 Test Cases

**Cloud Mode:**
1. Upload workflow to Comfy Cloud
2. Execute workflow
3. Download result
4. Verify result

**Local Mode:**
1. Connect to local server
2. Execute workflow
3. Download result
4. Verify result

**Mode Switching:**
1. Start with cloud mode
2. Switch to local mode
3. Verify operations still work
4. Switch back to cloud mode

### 5.3 Acceptance Criteria

- Cloud operations work as before
- Local operations work correctly
- Mode switching works seamlessly
- Error handling appropriate for each mode
- All existing tests pass

---

## 6. Security Considerations

### 6.1 API Key Security

- **Never commit API keys to version control**
- Use environment variables
- Consider encrypted config files

### 6.2 Local Server Access

- **Restrict local server access** to trusted networks
- **Consider authentication** for local server
- **Limit permissions** for plugin scripts

### 6.3 Data Privacy

- **Local mode:** All data stays on local machine
- **Cloud mode:** Data sent to Comfy Cloud (per their privacy policy)
- **User choice:** Let users decide which mode to use

---

## 7. Performance Considerations

### 7.1 Cloud Mode

**Pros:**
- No local GPU required
- Access to larger models
- No local resource constraints

**Cons:**
- Network latency
- Cost per execution
- Dependency on cloud availability

### 7.2 Local Mode

**Pros:**
- No network latency
- No per-execution costs
- Full control over data

**Cons:**
- Requires local GPU
- Limited to local models
- Resource intensive

### 7.3 Recommendations

- **Default to local mode** for cost savings (unless GPU unavailable)
- **Use cloud mode** for models not available locally
- **Hybrid approach:** Start local, fall back to cloud if needed

---

## 8. Dependencies

### External

- **ComfyUI** (local server)
- **requests** (Python library for HTTP)
- **PyYAML** (configuration parsing)

### Internal

- **Scripts/Common/comfy-cloud-client/** (shared client)
- **Scripts/GIMP/gimp-comfy-cloud/** (GIMP plugin)
- **Scripts/Inkscape/inkscape-comfy-cloud/** (Inkscape plugin)

---

## 9. Timeline Estimate

- **Phase 1 (Analysis):** 1-2 days
- **Phase 2 (Implementation):** 3-4 days
- **Phase 3 (Testing):** 2-3 days
- **Phase 4 (Migration):** 2-3 days
- **Total:** 8-12 days

---

## 10. Questions and Decisions Required

### Questions

1. **Default mode:** Should we default to cloud or local? (Recommendation: local for cost savings)
2. **Configuration:** Environment variables vs. config file? (Recommendation: both, env overrides file)
3. **Error fallback:** If local fails, auto-switch to cloud? (Recommendation: No, require explicit choice)

### Decisions Required

1. **Timeline:** When should this be completed?
2. **Resource allocation:** Who will implement?
3. **Testing budget:** How much time for local server testing?

---

## 11. Notes

### Lessons from Similar Projects

- **Configuration is key:** Make it easy for users to configure
- **Documentation matters:** Users need to understand both modes
- **Testing both modes:** Don't assume they're equivalent
- **Backwards compatibility:** Don't break existing workflows

### Best Practices

- **Document assumptions** clearly
- **Test thoroughly** before release
- **Provide migration path** for existing users
- **Monitor performance** in both modes
