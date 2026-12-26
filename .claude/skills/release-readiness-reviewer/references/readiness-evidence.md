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
| Local-only profile | approved requirement IDs explicitly establish no hosted service, account/tenant backend or infrastructure; with a merge-base, the requirement text and IDs must exist at the merge-base or earlier; the approval reference (human approver, date, IDs, approved scope) is human-approved through `human-approval-boundary` and anchored in an external immutable record with a server-side or otherwise independently verifiable timestamp (issue/PR comment id or external approval-register entry) or in a gate-time human-approval-boundary confirmation captured as an immutable confirmation ID or record retrievable independently of gate-output prose, not an in-repo file alone; when no merge-base exists (unborn, orphan or unrelated history), both the requirement text/IDs and the approval are external immutable records with independently verifiable pre-change timestamps before the change's first work (the earliest independently verifiable server-side timestamp of the gated change — first pushed or PR-visible commit, PR opened or updated, or an independently timestamped external record; record its source, and if unavailable the profile is unavailable), and the gate-time route is unavailable; CI recorded as `not applicable: local-only (<requirement IDs>)`; artifact hash, opening command followed with what it produced, validation results, persistence/recovery observation, rehearsed rollback with primitive and result, and local data-at-rest security/privacy result all evidenced; every non-CI dimension evidenced, except only tests, migrations, rollback, flags, docs/changelog and observability may be `N/A: <reason>` where demonstrably inapplicable to this release with the observed basis stated; `N/A` never skips an applicable check; approvals, artifact provenance and tree provenance are always evidenced, never `N/A` | any requirement ID, requirement-text location or approval-record field missing or unverifiable, human approval absent, or requirement introduced or edited in the gated change, requirement text/IDs absent at the merge-base, or (when no merge-base exists because the repository is unborn, orphan or has unrelated history) either the requirement text/IDs or the approval not an external immutable record with an independently verifiable pre-change timestamp, or the first-work timestamp unavailable; only an in-repo approval file with no external immutable anchor or an immutable gate-time human-approval-boundary confirmation ID or record retrievable independently of gate-output prose; a worktree file, filesystem mtime or gate-agent note used as evidence; any local-only item missing/unverifiable; a non-CI dimension missing without an observed-basis `N/A`, or marked `N/A` to skip an applicable check; hosting applicability unknown, silent or conflicting, or hosted-dependent artifacts conflicting with the claim — blocks this profile only (hosted floor governs; not itself a release blocker); a folder name or stack label used as evidence |
| Tree provenance | applies to every release; step 0 records the real-index hash or absence, `git --no-optional-locks status --porcelain=v2`, and a deterministic working-tree content baseline (SHA-256 per file in the explicit intended-file list and every path shown by the status output, or the absent state when deleted; for a symlink its type and target without following the link; no reliance on mtime; an unobtainable baseline is UNKNOWN → NO-GO); private temporary index, initially absent, outside the worktree; `git read-tree --empty` for an unborn HEAD; for an already-committed release whose checkout HEAD equals the release commit, `git read-tree <release-sha>` and comparison with `<release-sha>^{tree}`; if shipped changes are already committed and checkout HEAD is not the release commit, the gate stops, records the release SHA/tag and checkout HEAD, does not seed or claim a comparison, records tree provenance as not verified, and returns NO-GO; for still-uncommitted shipped changes, seed from the base HEAD, record the base HEAD and "no release commit yet" (never a fabricated release SHA), and use an explicit intended-file list; committed change lists are derived with `git diff --name-status <recorded-base> <release-sha>`; every temporary-index add is explicit (`git add -A -- <explicit list>`); no pathless whole-worktree add, and an entire-worktree shipment enumerates every non-ignored worktree path in the intended list; loose objects may persist in backups and are not reliably removed by GC, so untracked, non-intended and sensitive paths are excluded before the add; `git write-tree`; for an unborn HEAD or an existing HEAD with uncommitted shipped changes the recorded tree is verified against the explicit intended-file list, the temp-index `git ls-files -s` matches `git ls-tree -r`, and each filtered working-file blob (`git hash-object --path=<path> -- <path>`) matches; for already-committed shipped changes the temp index is seeded from the release commit only when checkout HEAD equals it, and the recorded tree equals the release commit's tree (`<release-sha>^{tree}`) with the release SHA and checkout HEAD recorded; the release commit exists and the post-commit comparison against `<release-sha>^{tree}` has been performed and matched, otherwise the state is recorded only as `PENDING` and is NO-GO; step 7 recomputes and compares the real-index hash, working-tree content baseline and status output; a delegated read-only review records complete, internally consistent operator-attested outputs as attested, not independently verified, with `PENDING` recorded only as NO-GO and never satisfying provenance | provenance unverifiable, missing, or not equal to the expected tree for the state; release SHA, checkout HEAD or structural repository-state check unresolved; already-committed shipped changes with checkout HEAD not the release commit; the release commit absent or the post-commit comparison only `PENDING`; an already-committed release seeded from HEAD or an unrelated commit; a tracked-but-ignored path omitted from the explicit intended list; empty or reused index; `git stash create` used; delegated review missing or inconsistent operator-attested outputs; a read-only object store with uncommitted or unborn changes is a hard NO-GO; retention/cleanup is not a gate-time blocking condition — a missing or UNKNOWN retention entry is recorded and retained |
| Artifact provenance | shipping artifact stamped with commit + run id and deploy consumes it; before an auto-deploying merge, verified build/provenance contract with actual artifact checked afterward | untracked rebuild-at-deploy; unstamped artifact; provenance chain broken |
| Test signal | suites that ran exercise the changed surface (coverage-mapper cross-check) | green suites that never touch the changed module; retried-to-green on release-relevant checks unexplained |
| Migrations | `secure-migration-reviewer` output for every migration in scope | any unreviewed migration; review found blockers unresolved |
| Rollback path | runbook for THIS release shape: primitive named, migration posture covered, rehearsal status stated | no runbook; "revert the commit" without deploy/data story; runbook assumptions broken by this scope |
| Feature flags | new behavior behind flags with recorded default decisions; kill-switch coverage for risky paths | flag defaulted ON without a recorded decision; no kill switch on a high-risk path |
| Docs/changelog | user-facing changes documented; breaking changes called out | breaking change undocumented |
| Observability | dashboard/alert coverage for the new surface; on-call staffed for the release window; for a local-only artifact, the recorded local log or signal that detects a bad release | new surface invisible; nobody watching the window or no recorded local signal |
| Approvals | change-class approvals recorded (per `change-classification-gate` mapping) | required approval absent or granted for a different scope |

