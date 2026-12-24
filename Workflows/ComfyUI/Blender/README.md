# Blender workflow snapshots and API graphs

- `hunyuan3d-3-6-image-to-model.workflow.v1.json` is the official **editor/save** graph for manual Cloud UI import. It retains `hunyuan3d-3-6-image-to-model.options.v1.json` (`manual-cloud-ui`) and its official source sidecar.
- `hunyuan3d-3-6-image-to-model.api.v1.json` is the independently authored **API** graph. Its distinct adapter companion is `hunyuan3d-3-6-image-to-model.api.options.v1.json`: top-level `source_image` maps to `{"node_id":"2","input":"image"}` and `seed` to `{"node_id":"3","input":"seed"}`, with no wrapper or embedded values.

Both are validated locally and **not executed**. The API graph’s `placeholder.png` is unresolved: replace it through the companion mapping with an authorized uploaded input name before any submission. Do not reuse the editor companion for API overrides.

Review normal versus geometry mode, approximate face count, texture resolution, PBR maps, and baked lighting before approval. Outputs can include GLB/OBJ and texture/material images. On import, create a new Blender collection, verify bounds/scale/orientation, textures, UVs, and topology, and render inspection views. A generated GLB is not automatically production-ready.

See the [Blender plan](../../../Documentation/Workflows/blender-development-implementation-plan.md) and [shared policy](../Shared/README.md).
