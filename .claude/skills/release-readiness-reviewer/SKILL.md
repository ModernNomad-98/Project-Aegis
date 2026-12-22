---
name: release-readiness-reviewer
description: 'Run the ship/no-ship gate for a specific release on EVIDENCE — every blocking dimension cites an artifact or is MISSING: CI on the exact candidate or shipping tree, artifact provenance, change-relevant tests, migration review, rollback path and rehearsal, flag defaults, docs, observability, and approvals. For auto-deploy-on-merge, gate the exact PR or merge-queue candidate before merge and verify the final commit afterward. Unknown on a blocking item is No-Go with the evidence that would flip it. Produces GO / CONDITIONAL-GO / NO-GO, blockers, risks and an evidence table. The same-named subagent composes this review; the provenance procedure needs a shell tool. Use for release/deploy/merge readiness or a risky change gate. Do NOT use for line review (code-reviewer), pipeline design (ci-pipeline-architect), or writing rollback plans (rollback-runbook-author). A local-only release profile applies only from approved requirements, with CONDITIONAL-GO for named nonblocking conditions.'
---

# Release Readiness Reviewer

**Reading key:** Continuous integration (CI) runs automated checks; a pull
request (PR) proposes a change before merge. A release commit is the exact
commit that ships; a merge queue may test a combined candidate tree first.

## Purpose

Produce a GO / CONDITIONAL-GO / NO-GO decision for a specific release that a stranger could
audit: an evidence table where every readiness dimension cites a verifiable
artifact (a CI run on the exact candidate or shipping tree, a migration review, a rollback
runbook, a dashboard) or is honestly recorded as missing — and missing
evidence on a blocking dimension is a No-Go with the exact evidence that
would flip it. The discipline is evidence-not-vibes: "the tests should be
green" and "rollback is just a revert" are the two sentences this gate
exists to catch.

## Use When

- Use when: asked whether a release, deploy, or merge to a
  production-bound branch is ready to ship.
- Use when: running a release checklist or pre-deploy gate for a specific
  change set.
- Use when: a risky change (migration, flag flip, infra change) needs a
  structured readiness pass before production.
- Use when: `ai-closeout-reporter` output for a release-class change needs
  its claims verified against artifacts (compose `agent-governance-audit`
  for full process audits).
- Do NOT use when: reviewing the code itself — `code-reviewer` /
  `security-pr-reviewer` (their findings are inputs here).
- Do NOT use when: designing which gates the pipeline should have —
  `ci-pipeline-architect` builds the gates; this skill demands their
  output for one release.
- Do NOT use when: authoring the rollback plan — `rollback-runbook-author`
  (this gate verifies that artifact exists and is executable, it does not
  write it).
- Note: the same-named SUBAGENT (`.claude/agents/`) composes this skill for
  delegated reviews — same pattern as `full-codebase-auditor`. Its read-only
  guarantee covers the worktree, the real index and refs; the provenance
  procedure below writes loose objects into `.git/objects` and leaves them
  unreachable. That subagent declares only `Read`, `Grep` and `Glob`, so it has
  no shell and cannot execute the provenance steps: a delegated review records
  the capability gap and leaves the procedure to the operator.

## Inputs to Inspect

1. The exact release scope: commit range / PR set / artifact version going
   out. No identified scope, no gate.
2. CI state on the exact tree available at the gate: shipping commit for a
   post-merge release, or exact PR head / merge-queue candidate when merge
   automatically deploys. Record which checks ran, results and links; plan
   verification on the final merged commit after merge.
3. The built artifact and its provenance (commit, run id) from the
   pipeline's artifact governance.
4. Migrations in the release: `secure-migration-reviewer` output or its
   absence.
5. The rollback path for THIS release: `rollback-runbook-author` artifact,
   the deployment strategy's rollback primitive, and whether it was ever
   rehearsed.
6. Feature-flag inventory for the change: new flags, their default states,
   kill-switch coverage.
7. Observability readiness: dashboards/alerts covering the new surface
   (`slo-reliability-architect` / `observability-operator` artifacts),
   plus the on-call/comms path if this release fails.
8. Docs/changelog for user-facing changes; approvals recorded for the
   change class (`change-classification-gate` mapping).

## Local-Only Release Profile

