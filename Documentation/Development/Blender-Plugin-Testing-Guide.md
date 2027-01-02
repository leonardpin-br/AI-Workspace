# Blender Plugin Testing Guide

**Project:** Blender Comfy Cloud Dual-Backend Plugin  
**Version:** 0.2.0  
**Date:** 2027-01-01

---

## Overview

This guide provides comprehensive testing procedures for the Blender Comfy Cloud dual-backend plugin, covering offline tests, manual testing, and acceptance criteria.

---

## Table of Contents

1. [Setup](#setup)
2. [Offline Tests](#offline-tests)
3. [Manual Testing](#manual-testing)
4. [Backend-Specific Testing](#backend-specific-testing)
5. [Acceptance Criteria](#acceptance-criteria)
6. [Known Issues](#known-issues)

---

## Setup

### Prerequisites

- Blender 4.2+ installed
- AI Workspace configured
- Optional: Local ComfyUI server running

### Environment Variables

```bash
export AI_WORKSPACE="/home/john/AI-Workspace"
export COMFY_CLOUD_API_KEY="your-api-key"  # Optional, for Cloud backend
```

### Install Addon

1. Copy `Scripts/Blender/blender-comfy-cloud/` to:
   - `~/.config/blender/4.2/scripts/addons/`
2. Enable in Blender: Edit > Preferences > Add-ons > Install
3. Select the addon directory or ZIP file
4. Enable "Comfy Cloud Dual-Backend"

---

## Offline Tests

### Run All Tests

```bash
cd /home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud
python3 -m unittest discover -s tests -v
```

### Test Categories

#### 1. Configuration Validation

**Test File:** `tests/test_addon.py`

**Tests:**
- API workspace path validation
- Local server URL validation
- Output directory validation
- API key presence check

**Expected Results:**
- Valid configurations pass
- Invalid configurations raise appropriate errors
- Error messages are informative

#### 2. Workflow Format Validation

**Test File:** `tests/test_bridge.py`

**Tests:**
- API format detection (object keyed by node ID)
- Editor format rejection (array with metadata)
- Node ID validation
- Class type validation
- Input validation

**Expected Results:**
- Valid API format workflows pass
- Editor format workflows are rejected with clear error
- Invalid node IDs are caught
- Missing class types are caught

#### 3. Source Image Handling

**Tests:**
- Valid image format detection (PNG, JPEG, WEBP)
- Invalid image format rejection
- File path validation
- Companion file discovery

**Expected Results:**
- Valid images are accepted
- Invalid formats are rejected
- Companion files are discovered correctly

#### 4. Worker Lifecycle

**Tests:**
- Job submission
- Status polling
- Output download
- GLB import
- Provenance tracking

**Expected Results:**
- Worker starts and stops correctly
- Status updates are posted
- Events are processed correctly

#### 5. Cancellation Behavior

**Tests:**
- Pre-submission cancellation
- Post-submission cancellation (Cloud only)
- Local unsupported error

**Expected Results:**
- Cloud: Cancellation requested
- Local: Unsupported error raised
- No automatic retry

### Syntax Validation

```bash
# Validate Python syntax
python3 -m py_compile blender_comfy_cloud/__init__.py
python3 -m py_compile blender_comfy_cloud/comfy_cloud_bridge.py

# Expected: No errors
```

---

## Manual Testing

### Test 1: UI Panel Visibility

**Steps:**
1. Open Blender
2. Enable addon
3. Open 3D View
4. Press N to open sidebar
5. Look for "Comfy Cloud" panel

**Expected:**
- Panel appears in sidebar
- All sections visible
- No errors in console

### Test 2: Local Server URL Configuration

**Steps:**
1. Open "Comfy Cloud" panel
2. Locate "Local ComfyUI Server" section
3. Verify default URL: `http://127.0.0.1:8188`
4. Change URL to different port: `http://127.0.0.1:3000`
5. Click checkmark test button

**Expected:**
- URL field is editable
- Test button appears
- Error message if server not running
- Success message with version if server is running

**Test Scenarios:**

| Scenario | URL | Expected |
|----------|-----|----------|
| Default | `http://127.0.0.1:8188` | Error if no server, success if running |
| Custom port | `http://127.0.0.1:3000` | Error if no server, success if running |
| Invalid URL | `http://invalid:9999` | Connection error |
| HTTPS | `https://127.0.0.1:8188` | Error (ComfyUI uses HTTP) |

### Test 3: Backend Selection

**Steps:**
1. Open "Comfy Cloud" panel
2. Locate "Execution backend" dropdown
3. Select "Comfy Cloud"
4. Select "ComfyUI Local"

**Expected:**
- Dropdown shows both options
- Cloud is default
- Selection persists
- UI updates appropriately

### Test 4: Workflow Upload

**Steps:**
1. Create a simple API-format workflow JSON:
   ```json
   {
     "1": {"class_type": "KSampler", "inputs": {"seed": 12345}},
     "2": {"class_type": "EmptyLatentImage", "inputs": {"width": 512, "height": 512, "batch_size": 1}},
     "3": {"class_type": "SaveImage", "inputs": {"filename_prefix": "test"}}
   }
   ```
2. Save as `test-workflow.json`
3. Click "Workflow JSON" button
4. Select the file

**Expected:**
- File browser works
- File path is displayed
- No errors

### Test 5: Source Image Upload

**Steps:**
1. Create a simple image (512x512 PNG)
2. Save as `test-image.png`
3. Click "Source image" button
4. Select the image

**Expected:**
- File browser works
- Image path is displayed
- Valid image formats accepted
- Invalid formats rejected

### Test 6: Seed Configuration

**Steps:**
1. Enable "Set seed" checkbox
2. Enter seed value: `12345`
3. Disable checkbox
4. Re-enable and enter different value

**Expected:**
- Checkbox toggles correctly
- Seed value is editable
- Disabled seed field when checkbox is off
- Enabled seed field when checkbox is on

### Test 7: Output Directory

**Steps:**
1. Click "Output directory" button
2. Select custom directory
3. Verify path is displayed

**Expected:**
- File browser works
- Directory path is validated
- Custom paths are accepted

### Test 8: Run Job (Local Backend)

**Steps:**
1. Ensure ComfyUI is running on default port
2. Select "ComfyUI Local" backend
3. Select a valid workflow JSON
4. Click "Run Workflow"
5. Monitor status panel

**Expected:**
- Job is submitted
- Status shows "Job is running"
- Job ID is displayed
- GLB is imported when complete
- Provenance text block is created

### Test 9: Cancel Job

**Steps:**
1. Start a job
2. Click "Cancel Job" button

**Expected:**
- Cloud: Cancellation requested, status updated
- Local: Unsupported error shown
- No automatic retry

### Test 10: Import Behavior

**Steps:**
1. Run a job that generates a GLB
2. Wait for import to complete
3. Check 3D View
4. Look for "AI Generated" collection
5. Verify existing objects are preserved

**Expected:**
- New collection is created
- GLB is imported into collection
- Existing objects are NOT deleted
- Selection is restored
- Active object is restored

---

## Backend-Specific Testing

### Cloud Backend Testing

**Requirements:**
- `COMFY_CLOUD_API_KEY` environment variable set
- Valid Cloud API key

**Test Scenarios:**

1. **Submit to Cloud:**
   - Select "Comfy Cloud" backend
   - Upload valid workflow
   - Submit job
   - Verify status updates
   - Verify job ID is tracked

2. **Cancel Cloud Job:**
   - Submit job
   - Click cancel
   - Verify cancellation request sent
   - Verify status reflects Cloud's response

3. **Provenance Tracking:**
   - Complete a job
   - Check provenance text block
   - Verify no credentials recorded
   - Verify job ID recorded
   - Verify workflow hash recorded

### Local Backend Testing

**Requirements:**
- Local ComfyUI server running
- Valid local workflow JSON

**Test Scenarios:**

1. **Submit to Local:**
   - Ensure ComfyUI is running
   - Select "ComfyUI Local" backend
   - Upload valid workflow
   - Submit job
   - Verify status updates
   - Verify GLB is imported

2. **Cancel Local Job:**
   - Submit job
   - Click cancel
   - Verify unsupported error
   - Verify no interrupt sent

3. **URL Configuration:**
   - Configure different port
   - Test connection
   - Submit job
   - Verify job submitted to configured URL

---

## Acceptance Criteria

### UI/UX

- [ ] Panel appears in 3D View sidebar
- [ ] Backend selection dropdown works
- [ ] Local server URL is configurable
- [ ] Test connection button works
- [ ] Status messages are clear
- [ ] Error messages are helpful
- [ ] All controls are enabled/disabled appropriately

### Functionality

- [ ] Workflow validation works (API format only)
- [ ] Source image upload works
- [ ] Seed mapping works
- [ ] Output directory is configurable
- [ ] Job submission works for both backends
- [ ] Status updates are posted correctly
- [ ] GLB import works
- [ ] Provenance tracking works
- [ ] Selection is restored after import

### Backend-Specific

**Cloud:**
- [ ] Job submission works
- [ ] Cancellation works
- [ ] API key is not exposed in UI
- [ ] API key is not recorded in provenance

**Local:**
- [ ] Job submission works
- [ ] URL is configurable
- [ ] Connection test works
- [ ] Cancellation unsupported error is shown

### Documentation

- [ ] README.md is comprehensive
- [ ] CONTEXT.md provides developer guidance
- [ ] DEVELOPMENT.md tracks status
- [ ] DEVELOPMENT_PLAN.md outlines roadmap
- [ ] CHANGELOG.md tracks changes
- [ ] All documentation is up to date

---

## Known Issues

### Current Limitations

1. **Test suite needs refinement:**
   - Mock `bpy` module requires adjustment
   - Shared client mocking in worker tests needs work

2. **Real backend testing pending:**
   - Not yet tested with real Comfy Cloud API
   - Not yet tested with real local ComfyUI server
   - Real GLB import verification needed

3. **Performance:**
   - No performance testing with large workflows
   - Need to test with complex graphs

### Future Improvements

1. **URL validation:**
   - Add real-time URL validation
   - Show validation errors before testing

2. **Status indicators:**
   - Add online/offline indicator
   - Show last successful connection time

3. **Multiple servers:**
   - Support multiple local server configurations
   - Add server selector dropdown

4. **Reset functionality:**
   - Add "Reset to Default" button
   - Easy way to restore default URL

---

## Debugging Tips

### Check Console

```python
import bpy
print(bpy.context.window_manager.comfy_cloud.local_base_url)
print(bpy.context.window_manager.comfy_cloud.backend)
```

### Enable Debug Logging

Add to `__init__.py`:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Test in Isolated Blender

1. Create new Blender instance
2. Enable only Comfy Cloud addon
3. Test basic functionality
4. Avoid conflicts with other addons

---

## Quick Test Checklist

- [x] Syntax validation passes
- [ ] Offline tests pass
- [ ] UI panel appears
- [ ] Backend selection works
- [ ] Local URL configurable
- [ ] Connection test works
- [ ] Workflow upload works
- [ ] Source image upload works
- [ ] Seed configuration works
- [ ] Output directory configurable
- [ ] Job submission works (local)
- [ ] GLB import works
- [ ] Provenance tracking works
- [ ] Selection restoration works
- [ ] Cancel button works
- [ ] Documentation is comprehensive

---

**Document Version:** 1.0  
**Last Updated:** 2027-01-01  
**Next Review:** TBD
