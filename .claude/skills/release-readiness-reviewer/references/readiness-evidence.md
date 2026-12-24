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
| Local-only profile | approved requirement IDs explicitly establish no hosted service, account/tenant backend or infrastructure; the requirement text and its approval record (human approver, date, IDs, approved scope, immutable reference) are human-approved through `human-approval-boundary` and exist at the merge-base (or, for an unborn repository, carry an immutable pre-change approval timestamp); CI recorded as `not applicable: local-only (<requirement IDs>)`; artifact hash, opening command followed with what it produced, validation results, persistence/recovery observation, rehearsed rollback with primitive and result, and local data-at-rest security/privacy result all evidenced; every non-CI dimension evidenced or, only where demonstrably inapplicable to this release with the observed basis stated, `N/A: <reason>`; `N/A` never skips an applicable check; approvals are evidenced, never marked `N/A` | any requirement ID or approval-record field missing or unverifiable, human approval absent, or requirement/approval introduced or edited in the gated change, absent at the merge-base, or (for an unborn repository) lacking an immutable pre-change approval timestamp; any local-only item missing/unverifiable; a non-CI dimension missing without an observed-basis `N/A`, or marked `N/A` to skip an applicable check; hosting applicability unknown, silent or conflicting, or hosted-dependent artifacts conflicting with the claim — blocks this profile only (hosted floor governs; not itself a release blocker); a folder name or stack label used as evidence |
| Tree provenance | applies to every release; private temporary index, initially absent, outside the worktree; `git read-tree --empty` for an unborn HEAD or `git read-tree HEAD` for an existing commit; `git add -A -- <intended files>`, or a whole-worktree `git add -A` only when it is seeded (`read-tree HEAD`, or `read-tree --empty` for an unborn HEAD) and the shipment is the entire worktree; `git write-tree`; for an unborn HEAD or an existing HEAD with uncommitted shipped changes the recorded tree is verified against the intended file list and blob hashes, and for already-committed shipped changes it equals the commit tree; the post-commit comparison (`git rev-parse HEAD^{tree}`) is performed once the owner commits and otherwise recorded as pending; real index and working files unchanged; a delegated read-only review records complete, internally consistent operator-attested outputs as attested, not independently verified | provenance unverifiable, missing, or not equal to the expected tree for the state; a tracked-but-ignored path omitted by an unseeded whole-worktree add; empty or reused index; `git stash create` used; delegated review missing or inconsistent operator-attested outputs; retention record missing — post-merge cleanup path or ledger is not a gate-time blocking condition, and an unresolved cleanup path is retained as UNKNOWN |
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
  CI is `not applicable: local-only (<requirement IDs>)` and all six local-only
  evidence items are required. CI is the only dimension the profile replaces:
  tests, migrations, rollback, flags, docs/changelog, observability and
  approvals keep their normal blocking status, evidenced or recorded as
  `N/A: <reason>` only where the dimension is demonstrably inapplicable to this
  release with the observed basis stated; `N/A` never skips an applicable
  check, and approvals are evidenced rather than marked `N/A`. Hosted releases
  keep the full CI floor — missing/not-run or unknown checks are NO-GO.
  Release-tree provenance applies to every release, hosted included.
- `CONDITIONAL-GO` is available for every release only when no blocking
  dimension is failed or unknown and every remaining condition is nonblocking,
  with its closure evidence, an owner, a monitoring/closure plan and a date
  named; the release does not proceed until the condition is evidenced and the
  human authorizes through `human-approval-boundary`. No owner, plan or date
  escalates the condition to blocking → NO-GO. It never converts an unknown
  into a pass. Only the exact token `GO` authorizes release.
- Conflicting or unknown hosting applicability keeps the hosted floor (per
  `change-classification-gate`): the gate returns the hosted-floor verdict —
  NO-GO where the hosted evidence is missing — and names the conflict for the
  human; the verdict is not withheld. An unverifiable provenance hash is
  blocking.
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
