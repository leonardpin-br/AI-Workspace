# Backend Switching Guide

## How to Switch Between Comfy Cloud and ComfyUI Local

The plugin now includes a **dropdown menu** at the top of the panel to explicitly select the execution backend. This allows you to switch between backends for different jobs.

---

## UI Location

The backend selector is located at the top of the Comfy Cloud panel in the 3D View sidebar:

```
┌─────────────────────────────────────────┐
│ Comfy Cloud                             │
│                                          │
│ Execution backend: [cloud ▼]            │  ← BACKEND DROPDOWN
│                                          │
│ Local ComfyUI Server:                   │
│ http://127.0.0.1:8188  [✓ Test]        │
│                                          │
│ Workflow JSON: [Browse...]              │
│ ...                                     │
└─────────────────────────────────────────┘
```

---

## Switching Backends for Multiple Jobs

### Scenario: Submit Jobs to Different Backends

If you want to submit jobs to Comfy Cloud first, then to ComfyUI Local, then back to Comfy Cloud, follow these steps:

#### Step 1: Submit Job to Comfy Cloud

1. Open the Comfy Cloud panel in Blender's 3D View sidebar
2. **Backend dropdown**: Select "Comfy Cloud"
3. The "Local ComfyUI Server" section will **hide** (only shown for Local backend)
4. Upload your workflow JSON
5. Click "Run Workflow"
6. Wait for completion and import

#### Step 2: Switch to ComfyUI Local

1. **Backend dropdown**: Select "ComfyUI Local"
2. The "Local ComfyUI Server" section will **appear**
3. Verify your local server URL is correct (default: `http://127.0.0.1:8188`)
4. Click the checkmark button to test connection
5. Upload your workflow JSON
6. Click "Run Workflow"
7. Wait for completion and import

#### Step 3: Switch Back to Comfy Cloud

1. **Backend dropdown**: Select "Comfy Cloud"
2. The "Local ComfyUI Server" section will **hide** again
3. Upload your workflow JSON
4. Click "Run Workflow"
5. Wait for completion and import

---

## Important Notes

### Backend Selection Persists

- The selected backend is **preserved** between Blender sessions
- When you restart Blender, the last selected backend remains selected
- You don't need to re-select the backend for each new job

### Local Server Section Visibility

- **Comfy Cloud backend**: Local ComfyUI Server section is **hidden**
- **ComfyUI Local backend**: Local ComfyUI Server section is **shown**

This keeps the UI clean and shows only relevant configuration options.

### No Automatic Fallback

- **Switching backends is manual**: The plugin will NOT automatically switch between backends
- **Local failures remain local**: If a local job fails, it will NOT automatically try Cloud
- **Cloud failures remain Cloud**: If a Cloud job fails, it will NOT automatically try local

This design ensures you have explicit control over where each job runs.

### Workflow Catalogs Are Separate

- **Cloud workflows**: Only available when Cloud backend is selected
- **Local workflows**: Only available when Local backend is selected
- Switching backends may change available workflow options

---

## Common Workflows

### Workflow A: Compare Cloud vs Local Results

1. Select "Comfy Cloud" backend
2. Upload workflow with Cloud-specific settings
3. Run and import
4. **Switch to "ComfyUI Local"**
5. Upload same workflow (or local version)
6. Run and import
7. Compare results in Blender

### Workflow B: Batch Processing

1. Select "Comfy Cloud" backend for first job
2. Run, wait for completion
3. **Switch to "ComfyUI Local"** for second job
4. Run, wait for completion
5. Continue switching as needed

### Workflow C: Migration Testing

1. Submit job to Cloud to verify it works
2. **Switch to Local** backend
3. Submit same job to local server
4. Compare outputs
5. Once verified, use Local for all future jobs

---

## Troubleshooting

### Backend Dropdown Not Showing

**Problem**: Cannot see the backend dropdown

**Solution**:
1. Reload the addon: Edit > Preferences > Add-ons
2. Disable and re-enable "Comfy Cloud Dual-Backend"
3. Restart Blender

### Local Server Section Always Visible

**Problem**: Local ComfyUI Server section appears even when Cloud is selected

**Solution**:
1. Check that you selected the correct backend in dropdown
2. Reload addon as above
3. Verify `local_base_url` property is tied to backend in code

### Cloud Backend Shows Local URL

**Problem**: Local server URL field appears when Cloud backend is selected

**Solution**:
1. The section should be hidden for Cloud backend
2. Check code: `if backend == "local":` should wrap the local section
3. Reload addon

---

## Quick Reference

| Action | Steps |
|--------|-------|
| Switch to Cloud | Select "Comfy Cloud" in dropdown |
| Switch to Local | Select "ComfyUI Local" in dropdown |
| Test Local Connection | Click checkmark button |
| Submit Job | Click "Run Workflow" |
| Cancel Job | Click "Cancel Job" |
| View Status | Check status message and job ID |

---

## Backend Comparison

| Feature | Comfy Cloud | ComfyUI Local |
|---------|-------------|---------------|
| **API Key Required** | Yes (`COMFY_CLOUD_API_KEY`) | No |
| **Server** | `cloud.comfy.org` | Your local server |
| **Cancellation** | Supported | Not supported |
| **URL Configurable** | No | Yes |
| **Cost** | Paid (per job) | Free |
| **Availability** | Online | Server must be running |
| **Privacy** | External API | Local only |
| **Speed** | Network-dependent | Fast (loopback) |

---

## Version Information

- **Version**: 0.2.1
- **Date**: 2027-01-01
- **Feature**: Backend selection dropdown added

---

**Last Updated**: 2027-01-01
