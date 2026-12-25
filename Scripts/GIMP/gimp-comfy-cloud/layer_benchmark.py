"""Deterministic, offline PNG inspection and layer-benchmark aggregation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import math
from pathlib import Path
import statistics
import struct
from typing import Any
import zlib

from native_results import canonical_json_bytes, sha256_hex

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
DEFAULT_DECOMPRESSED_LIMIT = 256 * 1024 * 1024
RUBRIC_CATEGORIES = (
    "brief_compliance",
    "edit_integrity",
    "production_editability",
    "typography_accessibility",
    "operational_fit",
    "economics",
)
RUN_STATUSES = ("succeeded", "failed", "cancelled")


def _limited_zlib_decompress(data: bytes, limit: int) -> bytes:
    """Decompress at most ``limit`` bytes and reject trailing or partial streams."""
    decompressor = zlib.decompressobj()
    try:
        output = decompressor.decompress(data, limit + 1)
        if len(output) > limit or decompressor.unconsumed_tail:
            raise ValueError(f"Decompressed data exceeds the {limit}-byte limit.")
        if not decompressor.eof or decompressor.unused_data:
            raise ValueError("The zlib stream is incomplete or has trailing data.")
        output += decompressor.flush(limit + 1 - len(output))
    except zlib.error as exc:
        raise ValueError(f"Invalid zlib stream: {exc}") from exc
    if len(output) > limit:
        raise ValueError(f"Decompressed data exceeds the {limit}-byte limit.")
    return output


def _profile_metadata(data: bytes, limit: int) -> dict[str, Any]:
    """Describe an iCCP chunk without implying color-managed pixel decoding."""
    name, separator, remainder = data.partition(b"\x00")
    if not separator or not name or len(name) > 79 or not remainder:
        raise ValueError("The iCCP chunk has an invalid profile name or payload.")
    if any(byte < 32 or byte > 126 for byte in name):
        raise ValueError("The iCCP profile name must be printable Latin-1 text.")
    compression_method = remainder[0]
    compressed = remainder[1:]
    result: dict[str, Any] = {
        "name": name.decode("latin-1"),
        "compression_method": compression_method,
        "compressed_byte_length": len(compressed),
        "compressed_sha256": sha256_hex(compressed),
        "byte_length": None,
        "sha256": None,
        "error": None,
        "applied_to_decoded_pixels": False,
    }
    if compression_method != 0:
        result["error"] = "Unsupported iCCP compression method."
        return result
    try:
        profile = _limited_zlib_decompress(compressed, limit)
    except ValueError as exc:
        result["error"] = str(exc)
    else:
        result["byte_length"] = len(profile)
        result["sha256"] = sha256_hex(profile)
    return result


def _metadata_chunk(kind: bytes, data: bytes, limit: int) -> tuple[str, Any] | None:
    """Parse a supported ancillary metadata chunk."""
    if kind == b"iCCP":
        return "icc_profile", _profile_metadata(data, limit)
    if kind == b"sRGB":
        if len(data) != 1 or data[0] > 3:
            raise ValueError("The sRGB chunk must contain one valid rendering intent.")
        return "srgb", {"rendering_intent": data[0]}
    if kind == b"gAMA":
        if len(data) != 4:
            raise ValueError("The gAMA chunk must contain four bytes.")
        return "gamma", struct.unpack(">I", data)[0] / 100000.0
    if kind == b"cHRM":
        if len(data) != 32:
            raise ValueError("The cHRM chunk must contain 32 bytes.")
        values = struct.unpack(">8I", data)
        names = (
            "white_x",
            "white_y",
            "red_x",
            "red_y",
            "green_x",
            "green_y",
            "blue_x",
            "blue_y",
        )
        return "chromaticities", {
            name: value / 100000.0 for name, value in zip(names, values)
        }
    return None


def _unfilter(
    raw: bytes, height: int, stride: int, bytes_per_pixel: int
) -> list[bytearray]:
    """Reverse all five PNG filters without function-level mutable state."""
    rows: list[bytearray] = []
    previous = bytearray(stride)
    offset = 0
    for row_number in range(height):
        filter_type = raw[offset]
        offset += 1
        filtered = raw[offset : offset + stride]
        offset += stride
        row = bytearray(stride)
        for index, value in enumerate(filtered):
            left = row[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            above = previous[index]
            upper_left = (
                previous[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            )
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = above
            elif filter_type == 3:
                predictor = (left + above) // 2
            elif filter_type == 4:
                estimate = left + above - upper_left
                distances = (
                    abs(estimate - left),
                    abs(estimate - above),
                    abs(estimate - upper_left),
                )
                predictor = (left, above, upper_left)[distances.index(min(distances))]
            else:
                raise ValueError(
                    f"Row {row_number} uses invalid PNG filter {filter_type}."
                )
            row[index] = (value + predictor) & 0xFF
        rows.append(row)
        previous = row
    return rows


def _pixel_analysis(
    compressed: bytes,
    width: int,
    height: int,
    color_type: int,
    transparency: bytes | None,
    limit: int,
) -> dict[str, Any]:
    """Decode supported pixels and summarize alpha and nontransparent bounds."""
    channels = {0: 1, 2: 3, 4: 2, 6: 4}[color_type]
    stride = width * channels
    expected = height * (stride + 1)
    if expected > limit:
        raise ValueError(
            f"Decoded scanlines require {expected} bytes, above the {limit}-byte limit."
        )
    raw = _limited_zlib_decompress(compressed, limit)
    if len(raw) != expected:
        raise ValueError(
            f"Decoded scanlines contain {len(raw)} bytes; expected {expected}."
        )
    rows = _unfilter(raw, height, stride, channels)
    transparent_gray = None
    transparent_rgb = None
    if transparency is not None and color_type == 0:
        if len(transparency) != 2:
            raise ValueError("Grayscale tRNS must contain two bytes.")
        transparent_gray = struct.unpack(">H", transparency)[0]
    elif transparency is not None and color_type == 2:
        if len(transparency) != 6:
            raise ValueError("RGB tRNS must contain six bytes.")
        transparent_rgb = struct.unpack(">3H", transparency)

    fully_transparent = 0
    fully_opaque = 0
    partial_alpha = 0
    alpha_min = 255
    alpha_max = 0
    left, top, right, bottom = width, height, -1, -1
    for y, row in enumerate(rows):
        for x in range(width):
            start = x * channels
            pixel = tuple(row[start : start + channels])
            if color_type in {4, 6}:
                alpha = pixel[-1]
            elif color_type == 0:
                alpha = 0 if pixel[0] == transparent_gray else 255
            elif color_type == 2:
                alpha = 0 if pixel == transparent_rgb else 255
            else:  # Palette images are rejected before reaching this function.
                raise ValueError("Unsupported alpha channel.")
            alpha_min = min(alpha_min, alpha)
            alpha_max = max(alpha_max, alpha)
            if alpha == 0:
                fully_transparent += 1
                continue
            if alpha == 255:
                fully_opaque += 1
            else:
                partial_alpha += 1
            left = min(left, x)
            top = min(top, y)
            right = max(right, x + 1)
            bottom = max(bottom, y + 1)
    return {
        "pixel_count": width * height,
        "fully_transparent": fully_transparent,
        "fully_opaque": fully_opaque,
        "partial_alpha": partial_alpha,
        "alpha_min": alpha_min,
        "alpha_max": alpha_max,
        "nontransparent_bbox": ([left, top, right, bottom] if right >= 0 else None),
    }


def analyze_png(
    path: str | Path, *, max_decompressed_bytes: int = DEFAULT_DECOMPRESSED_LIMIT
) -> dict[str, Any]:
    """Validate a PNG and report source, metadata, and practical alpha metrics.

    Pixel decoding is limited to non-interlaced, 8-bit grayscale, RGB,
    grayscale-alpha, and RGBA images. Unsupported or unsafe pixel decoding sets
    ``pixel_analysis`` to null and explains the limitation in
    ``pixel_analysis_error``; validated container metadata remains available.
    Embedded ICC bytes are measured and hashed, but are not color-managed or
    applied to decoded pixels.

    Args:
        path: Local PNG file to read. No network access is performed.
        max_decompressed_bytes: Positive limit for scanlines and each ICC stream.

    Returns:
        A JSON-serializable analysis dictionary.

    Raises:
        ValueError: If the limit, signature, chunks, CRC, IHDR, or metadata are invalid.
        OSError: If the file cannot be read.
    """
    if type(max_decompressed_bytes) is not int or max_decompressed_bytes < 1:
        raise ValueError("max_decompressed_bytes must be a positive integer.")
    source_path = Path(path)
    data = source_path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("The file does not have a PNG signature.")

    offset = len(PNG_SIGNATURE)
    ihdr: bytes | None = None
    idat_parts: list[bytes] = []
    transparency: bytes | None = None
    metadata: dict[str, Any] = {
        "icc_profile": None,
        "srgb": None,
        "gamma": None,
        "chromaticities": None,
    }
    seen_iend = False
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError("The PNG contains a truncated chunk header or CRC.")
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        kind = data[offset + 4 : offset + 8]
        chunk_end = offset + 12 + length
        if chunk_end > len(data):
            raise ValueError("The PNG contains a truncated chunk payload.")
        payload = data[offset + 8 : offset + 8 + length]
        expected_crc = struct.unpack(">I", data[offset + 8 + length : chunk_end])[0]
        actual_crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ValueError(f"PNG chunk {kind.decode('latin-1')} has an invalid CRC.")
        if ihdr is None and kind != b"IHDR":
            raise ValueError("The first PNG chunk must be IHDR.")
        if kind == b"IHDR":
            if ihdr is not None or length != 13:
                raise ValueError("The PNG must contain one 13-byte IHDR chunk.")
            ihdr = payload
        elif kind == b"IDAT":
            idat_parts.append(payload)
        elif kind == b"tRNS":
            transparency = payload
        elif kind == b"IEND":
            if length != 0:
                raise ValueError("The IEND chunk must be empty.")
            if chunk_end != len(data):
                raise ValueError("The PNG contains data after IEND.")
            seen_iend = True
            offset = chunk_end
            break
        else:
            parsed = _metadata_chunk(kind, payload, max_decompressed_bytes)
            if parsed is not None:
                key, value = parsed
                if metadata[key] is not None:
                    raise ValueError(f"Duplicate {kind.decode('latin-1')} chunk.")
                metadata[key] = value
        offset = chunk_end
    if ihdr is None or not seen_iend:
        raise ValueError("The PNG has no complete IHDR/IEND structure.")

    width, height, bit_depth, color_type, compression, filtering, interlace = (
        struct.unpack(">IIBBBBB", ihdr)
    )
    if min(width, height) < 1:
        raise ValueError("PNG dimensions must be positive.")
    allowed_depths = {
        0: {1, 2, 4, 8, 16},
        2: {8, 16},
        3: {1, 2, 4, 8},
        4: {8, 16},
        6: {8, 16},
    }
    if color_type not in allowed_depths or bit_depth not in allowed_depths[color_type]:
        raise ValueError("The PNG has an invalid color-type/bit-depth combination.")
    if compression != 0 or filtering != 0 or interlace not in {0, 1}:
        raise ValueError(
            "The PNG uses invalid compression, filter, or interlace values."
        )

    result = {
        "source_name": source_path.name,
        "source_bytes": len(data),
        "source_sha256": sha256_hex(data),
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "interlace": interlace,
        "has_alpha": color_type in {4, 6} or transparency is not None,
        "metadata": metadata,
        "pixel_analysis": None,
        "pixel_analysis_error": None,
    }
    if bit_depth != 8 or color_type not in {0, 2, 4, 6} or interlace != 0:
        result["pixel_analysis_error"] = (
            "Pixel analysis supports only non-interlaced 8-bit gray, RGB, "
            "gray-alpha, and RGBA PNGs."
        )
        return result
    try:
        result["pixel_analysis"] = _pixel_analysis(
            b"".join(idat_parts),
            width,
            height,
            color_type,
            transparency,
            max_decompressed_bytes,
        )
    except ValueError as exc:
        result["pixel_analysis_error"] = str(exc)
    return result


def _nonempty_text(value: Any, field: str) -> str:
    """Validate and return a nonempty string without normalizing its content."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text.")
    return value


