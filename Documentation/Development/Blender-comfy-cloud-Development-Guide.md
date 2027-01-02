# Blender Comfy Cloud Plugin - Development Guide

**Status:** Active Development  
**Version:** 0.2.0  
**Last Updated:** 2027-01-01

---

## Overview

This guide provides comprehensive instructions for developing, testing, and maintaining the Blender Comfy Cloud dual-backend plugin.

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Setup and Configuration](#setup-and-configuration)
3. [Development Workflow](#development-workflow)
4. [Testing](#testing)
5. [Code Standards](#code-standards)
6. [Debugging](#debugging)
7. [Troubleshooting](#troubleshooting)
8. [Release Process](#release-process)

---

## Project Structure

```
Scripts/Blender/blender-comfy-cloud/
├── blender_comfy_cloud/
│   ├── __init__.py              # Main addon file
│   ├── comfy_cloud_bridge.py    # Execution bridge
│   ├── README.md                # User documentation
│   ├── CONTEXT.md               # Developer context
│   ├── DEVELOPMENT.md           # Status documentation
│   └── DEVELOPMENT_PLAN.md      # Development roadmap
├── tests/
│   ├── __init__.py
│   ├── test_addon.py
│   └── test_bridge.py
└── [other files]
```

### File Responsibilities

- **`__init__.py`**: Blender addon registration, UI, operators
- **`comfy_cloud_bridge.py`**: Execution logic, validation, import
- **`tests/`**: Unit tests for offline validation

---

## Setup and Configuration

### Prerequisites

1. **Blender 4.2+** installed
2. **Python 3.10+** (Blender's embedded Python)
3. **AI Workspace** configured

### Environment Variables

Set these before running Blender:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
export COMFY_CLOUD_API_KEY="your-api-key"  # Optional, for Cloud backend
```

### Installation

1. Copy the `blender_comfy-cloud` directory to:
   - `~/.config/blender/4.2/scripts/addons/` (Linux/macOS)
   - `%APPDATA%\Blender Foundation\Blender\4.2\scripts\addons\` (Windows)

2. Or install as ZIP:
   - In Blender: Edit > Preferences > Add-ons > Install
   - Select the `blender-comfy-cloud` ZIP file

3. Enable the addon in Preferences > Add-ons

---

## Development Workflow

### Coding Standards

#### Python (PEP 8)

- 4-space indentation
- Max line length: 79 characters
- Function and class names in snake_case
- Constants in UPPER_CASE
- Google-style docstrings

#### Blender Add-on (bpy)

- Use `bpy.types` for all classes
- Follow Blender's naming conventions:
  - Property groups: `COMFY*Properties`
  - Operators: `COMFY_OT_*`
  - Panels: `COMFY_PT_*`
- Use `bl_idname` for unique identifiers
- Use `bl_label` for UI labels

#### Documentation

- Google-style docstrings
- Clear parameter descriptions
- Return value documentation
- Error handling documentation

### Development Steps

1. **Create branch** for new feature
2. **Implement changes** following code standards
3. **Update documentation** (README, CONTEXT.md)
4. **Write tests** for new functionality
5. **Run tests** to verify changes
6. **Update CHANGELOG** if needed
7. **Create pull request**

### Version Control

```bash
# Create feature branch
git checkout -b feature/new-workflow

# Make changes
git add .
git commit -m "Add new workflow type"

# Push to remote
git push origin feature/new-workflow
```

---

## Testing

### Offline Tests

Run all tests without Blender or credentials:

```bash
cd /home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud
python3 -m unittest discover -s tests -v
```

### Test Coverage

Tests cover:

- **Configuration validation**
  - API key presence
  - Workspace path
  - Output directory
  - Local server URL

- **Workflow format validation**
  - API format (object keyed by node ID)
  - Rejection of editor format
  - Node ID validation
  - Class type validation

- **Source image handling**
  - Valid image formats
  - File path validation
  - Companion file discovery

- **Companion file mapping**
  - Seed mapping from options file
  - Source image mapping
  - Error handling for missing files

- **Worker lifecycle**
  - Job submission
  - Status polling
  - Output download
  - Import process

- **Cancellation behavior**
  - Pre-submission cancellation
  - Post-submission cancellation (Cloud only)
  - Local unsupported error

- **GLB validation**
  - File suffix check
  - Header validation
  - Size limit enforcement

- **Provenance tracking**
  - Credential-free recording
  - Complete metadata capture

### Mocking Strategies

#### Mocking `bpy`

```python
import unittest
from unittest.mock import MagicMock, patch

class TestAddon(unittest.TestCase):
    @patch('bpy')
    def test_addon_registration(self, mock_bpy):
        # Test addon registration without real Blender
        pass
```

#### Mocking Shared Client

```python
from unittest.mock import MagicMock

class TestBridge(unittest.TestCase):
    @patch('comfy_cloud_bridge.ComfyExecutionClient')
    def test_job_submission(self, mock_client):
        # Test bridge logic without real API calls
        pass
```

### Test Execution

```bash
# Run all tests
python3 -m unittest discover -s tests -v

# Run specific test
python3 -m unittest tests.test_addon -v

# Run with coverage
python3 -m unittest discover -s tests --coverage
```

---

## Code Standards

### Google-Style Docstrings

```python
def submit_job(client, workflow_path, image_path=None, seed=None):
    """Submit a workflow to the Comfy backend.

    Args:
        client: ComfyExecutionClient instance
        workflow_path: Path to API-format workflow JSON
        image_path: Optional source image path
        seed: Optional seed value

    Returns:
        Job ID string

    Raises:
        ValueError: If workflow is invalid
        IOError: If file operations fail
    """
    # Implementation
```

### Error Handling

```python
def validate_workflow(path):
    """Validate workflow file.

    Raises:
        ValueError: If workflow format is invalid
        FileNotFoundError: If file doesn't exist
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Workflow not found: {path}")
    
    try:
        with open(path) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")
    
    # Validate format
    if not isinstance(data, dict):
        raise ValueError("Workflow must be API format (object keyed by node ID)")
    
    return data
```

### Type Hints

```python
from typing import Any, Dict, Optional, List

def process_workflow(
    workflow: Dict[str, Dict[str, Any]],
    image_path: Optional[str] = None,
    seed: Optional[int] = None
) -> str:
    """Process workflow and return job ID."""
    pass
```

---

## Debugging

### Common Issues

#### "AI_WORKSPACE is not set"

**Solution:** Set environment variable before launching Blender:

```bash
export AI_WORKSPACE="/path/to/AI-Workspace"
blender
```

#### "COMFY_CLOUD_API_KEY is not set"

**Solution:** Set environment variable for Cloud backend:

```bash
export COMFY_CLOUD_API_KEY="your-api-key"
```

#### "Workflow is editor format, not API format"

**Solution:** Export workflow in API format:
- Cloud: Use "API Format" export option
- Local: Manually convert to API format

#### "Failed to load shared client"

**Solution:** Verify client file exists:
```bash
ls -la $AI_WORKSPACE/Scripts/Common/comfy-cloud-client/comfy_cloud_client.py
```

#### "Job timed out"

**Solutions:**
1. Check backend status (Cloud: cloud.comfy.org, Local: your server)
2. Verify network connectivity
3. Check for server overload
4. Retry after checking backend

### Debug Logging

Enable debug logging:

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Testing in Blender

1. **Enable addon** in Preferences > Add-ons
2. **Open 3D View** and press N to open sidebar
3. **Click "Comfy Cloud"** panel
4. **Test configuration** before running
5. **Check status messages** in panel

### Console Debugging

Add temporary debug prints:

```python
def draw(self, context):
    props = _get_properties(context)
    print(f"DEBUG: Backend = {props.backend}")  # Remove before release
    # ... rest of draw method
```

---

## Troubleshooting

### Workflow Submission Fails

**Symptoms:** "Failed to submit job"

**Possible Causes:**
1. Invalid workflow format
2. Missing API key (Cloud)
3. Server unavailable (Local)
4. Network connectivity issue

**Debug Steps:**
1. Verify workflow is API format
2. Check environment variables
3. Test local server connectivity
4. Check network connection

### GLB Import Fails

**Symptoms:** "Failed to import GLB"

**Possible Causes:**
1. Invalid GLB file
2. File too large (>100 MB)
3. Corrupt file
4. Blender version incompatibility

**Debug Steps:**
1. Check file size and suffix
2. Verify glTF header
3. Try importing manually in Blender
4. Check Blender version supports glTF 2.0

### Job Status Not Updating

**Symptoms:** Status stuck on "Job is running…"

**Possible Causes:**
1. Polling interval too long
2. Backend not responding
3. Network timeout

**Debug Steps:**
1. Check backend server status
2. Verify network connectivity
3. Check job ID in status
4. Retry after checking backend

### Local Server Connection Fails

**Symptoms:** "Could not connect to local server"

**Possible Causes:**
1. Server not running
2. Wrong URL configured
3. Firewall blocking connection
4. Server on different port

**Debug Steps:**
1. Verify server is running
2. Check URL in configuration
3. Test with curl: `curl http://127.0.0.1:8188/system_stats`
4. Adjust URL if needed

---

## Release Process

### Pre-Release Checklist

- [ ] All tests pass
- [ ] Documentation updated
- [ ] Code follows standards
- [ ] No debug prints remaining
- [ ] CHANGELOG updated
- [ ] Version number bumped
- [ ] Backward compatibility maintained

### Release Steps

1. **Create release branch:**
   ```bash
   git checkout -b release/v0.3.0
   ```

2. **Update version:**
   ```python
   bl_info = {
       "name": "Comfy Cloud Dual-Backend",
       "version": (0, 3, 0),  # Updated version
       # ...
   }
   ```

3. **Update CHANGELOG:**
   ```markdown
   ## Version 0.3.0 (2027-01-01)

   ### Added
   - New feature description

   ### Changed
   - Updated feature description

   ### Fixed
   - Bug fix description
   ```

4. **Create release ZIP:**
   ```bash
   cd ../..
   zip -r blender-comfy-cloud-v0.3.0.zip Scripts/Blender/blender-comfy-cloud/
   ```

5. **Test ZIP installation:**
   - Install in clean Blender instance
   - Verify all features work
   - Run tests

6. **Create release:**
   - Tag release: `git tag v0.3.0`
   - Push tag: `git push origin v0.3.0`
   - Create GitHub release

7. **Update documentation:**
   - Update README with release notes
   - Update version in header

---

## Best Practices

### Security

- Never hardcode credentials
- Use environment variables for secrets
- Validate all user input
- Sanitize file paths
- Trust nothing from external sources

### Performance

- Use threaded execution for long operations
- Minimize UI updates during processing
- Batch operations where possible
- Cache results when appropriate

### Maintainability

- Write clear, descriptive code
- Use meaningful variable names
- Add comprehensive docstrings
- Write tests for critical paths
- Keep dependencies minimal

### User Experience

- Provide clear error messages
- Show progress during long operations
- Preserve user's work (don't auto-save)
- Allow cancellation where possible
- Document limitations clearly

---

## References

- [Comfy Cloud Integration Architecture](../Architecture/comfy-cloud-integration.md)
- [GIMP Plugin Architecture](../Architecture/gimp-comfy-cloud-plugin.md)
- [Local Integration Status](local-comfyui-integration.md)
- [Add-on Code Standards](https://docs.blender.org/api/current/bpy.html)

---

**Document Version:** 1.0  
**Last Updated:** 2027-01-01
