#!/usr/bin/env bash
# Run host-side static and package checks; no Blender or backend is required.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_DIR="${SCRIPT_DIR}/blender_comfy_cloud"

printf '%s\n' 'Blender Comfy Cloud: static and host-side package checks'
printf '%s\n' 'These checks are not unit tests or Blender/backend acceptance.'

python3 - "${SCRIPT_DIR}" <<'PY'
"""Check package contents, syntax, imports, and selected static contracts."""

import ast
from pathlib import Path
import sys
from types import ModuleType

project = Path(sys.argv[1]).resolve()
package = project / "blender_comfy_cloud"
required = {
    "__init__.py",
    "comfy_cloud_bridge.py",
    "comfy_cloud_client.py",
    "comfy_execution_client.py",
    "local_comfyui_client.py",
    "README.md",
}

actual = {path.name for path in package.iterdir() if path.is_file()}
if actual != required:
    raise AssertionError(
        f"Package payload mismatch: missing={sorted(required - actual)}, "
        f"unexpected={sorted(actual - required)}"
    )
if not (project / "README.md").is_file():
    raise AssertionError("Project README.md is missing")
print(f"PASS: exact six-file package payload and documentation: {package}")

for source in sorted(package.glob("*.py")):
    compile(source.read_text(encoding="utf-8"), str(source), "exec")
    print(f"PASS: Python syntax: {source.name}")

facade_path = package / "comfy_execution_client.py"
facade_tree = ast.parse(facade_path.read_text(encoding="utf-8"))
relative_imports = {
    (node.module, node.level)
    for node in ast.walk(facade_tree)
    if isinstance(node, ast.ImportFrom)
}
for module in ("comfy_cloud_client", "local_comfyui_client"):
    if (module, 1) not in relative_imports:
        raise AssertionError(f"Facade must use a package-relative import for {module}")
print("PASS: facade transport imports are package-relative")

# Load package children without executing bpy-dependent __init__.py. This checks
# self-contained host-side imports, not Blender registration or UI acceptance.
sys.dont_write_bytecode = True
package_stub = ModuleType("blender_comfy_cloud")
package_stub.__path__ = [str(package)]
package_stub.__package__ = "blender_comfy_cloud"
sys.modules["blender_comfy_cloud"] = package_stub

from blender_comfy_cloud import comfy_cloud_bridge as bridge
from blender_comfy_cloud.comfy_execution_client import ComfyExecutionClient

facade = bridge.bootstrap_client({})
if facade.ComfyExecutionClient is not ComfyExecutionClient:
    raise AssertionError("Bridge did not return the packaged execution facade")
cloud = ComfyExecutionClient(backend="cloud", api_key="offline-check-only")
local = ComfyExecutionClient(
    backend="local", local_base_url="http://127.0.0.1:8188"
)
if cloud.backend != "cloud" or local.backend != "local":
    raise AssertionError("Explicit facade backend selection failed")
print("PASS: packaged bridge/facade/transports import without Scripts/Common")
print("PASS: bootstrap and explicit client construction perform no network request")

addon_source = (package / "__init__.py").read_text(encoding="utf-8")
bridge_source = (package / "comfy_cloud_bridge.py").read_text(encoding="utf-8")
for token in ("bl_info", "def register()", "def unregister()"):
    if token not in addon_source:
        raise AssertionError(f"Missing add-on source contract: {token}")
for token in ('"cloud", "Comfy Cloud', '"local", "Local'):
    if token not in addon_source:
        raise AssertionError(f"Missing backend source contract: {token}")
if "ComfyExecutionClient" not in bridge_source:
    raise AssertionError("Bridge does not reference the packaged execution facade")
print("PASS: selected registration and backend source contracts are present")

print("PASS: all host-side checks completed")
print("NOT RUN: unit tests, bpy registration, Blender UI, backends, ZIP, or GLB import")
PY
