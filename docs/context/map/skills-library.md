# Domain: skills-library

**Owner:** lead (coordinator). **Root:** `.claude/skills/`.

## What it owns

The Agent Skills the repository ships: each `SKILL.md` carries YAML frontmatter and
a workflow body. `context-co-update-ci-gate` designs the context freshness gate;
`agent-startup-context-gate` designs the session-start read.

## Entry point

`.claude/skills/context-co-update-ci-gate/SKILL.md`.

## Canonical inventories

`tools/skills-manifest.json` and `docs/skills-catalog.md`. This map points at them
and deliberately does not re-list the skills.

## Known unknowns

Whether every skill in the manifest is discoverable by the routing rules: not checked.
