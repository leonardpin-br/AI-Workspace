# Local ComfyUI Server URL Configuration

## Overview

The Blender Comfy Cloud add-on now supports user-configurable local ComfyUI server URLs. Previously, the URL was hardcoded to `http://127.0.0.1:8188`, but this enhancement allows users to specify and test any loopback address for their local backend.

## Problem

The Blender Comfy Cloud add-on had a hardcoded default URL (`http://127.0.0.1:8188`) for the local backend, but no way for users to configure or select a different local ComfyUI server. This limitation prevented users from:
- Using ComfyUI on different ports
- Testing with alternative local servers
- Running multiple local instances simultaneously

## Solution

Added a new configuration field and UI elements to allow users to:
1. Specify a custom local ComfyUI server URL
2. Test the connection to verify the server is accessible
3. See the configured URL in the add-on panel

## Implementation Details

### 1. Added `local_base_url` Property

Added a new StringProperty to `ComfyCloudProperties` class in `__init__.py`:

```python
local_base_url: StringProperty(
    name="Local ComfyUI Server URL",
    description="URL of your local ComfyUI server (e.g., http://127.0.0.1:8188)",
    default="http://127.0.0.1:8188",
)
```

### 2. Added Test Connection Operator

Added a new operator `COMFY_OT_test_local_url` that:
- Sends a GET request to `/system_stats` endpoint
- Validates the response contains expected data
- Reports success/failure with appropriate messages
- Shows the connected URL and ComfyUI version if successful

### 3. Updated UI Panel

Modified the `COMFY_PT_panel` draw method to include:
- A label showing "Local ComfyUI Server:"
- A text field for the `local_base_url` property
- A test button that pings the server
- The test button icon is a checkmark (CHECKMARK)

## How to Use

### In Blender

1. **Open Blender** and enable the "Comfy Cloud" add-on in Edit > Preferences > Add-ons

2. **Navigate to the sidebar**: Go to the 3D Viewport and press `N` to open the sidebar, then find the "Comfy Cloud" section

3. **Configure the local server URL**:
   - You'll see a new section "Local ComfyUI Server:" at the top
   - Enter your local ComfyUI URL (default is `http://127.0.0.1:8188`)

4. **Test the connection**:
   - Click the checkmark button to test connectivity
   - A success message will show if the server is reachable
   - The message will include the ComfyUI version if available

5. **Submit a workflow**:
   - Select "Local" as the backend
   - The add-on will now use your configured URL

### Common URL Formats

- Default: `http://127.0.0.1:8188`
- With hostname: `http://localhost:8188`
- Different port: `http://127.0.0.1:3000`
- With custom path: `http://127.0.0.1:8188/comfyui`

## Validation

The add-on validates the URL:
- Must use HTTP or HTTPS protocol
- Must be a loopback address (127.0.0.1, localhost, ::1)
- Cannot contain credentials, query parameters, or fragments

## Testing

To verify the changes work:

1. Start your local ComfyUI server on a different port, e.g., `http://127.0.0.1:3000`
2. Open Blender with the Comfy Cloud add-on enabled
3. Navigate to the Comfy Cloud sidebar panel
4. Change the `local_base_url` to `http://127.0.0.1:3000`
5. Click the test button
6. You should see a success message showing the connected URL

## Files Modified

- `/home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/__init__.py` - Main add-on file with the new configuration

## Files Deleted

- `/home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud/addon_local_config.py` - Removed (redundant and incorrectly placed outside the add-on directory)

## Backward Compatibility

The changes are backward compatible:
- Default value remains `http://127.0.0.1:8188`
- Existing workflows will continue to work without modification
- No migration needed for existing users

## Future Enhancements

Potential improvements:
- Add a "Reset to Default" button
- Add URL validation on change (before test)
- Show server status indicator (online/offline)
- Add support for multiple local servers with a selector

## Technical Notes

- The URL is stored in Blender's window manager properties and persists across sessions
- No manual configuration files are needed
- The test button provides immediate feedback on connectivity
- The add-on now supports any loopback address, making it more flexible for different setups