## Verdict rules

- Any blocking cell → **NO-GO**. Unknown/unverifiable on a blocking
  dimension → **NO-GO** (unknown ≠ pass).
- Blocking items must each carry the exact evidence that would flip them —
  the gate's output is an evidence request list, not a mood.
- The local-only profile applies only from approved requirements. Inside it,
  CI is `not applicable: local-only (<requirement IDs>)` and all six local-only
  evidence items are required. CI is the only dimension the profile replaces:
  tests, migrations, rollback, flags, docs/changelog and observability keep
  their normal blocking status, evidenced or recorded as `N/A: <reason>` only
  where the dimension is demonstrably inapplicable to this release with the
  observed basis stated; approvals, artifact provenance and tree provenance
  keep their normal blocking status and are always evidenced, never `N/A`;
  `N/A` never skips an applicable check. Hosted releases keep the full CI floor
  — missing/not-run or unknown checks are NO-GO. Release-tree provenance
  applies to every release, hosted included.
- Tree provenance is a pre-release condition: a pending comparison is recorded
  only as `PENDING` (NO-GO) and never satisfies it. A verified intended-file
  tree with no release commit yet or a post-commit comparison still pending is
  NO-GO. For already-committed shipped changes, if the checkout HEAD is not the
  release commit the gate stops, records the release SHA/tag and checkout HEAD,
  does not seed or claim a comparison, and returns NO-GO. GO requires the
  release commit to exist and its tree (`<release-sha>^{tree}`) to match the
  recorded tree.
- `CONDITIONAL-GO` is available for every release only when no blocking
  dimension is failed or unknown and every remaining condition is nonblocking,
  with its closure evidence, an owner, a monitoring/closure plan and a date
  named; the release does not proceed until the condition is evidenced and the
  human authorizes through `human-approval-boundary`. Missing closure evidence,
  an owner, a monitoring/closure plan or a date escalates the condition to
  blocking → NO-GO. It never converts an unknown into a pass. Only the exact
  token `GO` authorizes release. An item that must be completed or evidenced
  before release proceeds is a conditional item and drives CONDITIONAL-GO even
  if no date was offered; canonical conditional item: condition, closure
  evidence, owner, monitoring/closure plan and date. A ship-with-awareness risk
  is a residual risk with no pre-release action and needs an owner and
  monitoring plan; canonical ship-with-awareness risk: risk, owner and
  monitoring plan, and missing an owner or monitoring plan escalates to
  blocking → NO-GO; it stays under GO only when both are present.
- Conflicting or unknown hosting applicability keeps the hosted floor (per
  `change-classification-gate`): the gate returns the hosted-floor verdict —
  NO-GO where the hosted evidence is missing — and names the conflict for the
  human; the verdict is not withheld. An unverifiable provenance hash is
  blocking.
- Ship-with-awareness risks are residual risks with no pre-release action; each
  needs a monitoring plan and an owner and stays under GO, and a missing owner
  or monitoring plan escalates to blocking → NO-GO. A required pre-release
  action is a conditional item, not a ship-with-awareness risk; omitting its
  date does not reclassify it, and missing closure evidence, an owner, a
  monitoring/closure plan or a date makes it blocking → NO-GO.
- Overrides are human decisions routed through `human-approval-boundary`
  and recorded as overrides — the gate never relabels a NO-GO.
- Output grammar: the `Verdict:` line carries exactly one of GO, CONDITIONAL-GO
  or NO-GO; `Reason:` carries the prose. Consumers parse that exact token and
  never use substring or endsWith("GO") matching.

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
