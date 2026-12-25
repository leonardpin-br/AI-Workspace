#!/usr/bin/env python3
"""Prepare and verify non-destructive SVG handoffs for Inkscape MCP.

This module deliberately does not call D-Bus or mutate a document. An agent must
identify the active target through ``inkscape_mcp`` and apply the returned
fragment with its undoable ``insert_svg`` operation. Generation and native-document
editing therefore remain separate transactions.
"""

from __future__ import annotations

import argparse
import copy
from dataclasses import dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from typing import Any
import uuid
import xml.etree.ElementTree as ET

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
INKSCAPE_NAMESPACE = "http://www.inkscape.org/namespaces/inkscape"
SODIPODI_NAMESPACE = "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
MAX_DOCUMENT_BYTES = 25 * 1024 * 1024
EXCLUDED_ELEMENTS = {"metadata", "namedview"}
RASTER_OR_ACTIVE_ELEMENTS = {
    "animate",
    "animatemotion",
    "animatetransform",
    "discard",
    "foreignobject",
    "image",
    "set",
}
DRAWABLE_ELEMENTS = {
    "circle",
    "ellipse",
    "line",
    "path",
    "polygon",
    "polyline",
    "rect",
    "text",
    "use",
}
URL_REFERENCE_RE = re.compile(r"url\(\s*(['\"]?)#([^)'\"\s]+)\1\s*\)")

ET.register_namespace("", SVG_NAMESPACE)
ET.register_namespace("inkscape", INKSCAPE_NAMESPACE)
ET.register_namespace("sodipodi", SODIPODI_NAMESPACE)


class HandoffError(RuntimeError):
    """Report an unsafe, ambiguous, or unverified native-document handoff."""


