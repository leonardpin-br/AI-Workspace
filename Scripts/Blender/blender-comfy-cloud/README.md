# Blender Comfy Cloud add-on project

## Purpose

This project contains the Blender 4.2+ add-on for explicitly selected Comfy Cloud or local ComfyUI execution. It generates starting assets for review; it does not replace conventional modeling, retopology, UV, material, lighting, or rendering work.

## Distribution boundary

`blender_comfy_cloud/` is both the importable Python package and the complete source directory for the distributable ZIP. It contains every runtime module required by the add-on. The hyphenated outer project directory is **not** the directory to install.

Package the contents so the ZIP has this layout:

```text
blender_comfy_cloud/
├── __init__.py
├── comfy_cloud_bridge.py
├── comfy_cloud_client.py
├── comfy_execution_client.py
├── local_comfyui_client.py
└── README.md
```

Do not include `__pycache__/`, `.pyc` files, test output, credentials, development records, or the outer project directory in the ZIP.

## Documentation map

| Document | Responsibility |
|---|---|
| [Add-on user guide](blender_comfy_cloud/README.md) | ZIP creation, installation, configuration, operation, and troubleshooting |
| [Architecture](../../../Documentation/Architecture/blender-comfy-cloud-plugin.md) | Runtime components, package boundary, and behavioral contracts |
| [Development guide](../../../Documentation/Development/blender-comfy-cloud-development-guide.md) | Setup, maintenance, vendored-client synchronization, and release procedure |
| [Testing guide](../../../Documentation/Development/blender-comfy-cloud-testing-guide.md) | Offline checks and target-environment acceptance procedures |
| [Current status](../../../Documentation/Development/blender-comfy-cloud-status.md) | Implemented scope and unaccepted gates |
| [Changelog](../../../Documentation/Development/blender-comfy-cloud-changelog.md) | Release chronology |
| [Application plan](../../../Documentation/Workflows/blender-development-plan.md) | Future Blender workflow milestones; not completion evidence |
| [Shared integration architecture](../../../Documentation/Architecture/comfy-cloud-integration.md) | Cross-application backend, security, and provenance contracts |

## Local checks

From this project directory, with `AI_WORKSPACE` set to the workspace root:

```bash
bash -n test_addon.sh
bash test_addon.sh
```

The runner performs syntax, package-import, package-content, documentation, and static source checks. It is not a unit-test suite and does not establish Blender UI, backend execution, or generated-asset acceptance.
