# Blender Comfy Cloud Dual-Backend Plugin - Development Plan

**Status:** Stage 1 Foundation Complete  
**Date:** 2027-01-01  
**Author:** AI Workspace Developer

---

## Overview

This document outlines the development plan for the Blender Comfy Cloud dual-backend plugin, which allows users to generate 3D assets via either Comfy Cloud (hosted API) or local ComfyUI (loopback server) with explicit backend selection.

## Architecture Principles

### 1. Dual Backend Execution
- **Explicit selection required**: Users must choose between "Comfy Cloud" and "ComfyUI Local"
- **No automatic fallback**: Local failures remain local failures; never convert to Cloud
- **Separate catalogs**: Cloud and local workflows are independent
- **Shared facade**: Uses `ComfyExecutionClient` for common execution operations

### 2. Non-Destructive Workflow
- Generated assets imported into a new "AI Generated" collection
- Existing scene content is preserved
- User's `.blend` project is never auto-saved
- All operations are reversible via Blender's undo system

### 3. Security and Privacy
- API keys read only from environment variables
- No credentials in UI, provenance, or logs
- Local execution uses loopback-only URLs
- Trusted source validation for imported assets

---

## Stage 1: Foundation (COMPLETE)

### Completed Features

#### 1. Plugin Infrastructure
- [x] Main UI panel in 3D View sidebar
- [x] Backend selection dropdown (Cloud/Local)
- [x] Workflow JSON file browser
- [x] Optional source image upload
- [x] Optional seed mapping via companion files
- [x] Customizable output directory
- [x] Local server URL configuration
- [x] Connection test button for local backend
- [x] Status and job ID display

#### 2. Execution Bridge
- [x] Shared `ComfyExecutionClient` facade integration
- [x] Cloud backend submission
- [x] Local backend submission
- [x] Threaded worker for non-blocking execution
- [x] Job status polling
- [x] GLB validation and import
- [x] Provenance tracking (credential-free)

#### 3. UI Features
- [x] Local ComfyUI Server URL field
- [x] Test connection button with checkmark icon
- [x] Backend status display
- [x] Run and cancel operators
- [x] Status message display
- [x] Job ID display

#### 4. Documentation
- [x] Comprehensive README.md
- [x] CONTEXT.md for developers
- [x] DEVELOPMENT.md (this file)
- [x] Environment variable documentation

#### 5. Testing
- [x] Test suite structure created
- [x] Offline unit tests defined
- [x] Mocking strategies documented

---

## Stage 2: Workflow Implementation (NEXT)

### Priority Workflows

#### 1. Image-to-3D Generation
- **Purpose**: Generate starting mesh from a single reference image
- **Input**: PNG/JPEG/WEBP image file
- **Output**: GLB 3D model
- **Validation**: Topology, scale, UVs, materials
- **Status**: Not yet implemented

#### 2. Text-to-3D Generation
- **Purpose**: Generate starting mesh from text prompt
- **Input**: Text prompt
- **Output**: GLB 3D model
- **Validation**: Same as image-to-3D
- **Status**: Not yet implemented

#### 3. Multi-View Reconstruction
- **Purpose**: Reconstruct 3D model from multiple 2D images
- **Input**: 2-8 reference images
- **Output**: GLB 3D model
- **Validation**: Geometry consistency, scale, UVs
- **Status**: Not yet implemented

#### 4. Texture Generation
- **Purpose**: Create surface textures for existing models
- **Input**: 3D model or texture parameters
- **Output**: Texture maps (PNG/JPG)
- **Status**: Not yet implemented

#### 5. Material Generation
- **Purpose**: Develop PBR materials for 3D assets
- **Input**: Material parameters or reference images
- **Output**: glTF materials
- **Status**: Not yet implemented

---

## Stage 3: Advanced Features (FUTURE)

### Advanced Workflows

1. **Depth Extraction**
   - Extract depth maps from images for 3D generation

2. **Object Segmentation**
   - Generate segmented masks for object isolation

3. **Environment Creation**
   - Procedural environment/background generation

4. **Lighting-Reference Workflows**
   - Generate lighting setups from reference images

5. **Video-to-3D**
   - Extract 3D structure from video sequences

6. **Scene Variations**
   - Generate multiple variations of a base model

---

## Technical Requirements

### Blender
- Minimum version: 4.2
- Required features: Built-in glTF/glTF-IO importer

### Shared Dependencies
- `Scripts/Common/comfy-cloud-client/comfy_cloud_client.py`
- `Scripts/Common/comfy-cloud-client/comfy_execution_client.py`
- `Scripts/Common/comfy-cloud-client/local_comfyui_client.py`

### Environment Variables
- `AI_WORKSPACE`: Path to AI workspace directory
- `COMFY_CLOUD_API_KEY`: Required for Cloud backend only

### API Format
- Workflows must be in API format (object keyed by node ID)
- Editor format (array with metadata) is rejected
- Companion files for seed mapping supported

---

## Development Guidelines

### Workspace Conventions
- **Scripts**: `$AI_WORKSPACE/Scripts/Blender/`
- **Exports**: `$AI_WORKSPACE/Exports/Blender/`
- **Workflows**: `$AI_WORKSPACE/Workflows/Comfy-Cloud/Blender/`

### Code Standards
- Follow PEP 8 for Python code
- Use Google-style docstrings
- Type hints where appropriate
- Comprehensive error handling
- Idempotent operations

### Testing Requirements
- Offline unit tests pass
- Mock `bpy` module for addon tests
- Mock shared client for bridge tests
- Test workflow validation
- Test GLB validation
- Test worker lifecycle
- Test cancellation behavior

---

## Implementation Timeline

### Week 1: Foundation (COMPLETE)
- Plugin infrastructure
- Execution bridge
- UI implementation
- Documentation

### Week 2-3: Workflow Implementation
- Image-to-3D workflow
- Text-to-3D workflow
- Multi-view reconstruction workflow
- Texture generation workflow

### Week 4-5: Advanced Features
- Material generation
- Depth extraction
- Object segmentation
- Environment creation

### Week 6+: Testing and Refinement
- Comprehensive testing
- Performance optimization
- Edge case handling
- User documentation

---

## Known Limitations

1. **GLB-only output**: Only `.glb` files are imported; other formats are downloaded but not imported
2. **No auto-save**: The add-on never auto-saves your `.blend` project
3. **No local cancellation**: ComfyUI's `/interrupt` is server-wide, not job-scoped
4. **Editor format rejected**: Only API-format workflows are accepted
5. **Threaded execution**: Job status updates via timer; not real-time

---

## Production Readiness Checklist

- [x] Dual backend selection implemented
- [x] Workflow validation (API format)
- [x] Source image upload
- [x] Seed mapping via companion files
- [x] GLB import into new collection
- [x] Provenance tracking
- [x] Threaded execution (non-blocking UI)
- [x] Cooperative cancellation (Cloud only)
- [ ] Tested with real Comfy Cloud API
- [ ] Tested with real local ComfyUI server
- [ ] Real GLB import verification
- [ ] Performance testing with large workflows
- [ ] Error handling with real backend failures
- [ ] Stage 2 workflows implemented
- [ ] Stage 3 workflows implemented

---

## References

- [Architecture Document](../Architecture/comfy-cloud-integration.md)
- [GIMP Plugin Architecture](../Architecture/gimp-comfy-cloud-plugin.md)
- [Local Integration Status](../Development/local-comfyui-integration.md)
- [Comfy Cloud Integration](../Development/COMFY_LOCAL_SERVER_FIX.md)

---

**Document Version:** 1.0  
**Last Updated:** 2027-01-01  
**Next Review:** TBD
