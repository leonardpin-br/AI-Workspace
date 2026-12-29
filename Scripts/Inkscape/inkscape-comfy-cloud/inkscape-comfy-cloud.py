#!/usr/bin/env python3
"""Run an explicitly mapped Comfy Cloud API workflow and return safe SVG."""

from __future__ import annotations

import base64
import binascii
import copy
from dataclasses import dataclass
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any
import xml.etree.ElementTree as ET

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
MAX_SVG_BYTES = 25 * 1024 * 1024
MAX_WORKFLOW_BYTES = 10 * 1024 * 1024
MAX_EMBEDDED_FONT_BYTES = 5 * 1024 * 1024
MAPPING_KINDS = ("prompt", "image", "seed")
MARKER_RE = re.compile(r"^ComfyCloud:(prompt|image|seed):([A-Za-z_][A-Za-z0-9_]*)$")
URL_RE = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE)
FONT_FACE_RE = re.compile(r"@font-face\s*\{([^{}]*)\}", re.IGNORECASE | re.DOTALL)
FONT_SOURCE_RE = re.compile(
    r"\bsrc\s*:(?:url\([^)]*\)|[^;{}])*", re.IGNORECASE
)
WOFF2_DATA_RE = re.compile(
    r"data:font/woff2;base64,([A-Za-z0-9+/]+={0,2})", re.IGNORECASE
)
BOOLEAN_VALUES = {"true": True, "false": False, "1": True, "0": False}
DEFAULT_WORKFLOW = (
    "$AI_WORKSPACE/Workflows/Comfy-Cloud/Inkscape/"
    "recraft-v4-1-text-to-vector.api.v1.json"
)
DEFAULT_OUTPUT_DIR = "$AI_WORKSPACE/Exports/Inkscape"
EXTERNAL_REFERENCE_ATTRIBUTES = {
    "href",
    "src",
    "data",
    "poster",
    "action",
    "formaction",
}


def parse_bool(value: str) -> bool:
    """Parse Inkscape's textual boolean values without Python's bool pitfall."""
    try:
        return BOOLEAN_VALUES[value.strip().lower()]
    except (AttributeError, KeyError):
        raise ValueError("Expected true/false or 1/0.") from None


class ExtensionError(RuntimeError):
    """Report an actionable configuration, input, client, or output error."""


class DocumentIndependentSvgMixin:
    """Adapt a no-input INX effect to Inkex's normal SVG output lifecycle."""

    def load_raw(self) -> None:
        """Skip SVG parsing because Inkscape supplies no document on stdin."""
        self.document = b""

    def has_changed(self, _result: Any) -> bool:
        """Write output only after effect() has supplied generated SVG bytes."""
        return bool(self.document)

    def emit_svg(self, path: Path) -> None:
        """Set an already validated SVG file as Inkex's output document."""
        self.document = path.read_bytes()


@dataclass(frozen=True)
class Target:
    """Identify one existing, unlinked scalar workflow input."""

    node_id: str
    input_name: str


def require_workspace() -> Path:
    """Return the configured workspace or fail without guessing a location.

    Raises:
        ExtensionError: If AI_WORKSPACE is absent, empty, or not a directory.
    """
    value = os.environ.get("AI_WORKSPACE", "").strip()
    if not value:
        raise ExtensionError(
            "AI_WORKSPACE is not set. Configure it to your AI workspace root, "
            "then restart Inkscape so the extension inherits it."
        )
    workspace = Path(value).expanduser().resolve()
    if not workspace.is_dir():
        raise ExtensionError(
            f"AI_WORKSPACE is not an existing directory: {workspace}. "
            "Correct the variable and restart Inkscape."
        )
    return workspace


