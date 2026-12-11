# Goose Skill Configuration

Authoritative skill location:

AI_WORKSPACE/Shared-Skills/

Goose global skill discovery:

~/.agents/skills/

Integration method:

Create symbolic links from individual skill directories
inside ~/.agents/skills/ to their authoritative directories
inside AI_WORKSPACE/Shared-Skills/.

Example:

~/.agents/skills/gimp-design
    -> AI_WORKSPACE/Shared-Skills/gimp-design/

Rules:

- Never maintain independent skill copies.
- Never edit files inside the Goose discovery directory.
- Always edit the authoritative SKILL.md.
- Restart Goose when necessary to refresh skill discovery.
