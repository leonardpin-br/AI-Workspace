# Shared Automation and Scripting

## 1. Purpose

This document defines common rules for MCP operations, application scripting, command-line automation, batch processing, failure handling, and verification.

It supplements application-specific skills. Application skills remain authoritative for their available interfaces and safety requirements.

## 2. When to Apply This Document

Read this document before:

- Writing or modifying reusable automation scripts.
- Executing complex or repetitive automation.
- Running background or batch operations.
- Designing retry or recovery procedures.
- Automating multiple documents, objects, or outputs.
- Establishing a new application integration or execution profile.

It is not necessary for a simple, well-understood inspection or modification whose required operation and schema have already been verified.

Read it once per task and reuse its rules throughout that task.

## 3. Capability Discovery

Before automation:

1. Identify the application and intended document or files.
2. Identify the operating system when relevant.
3. Inspect the available MCP tools, scripting interfaces, and process-execution capabilities.
4. Read relevant operation descriptions and argument schemas.
5. Identify required and optional arguments.
6. Identify filesystem, permission, and environment constraints.
7. Select the simplest supported method that satisfies the task.

Never invent tool names, operation names, arguments, executable paths, or capabilities.

## 4. Execution Contexts

Treat these as separate capabilities:

- Agent filesystem access.
- Application filesystem access.
- MCP server filesystem access.
- Shell or subprocess environment.
- Application process availability.
- MCP server availability.
- Live application connectivity.
- GUI availability.
- Background execution availability.

Success in one context does not prove success in another.

Do not assume that environment variables, working directories, permissions, or installation paths are shared across contexts.

## 5. Baseline and Scope

Before modification:

1. Establish the current application or document state.
2. Identify the intended target.
3. Preserve unrelated content.
4. Determine the intended output.
5. Check whether the output already exists.
6. Establish whether unsaved user changes are present when possible.

Use the smallest operation sequence that can safely accomplish the task.

## 6. Script Safety

Prefer scripts that are:

- Readable.
- Maintainable.
- Explicit about paths and parameters.
- Validated against the installed application version.
- Limited to the intended scope.
- Reusable when reuse provides real value.
- Idempotent when practical.

Do not execute untrusted, uninspected, or arbitrarily downloaded scripts.

Do not execute arbitrary scripts embedded in documents.

Do not access unrelated files, credentials, or system configuration.

Do not install or reinstall software automatically.

## 7. Idempotency and Existing State

Before creating an object, layer, document, material, style, or output:

1. Check whether the intended item already exists.
2. Determine whether it should be reused, updated, or separately created.
3. Avoid unintended duplicates.
4. Do not reset an entire document or scene unless explicitly requested.
5. Do not repeat a successful operation.

A second execution should not create unintended duplicate content.

## 8. File and Destination Handling

Resolve workspace paths using `AI_WORKSPACE`.

Store reusable automation scripts in:

`Scripts/<Application>/`

Store genuinely cross-application scripts in:

`Scripts/Common/`

Before writing output:

- Verify the destination directory.
- Construct the complete destination path.
- Check for filename collisions.
- Preserve source documents and assets.
- Do not silently choose another destination.
- Do not overwrite important existing files without authorization.

## 9. Failure Classification

When an operation fails, distinguish between:

- Invocation or schema rejection before execution.
- Application or operation error.
- Permission or filesystem failure.
- Missing executable or dependency.
- MCP connection failure.
- Timeout or interrupted response.
- Partial success.
- Successful execution with an unverified result.

Read the actual error and inspect the current state when safe.

Do not assume that an error response proves that no modification occurred.

## 10. Retry Budget

Unless an application skill defines a stricter limit:

1. Make one initial execution attempt.
2. Permit at most one genuinely different, safe alternative after a confirmed failure.
3. Permit no more than two document-modifying execution attempts for one logical operation.
4. Stop and report when the operation remains unsuccessful.

Never repeat an identical failed operation with identical parameters.

A call rejected before document execution because of an invocation-schema error may be corrected once using newly verified schema information.

After a timeout or unknown outcome:

1. Do not immediately repeat the modification.
2. Inspect the document or output state once when safe.
3. If the change is already present, verify it rather than repeating it.
4. If the state cannot be established, stop that operation and report the uncertainty.

Never recursively invoke repair operations or enter repeated inspection-and-repair loops.

## 11. Batch Processing

For batch work:

1. Inspect all intended inputs.
2. Define output naming and collision rules.
3. Preserve every source.
4. Process items independently when possible.
5. Record per-item status.
6. Prevent one failure from causing unrelated destructive actions.
7. Verify outputs individually or through an appropriate aggregate validation procedure.

Do not report complete batch success merely because the batch process exited successfully.

## 12. Background and GUI Operations

Do not assume that GUI-dependent operations work in background mode.

Do not launch a GUI solely for work that can be completed and verified safely through file-based tools.

Do not use file-based editing as a fallback for an already-open live document unless the application skill explicitly provides a safe, authorized reconciliation procedure.

Treat live modification, file modification, GUI synchronization, and saving as separate states.

## 13. Verification

Distinguish between:

- Command executed.
- Operation reported successful.
- Document or scene modified.
- Output saved or exported.
- Output structure verified.
- Visual result verified.
- Final delivery requirements verified.

Verify generated files exist and are not empty.

Inspect the actual document, scene, image, or publication when suitable tools are available.

Report errors, skipped items, unverified states, and remaining limitations.