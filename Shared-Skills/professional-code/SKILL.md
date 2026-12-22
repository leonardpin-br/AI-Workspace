---
name: professional-code
description: Use when generating, modifying, extending, reviewing, or maintaining programming or scripting code intended to be kept, reused, maintained, distributed, or integrated into a project. Do not use for temporary code, one-off commands, or code used exclusively for immediate task execution. Provides language-independent standards for code quality, architecture, maintainability, documentation, conventions, security, error handling, testing, and validation. Requires Google-style docstrings for Python code where appropriate.
---

# Professional Code

## Purpose

Establish consistent professional software engineering standards for generating, modifying, reviewing, and maintaining programming and scripting code intended for long-term use.

The objective is to ensure that generated code is reliable, secure, maintainable, readable, well-documented, reusable, and appropriate for its intended environment.

This skill is language-independent and agent-platform-independent. Its principles apply regardless of the AI agent, development environment, operating system, programming language, or scripting language being used.

## 1. Activation and Scope

### 1.1 When to use this skill

Apply this skill whenever generating, modifying, extending, or reviewing code that the user intends to keep, reuse, maintain, distribute, or integrate into a project.

Examples include:

- Creating reusable scripts and automation tools.
- Developing applications, libraries, modules, and utilities.
- Creating or modifying project source files.
- Implementing reusable functions, classes, and components.
- Developing infrastructure and configuration automation.
- Maintaining and refactoring existing code.
- Reviewing code intended for continued use.
- Creating code that will become part of a persistent project or shared workspace.

### 1.2 When not to use this skill

Do not apply this skill to temporary code or code generated exclusively to accomplish an immediate task.

Examples include:

- One-off shell commands.
- Temporary scripts used for troubleshooting.
- Short-lived code snippets used for demonstrations.
- Simple expressions executed to inspect or transform data.
- Temporary code used internally during task execution.
- Disposable code used to validate a hypothesis or investigate an issue.

Do not unnecessarily introduce software engineering overhead into simple, temporary operations.

### 1.3 Determining whether the skill applies

Determine whether the generated code is intended to become a reusable deliverable.

Consider the user's stated intentions, the surrounding project context, and the expected lifetime of the code.

When the intended use is unclear and the distinction materially affects the implementation, ask the user whether the code is intended for reuse.

Do not assume that every programming or scripting request requires this skill.

## 2. General Engineering Principles

All code developed under this skill must follow these principles.

### 2.1 Correctness

- Implement the requested functionality accurately.
- Avoid assumptions that could introduce incorrect behavior.
- Handle expected inputs, outputs, and execution conditions.
- Consider edge cases and failure scenarios.
- Preserve existing functionality when modifying established code.
- Never claim that code has been tested or verified unless the corresponding checks have actually been performed.

### 2.2 Simplicity

- Prefer simple, understandable solutions.
- Avoid unnecessary complexity and abstractions.
- Do not introduce dependencies without a justified reason.
- Avoid implementing functionality that the user has not requested unless it is necessary for correctness, security, or reliability.
- Prefer established language features and standard libraries when appropriate.

### 2.3 Maintainability

- Organize code into logical and cohesive components.
- Use meaningful names for variables, functions, classes, modules, and files.
- Avoid unnecessary duplication.
- Separate responsibilities appropriately.
- Keep functions and methods focused on clearly defined tasks.
- Make future modifications straightforward.

### 2.4 Consistency

- Follow the conventions and architecture of the existing project.
- Respect established naming conventions, directory structures, and coding patterns.
- Prefer consistency with the existing codebase over introducing an unrelated personal style.
- Do not silently introduce incompatible architectural changes.

### 2.5 Portability and compatibility

- Consider the target operating system, runtime, interpreter, and application versions.
- Avoid unnecessary platform-specific assumptions.
- Clearly identify platform-specific behavior when unavoidable.
- Respect the project's existing compatibility requirements.
- Do not use language features unavailable in the declared minimum supported version.

