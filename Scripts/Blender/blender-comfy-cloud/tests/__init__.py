"""Test suite for Blender Comfy Cloud dual-backend plugin."""

from __future__ import annotations

import sys
import unittest

from . import test_addon, test_bridge


def load_tests(loader: unittest.TestLoader, module: unittest.Module) -> unittest.TestSuite:
    """Load all test modules."""
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromModule(test_addon))
    suite.addTests(loader.loadTestsFromModule(test_bridge))
    return suite


if __name__ == "__main__":
    unittest.main()
