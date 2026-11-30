# Domain: ci-workflows

**Owner:** lead (coordinator). **Root:** `.github/workflows/`.

## What it owns

The two check surfaces: `validate-skills.yml` (the merge gate) and
`deepseek-code-review.yml` (automated review).

## Entry point

`.github/workflows/validate-skills.yml`.

## Depends on

`scripts/validate-skills.py`, `requirements.txt`, and each tool's `tests/` directory.

## Known unknowns

Which jobs are registered as required checks in branch protection: not observable
from a local checkout.
