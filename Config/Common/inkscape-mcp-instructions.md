# Inkscape MCP — Common Agent Instructions

## Primary interface

Use `inkscape_mcp` as the primary interface for all Inkscape document manipulation.

## Live document operations

When an Inkscape window is already open:

1. Connect to the existing Inkscape instance.
2. Use `inkscape_live` operations.
3. Inspect the selection or document XML when necessary.
4. Perform modifications using the appropriate live MCP operation.
5. Verify the resulting document state.

## Tool selection

- Prefer `get_selection` for inspecting the current selection.
- Prefer `get_document_xml` for understanding document structure.
- Prefer `set_selection` when selecting an object by ID.
- Prefer `edit_xml` for direct SVG element and attribute modifications.
- Prefer `inspect_element` for checking computed styles and properties.
- Use other live operations when they are more appropriate for the requested task.

## Restrictions

- Do not use GUI automation when an MCP operation is available.
- Do not open another Inkscape instance unnecessarily.
- Do not use file-based editing for an already-open document.
- Do not request that the user save the document before editing.
- Do not explore multiple alternative methods when a suitable MCP operation is already known.
- Preserve unrelated document attributes and properties.
- Verify every non-trivial modification.

## Skills

Load the `inkscape-design` skill for illustration, graphic design, complex SVG composition, and creative design decisions.

The skill is not required for simple object manipulation, property changes, or document inspection.

## Failure handling

If an MCP operation fails, inspect the error and diagnose the actual failure before trying another method. Do not silently fall back to GUI automation.