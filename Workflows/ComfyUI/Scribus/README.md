# Scribus workflow candidates

`nano-banana-3-text-to-image.api.v1.json` is an **independently authored API-format** Nano Banana 3 editorial-image graph associated with official template `api_nano_banana_pro_3_t2i`. It does not claim an official-download source sidecar. The manifest records format `comfyui-api-json`, bytes, SHA-256, `api-node-input-v1`, and `not-executed`.

Its sibling `nano-banana-3-text-to-image.api.options.v1.json` uses the Scribus Scripter adapter’s distinct contract: top-level `prompt` and `seed` map to `{"node":"5","input":"prompt"}` and `{"node":"5","input":"seed"}`. Its `metadata` object records model and purpose. This `node`/`input` form is intentionally different from the Inkscape/Blender `node_id` contract. Manual editor `.options.v1.json` files are not API companions.

No Cloud run is authorized or implied. Scribus consumes reviewed assets rather than directly executing generated layout or scripts. Every image needs editorial, effective-DPI, crop, color, font, and preflight review before publication.

See the [Scribus plan](../../../Documentation/Workflows/scribus-development-implementation-plan.md) and [shared policy](../Shared/README.md).
