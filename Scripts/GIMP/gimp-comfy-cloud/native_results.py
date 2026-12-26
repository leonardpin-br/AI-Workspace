"""Native GIMP result naming, provenance, and collision-safe PNG export."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import struct
from typing import Any

PROVENANCE_PARASITE = "comfy-cloud-provenance"
PROVENANCE_SCHEMA = "gimp-comfy-cloud.layer-provenance.v1"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def sha256_hex(data: bytes) -> str:
    """Return the canonical lowercase SHA-256 digest of a byte string."""
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(value: dict[str, Any]) -> bytes:
    """Serialize deterministic JSON as ASCII-safe bytes without a trailing newline.

    ASCII escapes preserve JSON string values while avoiding GIMP's signed-byte
    overflow when PyGObject passes non-ASCII UTF-8 to ``Gimp.Parasite.new``.
    """
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("ascii")


def inspect_png(image_png: bytes) -> tuple[int, int, bool]:
    """Return PNG width, height, and whether its chunks declare transparency.

    Raises:
        ValueError: If the signature, IHDR, dimensions, or chunk boundaries are invalid.
    """
    if not isinstance(image_png, bytes) or not image_png.startswith(
        b"\x89PNG\r\n\x1a\n"
    ):
        raise ValueError("The result is not a PNG.")
    if len(image_png) < 33 or image_png[12:16] != b"IHDR":
        raise ValueError("The PNG has no valid IHDR header.")
    width, height = struct.unpack(">II", image_png[16:24])
    if min(width, height) < 1:
        raise ValueError("The PNG dimensions are invalid.")
    color_type = image_png[25]
    has_alpha = color_type in {4, 6}
    offset = 8
    while offset + 12 <= len(image_png):
        length = struct.unpack(">I", image_png[offset : offset + 4])[0]
        chunk_type = image_png[offset + 4 : offset + 8]
        if offset + 12 + length > len(image_png):
            raise ValueError("The PNG contains a truncated chunk.")
        has_alpha = has_alpha or chunk_type == b"tRNS"
        offset += 12 + length
        if chunk_type == b"IEND":
            return width, height, has_alpha
    raise ValueError("The PNG has no complete IEND chunk.")


def result_layer_name(job_id: str) -> str:
    """Return a compact job-linked layer label, or a legacy fallback label.

    Args:
        job_id: Cloud job identifier returned for the downloaded result.

    Returns:
        A single-line GIMP layer name bounded to 80 characters.
    """
    compact = " ".join(job_id.split())
    return f"Comfy Cloud {compact}"[:80] if compact else "Comfy Cloud"


def make_layer_provenance(
    *,
    job_id: str,
    output_filename: str,
    workflow_id: str,
    workflow_name: str,
    workflow_version: str,
    workflow_sha256: str,
    output_png_sha256: str,
    source_png_sha256: str | None,
    mask_png_sha256: str | None,
    positive_prompt: str,
    result_offset: tuple[int, int] | None,
    width: int,
    height: int,
    has_alpha: bool,
    created_at: str,
    document_path: str | None = None,
    reviewer_decision: str = "pending-native-review",
) -> dict[str, Any]:
    """Build the non-secret JSON object persisted on a generated GIMP layer.

    Source and mask hashes are nullable because text-to-image has no source pixels.
    They refer to the exact uploaded PNG bytes, not to an XCF or flattened document.
    """
    required_text = {
        "job_id": job_id,
        "output_filename": output_filename,
        "workflow_id": workflow_id,
        "workflow_name": workflow_name,
        "workflow_version": workflow_version,
        "created_at": created_at,
        "reviewer_decision": reviewer_decision,
    }
    for label, value in required_text.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Provenance {label} must be nonempty text.")
    for label, value in (
        ("workflow_sha256", workflow_sha256),
        ("output_png_sha256", output_png_sha256),
    ):
        if not isinstance(value, str) or not _SHA256.fullmatch(value):
            raise ValueError(f"Provenance {label} must be a lowercase SHA-256 digest.")
    for label, value in (
        ("source_png_sha256", source_png_sha256),
        ("mask_png_sha256", mask_png_sha256),
    ):
        if value is not None and (
            not isinstance(value, str) or not _SHA256.fullmatch(value)
        ):
            raise ValueError(f"Provenance {label} must be null or a SHA-256 digest.")
    if type(width) is not int or type(height) is not int or min(width, height) < 1:
        raise ValueError("Provenance dimensions must be positive integers.")
    if result_offset is not None and (
        not isinstance(result_offset, tuple)
        or len(result_offset) != 2
        or any(type(value) is not int for value in result_offset)
    ):
        raise ValueError("Provenance result_offset must be null or an integer pair.")

    return {
        "schema": PROVENANCE_SCHEMA,
        "job_id": job_id.strip(),
        "output_filename": output_filename,
        "workflow": {
            "id": workflow_id,
            "name": workflow_name,
            "version": workflow_version,
            "sha256": workflow_sha256,
        },
        "source_png_sha256": source_png_sha256,
        "mask_png_sha256": mask_png_sha256,
        "output_png_sha256": output_png_sha256,
        "positive_prompt": positive_prompt,
        "result_offset": list(result_offset) if result_offset is not None else None,
        "dimensions": {"width": width, "height": height},
        "has_alpha": bool(has_alpha),
        "created_at": created_at,
        "document_path": document_path,
        "reviewer_decision": reviewer_decision,
    }


def export_result_png(
    destination: Path, image_png: bytes, provenance: dict[str, Any]
) -> tuple[Path, Path]:
    """Write a new PNG and its provenance sidecar without replacing either file.

    Both destinations are checked before writing and opened in exclusive-create mode.
    A partial output created by this function is removed if a later write or byte
    verification fails. Existing files, including symlinks, are never overwritten.

    Args:
        destination: Absolute or relative new PNG path chosen by the user.
        image_png: Complete PNG bytes retained for the generated result.
        provenance: JSON-serializable provenance linked to those PNG bytes.

    Returns:
        The confirmed PNG path and its ``.provenance.json`` sidecar path.

    Raises:
        ValueError: If the destination is not a PNG or the PNG signature is invalid.
        FileExistsError: If either destination already exists.
        OSError: If the parent is unavailable or either output cannot be written.
    """
    if destination.suffix.lower() != ".png":
        raise ValueError("Choose a .png destination for the generated result.")
    if not isinstance(image_png, bytes) or not image_png.startswith(
        b"\x89PNG\r\n\x1a\n"
    ):
        raise ValueError("Only verified PNG bytes can be exported.")
    parent = destination.parent
    if not parent.is_dir():
        raise FileNotFoundError(f"Export directory does not exist: {parent}")
    sidecar = destination.with_name(destination.name + ".provenance.json")
    for path in (destination, sidecar):
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"Refusing to overwrite existing output: {path}")

    payload = canonical_json_bytes(provenance) + b"\n"
    created: list[Path] = []
    try:
        for path, data in ((destination, image_png), (sidecar, payload)):
            with path.open("xb") as output:
                output.write(data)
                output.flush()
            created.append(path)
        if destination.read_bytes() != image_png or sidecar.read_bytes() != payload:
            raise OSError("Exported result verification failed.")
    except Exception:
        for path in created:
            try:
                path.unlink()
            except OSError:
                pass
        raise
    return destination, sidecar
