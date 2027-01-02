# Blender Comfy Cloud Plugin - Changelog

**Project:** Blender Comfy Cloud Dual-Backend Plugin  
**Location:** `Scripts/Blender/blender-comfy-cloud/`  
**Current Version:** 0.2.0

---

## Version 0.2.0 (2027-01-01)

### Added

- **Local ComfyUI Server URL Configuration**
  - Configurable local server URL field in UI panel
  - Default value: `http://127.0.0.1:8188`
  - Supports any loopback address (127.0.0.1, localhost, different ports)
  
- **Connection Testing**
  - Test button with checkmark icon to verify local server connectivity
  - Validates connection to `/system_stats` endpoint
  - Shows ComfyUI version on successful connection
  - Provides clear error messages for connection failures

- **Enhanced Documentation**
  - Updated `README.md` with comprehensive user guide
  - Added `CONTEXT.md` for developer guidance
  - Added `DEVELOPMENT.md` for status documentation
  - Added `DEVELOPMENT_PLAN.md` for development roadmap
  - Created `Documentation/Architecture/blender-comfy-cloud-plugin.md`
  - Created `Documentation/Development/Blender-comfy-cloud-Development-Guide.md`
  - Created `Documentation/Development/CHANGES.md` (this file)

### Changed

- **UI Panel Layout**
  - Moved Local ComfyUI Server configuration to top of panel
  - Added connection test button with checkmark icon
  - Improved status message display
  - Better organization of backend selection controls

- **Code Quality**
  - Applied Google-style docstrings to all functions and classes
  - Added comprehensive error handling
  - Improved type hints where appropriate
  - Enhanced code comments

### Fixed

- **Environment Variable Names**
  - Updated from `COMFY_API_KEY` to `COMFY_CLOUD_API_KEY` for consistency with GIMP and Inkscape plugins
  - Ensures proper integration with GNOME Keyring and other secret managers

- **Documentation Organization**
  - Moved fix documentation from `Projects/Blender/` to `Documentation/Development/`
  - Removed redundant `addon_local_config.py` (code integrated in `__init__.py`)
  - Consolidated duplicate documentation

### Removed

- **Redundant Files**
  - Deleted `addon_local_config.py` (code already in `__init__.py`)
  - Removed duplicate fix documentation

---

## Version 0.1.2 (2026-12-30)

### Fixed

- **Seed Property Range**
  - Fixed `seed` IntProperty max value from `2**63-1` to `2**31-1`
  - Resolved addon registration error due to excessive max value

### Changed

- **Documentation Updates**
  - Updated `DEVELOPMENT.md` with latest implementation details
  - Added change log entries

---

## Version 0.1.1 (2026-12-29)

### Added

- **Dual Backend Foundation**
  - Explicit backend selection (Cloud/Local) via EnumProperty
  - No automatic fallback or autodetection
  - Separate catalogs for Cloud and local workflows

- **Execution Bridge**
  - `comfy_cloud_bridge.py` with shared facade integration
  - Cloud and local backend support
  - Threaded worker for non-blocking execution
  - GLB validation and import
  - Provenance tracking

- **UI Features**
  - Workflow JSON file browser
  - Optional source image upload
  - Optional seed mapping via companion files
  - Customizable output directory
  - Status and job ID display

- **Documentation**
  - Comprehensive `README.md`
  - `CONTEXT.md` for developers
  - Test suite structure

### Changed

- **Architecture**
  - Uses `ComfyExecutionClient` facade for common operations
  - Explicit `backend="cloud"` or `backend="local"` parameter
  - No constructor network access

- **Security**
  - API key read only from environment variable
  - No credentials in UI or provenance
  - Local backend never uses Cloud API key

---

## Version 0.1.0 (2026-12-28)

### Added

- Initial plugin foundation
- Basic UI panel structure
- Cloud backend integration (prototype)

---

## Known Issues

### Testing

- [ ] Test suite needs refinement for real backend testing
- [ ] Mock `bpy` module requires adjustment for addon tests
- [ ] Shared client mocking in worker tests needs work

### Real-World Usage

- [ ] Not yet tested with real Comfy Cloud API
- [ ] Not yet tested with real local ComfyUI server
- [ ] Real GLB import verification pending
- [ ] Performance testing with large workflows needed
- [ ] Error handling with real backend failures needs testing

### Limitations

- GLB-only output (other formats downloaded but not imported)
- No auto-save of `.blend` projects
- No local cancellation (server-wide interrupt only)
- Editor format workflows rejected
- Threaded execution (status updates via timer)

---

## Implementation Timeline

- **2026-12-28**: Initial foundation (v0.1.0)
- **2026-12-29**: Dual backend foundation (v0.1.1)
- **2026-12-30**: Seed property fix, env var update (v0.1.2)
- **2027-01-01**: Local server URL config, documentation overhaul (v0.2.0)

---

## Dependencies

### External

- **Blender**: 4.2+ with glTF importer
- **Comfy Cloud API**: https://cloud.comfy.org (Cloud backend only)
- **Local ComfyUI**: Loopback server at configurable URL

### Internal

- `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`
- `Scripts/Common/comfy-cloud-client/comfy_execution_client.py`
- `Scripts/Common/comfy-cloud-client/local_comfyui_client.py`

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `AI_WORKSPACE` | Yes | Path to AI workspace directory |
| `COMFY_CLOUD_API_KEY` | No (Cloud only) | Comfy Cloud API key |

---

## Quick Start

### Installation

1. Enable addon in Blender: Edit > Preferences > Add-ons > Install
2. Select `Scripts/Blender/blender-comfy-cloud/` directory or ZIP
3. Enable "Comfy Cloud Dual-Backend" in add-ons list
4. Set environment variables:
   ```bash
   export AI_WORKSPACE="/path/to/AI-Workspace"
   export COMFY_CLOUD_API_KEY="your-key"  # Optional
   ```

### Usage

1. Open 3D View and press N to open sidebar
2. Click "Comfy Cloud" panel
3. Configure local server URL (default: http://127.0.0.1:8188)
4. Test connection with checkmark button
5. Select backend (Cloud or Local)
6. Choose workflow JSON file
7. Optionally add source image and seed
8. Click "Run Job"
9. Monitor status and import GLB when complete

---

**Document Version:** 1.0  
**Last Updated:** 2027-01-01  
**Next Review:** TBD