def _nullable_nonnegative_number(value: Any, field: str) -> float | int | None:
    """Validate a nullable, finite, nonnegative JSON-style number."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be null or a nonnegative number.")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{field} must be null or a nonnegative finite number.")
    return value


def _validate_record(record: Any, index: int) -> dict[str, Any]:
    """Validate one run record and reject acceptance contradicted by hard gates."""
    if not isinstance(record, Mapping):
        raise ValueError(f"Run {index} must be a mapping.")
    required = {
        "candidate",
        "brief_id",
        "replicate",
        "status",
        "latency_seconds",
        "credits",
        "accepted",
        "hard_gate_failures",
        "reviewer_scores",
    }
    missing = sorted(required - record.keys())
    if missing:
        raise ValueError(f"Run {index} is missing fields: {', '.join(missing)}.")
    candidate = _nonempty_text(record["candidate"], f"Run {index} candidate")
    brief_id = _nonempty_text(record["brief_id"], f"Run {index} brief_id")
    replicate = record["replicate"]
    if type(replicate) is not int or replicate < 0:
        raise ValueError(f"Run {index} replicate must be a nonnegative integer.")
    status = record["status"]
    if status not in RUN_STATUSES:
        raise ValueError(f"Run {index} has invalid status {status!r}.")
    latency = _nullable_nonnegative_number(
        record["latency_seconds"], f"Run {index} latency_seconds"
    )
    credits = _nullable_nonnegative_number(record["credits"], f"Run {index} credits")
    accepted = record["accepted"]
    if type(accepted) is not bool:
        raise ValueError(f"Run {index} accepted must be a boolean.")
    failures = record["hard_gate_failures"]
    if not isinstance(failures, list) or any(
        not isinstance(failure, str) or not failure.strip() for failure in failures
    ):
        raise ValueError(f"Run {index} hard_gate_failures must be a list of text.")
    if accepted and failures:
        raise ValueError(
            f"Run {index} cannot be accepted while hard_gate_failures are present."
        )
    if accepted and status != "succeeded":
        raise ValueError(f"Run {index} cannot be accepted unless status is succeeded.")
    scores = record["reviewer_scores"]
    if not isinstance(scores, Mapping):
        raise ValueError(f"Run {index} reviewer_scores must be a mapping.")
    for reviewer, reviewer_values in scores.items():
        _nonempty_text(reviewer, f"Run {index} reviewer")
        if not isinstance(reviewer_values, Mapping):
            raise ValueError(
                f"Run {index} reviewer {reviewer!r} scores must be a mapping."
            )
        unknown = sorted(set(reviewer_values) - set(RUBRIC_CATEGORIES))
        if unknown:
            raise ValueError(
                f"Run {index} reviewer {reviewer!r} has unknown rubric categories: "
                f"{', '.join(unknown)}."
            )
        for category, score in reviewer_values.items():
            if type(score) is not int or not 1 <= score <= 5:
                raise ValueError(
                    f"Run {index} {category} scores must be integers from 1 to 5."
                )
    structural_metrics = record.get("structural_metrics")
    if structural_metrics is not None and not isinstance(structural_metrics, Mapping):
        raise ValueError(f"Run {index} structural_metrics must be a mapping or null.")
    return {
        "candidate": candidate,
        "brief_id": brief_id,
        "replicate": replicate,
        "status": status,
        "latency_seconds": latency,
        "credits": credits,
        "accepted": accepted,
        "hard_gate_failures": failures,
        "reviewer_scores": scores,
        "structural_metrics": structural_metrics,
    }


def _median_worst(
    values: list[float | int], *, lowest_is_worst: bool
) -> dict[str, Any]:
    """Return median and worst values, preserving null when evidence is absent."""
    return {
        "median": statistics.median(values) if values else None,
        "worst": (min(values) if lowest_is_worst else max(values)) if values else None,
    }


def _aggregate_candidate(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate validated records for one candidate without hiding failed runs."""
    latencies = [
        r["latency_seconds"] for r in records if r["latency_seconds"] is not None
    ]
    credit_values = [r["credits"] for r in records if r["credits"] is not None]
    accepted_count = sum(r["accepted"] for r in records)
    total_credits = math.fsum(credit_values) if credit_values else None
    rubric_scores: dict[str, dict[str, Any]] = {}
    disagreement_max: dict[str, int | None] = {}
    missing_by_category: dict[str, int] = {}
    disagreement_runs: list[dict[str, Any]] = []
    for category in RUBRIC_CATEGORIES:
        values = [
            score
            for record in records
            for reviewer_values in record["reviewer_scores"].values()
            for name, score in reviewer_values.items()
            if name == category
        ]
        rubric_scores[category] = _median_worst(values, lowest_is_worst=True)
        ranges = []
        for record in records:
            run_values = [
                values[category]
                for values in record["reviewer_scores"].values()
                if category in values
            ]
            if run_values:
                ranges.append(max(run_values) - min(run_values))
        disagreement_max[category] = max(ranges) if ranges else None
        missing_by_category[category] = sum(
            not any(category in values for values in record["reviewer_scores"].values())
            for record in records
        )
    for record in records:
        ranges: dict[str, int | None] = {}
        for category in RUBRIC_CATEGORIES:
            values = [
                scores[category]
                for scores in record["reviewer_scores"].values()
                if category in scores
            ]
            ranges[category] = max(values) - min(values) if values else None
        disagreement_runs.append(
            {
                "brief_id": record["brief_id"],
                "replicate": record["replicate"],
                "ranges": ranges,
            }
        )
    observed_ranges = [
        value for value in disagreement_max.values() if value is not None
    ]
    return {
        "run_count": len(records),
        "status_counts": {
            status: sum(record["status"] == status for record in records)
            for status in RUN_STATUSES
        },
        "accepted_count": accepted_count,
        "failure_count": sum(record["status"] == "failed" for record in records),
        "hard_gate_failed_run_count": sum(
            bool(record["hard_gate_failures"]) for record in records
        ),
        "total_credits": total_credits,
        "cost_per_accepted_result": (
            total_credits / accepted_count
            if total_credits is not None and accepted_count
            else None
        ),
        "latency_seconds": _median_worst(latencies, lowest_is_worst=False),
        "rubric_scores": rubric_scores,
        "reviewer_disagreement": {
            "per_run": disagreement_runs,
            "max_by_category": disagreement_max,
            "max": max(observed_ranges) if observed_ranges else None,
        },
        "missing_evidence": {
            "latency_seconds": sum(r["latency_seconds"] is None for r in records),
            "credits": sum(r["credits"] is None for r in records),
            "reviewer_scores": sum(not r["reviewer_scores"] for r in records),
            "structural_metrics": sum(r["structural_metrics"] is None for r in records),
            "rubric_scores": missing_by_category,
        },
    }


