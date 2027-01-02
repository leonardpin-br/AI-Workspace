> **Historical instructions.** These steps record a specific proposed/manual attempt and do not authorize a new run. Confirm the outcome in the linked validation or ingestion evidence before further work.

# Manual instructions — raster-layer-photo-002 / input r01

**User-run proposal:** the user will perform the manual run. This document authorizes no agent submission. No current charge estimate was obtained; missing is not zero. Check current Cloud exposure before running.

## 1. Preserve the workflow and previous attempt

- Use the existing `gimp-krita-flux3-klein-text-to-image.workflow.v1` Cloud workflow.
- **Do not save these temporary graph/control changes over the original local or Cloud workflow.**
- Keep r00 and its validation/recovered-graph records unchanged.
- Exact machine-readable proposal: `Documentation/Benchmarks/raster-layer-photo-002.input-generation.proposal.v2.json`.

## 2. Graph/control setup

1. Keep the **Resolution Selector** width and height outputs disconnected, as they were for r00.
2. In **Empty Flux 2 Latent** (`18:6`), set width **1600**, height **1200**, batch size **1**.
3. In **If/Else Switch** (`18:16`), set **switch = false**. This bypasses TextGenerateV2 so the exact prompt below goes directly from Text (Multiline) to positive conditioning. r00 had this switch enabled.
4. Put the positive prompt in **Text (Multiline)** (`18:17`).
5. Put the negative prompt in **Negative Prompt** (`18:5`).
6. In **KSampler** (`18:7`), use:
   - Random seed: **off**
   - Seed: **20261226** (deliberately changed from r00)
   - Steps: **50**
   - CFG: **3.5**
   - Sampler: **euler**
   - Scheduler: **simple**
   - Denoise: **1.0**

## 3. Positive prompt

```text
Photorealistic outdoor editorial photograph, landscape 4:3 composition. Exactly one person anywhere in the entire image: one adult cyclist riding one red road bicycle from left to right on a winding park path, positioned slightly right of center. No other people appear in the foreground, midground, or distant background. The rider and bicycle are complete and uncropped by the image frame, with both wheels present and recognizable. The rider has shoulder-length curly dark hair with fine individual strands, medium-brown skin, and a calm face in three-quarter view facing right and turned slightly toward the camera, not a pure side profile. The rider wears a mustard-yellow jacket and dark trousers. Place one single mature tree in the left-center foreground immediately beside the cyclist, with its textured trunk directly in front of the bicycle's rear wheel. The trunk must cover a narrow vertical portion of the rear wheel, creating unmistakable partial occlusion, while the remaining rear wheel and the entire front wheel stay visible. The tree does not cover the rider's face or body. One blank untreated wooden information sign on two posts stands separately in the lower-left foreground, with no writing or symbols. The background contains grass, the winding gravel path, shrubs, distant trees without people, low hills, and a pale blue sky with a few soft clouds. Natural soft late-afternoon daylight, moderate depth of field with the rider and foreground objects sharp and the background still readable, realistic anatomy, bicycle spokes, materials, and contact shadows. Clear spatial separation and realistic overlap between foreground and background, no motion blur.
```

SHA-256: `687f154b4d4c4c9979b31abe10f92d8135cb50b23aaa79bdd994aafc1c32bf71`

## 4. Negative prompt

```text
extra people, second person, distant person, people in background, pedestrians, walkers, joggers, extra bicycles, duplicated rider, extra limbs, malformed hands, missing wheels, additional wheels, cropped rider, cropped wheels, fully visible unoccluded rear wheel, tree behind bicycle, tree far from bicycle, pure side profile, text, letters, numbers, logos, watermark, caption, poster, collage, illustration, painting, cartoon, 3D render, plastic skin, oversaturated colors, harsh backlight, silhouette, motion blur, extreme bokeh, fog, smoke, transparent objects, fisheye, tilted frame
```

SHA-256: `d030181dbf496b156c2063a3c2bc086bc760996c232e950405aa1d47235ebb82`

## 5. Run once and preserve the result

- Manually queue **one** run only after checking its current Cloud charge/exposure.
- Do not automatically retry a failed or ambiguous run.
- Save the individual PNG as:
  `Exports/GIMP/P3/raster-layer-photo-002/input-generation/flux3-klein/r01/raster-layer-photo-002.input-generation.flux3-klein.r01.png`
- A ZIP is optional when the individual PNG is saved directly. If retained, name it `raster-layer-photo-002.input-generation.flux3-klein.r01.zip` in the same directory.
- Preserve the original Cloud export filename and embedded PNG metadata.
- Supply the run ID, workflow ID, status, submitted time, elapsed time, credit usage, and export location when available. Unknown fields will remain null rather than inferred.

## 6. Acceptance boundary

Do not run Nano Banana 3 or Seedream yet. I will check all gates, including exactly one person anywhere, three-quarter face, and unmistakable tree/rear-wheel occlusion. Only an input passing every gate may be copied exclusively to `Assets/Images/raster-layer-photo-002.input.v1.png` and frozen. A failed r01 remains a rejected attempt; the gates will not be weakened to match it.
