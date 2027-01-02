> **Superseded proposal.** The roadmap selected the existing Comfy MCP Local integration. Do not use the sample APIs or configuration in this document as current setup instructions. See [agent configuration](../../../Config/Agents/README.md) and the [shared roadmap](../../Workflows/shared-roadmap.md).

# Goose Desktop Local ComfyUI Access: MCP vs Plugin

**Document Type:** Plan
**Status:** Draft
**Created:** 2026-12-28
**Author:** Workspace Developer

---

## 1. Overview

### Problem Statement

Goose Desktop needs direct access to a local ComfyUI server to:
1. Execute workflows locally (cost savings)
2. Run model selection tests without cloud credits
3. Provide users with local execution options
4. Enable offline/low-cost testing

### Options

**Option A: Custom MCP Server**
**Option B: Plugin-Based Access**
**Option C: Hybrid Approach**

This document analyzes each option and provides recommendations.

---

## 2. Option Analysis

### 2.1 Option A: Custom MCP Server

**Concept:** Create a dedicated MCP server that connects to local ComfyUI and exposes it to Goose Desktop.

```
┌─────────────────┐     ┌─────────────────┐     ┌──────────────┐
│   Goose Desktop │     │   Custom MCP    │     │ Local        │
│                 │────▶│   Server        │◀────│ ComfyUI      │
│ (AI Agent)      │     │   (Bridge)      │     │ Server       │
└─────────────────┘     └─────────────────┘     └──────────────┘
```

#### Pros

1. **Native Integration:** MCP is designed for this purpose
2. **Full Control:** Complete access to ComfyUI operations
3. **Standard Interface:** Uses MCP protocol (industry standard)
4. **Tool Discovery:** Goose can discover available tools automatically
5. **Live Operations:** Real-time document editing and inspection
6. **Error Handling:** Standard MCP error patterns
7. **Multi-Agent:** Multiple agents can use same MCP server

#### Cons

1. **Development Effort:** Need to build entire MCP server
2. **Maintenance:** Separate codebase to maintain
3. **Security:** MCP server needs proper authentication
4. **Testing:** Need to test MCP protocol compatibility
5. **Complexity:** Adds another layer to architecture

#### MCP Server Requirements

```python
# Example MCP server structure
comfyui_local_mcp/
├── server.py                 # MCP server implementation
├── comfyui_client.py         # ComfyUI API client
├── tools/
│   ├── execute_workflow.py   # Execute prompt
│   ├── get_status.py         # Get job status
│   ├── download_output.py    # Download results
│   ├── upload_graph.py       # Upload workflow
│   └── list_models.py        # List available models
├── tests/
│   ├── test_execute.py
│   └── test_status.py
└── requirements.txt
```

**Required MCP Operations:**

1. **execute_workflow**
   - Input: `{"prompt": <graph>, "inputs": <inputs>}`
   - Output: `{"job_id": "...", "status_url": "..."}`
   - Purpose: Submit workflow to ComfyUI

2. **get_job_status**
   - Input: `{"job_id": "..."}`
   - Output: `{"status": "running/queued/completed/failed"}`
   - Purpose: Check workflow status

3. **download_output**
   - Input: `{"job_id": "...", "filename": "..."}`
   - Output: Base64 encoded image
   - Purpose: Download execution result

4. **upload_graph**
   - Input: `{"prompt": <graph>, "name": "..."}`
   - Output: `{"graph_id": "..."}`
   - Purpose: Save workflow for later

5. **list_models**
   - Input: `{"folder": "..."}` (optional)
   - Output: `{"models": [{"name": "...", "type": "..."}]}`
   - Purpose: List available models

#### Implementation Complexity

**High** — Requires:
- MCP protocol knowledge
- ComfyUI API understanding
- Error handling for all scenarios
- Security considerations
- Testing infrastructure

**Estimated Effort:** 5-7 days

### 2.2 Option B: Plugin-Based Access

**Concept:** Use existing plugin infrastructure to access local ComfyUI. No new MCP server.

```
┌─────────────────┐     ┌─────────────────┐     ┌──────────────┐
│   Goose Desktop │     │   Goose Plugin  │     │ Local        │
│                 │────▶│   (Python)      │───▶│ ComfyUI      │
│ (AI Agent)      │     │                 │     │ Server       │
└─────────────────┘     └─────────────────┘     └──────────────┘
```

#### Pros

1. **Simpler:** Uses existing plugin architecture
2. **Less Code:** No MCP server to build
3. **Faster:** Can implement quickly
4. **Consistent:** Same code as GIMP/Inkscape plugins
5. **Maintenance:** Single codebase

