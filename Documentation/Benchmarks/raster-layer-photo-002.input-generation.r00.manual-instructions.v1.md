> **Historical instructions.** These steps record a specific proposed/manual attempt and do not authorize a new run. Confirm the outcome in the linked validation or ingestion evidence before further work.

# Step 2 manual instructions — raster-layer-photo-002 / input r00

**Proposal only:** this document does not authorize an agent submission or represent a charge estimate. Confirm current Cloud exposure before manually generating.

## Workflow

`gimp-krita-flux3-klein-text-to-image.workflow.v1`

Use the existing saved Cloud workflow. Do not upload a replacement or change the workflow graph.

## Controls

- Width: **1600**
- Height: **1200**
- Random seed: **off**
- Seed: **20261225**
- Steps: **50**
- CFG: **3.5**
- Sampler: **euler**
- Scheduler: **simple**

## Positive prompt

```text
Photorealistic outdoor editorial photograph, landscape 4:3 composition. Exactly one adult cyclist riding one red road bicycle from left to right on a winding park path, positioned slightly right of center, with the entire rider and both wheels visible. The rider has shoulder-length curly dark hair with fine individual strands, medium-brown skin, a calm face in three-quarter view, a mustard-yellow jacket, and dark trousers. A single mature tree in the left foreground partially occludes the bicycle's rear wheel; its textured trunk is clearly distinct from the background. One blank untreated wooden information sign on two posts stands in the lower-left foreground, with no writing or symbols. The background contains grass, the winding gravel path, shrubs, distant trees, low hills, and a pale blue sky with a few soft clouds. Natural soft late-afternoon daylight, moderate depth of field with the rider and foreground objects sharp and the background still readable, realistic anatomy, bicycle spokes, materials, and contact shadows. Clear spatial separation and realistic overlap between foreground and background, no motion blur.
```

SHA-256: `f2880ccc4bdd5ac3eb5dfa490ac2e2783f763d4d41d5200a98fcce2f9bd2b7b1`

## Negative prompt

```text
extra people, extra bicycles, duplicated rider, extra limbs, malformed hands, missing wheels, additional wheels, cropped rider, cropped wheels, text, letters, numbers, logos, watermark, caption, poster, collage, illustration, painting, cartoon, 3D render, plastic skin, oversaturated colors, harsh backlight, silhouette, motion blur, extreme bokeh, fog, smoke, transparent objects, fisheye, tilted frame
```

SHA-256: `0b36356bd0fde8cf445de7c11c23e79190bbd611e590104f186f14d57c9832ac`

## After manual generation

1. Keep the original Cloud export unchanged.
2. Rename a copy of the ZIP to `raster-layer-photo-002.input-generation.flux3-klein.r00.zip`.
3. Place it in `Exports/GIMP/P3/raster-layer-photo-002/input-generation/flux3-klein/r00/`.
4. Preserve the original `comfy-export-...` name for the run manifest.
5. Supply the run ID, status, submitted/elapsed time, credit usage, and export location when available.
6. Do not run Nano or Seedream yet. The image must first pass the input gates and be frozen as `Assets/Images/raster-layer-photo-002.input.v1.png`.

The exact gates and provenance fields are in `raster-layer-photo-002.input-generation.proposal.v1.json`.
