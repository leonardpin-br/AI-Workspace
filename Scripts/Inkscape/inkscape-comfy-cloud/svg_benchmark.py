"""Offline, deterministic SVG measurements for controlled Inkscape benchmarks."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import uuid
import xml.etree.ElementTree as ET
from typing import Any


MAX_BYTES = 25 * 1024 * 1024
_PATH_COMMAND = re.compile(r"[AaCcHhLlMmQqSsTtVvZz]")
_HEX_COLOR = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
_RGB_COLOR = re.compile(
    r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,[^)]*)?\)",
    re.IGNORECASE,
)
_GEOMETRY_TAGS = {
    "circle",
    "ellipse",
    "line",
    "path",
    "polygon",
    "polyline",
    "rect",
}
_FEATURE_TAGS = (
    "clipPath",
    "filter",
    "foreignObject",
    "image",
    "linearGradient",
    "marker",
    "mask",
    "pattern",
    "radialGradient",
    "script",
    "text",
)


def _local_name(tag: str) -> str:
    """Return an XML tag without its namespace."""
    return tag.rsplit("}", 1)[-1]


def _file_digest(path: Path) -> str:
    """Return a file's SHA-256 digest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze_svg(source_path: Path) -> dict[str, Any]:
    """Measure structural SVG properties without executing or modifying content.

    Args:
        source_path: Preserved SVG file to inspect.

    Returns:
        Deterministic structural measurements and source provenance. This is not
        a visual-quality score, rendered transparency measurement, or security
        certification.

    Raises:
        ValueError: If the file is empty, too large, or not a well-formed SVG.
    """
    data = source_path.read_bytes()
    if not data or len(data) > MAX_BYTES:
        raise ValueError("SVG must be nonempty and no larger than 25 MB.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise ValueError(f"Invalid SVG XML: {error}") from error
    if _local_name(root.tag) != "svg":
        raise ValueError("The document root must be SVG.")

    elements = list(root.iter())
    paths = [element for element in elements if _local_name(element.tag) == "path"]
    path_data = [element.get("d", "") for element in paths]
    groups = [element for element in elements if _local_name(element.tag) == "g"]
    colors: set[str] = set()
    for element in elements:
        for value in element.attrib.values():
            colors.update(match.upper() for match in _HEX_COLOR.findall(value))
            for red, green, blue in _RGB_COLOR.findall(value):
                colors.add(f"#{int(red):02X}{int(green):02X}{int(blue):02X}")

    features = {
        name: sum(_local_name(element.tag) == name for element in elements)
        for name in _FEATURE_TAGS
    }
    event_handlers = sum(
        attribute.lower().startswith("on")
        for element in elements
        for attribute in element.attrib
    )
    layer_attribute = "{http://www.inkscape.org/namespaces/inkscape}groupmode"
    return {
        "analysis_schema_version": 1,
        "source_file": source_path.name,
        "source_bytes": len(data),
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "canvas": {
            "width": root.get("width"),
            "height": root.get("height"),
            "viewBox": root.get("viewBox"),
        },
        "structure": {
            "element_count": len(elements),
            "vector_geometry_count": sum(
                _local_name(element.tag) in _GEOMETRY_TAGS for element in elements
            ),
            "path_count": len(paths),
            "path_command_count": sum(len(_PATH_COMMAND.findall(d)) for d in path_data),
            "closed_subpath_count": sum(
                len(re.findall(r"[Zz]", d)) for d in path_data
            ),
            "group_count": len(groups),
            "inkscape_layer_count": sum(
                element.get(layer_attribute) == "layer" for element in groups
            ),
            "text_element_count": features["text"],
            "embedded_raster_count": features["image"],
            "id_count": sum("id" in element.attrib for element in elements),
        },
        "palette": {
            "literal_color_count": len(colors),
            "literal_colors": sorted(colors),
            "gradient_count": features["linearGradient"] + features["radialGradient"],
        },
        "features": features,
        "event_handler_count": event_handlers,
        "measurement_scope": (
            "Structural measurements only; visual quality, node economy, alpha "
            "distribution, semantic layer names, and editorial acceptance require "
            "separate review."
        ),
    }


def build_run_record(
    source_path: Path,
    workflow_path: Path,
    job_id: str,
    brief_id: str,
) -> dict[str, Any]:
    """Combine immutable artifact measurements with exact run provenance.

    Args:
        source_path: Existing generated SVG output.
        workflow_path: Exact API workflow submitted for the run.
        job_id: Completed Cloud job UUID supplied by the caller.
        brief_id: Stable benchmark brief identifier supplied by the caller.

    Returns:
        A preliminary record with no inferred score, charge, or acceptance result.

    Raises:
        ValueError: If the job ID is not a UUID or the brief ID is empty.
    """
    try:
        parsed_job_id = str(uuid.UUID(job_id))
    except ValueError as error:
        raise ValueError("job_id must be a valid UUID.") from error
    if parsed_job_id != job_id.lower() or not brief_id.strip():
        raise ValueError("job_id must be canonical and brief_id must be nonempty.")
    return {
        "record_schema_version": 1,
        "job_id": parsed_job_id,
        "brief_id": brief_id.strip(),
        "workflow_file": workflow_path.name,
        "workflow_sha256": _file_digest(workflow_path),
        "artifact": analyze_svg(source_path),
        "evaluation_status": "preliminary-single-brief",
        "subjective_scores": None,
        "acceptance": "not-a-general-model-ranking",
    }


def write_new_json(path: Path, value: dict[str, Any]) -> None:
    """Write formatted JSON without replacing an existing record."""
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def main() -> None:
    """Run the offline record builder from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--workflow", type=Path, required=True)
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--brief-id", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    record = build_run_record(args.source, args.workflow, args.job_id, args.brief_id)
    if args.output:
        write_new_json(args.output, record)
    else:
        print(json.dumps(record, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