#### Cons

1. **Limited MCP Features:** No tool discovery, limited live operations
2. **Manual Integration:** Goose needs to call plugin functions manually
3. **No Standardization:** Not an MCP-compliant interface
4. **Single Agent:** Only Goose can use it (not multi-agent)
5. **Less Flexible:** Harder to extend for new operations

#### Plugin Structure

```python
# Scripts/Goose/goose-comfyui-client/
class LocalComfyUIClient:
    def __init__(self, host="localhost", port=8188):
        self.host = host
        self.port = port
    
    def execute_workflow(self, graph, inputs):
        """Execute workflow locally"""
        # ... implementation
    
    def get_status(self, job_id):
        """Get job status"""
        # ... implementation
    
    def download_output(self, job_id, filename):
        """Download execution result"""
        # ... implementation
```

**Goose Integration:**

```python
# In Goose's prompt/context
from goose_comfyui_client import LocalComfyUIClient

client = LocalComfyUIClient(host="localhost", port=8188)

# Execute workflow
result = client.execute_workflow(graph, inputs)

# Check status
status = client.get_status(result["job_id"])
```

#### Implementation Complexity

**Medium** — Requires:
- Plugin API design
- Goose integration
- Error handling
- Basic testing

**Estimated Effort:** 2-3 days

### 2.3 Option C: Hybrid Approach

**Concept:** Combine MCP server for advanced features with plugin for basic operations.

```
┌─────────────────┐     ┌─────────────────┐     ┌──────────────┐
│   Goose Desktop │     │   Custom MCP    │     │ Local        │
│                 │────▶│   Server (Full) │───▶│ ComfyUI      │
│ (AI Agent)      │     │                 │     │ Server       │
└─────────────────┘     └─────────────────┘     └──────────────┘
       ↑
       │
   Plugin fallback
```

#### Pros

1. **Best of Both:** Full MCP features + simple fallback
2. **Flexible:** Can use MCP when available, plugin otherwise
3. **Scalable:** Can extend MCP features as needed
4. **Future-Proof:** Ready for multi-agent scenarios

#### Cons

1. **Complexity:** Two codebases to maintain
2. **Sync Issues:** Need to keep them in sync
3. **Testing:** Need to test both paths
4. **Maintenance:** More code to maintain

#### Implementation Complexity

**Very High** — Requires:
- Both Option A and Option B implementations
- Sync strategy
- Fallback logic
- Comprehensive testing

**Estimated Effort:** 8-10 days

---

## 3. Recommendation

### Recommended: Option A (Custom MCP Server)

**Rationale:**

1. **Cost Savings Priority:** Local execution is critical for cost reduction
2. **Full Control Needed:** Need complete access to ComfyUI operations
3. **Future-Proof:** MCP is the standard for agent-tool interaction
4. **Multi-Agent Ready:** Other agents could use same MCP server
5. **Standard Interface:** Makes integration with other tools easier

**When to Use:**
- Running model selection tests (Inkscape P3 comparison)
- Development/testing phase (cost critical)
- Production with local execution preference

**Trade-offs:**
- Higher initial development effort (5-7 days)
- Ongoing maintenance of MCP server
- Security considerations (MCP server access)

### Alternative: Option B (Plugin-Based)

**When to Consider:**
- Quick prototype needed
- Limited development resources
- Short-term solution
- Only Goose will use local execution

**Trade-offs:**
- Faster to implement (2-3 days)
- Less flexible
- Not future-proof
- Limited features

---

## 4. Implementation Plan (Option A - Recommended)

### Phase 1: Design (1 day)

**Tasks:**
1. Review ComfyUI API documentation
2. Design MCP server architecture
3. Define tool schemas
4. Plan error handling
5. Create implementation spec

**Deliverables:**
- Architecture diagram
- Tool schema definitions
- Implementation spec document

### Phase 2: Implementation (3-4 days)

**Tasks:**
1. Set up MCP server project structure
2. Implement ComfyUI client layer
3. Implement MCP tools (execute, status, download, upload, list)
4. Add authentication/authorization
5. Add logging
6. Write unit tests

**Deliverables:**
- Working MCP server
- Unit tests
- Documentation

### Phase 3: Integration (1-2 days)

**Tasks:**
1. Configure Goose Desktop to use MCP server
2. Test tool discovery
3. Test workflow execution
4. Test error handling
5. Update Goose documentation

**Deliverables:**
- Integrated Goose Desktop
- Integration test results
- Updated documentation

### Phase 4: Testing (2 days)

**Tasks:**
1. Run model selection tests (Inkscape P3)
2. Test edge cases
3. Test error scenarios
4. Performance testing
5. Security review

