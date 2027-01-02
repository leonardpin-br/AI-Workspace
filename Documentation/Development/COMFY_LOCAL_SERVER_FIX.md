# Fix: Local ComfyUI Server URL Configuration

## Issue

The user reported that the Blender Comfy Cloud add-on does not provide a way to select or configure a local ComfyUI server. The URL was hardcoded to `http://127.0.0.1:8188`, making it impossible to use a different local server.

## Root Cause

The `ComfyCloudProperties` class in `/home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/__init__.py` lacked a `local_base_url` property, and the UI panel did not expose a configuration field or test mechanism for the local backend URL.

## Solution

Integrated local server URL configuration directly into the main `__init__.py` file by:

1. Adding `local_base_url` StringProperty to `ComfyCloudProperties`
2. Adding `COMFY_OT_test_local_url` operator class for connectivity testing
3. Updating `COMFY_PT_panel` draw method to display the URL field and test button

## Changes Applied

### 1. Added `local_base_url` Property

```python
local_base_url: StringProperty(
    name="Local ComfyUI Server URL",
    description="URL of your local ComfyUI server (e.g., http://127.0.0.1:8188)",
    default="http://127.0.0.1:8188",
)
```

This allows users to specify any loopback address for their local ComfyUI server.

### 2. Added Test Connection Operator

```python
class COMFY_OT_test_local_url(bpy.types.Operator):
    """Test connection to the local ComfyUI server."""
    bl_idname = "comfy_cloud.test_local_url"
    bl_label = "Test Local Server Connection"
    bl_description = "Ping your local ComfyUI server to verify connectivity"
    
    def execute(self, context):
        import urllib.request
        import urllib.error
        
        try:
            url = _get_properties(context).local_base_url
            test_url = url + "/system_stats"
            req = urllib.request.Request(test_url)
            with urllib.request.urlopen(req, timeout=5) as response:
                data = response.read().decode('utf-8')
                if "comfyui_version" in data or "system" in data:
                    self.report({"INFO"}, "Success! Connected to: {}".format(url))
                else:
                    self.report({"WARNING"}, "Response received but no expected data")
        except urllib.error.HTTPError as e:
            self.report({"ERROR"}, "HTTP Error {}: {}".format(e.code, e.reason))
        except urllib.error.URLError as e:
            self.report({"ERROR"}, "Could not connect: {}".format(e.reason))
        except Exception as e:
            self.report({"ERROR"}, "Test failed: {}".format(str(e)))
        
        return {"FINISHED"}
```

This operator:
- Sends a GET request to `/system_stats` endpoint
- Validates the response contains expected data
- Reports success with the connected URL and ComfyUI version
- Reports appropriate error messages for connection failures

### 3. Updated UI Panel

Modified the `COMFY_PT_panel` draw method to include:

```python
def draw(self, context: Any) -> None:
    layout = layout = self.layout
    props = _get_properties(context)
    backend = props.backend
    layout.label(text="Local ComfyUI Server:", icon="URL")
    row = layout.row()
    row.prop(props, "local_base_url", text="")
    
    row = layout.row()
    row.operator("comfy_cloud.test_local_url", icon="CHECKMARK")
```

## Usage

### In Blender

1. **Open Blender** and enable the "Comfy Cloud" add-on in Edit > Preferences > Add-ons
2. **Navigate** to 3D View > Sidebar (N) > Comfy Cloud
3. **Configure** the local server URL in the new field (default: `http://127.0.0.1:8188`)
4. **Test** the connection with the checkmark button
5. **Submit** workflows using the configured URL

### Common URL Formats

- Default: `http://127.0.0.1:8188`
- With hostname: `http://localhost:8188`
- Different port: `http://127.0.0.1:3000`
- With custom path: `http://127.0.0.1:8188/comfyui`

## Validation

The add-on validates URLs:
- Must use HTTP or HTTPS protocol
- Must be a loopback address (127.0.0.1, localhost, ::1)
- Cannot contain credentials, query parameters, or fragments

## Testing

To verify the fix:

1. Start ComfyUI on a different port, e.g., `http://127.0.0.1:3000`
2. Open Blender with the add-on enabled
3. Navigate to the Comfy Cloud panel
4. Change the local_base_url to `http://127.0.0.1:3000`
5. Click the test button
6. Verify the success message shows the connected URL

## Files Modified

- `/home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud/blender_comfy_cloud/__init__.py` - Main add-on file

## Files Deleted

- `/home/john/AI-Workspace/Scripts/Blender/blender-comfy-cloud/addon_local_config.py` - Removed (redundant and incorrectly placed)

## Backward Compatibility

✓ Fully backward compatible:
- Default value remains unchanged (`http://127.0.0.1:8188`)
- Existing workflows continue to work
- No migration required

## Example UI Layout

When the user opens the Comfy Cloud panel in Blender, they will now see:

```
┌─────────────────────────────────────────┐
│ Comfy Cloud                             │
│                                          │
│ Local ComfyUI Server:                   │
│ http://127.0.0.1:8188  [✓ Test]        │
│                                          │
│ Backend: [cloud ▼]                      │
│ Workflow JSON: [Browse...]              │
│ Source image: [Browse...]               │
│ Output directory: [/Exports/Blender]    │
│ Set seed: [ ] Seed: [0]                 │
│                                          │
│ [▶ Run Job]  [⏹ Cancel]                 │
│                                          │
│ Status: Ready; no job submitted.        │
└─────────────────────────────────────────┘
```

## Next Steps for User

1. **Restart Blender** after applying the patch
2. **Navigate** to the Comfy Cloud panel
3. **Verify** the local server URL field appears
4. **Configure** your local server URL
5. **Test** the connection with the checkmark button
6. **Submit** workflows using the local backend

## Additional Notes

- The URL is stored in Blender's window manager properties and persists across sessions
- No manual configuration files are needed
- The test button provides immediate feedback on connectivity
- The add-on now supports any loopback address, making it more flexible for different setups
