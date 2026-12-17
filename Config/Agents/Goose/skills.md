# Goose Skill Configuration

## 1. Authoritative Skill Location

The authoritative skills are maintained in:

`AI_WORKSPACE/Shared-Skills/`

Each skill has its own directory containing its authoritative `SKILL.md` and any supporting files.

## 2. Goose Global Skill Discovery

Goose discovers global skills in:

`~/.agents/skills/`

## 3. Integration Method

Create one symbolic link per skill inside `~/.agents/skills/`.

Each link must point from the skill's Goose discovery directory to its authoritative directory under `AI_WORKSPACE/Shared-Skills/`.

Example:

```text
~/.agents/skills/gimp-design
    -> AI_WORKSPACE/Shared-Skills/gimp-design/
```

`AI_WORKSPACE/...` represents a path resolved using the actual value of the `AI_WORKSPACE` environment variable. It is not a literal directory name.

## 4. Maintenance Rules

- Never maintain independent, editable copies of the same skill.
- Do not create standalone skill content directly in Goose's discovery directory.
- Always make content changes in the authoritative skill directory.
- Edit the authoritative `SKILL.md` and its supporting files, not an independent copy.
- Preserve one symbolic link per discovered skill.
- Restart Goose when necessary to refresh skill discovery.