**Deliverables:**
- Test results
- Performance metrics
- Security assessment

### Phase 5: Deployment (1 day)

**Tasks:**
1. Set up production MCP server
2. Configure authentication
3. Document deployment procedure
4. Train users
5. Monitor initial usage

**Deliverables:**
- Deployed MCP server
- Deployment documentation
- User training materials

---

## 5. MCP Server Specification

### 5.1 Tool Definitions

#### Tool 1: execute_workflow

**Description:** Execute a ComfyUI workflow

**Parameters:**
```json
{
  "prompt": {"<node_id>": {"<socket>": {...}}},
  "inputs": {"<node_id>": {"<socket>": "value"}}
}
```

**Returns:**
```json
{
  "job_id": "uuid-string",
  "status_url": "/queue",
  "submitted_at": "timestamp"
}
```

**Errors:**
- `INVALID_GRAPH`: Prompt structure invalid
- `MODEL_MISSING`: Required model not found
- `QUEUE_FULL`: ComfyUI queue is full
- `NETWORK_ERROR`: Connection to ComfyUI failed

#### Tool 2: get_job_status

**Description:** Get status of a running job

**Parameters:**
```json
{
  "job_id": "uuid-string"
}
```

**Returns:**
```json
{
  "job_id": "uuid-string",
  "status": "running/queued/completed/failed",
  "progress": 0-100,
  "completed_at": "timestamp|null"
}
```

#### Tool 3: download_output

**Description:** Download execution output

**Parameters:**
```json
{
  "job_id": "uuid-string",
  "filename": "output-00001.png"
}
```

**Returns:**
```json
{
  "filename": "output-00001.png",
  "data": "base64-encoded-image-data",
  "content_type": "image/png"
}
```

#### Tool 4: upload_graph

**Description:** Save workflow for later use

**Parameters:**
```json
{
  "prompt": {"<node_id>": {...}},
  "name": "workflow-name"
}
```

**Returns:**
```json
{
  "graph_id": "hash-string",
  "saved_at": "timestamp"
}
```

#### Tool 5: list_models

**Description:** List available models

**Parameters:**
```json
{
  "folder": "checkpoints"  // optional, defaults to all folders
}
```

**Returns:**
```json
{
  "models": [
    {
      "name": "model-name",
      "type": "checkpoint",
      "path": "/path/to/model"
    }
  ]
}
```

### 5.2 Configuration

```python
# config.yaml
server:
  host: "localhost"
  port: 3000
  debug: false

comfyui:
  host: "localhost"
  port: 8188
  api_base: "/prompt"
  
authentication:
  enabled: true
  method: "api_key"  # or "oauth" or "none"
  api_key: "${COMFYUI_MCP_API_KEY}"

logging:
  level: "INFO"
  file: "/var/log/comfyui_mcp.log"
```

### 5.3 Security

**Authentication:**
- API key required (environment variable)
- Optional OAuth integration
- Rate limiting enabled

**Authorization:**
- Read-only by default
- Execute permission requires API key
- Admin users get full access

**Network:**
- Localhost only (no external access)
- Firewall rules to restrict access
- SSL/TLS for production

---

## 6. Alternative: Plugin Approach (Option B)

### When to Choose Plugin

**Choose Plugin If:**
- Need quick prototype (2-3 days vs 5-7 days)
- Only Goose will use local execution
- Limited development resources
- Short-term solution needed

### Implementation

```python
# Scripts/Goose/goose-comfyui-client/comfyui_client.py
import requests
import json
from pathlib import Path

class LocalComfyUIClient:
    """Client for local ComfyUI server"""
    
    def __init__(self, host="localhost", port=8188):
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
    
    def execute_workflow(self, prompt, inputs=None):
        """Execute a workflow on local ComfyUI"""
        url = f"{self.base_url}/prompt"
        payload = {
            "prompt": prompt,
            "inputs": inputs or {}
        }
        
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        return {
            "job_id": response.json()["prompt"]["node_id"],
            "status_url": f"{self.base_url}/queue"
        }
    
    def get_status(self, job_id):
        """Get job status"""
        url = f"{self.base_url}/queue"
        response = requests.get(url)
        response.raise_for_status()
        
        for job in response.json():
            if job["prompt"]["node_id"] == job_id:
                return {
                    "job_id": job_id,
                    "status": job["status"],
                    "progress": job.get("progress", 0)
                }
        
        raise ValueError(f"Job {job_id} not found")
    
    def download_output(self, job_id, filename):
        """Download execution output"""
        url = f"{self.base_url}/history/{job_id}/output/{filename}"
        response = requests.get(url)
        response.raise_for_status()
        
        # Save to file
        output_dir = Path(f"./comfyui-outputs/{job_id}")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filepath = output_dir / filename
        with open(filepath, "wb") as f:
            f.write(response.content)
        
        return str(filepath)
```