Apply this profile only when the **approved requirements** explicitly establish
that no hosted service, account or tenant backend, or infrastructure applies
(single operator, local artifact only). A folder name or stack label is never
evidence. When hosting applicability is unknown, silent or conflicting, the
`change-classification-gate` hosting-applicability rule governs: do not choose
the local-only profile; apply the hosted floor and derive the verdict from it —
missing CI on the exact gated tree is NO-GO — name the unresolved applicability
as the evidence request, and ask the human to resolve it. A conflict or an
unknown never suspends the verdict.

The requirement IDs must be human-approved through `human-approval-boundary`
and must predate the change under review: a requirement written or edited in
the same change as the release, or authored by the agent running the gate, is
not evidence for this profile. Record the approval reference beside the IDs.

Inside the profile only, record CI as `not applicable: local-only (<requirement
IDs>)` and require this evidence:

1. the artifact hash;
2. the opening command actually followed, with what it produced;
3. the validation results;
4. a persistence and recovery observation;
5. a rehearsed rollback, with the primitive and the rehearsal result;
6. a local data-at-rest security/privacy result — who can read the data at
   rest, checked and recorded.

Verdict rules inside the profile:

- all six evidenced **and every other readiness dimension either evidenced or
  explicitly `N/A: <reason>` only where the dimension is demonstrably
  inapplicable to this release**, the requirement IDs named, and provenance
  recorded and equal to the expected tree for the repository's state — the
  verified intended-file tree for an unborn HEAD, the commit tree when the
  shipped changes are already committed, and for an existing HEAD with
  uncommitted shipped changes the verified intended-file tree with the
  post-commit comparison recorded pending → **GO**;
- any blocking fact missing or unverifiable → **NO-GO**, naming the exact
  evidence that flips it (unknown is never a pass);
- an outstanding nonblocking condition → **CONDITIONAL-GO** only with the
  condition, its closure evidence, an owner and a monitoring/closure plan
  named; the release does not proceed until it is evidenced and the human
  authorizes; no owner or plan escalates to blocking → NO-GO.

Inside the profile, CI is the only dimension the profile replaces. Tests,
migrations, rollback, flags, docs/changelog, observability and approvals keep
their normal blocking status: each is recorded with its evidence or as
`N/A: <reason>` only where the dimension is demonstrably inapplicable to this
release, with the observed basis stated. The gate records that `N/A` reason
itself; `N/A` never waives or skips an applicable check. The reason is part of
the evidence table the human authorizes. GO on the six local-only items alone
is not a GO; a missing or unknown non-CI dimension is NO-GO with the evidence
that flips it.

`CONDITIONAL-GO` means: no blocking dimension is failed or unknown; every
outstanding nonblocking condition is named with the evidence that closes it,
an owner, a monitoring/closure plan and a date; the release does not proceed
until each condition is evidenced and the human authorizes. It never converts
an unknown into a pass. Any unknown or failed blocking dimension is NO-GO.
When every blocking dimension is evidenced and a nonblocking condition
remains, return CONDITIONAL-GO with the condition, its closure evidence, an
owner and a monitoring/closure plan.

Hosted releases are unchanged: required checks on the exact gated tree;
missing or not-run → NO-GO; unknown → NO-GO.

## Workflow

1. **Fix the release scope**: exactly what ships — commits, artifact
   version, migrations included, flags touched. Scope ambiguity is a stop,
   not a footnote.
2. **Verify CI evidence on the gated tree**: enumerate required checks
   (from branch protection / pipeline design), confirm each ran on the
   exact shipping commit when it exists, or the exact PR head/merge-queue
   candidate before an auto-deploying merge. Record the correspondence and
   any combined-tree risk; verify the final merged/deployed commit afterward.
   A check that is required
   but did not run (renamed job, skipped stage) is a blocking finding, not
   an assumption of green. Retried-to-green runs are noted with their
   first-failure signal. When the approved local-only profile applies, record
   CI as `not applicable: local-only (<requirement IDs>)` and verify the six
   local-only evidence items instead; the hosted rule above still governs any
   release the requirements show is hosted.
3. **Verify the artifact**: the thing deploying is the thing that was
   tested — provenance links artifact → commit → CI run. If an auto-deploying
   merge builds the artifact afterward, verify the build/provenance contract
   before merge and the actual artifact against the merged commit afterward.
   An untracked rebuild during deploy breaks the chain and is a finding.
