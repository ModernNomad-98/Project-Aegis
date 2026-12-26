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
| Local-only profile | approved requirement IDs explicitly establish no hosted service, account/tenant backend or infrastructure; with a merge-base, the requirement text and IDs must exist at the merge-base or earlier; the approval reference (human approver, date, IDs, approved scope) is human-approved through `human-approval-boundary` and anchored in an external immutable record with a server-side or otherwise independently verifiable timestamp (issue/PR comment id or external approval-register entry) or in a gate-time human-approval-boundary confirmation captured as an immutable confirmation ID or record retrievable independently of gate-output prose, not an in-repo file alone; when no merge-base exists (unborn, orphan or unrelated history), both the requirement text/IDs and the approval are external immutable records with independently verifiable pre-change timestamps before the change's first work (the earliest independently verifiable server-side timestamp of the gated change — first pushed or PR-visible commit, PR opened or updated, or an independently timestamped external record; record its source, and if unavailable the profile is unavailable), and the gate-time route is unavailable; CI recorded as `not applicable: local-only (<requirement IDs>)`; artifact hash, opening command followed with what it produced, validation results, persistence/recovery observation, rehearsed rollback with primitive and result, and local data-at-rest security/privacy result all evidenced; every non-CI dimension evidenced, except only tests, migrations, rollback, flags, docs/changelog and observability may be `N/A: <reason>` where demonstrably inapplicable to this release with the observed basis stated; `N/A` never skips an applicable check; approvals, artifact provenance and tree provenance are always evidenced, never `N/A` | any requirement ID, requirement-text location or approval-record field missing or unverifiable, human approval absent, or requirement introduced or edited in the gated change, when a merge-base exists requirement text/IDs absent at the merge-base and at every earlier commit, or (when no merge-base exists because the repository is unborn, orphan or has unrelated history) either the requirement text/IDs or the approval not an external immutable record with an independently verifiable pre-change timestamp, or the first-work timestamp unavailable; only an in-repo approval file with no external immutable anchor or an immutable gate-time human-approval-boundary confirmation ID or record retrievable independently of gate-output prose; a worktree file, filesystem mtime or gate-agent note used as evidence; any local-only item missing/unverifiable; a non-CI dimension missing without an observed-basis `N/A`, or marked `N/A` to skip an applicable check; hosting applicability unknown, silent or conflicting, or hosted-dependent artifacts conflicting with the claim — blocks this profile only (hosted floor governs; not itself a release blocker); a folder name or stack label used as evidence |
| Tree provenance | applies to every release; step 0 records the real-index hash or absence, `git --no-optional-locks status --porcelain=v2`, and a deterministic working-tree content baseline (SHA-256 per file in the explicit intended-file list and every path shown by the status output, or the absent state when deleted; for a symlink its type and target without following the link; no reliance on mtime; an unobtainable baseline is UNKNOWN → NO-GO); the intended-file inventory is the complete verified set, including indexed files and non-ignored untracked files in the applicable baseline (for example `git ls-files --cached --others --exclude-standard`; staged/indexed paths included for an unborn HEAD; never an `--others`-only enumeration), or the written intended-file list fixed before any add for a bounded shipment, where every selected entry must be one of its exact file entries, additional selection is unexpected membership and NO-GO, and every omission is a recorded gap; a path not listed is excluded whether tracked or untracked, an explicitly intended new untracked file may be included only through the literal exact-file resolution and pre-add equality check, and untracked status alone is neither inclusion nor exclusion; missing, inconsistent or unverifiable inventory is NO-GO; private temporary index, initially absent, outside the worktree; before any write/object creation each intended entry resolves literally and exclusively to an exact repository-relative file entry (no glob/pathspec expansion or directory-wide selection), and a non-object-writing pre-add check using the same literal selection shows the complete uniquely resolved intended-file set agrees exactly with the approved inventory; ambiguity, expansion, unexpected membership, inability to verify or absence of an exact-file resolver/pre-add check is NO-GO with no add, no recorded tree hash and tree provenance MISSING; a sensitive, excluded, unclassifiable or omitted path fails an entire-worktree claim closed (record the conflicting paths and basis, perform no add and record no tree hash, tree provenance MISSING/NO-GO; continue only with a newly written narrowed list, with omissions recorded gaps); `git read-tree --empty` for an unborn HEAD; at the at-release-commit branch (checkout HEAD equals the release commit): `git read-tree <release-sha>`, complete change list from `git diff --name-status <recorded-base> <release-sha>`, `git write-tree`, and recorded tree equals `<release-sha>^{tree}` — the performed-and-matched post-commit comparison belongs only to this branch; at the stopped branch (already-committed shipped changes with checkout HEAD not the release commit): gate stops, records the release SHA/tag and checkout HEAD, does not seed or claim a comparison, records tree provenance as not verified and returns NO-GO, never PENDING; for still-uncommitted shipped changes: seed from the base HEAD, record the base HEAD and "no release commit yet" (never a fabricated release SHA), use the explicit intended-file list, verify the recorded tree against it with `git ls-tree -r`, temp-index `git ls-files -s` and filtered working-file blob ids (`git hash-object --path=<path> -- <path>`), and record the future comparison only as `PENDING` (NO-GO); every temporary-index add uses the explicit intended list, literal exact-file selection and pre-add equality check (no pathless whole-worktree `git add -A`; an entire-worktree shipment uses the complete verified inventory); loose objects may persist in backups and are not reliably removed by GC; every add uses the approved intended-file inventory, and only paths named in it may be added — untracked status alone neither includes nor excludes a path, unlisted paths are excluded whether tracked or untracked, sensitive paths are excluded even if listed, and any sensitive/excluded or membership failure is fail-closed with no add, no recorded tree hash and MISSING/NO-GO; tracked-but-ignored paths in the shipment are named explicitly or are a recorded gap; `git write-tree`; step 7 recomputes and compares the real-index hash, working-tree content baseline and status output; a delegated read-only review records complete, internally consistent operator-attested outputs — including the approved inventory, pre-add membership result and matching before/after content, real-index and status evidence — as attested, not independently verified, with `PENDING` recorded only as NO-GO and never satisfying provenance | provenance unverifiable, missing, or not equal to the expected tree for the state; release SHA, checkout HEAD or structural repository-state check unresolved; already-committed shipped changes with checkout HEAD not the release commit; the release commit absent or the post-commit comparison only `PENDING`; an already-committed release seeded from a commit other than the resolved release commit (a HEAD independently established equal to that release commit is not itself blocking; an unrelated HEAD is blocking); missing, inconsistent or unverifiable inventory, failed literal exact-file resolution or pre-add membership inequality, or absence of an exact-file resolver/pre-add check (no add, no tree hash, MISSING/NO-GO); a whole-worktree conflict with a sensitive, excluded, unclassifiable or omitted path; a tracked-but-ignored path omitted from the explicit intended list; empty or reused index; `git stash create` used; delegated review missing or inconsistent operator-attested outputs, including index/status-only or non-matching content recomputation; a read-only object store with uncommitted or unborn changes is a hard NO-GO; retention/cleanup is not a gate-time blocking condition — a missing or UNKNOWN retention entry is recorded and retained |
| Artifact provenance | mandatory and never `N/A` in either profile; a hosted release keeps the full chain: shipping artifact stamped with commit + run id and deploy consumes it, and before an auto-deploying merge a verified build/provenance contract with the actual artifact checked afterward; in the approved local-only no-CI profile, CI is recorded `not applicable: local-only (<requirement IDs>)` and only the CI-run ingredient is replaced by observable artifact-to-release evidence: (a) the exact shipped artifact path and SHA-256 recomputed from the shipped file (a delegated read-only review accepts complete operator-supplied outputs only as operator-attested, records the capability gap and never claims to have computed the hash); (b) the release commit SHA and tree verified by tree provenance, or when no release commit exists yet the base HEAD and verified intended-file tree with the comparison recorded only as `PENDING`/NO-GO (stopped, mismatched or pending tree provenance means no GO); (c) the recorded local build command and output that produced that artifact from that release checkout; and (d) the recorded local launch/open/consumption of that same artifact path, with the SHA-256 rechecked after the action and still matching; a bare artifact hash, missing producing-command evidence, a hash change between build and launch, or a fabricated/unsupported CI run or run id is insufficient; missing or unknown evidence is NO-GO; the six local-only evidence items are unchanged and this evidences the existing artifact-provenance dimension, not a seventh item | **Hosted profile:** untracked rebuild-at-deploy; unstamped artifact; provenance chain artifact → commit → CI run broken; fabricated/unsupported CI run or run id; missing or inconsistent artifact/commit/run binding. **Local-only profile:** missing or inconsistent exact artifact path or recomputed SHA-256; missing or inconsistent release binding (release commit/tree, or base HEAD + verified intended tree); stopped, pending or mismatched release tree; missing or inconsistent recorded local build command/output; missing or inconsistent recorded launch/open/consumption of the same path or post-action SHA-256 recheck, including a changed hash. **Both profiles:** artifact provenance marked `N/A`; missing or unknown evidence; fabricated/unsupported evidence. |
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
  recorded tree. A missing, inconsistent or unverifiable inventory, a failed
  literal exact-file selection/pre-add equality, or an entire-worktree boundary
  conflict is `MISSING`/NO-GO and never converted to `PENDING`; a stopped
  moved-HEAD state is NO-GO and is not `PENDING`.
- `CONDITIONAL-GO` is available for every release only when no blocking
  dimension is failed or unknown and every remaining condition is nonblocking,
  with its closure evidence, an owner, a monitoring/closure plan and a date
  named; the release does not proceed until the condition is evidenced and the
  human authorizes through `human-approval-boundary`. Missing closure evidence,
  an owner, a monitoring/closure plan or a date escalates the condition to
  blocking → NO-GO. It never converts an unknown into a pass. Only the exact
  token `GO` authorizes release. Classification and verdict are distinct: an
  item that must be completed or evidenced before release proceeds remains a
  conditional item by nature, not a ship-with-awareness risk; canonical
  conditional item: condition, closure evidence, owner, monitoring/closure plan
  and date. CONDITIONAL-GO requires all five fields; missing any of them —
  including an omitted date — is blocking → NO-GO. A ship-with-awareness risk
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
