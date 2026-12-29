# Blender development and implementation plan

**Goal:** turn authorized Hunyuan3D or other generated assets into inspected, editable `.blend` content without treating a generated mesh as production-ready by default.

The [development roadmap](../Development/development-plan.md) places shared-client integration in the future plugin phase. It is not a prerequisite for P0 inventory or the controlled P1 manual pilot, and no Blender plugin, shared-client migration, or local execution is claimed here. Select a local/open-weight 3D route separately if local evaluation is later approved; hosted Hunyuan3D partner graphs are not local equivalents.

## Development priorities

- **P0:** Pin the Hunyuan3D 3.6 image-to-model editor/save snapshot; record that its demo input is not locally bundled. Define unit scale, facing, collection naming, texture handling, and mesh-health gates.
- **P1:** Manually import the template in Cloud UI, supply an authorized front view, and review optional views, geometry/normal mode, texture size, PBR, baked lighting, and approximate face count before seeking run approval.
- **P2:** Implement GLB/OBJ import into a new collection; verify world bounds, ground placement, orientation, UVs, materials, textures, and topology. Preserve unrelated scene content and the original download.
- **P3:** Compare single-view versus multiview and geometry versus textured outputs on representative objects. Measure actual topology/material quality and cleanup effort, not just render appeal.

## Implementation handoff

1. Inspect the current scene and create a target collection; never replace an arbitrary active object.
2. Import the verified GLB/OBJ, normalize real-world size and orientation, and place it intentionally relative to ground/origin.
3. Pack or deliberately link textures according to project policy; verify color spaces, normal maps, metallic/roughness, and baked-lighting choice.
4. Inspect nonmanifold/boundary geometry, loose vertices, normals, polygon count, UV coverage, scale, and rear/occluded surfaces. Keep remediation non-destructive where practical.
5. Save the authorized `.blend`, render preview views, export only requested derivatives, and record source/output/job lineage.

## Acceptance tests

- Asset opens with expected meshes and textures, no missing external resources, plausible scale/orientation, and correct material assignment.
- Silhouette and hidden-side geometry meet the task; declared face count is checked against actual mesh statistics.
- No destructive change to unrelated objects, collections, lights, cameras, or animation; `.blend` reopens.
- Preview renders expose obvious defects; known geometry/UV limitations are recorded rather than hidden by lighting.
- Demo input was replaced only with an authorized asset, and no paid run is claimed without an owned successful job.
