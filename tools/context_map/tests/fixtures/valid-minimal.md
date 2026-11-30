date: 2026-11-30
scanned-commit: 12c48ec6d8622b8ebbed6b3f9df3832685caf3cc

## Purpose

Minimal valid fixture. It exercises the validator without describing the repository.

## Domains

### Domain: docs
- owner: fixture
- root: docs/
- entry_point: docs/delivery-workflow.md
- map: map/governance-docs.md
- paths:
  - docs/

### Domain: tools
- owner: fixture
- root: tools/
- entry_point: tools/aegis_delivery_control/cli.py
- map: map/delivery-tooling.md
- paths:
  - tools/

### Domain: skills
- owner: fixture
- root: .claude/skills/
- entry_point: .claude/skills/context-co-update-ci-gate/SKILL.md
- map: map/skills-library.md
- paths:
  - .claude/skills/

### Domain: scripts
- owner: fixture
- root: scripts/
- entry_point: scripts/validate-skills.py
- map: map/validation-scripts.md
- paths:
  - scripts/

### Domain: workflows
- owner: fixture
- root: .github/workflows/
- entry_point: .github/workflows/validate-skills.yml
- map: map/ci-workflows.md
- paths:
  - .github/workflows/

## Important paths

- docs/delivery-workflow.md

## Known unknowns

Fixture only.