4. **Assess test-signal meaningfulness for THIS change**: do the suites
   that ran actually exercise the changed surface (consult
   `test-coverage-mapper` output when available)? A green suite that never
   touches the changed module is recorded as weak signal, not readiness.
5. **Gate migrations**: any schema/data migration in scope requires
   `secure-migration-reviewer` evidence (deploy order, reversibility,
   lock risk). Unreviewed migration = No-Go.
6. **Verify the rollback path**: the runbook exists for this release
   shape, names its primitive (artifact redeploy, traffic flip, canary
   abort, flag kill), covers the migration's reversibility posture, and
   states rehearsal status. "Rollback = revert the commit" without the
   deploy/data story is a blocking finding.
7. **Check flags, docs, observability, approvals**: new behavior defaults
   safe (flag off unless decided otherwise, with the decision cited);
   user-facing changes documented with breaking changes called out;
   dashboards/alerts exist for the new surface and someone is on call;
   approvals match the change class and are recorded.
8. **Decide and report**: Go / CONDITIONAL-GO / No-Go with the single biggest
   reason first; a CONDITIONAL-GO names every nonblocking condition, its
   closure evidence, an owner and a monitoring/closure plan;
   blocking items each with the evidence that would flip them;
   ship-with-awareness risks with their monitoring plan; the full evidence
   table. Unknown on a blocking dimension is No-Go — the gate's job is to
   convert unknowns into named evidence requests, and the release's
   closeout claims route to `ai-closeout-reporter`.

## Provenance Before the Owner Commits

Record the commit tree with a temporary index under the operating system's
temporary root, **outside the worktree** — never `git stash create`.

The procedure is read-only toward the worktree, the real index and refs, but
not toward the object database: `git add` and `git write-tree` write loose
blobs and trees into `.git/objects`. Those objects are unreachable and prunable
with `git gc --prune=now` once step 8's retention rule permits cleanup. A
checkout or sandbox that cannot write `.git/objects` cannot run this
procedure: record the capability gap and use a writable clone or operator
context; never report a read-only provenance pass that did not run.

1. Create a private temporary directory under the operating system's temporary
   root and outside the worktree, named with the project prefix:
   `<prefix>-<item>-<suffix>`.
2. Choose an index path inside it that is **initially absent**. Do not create
   or reuse an empty file: an existing empty index exits 128 with
   `fatal: index file smaller than expected`.
3. Set `GIT_INDEX_FILE` to that absent path and check the repository state
   with `git rev-parse --verify HEAD` (exit 0 = a commit exists; nonzero =
   unborn HEAD).
4. **Unborn HEAD:** run `git read-tree --empty`, then
   `git add -A -- <the intended files>`, then `git write-tree`. `write-tree`
   needs no commit, so the check is not circular: record the tree hash, then
   verify the tree itself with `git ls-tree -r <tree>` against the intended
   file list and with `git hash-object -- <path>` against each working file's
   blob. That verification is the equivalence check for an unborn HEAD. Do not
   create an initial commit, a ref or a tag to obtain a comparison tree. After
   the owner makes the first commit, compare the recorded hash with
   `git rev-parse HEAD^{tree}`; a mismatch is blocking and withdraws the GO.
   If the owner never commits, the record lists the post-commit comparison as
   pending — a forward duty, never as performed.
5. **Existing commit:** run `git read-tree HEAD`, then
   `git add -A -- <the complete change list>` (every path the commit adds,
   modifies or deletes), then `git write-tree`. When the shipped changes are
   already committed, compare the recorded hash with `git rev-parse HEAD^{tree}`;
   a mismatch is blocking. When the shipped changes are still uncommitted, there
   is no commit tree for that state yet: verify the recorded tree's entries and
   blob hashes with `git ls-tree -r <tree>` and `git hash-object -- <path>`
   against the intended files, record the HEAD it is based on, and record the
   comparison with `git rev-parse HEAD^{tree}` as pending — a forward duty,
   never as performed. After the owner commits, a mismatch is blocking and
   withdraws the GO; if the owner never commits, the comparison stays pending.
   A whole-worktree `git add -A` is an accepted alternative only when the
   shipment is the entire worktree state **and** it is seeded the same way: run
   `git read-tree HEAD` before the whole `git add -A`. From an initially absent
   index, `git add -A` treats a tracked path that an ignore rule matches as
   untracked and omits it, so the recorded tree is not the commit tree; the
   HEAD-seeded whole-worktree add records the same tree as the complete-change-list
   form. When the shipment deliberately excludes a worktree change, the
   whole-worktree form is not allowed.
