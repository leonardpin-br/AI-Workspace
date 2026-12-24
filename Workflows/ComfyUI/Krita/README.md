# Krita workflow candidates

No Krita-specific automation interface is assumed. Three shared GIMP/Krita editor snapshots are vendored under [`../GIMP/`](../GIMP/README.md) with `gimp-krita-` filename prefixes and suggested `GIMP-Krita | ...` Cloud library names. Import only their `.workflow.v1.json` files manually; their source/options companions are local metadata.

Begin with manual Cloud UI execution only after approval, followed by file-based import into a new `.kra` paint layer/group. These graphs are not supported by the current GIMP plugin's narrow converter and are not listed in its automatic local catalog.

Use the shared candidates for GIMP/Krita benchmarks while testing Krita color management, canvas registration, alpha, and paint-over editability. Add future Krita-specific official editor/save JSON with source/options sidecars and a manifest entry.

See the [Krita plan](../../../Documentation/Workflows/krita-development-implementation-plan.md) and [shared policy](../Shared/README.md).
