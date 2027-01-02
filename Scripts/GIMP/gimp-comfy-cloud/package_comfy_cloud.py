#!/usr/bin/env python3
"""Build the self-contained GIMP Comfy Cloud installation archive."""

from __future__ import annotations

import argparse
import hashlib
import os
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

PACKAGE_DIRECTORY = "gimp-comfy-cloud"
PLUGIN_FILES = (
    "gimp-comfy-cloud.py",
    "comfy_cloud.py",
    "comfy_execution_client.py",
    "comfy_local_client.py",
    "workflows.py",
    "modern_workflows.py",
    "history.py",
    "native_results.py",
    "workflows.json",
    "workflow.json",
    "workflow-fast.json",
    "README.md",
)
SHARED_SOURCE = (
    Path("Scripts") / "Common" / "comfy-cloud-client" / "comfy_cloud_client.py"
)
SHARED_DESTINATION = "comfy_cloud_shared.py"
PACKAGE_INPUTS = tuple(
    (Path("Scripts") / "GIMP" / PACKAGE_DIRECTORY / filename, filename)
    for filename in PLUGIN_FILES
) + ((SHARED_SOURCE, SHARED_DESTINATION),)
PACKAGE_FILES = PLUGIN_FILES + (SHARED_DESTINATION,)


def build_package(workspace: Path, destination: Path) -> str:
    """Create a new ZIP without overwriting an existing destination.

    Args:
        workspace: Absolute AI-Workspace root.
        destination: New ZIP pathname.

    Returns:
        The archive's SHA-256 digest in hexadecimal.

    Raises:
        FileNotFoundError: A required package input is missing.
        FileExistsError: The destination already exists.
        NotADirectoryError: The source package directory is missing.
        ValueError: The workspace is not a directory.
        OSError: A file cannot be read or written.
        zipfile.BadZipFile: The completed archive fails integrity checking.
    """
    if not workspace.is_dir():
        raise ValueError(f"AI_WORKSPACE is not a directory: {workspace}")

    source = workspace / "Scripts" / "GIMP" / PACKAGE_DIRECTORY
    if not source.is_dir():
        raise NotADirectoryError(f"Plugin source directory is missing: {source}")

    inputs = tuple(
        (workspace / source_path, destination_name)
        for source_path, destination_name in PACKAGE_INPUTS
    )
    for path, _destination_name in inputs:
        if not path.is_file():
            raise FileNotFoundError(f"Required package file is missing: {path}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        # Exclusive creation prevents accidental replacement of a prior deliverable.
        with destination.open("xb") as output:
            created = True
            with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
                for path, destination_name in inputs:
                    # Fixed timestamps make unchanged inputs produce identical archives.
                    info = zipfile.ZipInfo(
                        f"{PACKAGE_DIRECTORY}/{destination_name}", (1980, 1, 1, 0, 0, 0)
                    )
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.create_system = 3
                    info.external_attr = stat.S_IMODE(path.stat().st_mode) << 16
                    archive.writestr(info, path.read_bytes())

        with zipfile.ZipFile(destination) as archive:
            expected = [f"{PACKAGE_DIRECTORY}/{name}" for name in PACKAGE_FILES]
            if archive.namelist() != expected:
                raise ValueError("ZIP contents do not match the package manifest")
            corrupt = archive.testzip()
            if corrupt is not None:
                raise zipfile.BadZipFile(f"Corrupt ZIP member: {corrupt}")
            for name in archive.namelist():
                member = PurePosixPath(name)
                if member.is_absolute() or ".." in member.parts:
                    raise ValueError(f"Unsafe ZIP member path: {name}")

        return hashlib.sha256(destination.read_bytes()).hexdigest()
    except Exception:
        # Only remove a partial file created by this invocation.
        if created:
            destination.unlink(missing_ok=True)
        raise


def main() -> int:
    """Parse arguments, build one package, and print its verification details."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        help="new ZIP path (default: AI_WORKSPACE/Exports/GIMP/gimp-comfy-cloud.zip)",
    )
    args = parser.parse_args()

    workspace_value = os.environ.get("AI_WORKSPACE")
    if not workspace_value:
        parser.error("AI_WORKSPACE is not configured")
    workspace = Path(workspace_value).expanduser().resolve()
    destination = args.output
    if destination is None:
        destination = workspace / "Exports" / "GIMP" / f"{PACKAGE_DIRECTORY}.zip"
    destination = destination.expanduser().resolve()

    try:
        digest = build_package(workspace, destination)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"Packaging failed: {error}", file=sys.stderr)
        return 1

    print(f"Created: {destination}")
    print(f"Size: {destination.stat().st_size} bytes")
    print(f"SHA-256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