## 3. Code Quality and Implementation Standards

### 3.1 Coding conventions

Follow the official style guide or widely accepted conventions for the relevant programming or scripting language.

Examples include:

- Python: PEP 8 and the official Python documentation.
- JavaScript: established ECMAScript conventions and the applicable project style guide.
- TypeScript: official TypeScript recommendations and established project conventions.
- Bash: Google's Shell Style Guide.
- PHP: PSR standards, particularly PSR-12 where applicable.
- Go: official Go formatting and coding conventions.
- PowerShell: approved PowerShell scripting practices and established community conventions.

When no widely accepted standard exists, use a consistent, readable, and professional style.

Use automatic formatters and linters when appropriate and available.

### 3.2 Naming and structure

- Use descriptive and meaningful identifiers.
- Avoid ambiguous abbreviations.
- Follow language-specific naming conventions.
- Organize modules and files according to their responsibilities.
- Keep public interfaces clear and predictable.
- Avoid excessively long functions and methods.
- Avoid unnecessary global state.

### 3.3 Functions, classes, and interfaces

- Give each function or method a clearly defined responsibility.
- Define appropriate inputs, outputs, and expected behavior.
- Validate inputs when necessary.
- Use appropriate abstractions without overengineering.
- Design interfaces to be predictable and consistent.
- Document public functions, methods, classes, and modules where appropriate.

### 3.4 Dependencies

- Prefer standard libraries when they provide an appropriate solution.
- Introduce third-party dependencies only when their benefits justify the additional complexity.
- Identify external dependencies and their purpose.
- Specify relevant version requirements.
- Consider dependency maintenance, compatibility, and security.
- Never assume that an external dependency is installed without establishing that requirement.

## 4. Documentation and Comments

### 4.1 General documentation requirements

Code must be documented using the established documentation convention for its language.

Document public interfaces, non-obvious behavior, important assumptions, configuration requirements, and usage expectations.

Documentation should explain:

- What the component does.
- Its purpose and responsibilities.
- Relevant parameters and their expected types.
- Return values and their meaning.
- Exceptions, errors, or failure conditions.
- Important side effects.
- External dependencies or environmental requirements.

Do not add documentation that merely repeats what is already obvious from the code.

### 4.2 Python documentation

For Python code, use **Google Python Style Guide conventions**, particularly the Google-style docstring format.

Apply Google-style docstrings to modules, classes, functions, and methods where appropriate.

Document relevant sections such as:

- Summary.
- Args.
- Returns.
- Raises.
- Attributes.
- Examples, when useful.

Use appropriate type annotations alongside docstrings.

Example:

```python
from decimal import Decimal


def calculate_total(price: Decimal, quantity: int) -> Decimal:
    """Calculate the total price of an item.

    Args:
        price: Unit price of the item.
        quantity: Number of items.

    Returns:
        The calculated total price.

    Raises:
        ValueError: If price or quantity is negative.
    """
    if price < 0 or quantity < 0:
        raise ValueError("Price and quantity must be non-negative.")

    return price * quantity
```

Follow Google's conventions consistently rather than mixing multiple docstring styles.

### 4.3 Comments

- Write comments when they explain why something is done, rather than simply repeating what the code does.
- Document non-obvious decisions and important implementation details.
- Explain workarounds and compatibility considerations.
- Document limitations and assumptions where relevant.
- Keep comments accurate and synchronized with the implementation.
- Avoid redundant, misleading, or outdated comments.

## 5. Reliability and Error Handling

### 5.1 Input validation

- Validate external and user-provided inputs when appropriate.
- Check required parameters and configuration values.
- Handle missing, malformed, or unexpected input.
- Avoid relying on assumptions about external data.

### 5.2 Error handling

- Handle expected errors explicitly.
- Use language-appropriate exception and error-handling mechanisms.
- Provide meaningful error messages.
- Avoid silently ignoring failures.
- Do not use overly broad exception handling unless there is a justified reason.
- Preserve useful diagnostic information.
- Ensure that resources are properly released when errors occur.

