# Environment Variable Update: COMFY_API_KEY → COMFY_CLOUD_API_KEY

**Date:** 2026-12-30  
**Purpose:** Update environment variable name to match GNOME Keyring integration pattern used by GIMP and Inkscape plugins

## Summary

Updated all references to the Comfy Cloud API key environment variable from `COMFY_API_KEY` to `COMFY_CLOUD_API_KEY` to maintain consistency with other workspace plugins that retrieve secrets from GNOME Keyring.

## Files Modified

### Python Code Files

1. **`__init__.py`**
   - Updated docstring requirement comment
   - Line: `- COMFY_CLOUD_API_KEY set for Cloud backend (not required for local backend).`

2. **`comfy_cloud_bridge.py`**
   - Updated `build_cloud_request()` function
   - Line: `api_key = environ.get("COMFY_CLOUD_API_KEY", "").strip()`
   - Updated error message
   - Line: `"COMFY_CLOUD_API_KEY is not set in Blender. Set it in Blender's environment and restart Blender before using Cloud backend."`

3. **`tests/test_bridge.py`**
   - Updated test setup environment variable
   - Updated test assertions for missing key error message
   - Updated local request test environment variables

### Documentation Files

1. **`README.md`**
   - Already updated (no changes needed)

2. **`CONTEXT.md`**
   - Already updated (no changes needed)

3. **`DEVELOPMENT.md`**
   - Added change log entry documenting the update
   - Updated version number from 1.0 to 1.1
   - Updated last updated date

## Testing

- ✓ All Python files compile successfully
- ✓ Code syntax verified
- ✓ Environment variable name consistency across all files

## Backward Compatibility

This is a **breaking change** for existing configurations. Users must:

1. Update their environment variable from `COMFY_API_KEY` to `COMFY_CLOUD_API_KEY`
2. Restart Blender for the change to take effect

Example configuration update:
```bash
# Before
export COMFY_API_KEY="your-key"

# After
export COMFY_CLOUD_API_KEY="your-key"
```

## Rationale

The workspace follows a consistent pattern for secret management:
- GIMP plugin uses `GIMP_API_KEY`
- Inkscape plugin uses `INKSCAPE_API_KEY`
- Blender plugin should use `COMFY_CLOUD_API_KEY`

All these secrets are retrieved from GNOME Keyring for secure storage and retrieval across sessions.

## Verification

To verify the update is working correctly:

1. Set the new environment variable in your shell:
   ```bash
   export COMFY_CLOUD_API_KEY="your-key"
   ```

2. Restart Blender

3. Enable the add-on in Edit > Preferences > Add-ons

4. The Cloud backend should now accept the API key without errors

## Migration Checklist

- [ ] Update `COMFY_API_KEY` to `COMFY_CLOUD_API_KEY` in shell environment
- [ ] Restart Blender
- [ ] Verify Cloud backend accepts the key
- [ ] Test workflow submission with new variable name

---

**Document Version:** 1.0  
**Last Updated:** 2026-12-30