def resolve_path(value: str, workspace: Path, label: str) -> Path:
    """Expand environment/home notation and resolve a required path value.

    Only AI_WORKSPACE is expanded explicitly; other variables are left to the
    caller's shell or operating system rather than silently guessed.
    """
    text = value.strip()
    if not text:
        raise ExtensionError(f"{label} is required.")
    if text == "$AI_WORKSPACE" or text.startswith("$AI_WORKSPACE/"):
        text = str(workspace) + text[len("$AI_WORKSPACE") :]
    elif text == "${AI_WORKSPACE}" or text.startswith("${AI_WORKSPACE}/"):
        text = str(workspace) + text[len("${AI_WORKSPACE}") :]
    return Path(text).expanduser().resolve()


def _read_json(path: Path, label: str, maximum_bytes: int) -> dict[str, Any]:
    """Read a bounded JSON object from a local file."""
    if not path.is_file():
        raise ExtensionError(f"{label} does not exist or is not a file: {path}")
    if path.stat().st_size > maximum_bytes:
        raise ExtensionError(f"{label} exceeds the {maximum_bytes}-byte limit.")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ExtensionError(f"Could not read {label}: {error}") from None
    if not isinstance(value, dict):
        raise ExtensionError(f"{label} must contain a JSON object.")
    return value


def load_workflow(path: Path) -> dict[str, Any]:
    """Load and minimally validate ComfyUI API-format workflow JSON."""
    workflow = _read_json(path, "Workflow JSON", MAX_WORKFLOW_BYTES)
    if "nodes" in workflow:
        raise ExtensionError(
            "The workflow is in editor/save format. Export or convert it to "
            "ComfyUI API format: node IDs must be top-level keys with class_type "
            "and inputs."
        )
    if not workflow:
        raise ExtensionError("The API workflow contains no nodes.")
    for node_id, node in workflow.items():
        if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
            raise ExtensionError(f"Workflow node {node_id!r} has invalid inputs.")
        if not isinstance(node.get("class_type"), str):
            raise ExtensionError(f"Workflow node {node_id!r} has no class_type.")
    return workflow


def sidecar_path(workflow_path: Path) -> Path:
    """Return the options companion, preserving API/version name components.

    Examples:
        ``flow.json`` maps to ``flow.options.json`` and
        ``flow.api.v1.json`` maps to ``flow.api.options.v1.json``. The latter
        does not collide with manual-UI ``flow.options.v1.json`` metadata.
    """
    if workflow_path.name.endswith(".api.v1.json"):
        return workflow_path.with_name(
            workflow_path.name[: -len(".v1.json")] + ".options.v1.json"
        )
    return workflow_path.with_suffix(".options.json")


def _target(value: Any, kind: str) -> Target:
    """Validate one sidecar target without coercing or inferring node IDs."""
    if not isinstance(value, dict) or set(value) != {"node_id", "input"}:
        raise ExtensionError(
            f"Sidecar {kind} must contain exactly node_id and input."
        )
    node_id = value["node_id"]
    input_name = value["input"]
    if not isinstance(node_id, str) or not node_id or node_id.startswith("REPLACE_"):
        raise ExtensionError(f"Sidecar {kind}.node_id must be an exact workflow key.")
    if not isinstance(input_name, str) or not input_name:
        raise ExtensionError(f"Sidecar {kind}.input must be a nonempty string.")
    return Target(node_id, input_name)