### 5.3 Edge cases

Consider relevant edge cases, including:

- Empty or missing values.
- Invalid input types.
- Unexpected data formats.
- Permission problems.
- Missing files or directories.
- Network and external service failures.
- Resource limitations.
- Unsupported software versions.
- Interrupted operations.

Do not add unnecessary defensive checks for scenarios that are impossible under the established interface contract.

### 5.4 Logging

When logging is appropriate:

- Use the logging facilities recommended by the language or framework.
- Choose appropriate severity levels.
- Include useful diagnostic context.
- Avoid exposing passwords, tokens, credentials, personal information, or other sensitive data.
- Avoid using console output as a substitute for proper logging in reusable applications and libraries.

## 6. Security Standards

Security must be considered throughout the development process.

### 6.1 General security practices

- Follow the principle of least privilege.
- Validate and appropriately handle untrusted input.
- Avoid insecure defaults.
- Do not hardcode credentials, passwords, API keys, or tokens.
- Use environment variables or appropriate secret-management mechanisms when suitable.
- Avoid exposing sensitive information in logs, error messages, or output.
- Use secure communication mechanisms when communicating with external services.
- Consider filesystem permissions and access controls.

### 6.2 Common security concerns

Evaluate relevant risks, including:

- Command injection.
- SQL injection.
- Cross-site scripting (XSS).
- Path traversal.
- Insecure deserialization.
- Improper authentication and authorization.
- Insecure handling of files and temporary directories.
- Unsafe handling of subprocesses.
- Insecure network communication.
- Dependency vulnerabilities.

Use language- and framework-specific secure coding practices.

Do not introduce security mechanisms that provide only an appearance of protection without addressing the underlying risk.

### 6.3 Security-sensitive operations

Operations involving elevated privileges, system configuration, filesystem modification, external commands, network access, or destructive actions must be implemented carefully.

Where appropriate:

- Validate the intended operation.
- Minimize privileges.
- Avoid unnecessary destructive behavior.
- Provide clear failure handling.
- Make potentially destructive operations explicit.
- Prefer safe defaults.
- Avoid irreversible operations without appropriate safeguards.

## 7. Testing and Validation

### 7.1 Testing

Implement appropriate tests according to the complexity and purpose of the code.

When relevant, consider:

- Unit tests.
- Integration tests.
- Functional tests.
- Input validation tests.
- Error-handling tests.
- Regression tests.
- Compatibility tests.

Use established testing frameworks for the relevant language whenever appropriate.

When modifying existing code:

- Run relevant existing tests before and after the change when practical.
- Add or update regression coverage for fixed defects and changed behavior.
- Do not remove, weaken, skip, or rewrite unrelated tests merely to make the change pass.
- Distinguish pre-existing failures from regressions introduced by the change.
- Keep test data and fixtures free of real credentials and unnecessary sensitive information.

### 7.2 Static analysis and formatting

When available and appropriate, use:

- Language-specific linters.
- Static analysis tools.
- Automatic formatters.
- Type checkers.
- Security analysis tools.

Address relevant warnings and errors rather than ignoring them without justification.

### 7.3 Validation honesty

Clearly distinguish between:

- Code that has only been generated.
- Code that has been reviewed.
- Code that has passed static analysis.
- Code that has been executed.
- Code that has passed automated tests.
- Code that has been validated in its actual target environment.

Never claim successful execution, testing, or compatibility without supporting evidence.

If validation cannot be performed, explicitly state what remains unverified.

## 8. Project and Environment Awareness

Before generating or modifying reusable code:

- Inspect the relevant existing project structure when access is available.
- Read the target files and relevant surrounding code before editing them.
- Identify the target runtime, interpreter, operating system, and relevant application versions.
- Review existing project conventions and documentation.
- Identify existing dependencies and available utilities.
- Respect the project's established architecture.
- Avoid duplicating functionality that already exists.
- Consider integration with the surrounding project.

