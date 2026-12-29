# Workflow libraries

Workflow graphs are separated by their intended execution backend. A graph stored on this computer is not necessarily a local-ComfyUI workflow.

- [Comfy Cloud](Comfy-Cloud/README.md) — Cloud editor snapshots and Cloud API graphs, including hosted partner-model workflows. Consult its manifest for per-item execution state.
- [ComfyUI Local](ComfyUI-Local/README.md) — graphs authored and validated for the local ComfyUI server. No local model workflows are currently cataloged.

Do not move or submit a graph across these libraries without reviewing its nodes, models, inputs, output nodes, and execution policy. Cloud API format alone does not establish local compatibility, and a local model name alone does not establish that the model is installed or suitable for the available hardware.