def aggregate_runs(records: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Validate run records and return deterministic per-candidate benchmark metrics.

    All non-null credits contribute to total cost, including failed and cancelled
    runs. Rubric medians use all supplied reviewer scores. Missing score, latency,
    or credit evidence produces null metrics and explicit missing-evidence counts.
    An accepted record with any hard-gate failure is rejected as invalid.

    Args:
        records: Iterable of run mappings containing the required benchmark fields.

    Returns:
        A mapping from candidate name to its aggregate metrics.

    Raises:
        ValueError: If a run record or any of its required fields is invalid.
        TypeError: If ``records`` is not a non-text iterable.
    """
    if isinstance(records, (str, bytes, bytearray)):
        raise TypeError("records must be an iterable of run mappings.")
    try:
        validated = [
            _validate_record(record, index) for index, record in enumerate(records)
        ]
    except TypeError as exc:
        if "not iterable" in str(exc):
            raise TypeError("records must be an iterable of run mappings.") from exc
        raise
    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in validated:
        grouped.setdefault(record["candidate"], []).append(record)
    return {
        candidate: _aggregate_candidate(grouped[candidate])
        for candidate in sorted(grouped)
    }


def write_new_json(path: str | Path, value: dict[str, Any]) -> Path:
    """Exclusively create a canonical UTF-8 JSON file with a trailing newline.

    Existing files and symlinks are never replaced. A partial file created by this
    function is removed if writing or byte verification fails.

    Args:
        path: Destination in an existing directory.
        value: JSON-serializable object to serialize deterministically.

    Returns:
        The verified destination path.

    Raises:
        FileExistsError: If the destination already exists or is a symlink.
        FileNotFoundError: If the parent directory does not exist.
        OSError: If writing or verification fails.
    """
    destination = Path(path)
    if not destination.parent.is_dir():
        raise FileNotFoundError(
            f"Output directory does not exist: {destination.parent}"
        )
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Refusing to overwrite existing output: {destination}")
    payload = canonical_json_bytes(value) + b"\n"
    created = False
    try:
        # ``xb`` maps to O_CREAT|O_EXCL and therefore refuses existing symlinks too.
        with destination.open("xb") as output:
            created = True
            output.write(payload)
            output.flush()
        if destination.read_bytes() != payload:
            raise OSError("JSON output verification failed.")
    except Exception:
        if created:
            try:
                destination.unlink()
            except OSError:
                pass
        raise
    return destination


__all__ = [
    "DEFAULT_DECOMPRESSED_LIMIT",
    "RUBRIC_CATEGORIES",
    "RUN_STATUSES",
    "aggregate_runs",
    "analyze_png",
    "canonical_json_bytes",
    "sha256_hex",
    "write_new_json",
]