6. Do not use `git stash create`: it fails with `You do not have the initial
   commit yet` when the repository has no commit.
7. Unset `GIT_INDEX_FILE`; verify the real `.git/index` hash, the
   `git status --porcelain` lines and the working files are unchanged.
8. **Retention, then cleanup.** Retain the directory; do not remove it when the
   hash is recorded. The shared cleanup rule in `AGENTS.md` requires that no
   scratch created for a work item is deleted until the item's work is
   **completed AND the change is merged** to the repository's default branch;
   completion alone retains, and an abandoned, superseded or unmerged item
   keeps its resources. The rule applies to the Aegis source library and to a
   consumer repository alike — a local-only release is not an exception, and
   finishing this gate is not a merge. Until both conditions hold, record the
   canonical path, its owner and its purpose as retained and delete nothing.
   After both hold, clean up in one step: resolve the canonical path, verify it
   is under the canonical OS temp root, outside the worktree, and its final
   component matches `<prefix>-<item>-*`; audit the exact path; record the
   deletion in the project's cleanup ledger; then remove exactly that directory
   and touch no other path. If any check cannot be resolved, retain the
   directory and record it as UNKNOWN.

An unverifiable provenance hash is blocking; unknown provenance stops the
release. Conflicting or unknown hosting applicability follows the
`change-classification-gate` precedence rule: keep the hosted floor, return its
verdict, and name the conflict for the human — never pause without a verdict
and never guess.

## Output Format

```
RELEASE READINESS — <release/version/scope>
Verdict: <GO / CONDITIONAL-GO / NO-GO — single biggest reason>
Profile: <hosted | local-only — the requirement IDs that establish it>
Evidence table:
  <dimension — artifact cited (link/path/run id) OR "MISSING: <what would
   provide it>" — pass/blocking/risk>
  (dimensions: CI on exact gated tree, artifact provenance, test signal,
   migrations, rollback path, flags, docs/changelog, observability,
   approvals; when the local-only profile applies: artifact hash, opening
   command followed and what it produced, validation results, persistence/
   recovery observation, rehearsed rollback, local data-at-rest result)
Provenance: <expected tree hash for the repository's state — the verified
  intended-file tree for an unborn HEAD, the commit tree when the shipped
  changes are already committed, and for an existing HEAD with uncommitted
  shipped changes the verified intended-file tree with the post-commit
  comparison recorded pending — and the ref or branch the release is cut
  from | MISSING: <what would provide it>>
Blocking items: <each: what, why blocking, the exact evidence that flips it>
Conditional items: <each nonblocking condition: closure evidence, owner,
  monitoring/closure plan, date>
Ship-with-awareness risks: <each: risk, monitoring plan, owner>
Rollback path check: <primitive named, migration posture covered,
  rehearsal status>
Not verified: <dimensions this review could not reach and why>
```

Inside the local-only profile only, CI appears in the table as
`not applicable: local-only (<requirement IDs>)`; a hosted release never uses
that wording. A CONDITIONAL-GO is never a NO-GO relabelled: every condition it
names is nonblocking, owned and monitored.

## Validation Checklist

