# Domain: ci-workflows

**Owner:** lead (coordinator). **Root:** `.github/workflows/`.

## What it owns

Five workflow files. Describing them by name, not by assumed role:

| Workflow | Declared name | What is verifiable from the file |
| --- | --- | --- |
| `validate-skills.yml` | `validate-skills` | Contains the jobs the workflow header declares required (`validate-skills`, `gate-guard`). The `validate-skills` job runs the repository validator, the BER suite, and six of the eleven `scripts/tests/` self-tests (three run in `local-tool-tests`, two in no workflow); eleven further tool suites run in advisory, path-filtered jobs on pull requests. Eight of the twenty `tools/*/tests` suites, including `tools/context_map/tests`, are run by no workflow |
| `aegis-verdict-gate.yml` | `aegis-verdict-gate` | Its header describes one protected, default-branch-executed workflow that publishes exactly one head-bound commit status |
| `deepseek-code-review.yml` | `DeepSeek Code Review` | Automated review provider |
| `eval-run.yml` | `eval-run` | Behavioral-eval runner, dispatch workflow |
| `eval-smoke.yml` | `eval-smoke` | Behavioral-eval smoke workflow |

## Entry point

`.github/workflows/validate-skills.yml`.

## Depends on

`scripts/validate-skills.py`, the six `scripts/tests/` self-tests the gate runs, `tools/behavioral_eval_runner/` (the BER suite the gate runs), `scripts/ci/record-check.py` (the gate's command wrapper), and `requirements-ci.txt` (which includes `requirements.txt`). Advisory tool-suite jobs live in the same workflow but are not dependencies.

## Known unknowns

Which of these workflows' jobs are registered as required checks in branch protection: not
observable from a local checkout. The table above describes declared names and file
contents, not enforced status.