def load_mappings(
    workflow: dict[str, Any], workflow_path: Path, workspace: Path
) -> dict[str, Target]:
    """Load strict sidecar mappings, then unique, explicit title markers.

    Sidecar mappings take precedence per kind. Markers use the complete title
    ``ComfyCloud:prompt:text`` (or image/seed and the exact input name).
    """
    mappings: dict[str, Target] = {}
    companion = sidecar_path(workflow_path)
    if companion.is_file():
        config = _read_json(companion, "Workflow options JSON", 64 * 1024)
        unknown = set(config) - {"workflow", *MAPPING_KINDS}
        if unknown:
            raise ExtensionError(
                f"Unknown sidecar fields: {', '.join(sorted(unknown))}."
            )
        declared_workflow = config.get("workflow")
        if declared_workflow is not None:
            declared = resolve_path(declared_workflow, workspace, "Sidecar workflow")
            if declared != workflow_path:
                raise ExtensionError(
                    "The sidecar workflow field does not match the selected "
                    f"workflow: {workflow_path}"
                )
        for kind in MAPPING_KINDS:
            if kind in config:
                mappings[kind] = _target(config[kind], kind)

    for node_id, node in workflow.items():
        meta = node.get("_meta", {})
        title = meta.get("title") if isinstance(meta, dict) else None
        if not isinstance(title, str):
            continue
        match = MARKER_RE.fullmatch(title.strip())
        if not match:
            continue
        kind, input_name = match.groups()
        if kind in mappings:
            continue
        marker = Target(node_id, input_name)
        if any(
            existing.node_id == marker.node_id
            and existing.input_name == marker.input_name
            for existing in mappings.values()
        ):
            raise ExtensionError(f"Duplicate title marker target: {title}")
        mappings[kind] = marker

    for kind, target in mappings.items():
        node = workflow.get(target.node_id)
        if node is None:
            raise ExtensionError(
                f"Mapped {kind} node {target.node_id!r} is absent; refusing to "
                "guess a node ID."
            )
        inputs = node["inputs"]
        if target.input_name not in inputs:
            raise ExtensionError(
                f"Mapped {kind} input {target.input_name!r} does not exist on "
                f"node {target.node_id!r}."
            )
        if isinstance(inputs[target.input_name], list):
            raise ExtensionError(
                f"Mapped {kind} input {target.input_name!r} is linked; only "
                "unlinked scalar inputs can be overridden."
            )
    return mappings


def apply_overrides(
    workflow: dict[str, Any],
    mappings: dict[str, Target],
    prompt: str = "",
    seed: str = "",
    input_image: Path | None = None,
) -> dict[str, Any]:
    """Copy a workflow and apply only supplied, explicitly mapped overrides."""
    prepared = copy.deepcopy(workflow)
    values: dict[str, Any] = {}
    if prompt.strip():
        values["prompt"] = prompt.strip()
    if seed.strip():
        try:
            parsed_seed = int(seed.strip(), 10)
        except ValueError:
            raise ExtensionError("Seed must be a base-10 integer.") from None
        if not 0 <= parsed_seed < 2**53:
            raise ExtensionError("Seed must be between 0 and 2^53 - 1.")
        values["seed"] = parsed_seed
    if input_image is not None:
        if not input_image.is_file():
            raise ExtensionError(f"Input image is not a file: {input_image}")
        if input_image.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise ExtensionError("Input image must be PNG, JPEG, or WebP.")
        values["image"] = input_image

    for kind, value in values.items():
        target = mappings.get(kind)
        if target is None:
            raise ExtensionError(
                f"A {kind} override was supplied but no explicit mapping exists. "
                f"Add {kind} to the companion .options.json or use an exact "
                f"ComfyCloud:{kind}:<input> node title."
            )
        if kind != "image":
            prepared[target.node_id]["inputs"][target.input_name] = value
    return prepared