- [ ] Every dimension cites a verifiable artifact or an explicit MISSING
      entry — zero dimensions passed on assertion ("should be", "usually
      is", "I'm told").
- [ ] CI evidence is from the exact shipping commit or, before an
      auto-deploying merge, the exact gated PR/merge-queue candidate;
      required-but-not-run checks and final-commit follow-up are recorded.
- [ ] Artifact provenance chains deploy → commit → CI run, with actual
      post-merge verification when an auto-deploying merge builds it.
- [ ] Test signal was assessed against the changed surface, not just
      suite-level green.
- [ ] Migrations gated on `secure-migration-reviewer` evidence; rollback
      gated on the runbook artifact — neither re-reviewed inline here.
- [ ] Every unknown on a blocking dimension produced a No-Go, not a pass.
- [ ] The local-only profile is applied only from approved requirement IDs
      that explicitly establish no hosted service, account/tenant backend or
      infrastructure, are human-approved through `human-approval-boundary` and
      predate the change; a folder name or stack label was never the evidence.
- [ ] Inside the local-only profile only, CI is recorded as
      `not applicable: local-only (<requirement IDs>)` and all six local-only
      evidence items are present, including the opening command followed with
      what it produced, the rehearsed rollback and the data-at-rest result.
- [ ] Provenance follows the "Provenance Before the Owner Commits" branch for
      the repository's state: for an unborn HEAD or an existing HEAD with
      uncommitted shipped changes, the recorded tree was verified against the
      intended file list and blob hashes; where the shipped changes are already
      committed it equals the commit tree; where the owner has committed, the
      post-commit comparison was performed and matched, otherwise recorded as
      pending; the real index and working files are unchanged, and
      `git stash create` was not used.
- [ ] A CONDITIONAL-GO names the condition, closure evidence, owner and
      monitoring/closure plan; no unknown or failed blocking dimension was
      converted into it.
- [ ] Conflicting or unknown hosting applicability kept the hosted floor and
      produced its verdict — NO-GO where the hosted evidence is missing — with
      the conflict named for the human; an unverifiable provenance hash
      produced NO-GO. Neither withheld the verdict.
- [ ] Blocking items each name the evidence that would flip them.
- [ ] The verdict leads with the single biggest reason.

## Gotchas

- The branch being green is not proof of the exact candidate. Pin the
  pre-merge gate to its head or merge-queue tree; last-minute combined
  changes need new evidence, and the final shipping SHA needs post-merge
  verification.
- Required checks silently stop running when jobs are renamed; branch
  protection reports them as pending/stale, and humans read the overall
  green tick anyway.
- Retry-to-green hides real signal: a check that failed twice and passed
  once is flake evidence (`flaky-test-detective`) or a real intermittent
  bug — record it, don't launder it.
- Rollback confidence decays: a runbook rehearsed against last quarter's
  schema may not survive this release's migration — check the runbook's
  assumptions against THIS scope.
- Friday-evening and holiday-eve releases fail the observability
  dimension socially: dashboards exist but nobody is watching; on-call
  coverage is part of readiness.
- A flag defaulted ON because "it's basically done" converts deploy risk
  into release risk with no kill switch decision on record.

## Stop Conditions

- The release scope cannot be pinned to exact commits/artifacts → stop;
  a gate on an ambiguous scope certifies nothing.
- Evidence systems are unreachable (no CI access, no artifact store) →
  report **No-Go** for each unverifiable blocking dimension and the exact
  evidence needed to reconsider it; unknown is not a pass.
- The verdict would be overridden ("we're shipping anyway, just sign it
  off") → decline to convert a No-Go into a Go; record the blocking items
  and route the override decision to `human-approval-boundary` — the
  override is a human's to make and to own on the record.
- A blocking item's fix is requested inline ("just write the rollback
  plan now") → hand off to the owning skill; the gate does not author
  the evidence it demands.
- The requirements conflict about hosting, or a "local-only" claim is not
  established by approved requirements → keep the hosted floor from
  `change-classification-gate` and return its verdict (missing CI stays
  blocking → NO-GO), name the conflict and ask the human to resolve
  applicability; never extend the local-only CI exception to a hosted release
  and never withhold the verdict.
- Provenance is unverifiable or does not match the expected tree for the
  repository's state → NO-GO on that blocking dimension (unknown is not a
  pass); a pending post-commit comparison is never claimed as performed, and a
  post-commit mismatch is blocking; stop the release rather than guess the
  tree.

## Supporting Files

- `references/readiness-evidence.md` — the dimension-by-dimension evidence
  table template with pass/blocking criteria per dimension.
- `evals/evals.json` — trigger + behavior cases.
- `evals/trigger-evals.json` — discrimination within the delivery cluster
  (`ci-pipeline-architect`, `rollback-runbook-author`), against shipped
  `secure-migration-reviewer` / `code-reviewer`, and the skill-vs-subagent
  namespace note.
