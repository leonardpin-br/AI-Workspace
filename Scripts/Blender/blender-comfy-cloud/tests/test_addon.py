"""Import the add-on entry point outside Blender using a minimal bpy mock."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest


class AddonImportTests(unittest.TestCase):
    """Verify registration declarations without requiring a Blender process."""

    def test_entry_point_imports_with_mocked_bpy(self):
        bpy = types.ModuleType("bpy")
        bpy.types = types.SimpleNamespace(
            Operator=type("Operator", (), {}),
            Panel=type("Panel", (), {}),
            PropertyGroup=type("PropertyGroup", (), {}),
        )
        props = types.ModuleType("bpy.props")
        props.BoolProperty = lambda **_kwargs: None
        props.IntProperty = lambda **_kwargs: None
        props.StringProperty = lambda **_kwargs: None
        bpy.props = props
        old_bpy = sys.modules.get("bpy")
        old_props = sys.modules.get("bpy.props")
        sys.modules["bpy"] = bpy
        sys.modules["bpy.props"] = props
        module_name = "blender_comfy_cloud_test_package"
        path = Path(__file__).resolve().parents[1] / "__init__.py"
        spec = importlib.util.spec_from_file_location(
            module_name,
            path,
            submodule_search_locations=[str(path.parent)],
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
            self.assertEqual(module.bl_info["blender"], (4, 2, 0))
            self.assertEqual(module.COMFY_PT_panel.bl_category, "Comfy Cloud")
            self.assertFalse(hasattr(module.ComfyCloudProperties, "api_key"))
            # Verify backend property exists
            self.assertTrue(hasattr(module.ComfyCloudProperties, "backend"))
            # Verify backend is EnumProperty with cloud/local options
            self.assertEqual(
                module.ComfyCloudProperties.backend.items[0][0], "cloud"
            )
            self.assertEqual(
                module.ComfyCloudProperties.backend.items[1][0], "local"
            )
        finally:
            sys.modules.pop(module_name, None)
            if old_bpy is None:
                sys.modules.pop("bpy", None)
            else:
                sys.modules["bpy"] = old_bpy
            if old_props is None:
                sys.modules.pop("bpy.props", None)
            else:
                sys.modules["bpy.props"] = old_props


if __name__ == "__main__":
    unittest.main()
