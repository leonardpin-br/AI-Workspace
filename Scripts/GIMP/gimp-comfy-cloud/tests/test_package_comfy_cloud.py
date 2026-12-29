"""Offline integrity tests for the self-contained GIMP plugin archive."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from package_comfy_cloud import (  # noqa: E402
    PACKAGE_DIRECTORY,
    PACKAGE_FILES,
    PACKAGE_INPUTS,
    SHARED_DESTINATION,
    SHARED_SOURCE,
    build_package,
)

WORKSPACE = Path(__file__).resolve().parents[4]
PLUGIN_DIR = Path(__file__).resolve().parents[1]
DUAL_BACKEND_RUNTIME_FILES = (
    "comfy_execution_client.py",
    "comfy_local_client.py",
)


class PackageTests(unittest.TestCase):
    def build(self, directory: str) -> Path:
        """Build the complete archive in a new test-owned destination."""
        destination = Path(directory) / "plugin.zip"
        digest = build_package(WORKSPACE, destination)
        self.assertTrue(destination.is_file())
        self.assertGreater(destination.stat().st_size, 0)
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        return destination

    def test_manifest_paths_and_shared_runtime_match_canonical_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = self.build(directory)
            with zipfile.ZipFile(destination) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(
                    archive.namelist(),
                    [
                        f"{PACKAGE_DIRECTORY}/{name}"
                        for name in PACKAGE_FILES
                    ],
                )
                for name in DUAL_BACKEND_RUNTIME_FILES:
                    self.assertEqual(
                        archive.read(f"{PACKAGE_DIRECTORY}/{name}"),
                        (PLUGIN_DIR / name).read_bytes(),
                    )
                for name in archive.namelist():
                    member = PurePosixPath(name)
                    self.assertFalse(member.is_absolute())
                    self.assertNotIn("..", member.parts)
                for source, archive_name in PACKAGE_INPUTS:
                    with self.subTest(archive_name=archive_name):
                        self.assertEqual(
                            archive.read(f"{PACKAGE_DIRECTORY}/{archive_name}"),
                            (WORKSPACE / source).read_bytes(),
                        )
                self.assertEqual(
                    archive.read(f"{PACKAGE_DIRECTORY}/{SHARED_DESTINATION}"),
                    (WORKSPACE / SHARED_SOURCE).read_bytes(),
                )

    def test_existing_destination_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "existing.zip"
            destination.write_bytes(b"existing deliverable")

            with self.assertRaises(FileExistsError):
                build_package(WORKSPACE, destination)

            self.assertEqual(destination.read_bytes(), b"existing deliverable")

    def test_extracted_adapter_imports_bundled_runtime_without_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = self.build(directory)
            extraction = Path(directory) / "installed"
            with zipfile.ZipFile(destination) as archive:
                archive.extractall(extraction)
            plugin_directory = extraction / PACKAGE_DIRECTORY
            code = (
                "import os, sys; "
                f"sys.path.insert(0, {str(plugin_directory)!r}); "
                "os.environ.pop('AI_WORKSPACE', None); "
                "import comfy_cloud; "
                "assert comfy_cloud._shared.__file__ == "
                f"{str(plugin_directory / SHARED_DESTINATION)!r}; "
                "client = comfy_cloud.ComfyCloudClient('offline-test-key'); "
                "assert client._shared.__class__.__module__ == 'comfy_cloud_shared'; "
                "local = comfy_cloud.ComfyExecutionAdapter('local'); "
                "assert local._execution._client.__class__.__module__ == "
                "'comfy_local_client'; "
                "print('isolated package import passed')"
            )
            environment = os.environ.copy()
            environment.pop("AI_WORKSPACE", None)
            environment["PYTHONDONTWRITEBYTECODE"] = "1"
            result = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=directory,
                env=environment,
                capture_output=True,
                check=False,
                text=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("isolated package import passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