def bootstrap_client(workspace: Path) -> Any:
    """Import the shared client from AI_WORKSPACE and construct it from the key.

    The shared module must expose ``ComfyCloudClient(api_key)`` and its generic
    ``run(workflow, destination, uploads=...) -> list[Path]`` method.
    """
    client_path = (
        workspace
        / "Scripts"
        / "Common"
        / "comfy-cloud-client"
        / "comfy_cloud_client.py"
    )
    if not client_path.is_file():
        raise ExtensionError(
            f"Shared Comfy Cloud client is missing: {client_path}. Install the "
            "workspace comfy-cloud-client component before running this extension."
        )
    spec = importlib.util.spec_from_file_location("ai_workspace_comfy_client", client_path)
    if spec is None or spec.loader is None:
        raise ExtensionError(f"Could not load shared client: {client_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        sys.modules.pop(spec.name, None)
        raise ExtensionError(f"Shared client failed to import: {error}") from None
    client_class = getattr(module, "ComfyCloudClient", None)
    if client_class is None:
        raise ExtensionError("Shared client does not expose ComfyCloudClient.")
    api_key = os.environ.get("COMFY_CLOUD_API_KEY", "").strip()
    if not api_key:
        raise ExtensionError(
            "COMFY_CLOUD_API_KEY is not set. Configure it in Inkscape's "
            "environment and restart Inkscape. Paid Cloud generation requires "
            "credits; never put the key in workflow or sidecar files."
        )
    try:
        return client_class(api_key)
    except Exception as error:
        raise ExtensionError(f"Could not initialize shared client: {error}") from None


def run_generation(
    client: Any,
    workflow: dict[str, Any],
    output_dir: Path,
    uploads: dict[tuple[str, str], Path] | None = None,
) -> list[Path]:
    """Run the shared generic client once; never retry a paid submission.

    Exact ``(node_id, input_name)`` upload targets are forwarded unchanged.
    The shared client performs upload, submission, polling, and collision-safe
    downloads into the requested output directory.
    """
    runner = getattr(client, "run", None)
    if not callable(runner):
        raise ExtensionError(
            "Shared ComfyCloudClient must provide run(workflow, destination, "
            "uploads=...) returning a list of downloaded Paths."
        )
    try:
        result = runner(workflow, destination=output_dir, uploads=uploads or {})
    except Exception as error:
        raise ExtensionError(
            f"Comfy Cloud run failed: {error}. The job may have been submitted; "
            "check Comfy Cloud before trying again to avoid duplicate charges."
        ) from None
    if not isinstance(result, list) or not all(isinstance(path, Path) for path in result):
        raise ExtensionError("Shared client did not return a list of downloaded Paths.")
    return result


def _local_name(name: str) -> str:
    """Return an XML local name in lowercase."""
    return name.rsplit("}", 1)[-1].lower()


def _font_source_url_spans(css: str) -> list[range]:
    """Return URL spans occurring only in @font-face src declarations."""
    spans = []
    for font_face in FONT_FACE_RE.finditer(css):
        body = font_face.group(1)
        body_offset = font_face.start(1)
        for source in FONT_SOURCE_RE.finditer(body):
            for url in URL_RE.finditer(source.group(0)):
                spans.append(
                    range(
                        body_offset + source.start() + url.start(),
                        body_offset + source.start() + url.end(),
                    )
                )
    return spans


def _is_valid_embedded_woff2(value: str) -> bool:
    """Check a bounded Base64 WOFF2 payload and its internal length field."""
    match = WOFF2_DATA_RE.fullmatch(value)
    if match is None:
        return False
    payload = match.group(1)
    if len(payload) > ((MAX_EMBEDDED_FONT_BYTES + 2) // 3) * 4:
        return False
    try:
        decoded = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        return False
    return (
        48 <= len(decoded) <= MAX_EMBEDDED_FONT_BYTES
        and decoded[:4] == b"wOF2"
        and int.from_bytes(decoded[8:12], "big") == len(decoded)
    )


def _check_url_value(
    value: str, context: str, allow_embedded_woff2: bool = False
) -> None:
    """Allow fragments and tightly validated fonts only in font-face sources."""
    font_source_spans = (
        _font_source_url_spans(value) if allow_embedded_woff2 else []
    )
    for match in URL_RE.finditer(value):
        target = match.group(2).strip()
        if target.startswith("#") and len(target) > 1:
            continue
        in_font_source = any(
            url_span.start == match.start() and url_span.stop == match.end()
            for url_span in font_source_spans
        )
        if in_font_source and _is_valid_embedded_woff2(target):
            continue
        raise ExtensionError(f"External or invalid CSS reference in {context}.")
    without_urls = URL_RE.sub("", value)
    if re.search(r"@import|javascript\s*:|data\s*:", without_urls, re.IGNORECASE):
        raise ExtensionError(f"Unsafe CSS or URI in {context}.")


def validate_svg(data: bytes) -> ET.Element:
    """Validate a generated SVG root and reject active/external content.

    Internal ``#fragment`` and ``url(#fragment)`` references are allowed.
    A bounded, structurally valid WOFF2 data URI is allowed only in a style
    element's ``@font-face`` ``src`` declaration. Scripts, event handlers, XML
    entities, external resources, and stylesheet imports are rejected before
    the SVG can reach Inkscape.
    """
    if not data or len(data) > MAX_SVG_BYTES:
        raise ExtensionError("Generated SVG is empty or exceeds the 25 MB limit.")
    prefix = data[:65536].decode("utf-8", errors="ignore")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b|<\?xml-stylesheet\b", prefix, re.IGNORECASE):
        raise ExtensionError("SVG entities, doctypes, and XML stylesheets are forbidden.")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise ExtensionError(f"Generated output is not valid XML: {error}") from None
    if root.tag not in {"svg", f"{{{SVG_NAMESPACE}}}svg"}:
        raise ExtensionError("Generated output root is not an SVG element.")

    for element in root.iter():
        name = _local_name(element.tag)
        if name == "script":
            raise ExtensionError("Generated SVG contains a forbidden script element.")
        if name == "image":
            raise ExtensionError(
                "Generated SVG contains a raster image element; native-vector "
                "output is required."
            )
        if name == "style":
            _check_url_value(
                element.text or "", "style element", allow_embedded_woff2=True
            )
        for attribute, value in element.attrib.items():
            attribute_name = _local_name(attribute)
            if attribute_name.startswith("on"):
                raise ExtensionError(
                    f"Generated SVG contains event handler {attribute_name!r}."
                )
            if attribute_name in EXTERNAL_REFERENCE_ATTRIBUTES:
                reference = value.strip()
                if not reference.startswith("#") or len(reference) == 1:
                    raise ExtensionError(
                        f"External SVG reference in {attribute_name!r} is forbidden."
                    )
            _check_url_value(value, f"attribute {attribute_name!r}")
    return root


def validate_downloaded_svg(outputs: list[Path], output_dir: Path) -> Path:
    """Return the single safe SVG downloaded directly into the output directory.

    The shared client has already created files exclusively. This function only
    reads and validates them; it never moves, replaces, or resaves user files.
    """
    svg_outputs = [path for path in outputs if path.suffix.lower() == ".svg"]
    if len(svg_outputs) != 1:
        raise ExtensionError(
            "Comfy Cloud must return exactly one SVG output; "
            f"received {len(svg_outputs)}. Check the output directory before rerunning."
        )
    path = svg_outputs[0].resolve()
    if path.parent != output_dir.resolve() or not path.is_file():
        raise ExtensionError("The SVG output is not a file in the requested directory.")
    try:
        with path.open("rb") as source:
            data = source.read(MAX_SVG_BYTES + 1)
    except OSError as error:
        raise ExtensionError(f"Could not read generated SVG: {error}") from None
    validate_svg(data)
    return path


def choose_browser_workflow(
    workspace: Path, options: Any
) -> tuple[Any, dict[str, Any], Path, str, str, Path, Path | None]:
    """Open the local/Cloud selector without submitting a workflow."""
    client = bootstrap_client(workspace)
    helper = Path(__file__).with_name("workflow_browser.py")
    command = [
        sys.executable,
        str(helper),
        "--prompt",
        options.prompt,
        "--seed",
        options.seed,
        "--output-dir",
        options.output_dir,
        "--input-image",
        options.input_image,
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError as error:
        raise ExtensionError(f"Could not open the workflow selector: {error}") from None
    if completed.returncode == 2:
        raise ExtensionError("Workflow selection cancelled; no job was submitted.")
    if completed.returncode != 0:
        detail = completed.stderr.strip()[-1000:]
        raise ExtensionError(f"Workflow selector failed: {detail}")
    try:
        choice = json.loads(completed.stdout)
    except json.JSONDecodeError:
        raise ExtensionError("Workflow selector returned invalid data.") from None
    graph = choice.get("graph")
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from cloud_workflows import prepare_workflow

        spec, workflow = prepare_workflow(graph)
    except (ImportError, ValueError) as error:
        raise ExtensionError(f"Selected workflow is unsupported: {error}") from None
    finally:
        sys.path.pop(0)
    workflow_path = (
        workspace
        / "Workflows"
        / "Comfy-Cloud"
        / "Inkscape"
        / (spec.basename + ".api.v1.json")
    )
    output_dir = resolve_path(choice["output_dir"], workspace, "Output directory")
    image_text = choice.get("input_image", "")
    if spec.requires_input and not image_text.strip():
        raise ExtensionError("This workflow requires an input image; no job was submitted.")
    image = (
        resolve_path(image_text, workspace, "Input image")
        if image_text.strip()
        else None
    )
    return (
        client,
        workflow,
        workflow_path,
        choice.get("prompt", ""),
        choice.get("seed", ""),
        output_dir,
        image,
    )


def execute(options: Any) -> Path:
    """Validate options, run one Cloud job, and validate its downloaded SVG."""
    workspace = require_workspace()
    image = (
        resolve_path(options.input_image, workspace, "Input image")
        if options.input_image.strip()
        else None
    )
    client = None
    if getattr(options, "workflow_browser", False):
        client, workflow, workflow_path, prompt, seed, output_dir, image = (
            choose_browser_workflow(workspace, options)
        )
    else:
        workflow_path = resolve_path(options.workflow, workspace, "Workflow path")
        output_dir = resolve_path(options.output_dir, workspace, "Output directory")
        prompt = options.prompt
        seed = options.seed
        workflow = load_workflow(workflow_path)
    mappings = load_mappings(workflow, workflow_path, workspace)
    prepared = apply_overrides(workflow, mappings, prompt, seed, image)
    uploads = None
    if image is not None:
        target = mappings["image"]
        uploads = {(target.node_id, target.input_name): image}
    if client is None:
        client = bootstrap_client(workspace)
    outputs = run_generation(client, prepared, output_dir, uploads)
    return validate_downloaded_svg(outputs, output_dir)


def add_effect_arguments(parser: Any) -> None:
    """Register arguments with fallbacks matching the INX declared defaults."""
    parser.add_argument("--workflow", type=str, default=DEFAULT_WORKFLOW)
    parser.add_argument("--workflow_browser", type=parse_bool, default=True)
    parser.add_argument("--prompt", type=str, default="")
    parser.add_argument("--seed", type=str, default="")
    parser.add_argument("--output_dir", type=str, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--input_image", type=str, default="")


def main() -> None:
    """Run as a document-independent Inkscape effect emitting a new SVG."""
    import inkex

    class ComfyCloudEffect(DocumentIndependentSvgMixin, inkex.Effect):
        """Define options and emit SVG without reading a current document."""

        def add_arguments(self, parser: Any) -> None:
            """Add options matching inkscape-comfy-cloud.inx."""
            add_effect_arguments(parser)

        def effect(self) -> None:
            """Generate, save, report, and return the SVG through Inkex."""
            path = execute(self.options)
            inkex.utils.errormsg(f"Comfy Cloud SVG saved to: {path}")
            self.emit_svg(path)

    try:
        ComfyCloudEffect().run()
    except ExtensionError as error:
        inkex.errormsg(str(error))
        sys.exit(1)


if __name__ == "__main__":
    main()