**Goose Integration:**

```python
# goose_integration.py
from goose_comfyui_client import LocalComfyUIClient
from typing import Dict, Any

class GooseComfyUIIntegration:
    """Integrate ComfyUI client with Goose"""
    
    def __init__(self, host="localhost", port=8188):
        self.client = LocalComfyUIClient(host, port)
    
    async def execute_workflow(self, graph: Dict[str, Any], inputs: Dict[str, Any]) -> str:
        """Execute workflow and return job ID"""
        result = self.client.execute_workflow(graph, inputs)
        return result["job_id"]
    
    async def wait_for_completion(self, job_id: str, timeout: int = 300) -> str:
        """Wait for job completion"""
        import time
        start = time.time()
        
        while time.time() - start < timeout:
            status = self.client.get_status(job_id)
            if status["status"] == "completed":
                return job_id
            elif status["status"] == "failed":
                raise Exception(f"Job {job_id} failed")
            await asyncio.sleep(1)
        
        raise TimeoutError(f"Job {job_id} timed out")
    
    async def get_output_path(self, job_id: str, filename: str = "output-00001.png") -> str:
        """Get path to output file"""
        return self.client.download_output(job_id, filename)
```

---

## 7. Comparison Summary

| Feature | MCP Server | Plugin | Hybrid |
|---------|------------|--------|--------|
| **Development Time** | 5-7 days | 2-3 days | 8-10 days |
| **Full MCP Features** | ✓ | ✗ | ✓ |
| **Tool Discovery** | ✓ | ✗ | ✓ |
| **Multi-Agent Support** | ✓ | ✗ | ✓ |
| **Live Operations** | ✓ | ✗ | ✓ |
| **Maintenance Effort** | Medium | Low | High |
| **Future-Proof** | ✓ | ✗ | ✓ |
| **Security** | Good | Basic | Good |
| **Scalability** | High | Medium | High |

---

## 8. Decision Matrix

### Choose MCP Server If:
- [x] Cost reduction is top priority
- [x] Full ComfyUI control needed
- [x] Future multi-agent use anticipated
- [x] Standardization important
- [ ] Quick prototype needed

### Choose Plugin If:
- [x] Quick prototype needed
- [x] Limited development resources
- [x] Only Goose will use
- [x] Short-term solution
- [ ] Long-term solution needed

---

## 9. Recommendations

### Immediate Action

**For Cost Reduction (Recommended):**
1. Implement Option A (MCP Server)
2. Focus on execute_workflow, get_status, download_output tools
3. Test with local ComfyUI server
4. Deploy for Inkscape P3 comparison tests

**For Quick Prototype (Alternative):**
1. Implement Option B (Plugin)
2. Test with local ComfyUI server
3. Use for initial testing
4. Consider upgrading to MCP later

### Long-Term Planning

1. **Phase 1:** Implement chosen approach
2. **Phase 2:** Add remaining tools
3. **Phase 3:** Optimize performance
4. **Phase 4:** Consider hybrid if needed
5. **Phase 5:** Multi-agent support (if using MCP)

---

## 10. Questions and Decisions Required

### Questions

1. **Timeline:** When is local ComfyUI access needed?
2. **Resources:** How many developer-days available?
3. **Priority:** Cost reduction vs. speed?
4. **Future:** Will other agents use this?

### Decisions Required

1. **Approach:** MCP Server (A) vs Plugin (B) vs Hybrid (C)?
2. **Timeline:** When must be completed?
3. **Resources:** Who will implement?
4. **Testing:** What's the minimum viable test set?

---

## 11. Next Steps

1. **Review this document** — Understand options and trade-offs
2. **Make decision** — Choose approach based on priorities
3. **Create timeline** — Set completion deadline
4. **Allocate resources** — Assign developers
5. **Start implementation** — Begin Phase 1 or 2
6. **Document progress** — Update this document as work progresses

---

## 12. Notes

### Lessons from Similar Projects

- **MCP servers** are more work but worth it for long-term
- **Plugins** are quick but limited
- **Hybrid** is complex but most flexible
- **Security** is critical for local server access
- **Testing** must be thorough for both approaches

### Best Practices

- **Document everything** for future maintainers
- **Test extensively** with real workflows
- **Monitor performance** closely
- **Plan for upgrades** as ComfyUI evolves
- **Keep security top of mind**
