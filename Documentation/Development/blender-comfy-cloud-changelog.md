---
type: historical
status: active
updated: 2027-01-01
---

# Blender Comfy Cloud Plugin - Changelog

**Project:** Blender Comfy Cloud Dual-Backend Plugin  
**Location:** `Scripts/Blender/blender-comfy-cloud/`  
**Latest documented version:** 0.2.1

---

## Version 0.2.1 (2027-01-01)

### Added

- Visible **Execution backend** selector in the Blender panel.
- Backend-switching instructions in the add-on README.

### Changed

- Local server URL and connection-test controls remain visible for both backends; the connection-test control is disabled when Cloud is selected.

### Validation limits

- Syntax validation was recorded; real Cloud/local execution and interactive UI acceptance remained pending.
- Claims of session persistence and production readiness require separate acceptance evidence.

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
  - Created the central Blender development guide
  - Created the central Blender changelog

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
