# Readiness Evidence Reference

Detail file for the owning [Release Readiness Reviewer](../SKILL.md).
Loaded on demand. For an auto-deploying merge, the pre-merge gate uses the
exact PR head or merge-queue candidate; verify the final merged commit and
artifact afterward. Unknown on a blocking dimension remains NO-GO.
CI means continuous integration; PR means pull request; SHA denotes a
commit hash; API means application programming interface; UI means user
interface; CODEOWNERS is the repository file assigning code review owners.

## Evidence table template — pass/blocking criteria per dimension

| Dimension | Passing evidence looks like | Blocking when |
| --- | --- | --- |
| CI on gated tree | every required check ran on the exact shipping SHA, or on the exact PR/merge-queue candidate before auto-deploying merge, with result + run link and final-commit follow-up | required check missing/failed/not-run on the gated tree; evidence only from an unrelated branch tip |
| Local-only profile | approved requirement IDs explicitly establish no hosted service, account/tenant backend or infrastructure; CI recorded as `not applicable: local-only (<requirement IDs>)`; artifact hash, opening command followed with what it produced, validation results, persistence/recovery observation, rehearsed rollback with primitive and result, and local data-at-rest security/privacy result all evidenced | any named requirement ID or local-only item missing/unverifiable; hosting applicability unknown, silent or conflicting; a folder name or stack label used as evidence |
| Provenance | private temporary index, initially absent, outside the worktree; `git read-tree --empty` for an unborn HEAD or `git read-tree HEAD` for an existing commit; `git add -A -- <intended files>`; `git write-tree`; recorded tree equals the initial or commit tree; real index and working files unchanged | provenance unverifiable or not equal to the commit tree; empty or reused index; `git stash create` used; cleanup path not verified |
| Artifact provenance | shipping artifact stamped with commit + run id and deploy consumes it; before an auto-deploying merge, verified build/provenance contract with actual artifact checked afterward | untracked rebuild-at-deploy; unstamped artifact; provenance chain broken |
| Test signal | suites that ran exercise the changed surface (coverage-mapper cross-check) | green suites that never touch the changed module; retried-to-green on release-relevant checks unexplained |
| Migrations | `secure-migration-reviewer` output for every migration in scope | any unreviewed migration; review found blockers unresolved |
| Rollback path | runbook for THIS release shape: primitive named, migration posture covered, rehearsal status stated | no runbook; "revert the commit" without deploy/data story; runbook assumptions broken by this scope |
| Feature flags | new behavior behind flags with recorded default decisions; kill-switch coverage for risky paths | flag defaulted ON without a recorded decision; no kill switch on a high-risk path |
| Docs/changelog | user-facing changes documented; breaking changes called out | breaking change undocumented |
| Observability | dashboard/alert coverage for the new surface; on-call staffed for the release window | new surface invisible; nobody watching the window |
| Approvals | change-class approvals recorded (per `change-classification-gate` mapping) | required approval absent or granted for a different scope |

## Verdict rules

- Any blocking cell → **NO-GO**. Unknown/unverifiable on a blocking
  dimension → **NO-GO** (unknown ≠ pass).
- Blocking items must each carry the exact evidence that would flip them —
  the gate's output is an evidence request list, not a mood.
- The local-only profile applies only from approved requirements. Inside it,
  CI is `not applicable: local-only (<requirement IDs>)`; all six local-only
  evidence items are required. Hosted releases keep the full CI floor —
  missing/not-run or unknown checks are NO-GO.
- `CONDITIONAL-GO` is available only when no blocking dimension is failed or
  unknown and every remaining condition is nonblocking, with its closure
  evidence, an owner, a monitoring/closure plan and a date named. No owner or
  plan escalates the condition to blocking → NO-GO. It never converts an
  unknown into a pass.
- Conflicting requirements about hosting stop the gate: surface the conflict
  and ask the human to resolve applicability; an unverifiable provenance hash
  is blocking.
- Ship-with-awareness risks (non-blocking) each need a monitoring plan and
  an owner, otherwise they escalate to blocking.
- Overrides are human decisions routed through `human-approval-boundary`
  and recorded as overrides — the gate never relabels a NO-GO.

## Common evidence sources

- Branch protection / pipeline config → the required-check list
  (`ci-pipeline-architect` design).
- CI run API/UI filtered to the exact gated tree SHA → check states + links;
  verify the final shipping SHA after an auto-deploying merge.
- Artifact registry metadata → provenance fields.
- Migration PR + `secure-migration-reviewer` report.
- `rollback-runbook-author` artifact + rehearsal log.
- Flag-management system → flag states, defaults, owners.
- Dashboards/alert definitions → observability coverage
  (`observability-operator` / `slo-reliability-architect`).
- PR approvals / CODEOWNERS log → approval records.