### 8.1 Project documentation discovery

Read the relevant project README and any architecture documentation it references before changing established behavior. Architecture documents are authoritative for the decisions and constraints they explicitly record; the implementation and verified target environment remain authoritative for actual behavior.

Read only documentation relevant to the component being changed. Do not assume that a document's existence in a documentation directory makes it known to an agent: provide a reading trigger in an applicable skill and a discovery link in the project README.

For the AI-Workspace GIMP Comfy Cloud plugin, before reviewing, modifying, debugging, or extending `Scripts/GIMP/gimp-comfy-cloud/`, read:

- `Scripts/GIMP/gimp-comfy-cloud/README.md`.
- `Documentation/Architecture/gimp-comfy-cloud-plugin.md`.

This trigger does not apply to ordinary use of the plugin or unrelated GIMP work.

When modifying an existing project:

- Preserve the user's existing work and unrelated files.
- Inspect version-control state when available so existing changes are not mistaken for your own or overwritten.
- Keep changes scoped to the requested outcome and avoid unrelated reformatting or refactoring.
- Preserve public interfaces and backward compatibility unless a change is requested or necessary.
- Do not overwrite, delete, or reset existing work without authorization.

For code intended for a shared or persistent workspace, respect that workspace's established directory organization, configuration conventions, interoperability requirements, and project documentation. Use workspace-specific environment variables or path conventions only when required by the actual environment; do not make them universal prerequisites for using this skill.

Do not invent project structures, dependencies, configuration files, tools, or existing functionality. Inspect the capabilities available in the current environment rather than assuming a particular agent platform or tool interface.

If relevant information is unavailable, state the assumptions being made.

## 9. Code Delivery Standards

When delivering reusable code:

### 9.1 Implementation

Provide complete, coherent, and usable code appropriate to the requested scope.

Avoid presenting incomplete pseudocode as a finished implementation.

If the requested scope is intentionally partial, clearly identify what is omitted.

### 9.2 Usage documentation

When appropriate, explain:

- The purpose of the code.
- Its dependencies.
- Required software versions.
- Installation or configuration requirements.
- How to execute or integrate it.
- Expected inputs and outputs.
- Relevant limitations.

Include concise usage examples when they improve understanding or usability.

### 9.3 Configuration

Separate configurable values from implementation logic where appropriate.

Document configuration parameters and provide sensible defaults.

Never include real credentials or sensitive values in example configurations.

### 9.4 Delivery transparency

Identify relevant assumptions, compatibility constraints, dependencies, limitations, and unverified aspects.

When modifying existing files, explain the significant changes and any relevant migration or compatibility considerations.

Do not claim that files have been created, modified, installed, or tested unless those actions have actually been performed.

## 10. Priority of Standards

When applying this skill, use the following priority order:

1. User's explicit requirements.
2. Existing project architecture, conventions, and compatibility requirements.
3. Official language, framework, and platform documentation.
4. Established industry standards and recognized best practices.
5. General recommendations contained in this skill.

If two requirements conflict, identify the conflict and choose an appropriate solution rather than silently ignoring either requirement.

Do not sacrifice correctness, security, or compatibility merely to follow a stylistic preference.

## 11. Final Quality Standard

Before considering reusable code complete, evaluate it against the following criteria:

- Does it correctly implement the requested functionality?
- Is it readable and understandable?
- Does it follow the appropriate language conventions?
- Is it properly documented?
- Does it handle relevant errors and edge cases?
- Does it consider security implications?
- Does it avoid unnecessary complexity and dependencies?
- Is it compatible with the intended environment?
- Is it maintainable and suitable for future reuse?
- Have its limitations and validation status been communicated accurately?

The goal is not to produce the largest, most sophisticated, or most abstract implementation.

The goal is to produce the simplest implementation that satisfies the requirements while meeting professional standards for correctness, security, reliability, maintainability, and usability.
