date: 2026-11-30
scanned-commit: 12c48ec6d8622b8ebbed6b3f9df3832685caf3cc

## Purpose

This is the canonical context map for Project Aegis. It exists so that an agent
new to the repository, or resuming interrupted work, can find the owning domain,
the source roots and the entry point without rediscovering the tree. It is a
navigational index, not an authority: the source files, the approval register and
the delivery workflow govern where they disagree with this page.

**Owner** in this map means the accountable steward for a domain's changes. It is
not a substitute for code ownership: `.github/CODEOWNERS` records that once for the
whole repository and this map does not duplicate it.

Scope of this first map: the repository's engineering surfaces. It does not yet
describe the skill catalog item by item; that catalogue is
`docs/skills-catalog.md` and `tools/skills-manifest.json`, and this map points at
them rather than duplicating them.

## Domains

### Domain: delivery-tooling
- owner: lead (coordinator)
- root: tools/
- entry_point: tools/aegis_delivery_control/cli.py
- map: map/delivery-tooling.md
- paths:
  - tools/aegis_delivery_control/
  - tools/plan_preservation/
  - tools/record_verifier/
  - tools/behavioral_eval_runner/

### Domain: skills-library
- owner: lead (coordinator)
- root: .claude/skills/
- entry_point: .claude/skills/context-co-update-ci-gate/SKILL.md
- map: map/skills-library.md
- paths:
  - .claude/skills/

### Domain: governance-docs
- owner: owner (Peter) — the approval surface
- root: docs/
- entry_point: docs/delivery-workflow.md
- map: map/governance-docs.md
- paths:
  - docs/delivery-workflow.md
  - docs/approvals/
  - docs/roadmaps/
  - docs/evidence/

### Domain: ci-workflows
- owner: lead (coordinator)
- root: .github/workflows/
- entry_point: .github/workflows/validate-skills.yml
- map: map/ci-workflows.md
- paths:
  - .github/workflows/

### Domain: validation-scripts
- owner: lead (coordinator)
- root: scripts/
- entry_point: scripts/validate-skills.py
- map: map/validation-scripts.md
- paths:
  - scripts/

## Important paths

- docs/delivery-workflow.md
- AGENTS.md
- .github/workflows/validate-skills.yml
- .claude/skills/context-co-update-ci-gate/SKILL.md
- tools/aegis_delivery_control/

## Known unknowns

- Whether `tools/aegis_delivery_control` holds live CI-duration data for this
  repository, or only the capability to collect it: not verified.
- The complete dependency graph of `tools/behavioral_eval_runner`: only its
  top-level surface was read.
- Which protected paths are registered as required checks in branch protection:
  not observable from a local checkout.