@dataclass(frozen=True)
class HandoffPlan:
    """Describe one deterministic, collision-checked SVG insertion.

    Attributes:
        source_path: Absolute path of the preserved generated SVG.
        source_sha256: Hex digest binding the handoff to exact source bytes.
        target_document: Exact ``sodipodi:docname`` observed in the target.
        group_id: Stable ID of the new labeled group.
        fragment: Serialized SVG group for ``inkscape_live(insert_svg)``.
        element_count: Number of elements in the inserted group, including it.
    """

    source_path: Path
    source_sha256: str
    target_document: str
    group_id: str
    fragment: str
    element_count: int

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable operation and verification manifest."""
        return {
            "operation": "insert_svg",
            "source_path": str(self.source_path),
            "source_sha256": self.source_sha256,
            "target_document": self.target_document,
            "group_id": self.group_id,
            "fragment": self.fragment,
            "element_count": self.element_count,
        }


def _local_name(name: str) -> str:
    """Return an XML local name in lowercase."""
    return name.rsplit("}", 1)[-1].lower()


def _extension_module() -> Any:
    """Load the sibling extension to reuse its established SVG safety gate."""
    module_name = "_inkscape_comfy_cloud_for_handoff"
    existing = sys.modules.get(module_name)
    if existing is not None:
        return existing
    path = Path(__file__).with_name("inkscape-comfy-cloud.py")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise HandoffError(f"Could not load the SVG validator: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        sys.modules.pop(module_name, None)
        raise HandoffError(f"Could not initialize the SVG validator: {error}") from None
    return module


def _read_bytes(path: Path, label: str) -> bytes:
    """Read one bounded local document without modifying it."""
    try:
        with path.open("rb") as source:
            data = source.read(MAX_DOCUMENT_BYTES + 1)
    except OSError as error:
        raise HandoffError(f"Could not read {label}: {error}") from None
    if not data or len(data) > MAX_DOCUMENT_BYTES:
        raise HandoffError(f"{label} is empty or exceeds the 25 MB limit: {path}")
    return data


def _parse_target(document_xml: str) -> tuple[ET.Element, str]:
    """Parse a bounded live-document snapshot and require exact identity."""
    if not document_xml or len(document_xml.encode("utf-8")) > MAX_DOCUMENT_BYTES:
        raise HandoffError("Target document snapshot is empty or exceeds the 25 MB limit.")
    try:
        root = ET.fromstring(document_xml)
    except ET.ParseError as error:
        raise HandoffError(f"Target document snapshot is not valid XML: {error}") from None
    if root.tag not in {"svg", f"{{{SVG_NAMESPACE}}}svg"}:
        raise HandoffError("Target document root is not an SVG element.")
    document_name = root.attrib.get(f"{{{SODIPODI_NAMESPACE}}}docname", "").strip()
    if not document_name:
        raise HandoffError(
            "Target identity is missing. Read the live document through "
            "inkscape_mcp and confirm its sodipodi:docname before insertion."
        )
    ids = [element.attrib["id"] for element in root.iter() if "id" in element.attrib]
    if len(ids) != len(set(ids)):
        raise HandoffError("Target document contains duplicate IDs; insertion is unsafe.")
    return root, document_name


def _validate_generated_tree(root: ET.Element) -> None:
    """Require genuine editable vectors and prevent target-wide CSS side effects."""
    if any(_local_name(element.tag) == "style" for element in root.iter()):
        raise HandoffError(
            "Generated style elements are not inserted because their selectors could "
            "affect unrelated target artwork. Use scoped inline attributes instead."
        )
    for element in root.iter():
        name = _local_name(element.tag)
        if name in RASTER_OR_ACTIVE_ELEMENTS:
            raise HandoffError(
                f"Generated SVG contains unsupported raster/active element {name!r}."
            )
    if not any(
        _local_name(element.tag) in DRAWABLE_ELEMENTS for element in root.iter()
    ):
        raise HandoffError("Generated SVG contains no editable vector geometry.")


def _copy_with_stable_ids(
    source: ET.Element,
    id_map: dict[int, str],
    old_id_map: dict[str, str],
) -> ET.Element:
    """Copy one element while remapping IDs and internal references."""
    clone = ET.Element(source.tag)
    clone.set("id", id_map[id(source)])
    for attribute, value in source.attrib.items():
        if attribute == "id":
            continue
        if _local_name(attribute) == "href":
            reference = value.strip()
            old_id = reference[1:]
            if old_id not in old_id_map:
                raise HandoffError(f"Unresolved internal href target: {old_id!r}.")
            value = "#" + old_id_map[old_id]
        else:
            def replace_url(match: re.Match[str]) -> str:
                old_id = match.group(2)
                if old_id not in old_id_map:
                    raise HandoffError(
                        f"Unresolved internal CSS reference: {old_id!r}."
                    )
                return f"url(#{old_id_map[old_id]})"

            value = URL_REFERENCE_RE.sub(replace_url, value)
        if _local_name(attribute) in {"aria-labelledby", "aria-describedby"}:
            references = value.split()
            missing = [item for item in references if item not in old_id_map]
            if missing:
                raise HandoffError(
                    f"Unresolved ARIA ID reference(s): {', '.join(missing)}."
                )
            value = " ".join(old_id_map[item] for item in references)
        clone.set(attribute, value)
    clone.text = source.text
    clone.tail = source.tail
    for child in source:
        if _local_name(child.tag) not in EXCLUDED_ELEMENTS:
            clone.append(_copy_with_stable_ids(child, id_map, old_id_map))
    return clone


def prepare_handoff(
    source_path: Path,
    target_document_xml: str,
    label: str = "Comfy Cloud SVG",
    job_id: str = "",
) -> HandoffPlan:
    """Build a stable SVG group for an explicitly identified live target.

    Args:
        source_path: Generated SVG to preserve and import.
        target_document_xml: Read-only ``get_document_xml`` target snapshot.
        label: Human-readable Inkscape label for the new group.
        job_id: Optional Comfy job UUID recorded as group provenance.

    Returns:
        A collision-checked plan whose fragment is ready for ``insert_svg``.

    Raises:
        HandoffError: If validation, identity, references, or ID uniqueness fails.
    """
    source_path = source_path.expanduser().resolve()
    label = label.strip()
    if not label or len(label) > 120:
        raise HandoffError("Group label must contain 1 to 120 characters.")
    if job_id:
        try:
            job_id = str(uuid.UUID(job_id))
        except ValueError:
            raise HandoffError("Job ID must be a valid UUID.") from None

    extension = _extension_module()
    source_bytes = _read_bytes(source_path, "Generated SVG")
    try:
        source_root = extension.validate_svg(source_bytes)
    except extension.ExtensionError as error:
        raise HandoffError(str(error)) from None
    _validate_generated_tree(source_root)
    target_root, target_document = _parse_target(target_document_xml)
    target_ids = {
        element.attrib["id"]
        for element in target_root.iter()
        if "id" in element.attrib
    }

    source_digest = hashlib.sha256(source_bytes).hexdigest()
    group_id = f"comfy-cloud-{source_digest[:16]}"
    if group_id in target_ids:
        raise HandoffError(
            f"Handoff group {group_id!r} already exists or collides with target "
            "content. Inspect it instead of inserting a duplicate."
        )

    included: list[ET.Element] = []

    def collect(element: ET.Element) -> None:
        if _local_name(element.tag) in EXCLUDED_ELEMENTS:
            return
        included.append(element)
        for child in element:
            collect(child)

    for child in source_root:
        collect(child)
    source_ids = [element.attrib["id"] for element in included if "id" in element.attrib]
    if len(source_ids) != len(set(source_ids)):
        raise HandoffError("Generated SVG contains duplicate source IDs.")

    id_map: dict[int, str] = {}
    old_id_map: dict[str, str] = {}
    used_ids = set(target_ids) | {group_id}
    for index, element in enumerate(included, start=1):
        new_id = f"{group_id}-{_local_name(element.tag)}-{index:03d}"
        if new_id in used_ids:
            raise HandoffError(f"Stable handoff ID collides with target: {new_id}")
        id_map[id(element)] = new_id
        used_ids.add(new_id)
        if "id" in element.attrib:
            old_id_map[element.attrib["id"]] = new_id

    group = ET.Element(f"{{{SVG_NAMESPACE}}}g")
    group.set("id", group_id)
    group.set(f"{{{INKSCAPE_NAMESPACE}}}label", label)
    group.set("data-comfy-cloud-source", source_path.name)
    group.set("data-comfy-cloud-source-sha256", source_digest)
    if job_id:
        group.set("data-comfy-cloud-job-id", job_id)

    for child in source_root:
        name = _local_name(child.tag)
        if name in EXCLUDED_ELEMENTS:
            continue
        if name == "defs":
            if len(child):
                group.append(_copy_with_stable_ids(child, id_map, old_id_map))
        else:
            group.append(_copy_with_stable_ids(child, id_map, old_id_map))

    fragment = ET.tostring(group, encoding="unicode")
    return HandoffPlan(
        source_path=source_path,
        source_sha256=source_digest,
        target_document=target_document,
        group_id=group_id,
        fragment=fragment,
        element_count=sum(1 for _ in group.iter()),
    )


def _normalized_without_handoff(root: ET.Element, group_id: str = "") -> bytes:
    """Remove view state and the inserted group before comparing user content."""
    normalized = copy.deepcopy(root)
    parents = {child: parent for parent in normalized.iter() for child in parent}
    for element in list(normalized.iter()):
        if _local_name(element.tag) == "namedview" or element.attrib.get("id") == group_id:
            parent = parents.get(element)
            if parent is not None:
                parent.remove(element)
    for element in normalized.iter():
        if element.text is not None and not element.text.strip():
            element.text = None
        if element.tail is not None and not element.tail.strip():
            element.tail = None
    return ET.tostring(normalized, encoding="utf-8")


def verify_handoff(
    source_path: Path,
    before_document_xml: str,
    after_document_xml: str,
    label: str = "Comfy Cloud SVG",
    job_id: str = "",
) -> dict[str, Any]:
    """Verify exact insertion, target identity, and preservation of prior content.

    This checks a post-operation ``get_document_xml`` snapshot; it neither saves
    the document nor substitutes for rendered visual inspection.
    """
    plan = prepare_handoff(source_path, before_document_xml, label, job_id)
    after_root, after_document = _parse_target(after_document_xml)
    if after_document != plan.target_document:
        raise HandoffError(
            f"Active document changed from {plan.target_document!r} to "
            f"{after_document!r}; verification stopped."
        )
    matches = [
        element
        for element in after_root.iter()
        if element.attrib.get("id") == plan.group_id
    ]
    if len(matches) != 1:
        raise HandoffError(
            f"Expected one handoff group {plan.group_id!r}; found {len(matches)}."
        )
    group = matches[0]
    expected_group = ET.fromstring(plan.fragment)
    provenance_attributes = (
        f"{{{INKSCAPE_NAMESPACE}}}label",
        "data-comfy-cloud-source",
        "data-comfy-cloud-source-sha256",
        "data-comfy-cloud-job-id",
    )
    actual_provenance = {
        name: group.attrib.get(name) for name in provenance_attributes
    }
    expected_provenance = {
        name: expected_group.attrib.get(name) for name in provenance_attributes
    }
    if actual_provenance != expected_provenance:
        raise HandoffError("Inserted group label or provenance does not match the plan.")
    actual_ids = {
        element.attrib["id"] for element in group.iter() if "id" in element.attrib
    }
    expected_ids = {
        element.attrib["id"] for element in expected_group.iter() if "id" in element.attrib
    }
    if actual_ids != expected_ids or len(list(group.iter())) != plan.element_count:
        raise HandoffError("Inserted group structure or stable IDs do not match the plan.")
    if _normalized_without_handoff(after_root, plan.group_id) != _normalized_without_handoff(
        ET.fromstring(before_document_xml)
    ):
        raise HandoffError(
            "Content outside the handoff group changed. Do not repeat insertion; "
            "inspect the live document and use Inkscape's undo history if needed."
        )
    return {
        "verified": True,
        "target_document": plan.target_document,
        "group_id": plan.group_id,
        "source_sha256": plan.source_sha256,
        "element_count": plan.element_count,
        "unrelated_content_preserved": True,
        "visual_verification": "required separately through inkscape_mcp rasterize",
    }


def _read_xml(path_value: str) -> str:
    """Read a bounded live-document snapshot supplied by Inkscape MCP."""
    path = Path(path_value).expanduser().resolve()
    try:
        return _read_bytes(path, "Document snapshot").decode("utf-8")
    except UnicodeDecodeError as error:
        raise HandoffError(f"Document snapshot is not UTF-8: {error}") from None


def main() -> None:
    """Prepare an insertion manifest or verify before/after live snapshots."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "verify"))
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--before-xml", required=True)
    parser.add_argument("--after-xml")
    parser.add_argument("--label", default="Comfy Cloud SVG")
    parser.add_argument("--job-id", default="")
    options = parser.parse_args()
    try:
        before = _read_xml(options.before_xml)
        if options.command == "prepare":
            if options.after_xml:
                raise HandoffError("--after-xml is valid only for verify.")
            result: dict[str, Any] = prepare_handoff(
                options.source, before, options.label, options.job_id
            ).as_dict()
        else:
            if not options.after_xml:
                raise HandoffError("verify requires --after-xml.")
            result = verify_handoff(
                options.source,
                before,
                _read_xml(options.after_xml),
                options.label,
                options.job_id,
            )
    except HandoffError as error:
        parser.exit(1, f"Native SVG handoff failed: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
