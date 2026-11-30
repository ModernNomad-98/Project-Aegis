# Domain: ci-workflows

**Owner:** lead (coordinator). **Root:** `.github/workflows/`.

## What it owns

Five workflow files. Describing them by name, not by assumed role:

| Workflow | Declared name | What is verifiable from the file |
| --- | --- | --- |
| `validate-skills.yml` | `validate-skills` | Runs the repository validator and each tool's test suite; the merge gate |
| `aegis-verdict-gate.yml` | `aegis-verdict-gate` | Its header describes one protected, default-branch-executed workflow that publishes exactly one head-bound commit status |
| `deepseek-code-review.yml` | `DeepSeek Code Review` | Automated review provider |
| `eval-run.yml` | `eval-run` | Behavioral-eval runner, dispatch workflow |
| `eval-smoke.yml` | `eval-smoke` | Behavioral-eval smoke workflow |

## Entry point

`.github/workflows/validate-skills.yml`.

## Depends on

`scripts/validate-skills.py`, `requirements.txt`, and each tool's `tests/` directory.

## Known unknowns

Which of the five jobs are registered as required checks in branch protection: not
observable from a local checkout. The table above describes declared names and file
contents, not enforced status.
