---
name: release-readiness-reviewer
description: 'MANUAL-ONLY; never auto-invoke. Run the ship/no-ship gate for a specific release on EVIDENCE — every blocking dimension cites an artifact or is MISSING: CI on the exact candidate or shipping tree, artifact provenance, release-tree provenance (all releases), change-relevant tests, migration review, rollback path and rehearsal, flag defaults, docs, observability, and approvals. For auto-deploy-on-merge, gate the exact candidate and verify the final commit afterward. Unknown on a blocking item is No-Go with the evidence that would flip it. Produces GO / CONDITIONAL-GO / NO-GO; only exact GO authorizes release. Tree provenance needs a shell, and a delegated review accepts operator attestation. Use for release/deploy/merge readiness or a risky change gate. Do NOT use for line review (code-reviewer), pipeline design (ci-pipeline-architect), or writing rollback plans (rollback-runbook-author). CONDITIONAL-GO covers named nonblocking conditions; the local-only profile requires approved requirements.'
disable-model-invocation: true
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
  the capability gap and accepts release-tree provenance only as
  operator-attested evidence under "Provenance Before the Owner Commits".

## Inputs to Inspect

1. The exact release scope: commit range / PR set / artifact version going
   out. No identified scope, no gate.
2. CI state on the exact tree available at the gate: shipping commit for a
   post-merge release, or exact PR head / merge-queue candidate when merge
   automatically deploys. Record which checks ran, results and links; plan
   verification on the final merged commit after merge.
3. The built artifact and its provenance: for a hosted release, commit and CI run id from the pipeline's artifact governance; for an authorized local-only no-CI release, the canonical artifact-to-release evidence under "Local-Only Release Profile" (never a fabricated run id).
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
9. Approved requirements that establish hosting applicability, and any
   local-only approval record: IDs, approver, date, scope, reference and the
   merge-base where they exist.

## Local-Only Release Profile

Apply this profile only when the **approved requirements** explicitly establish
that no hosted service, account or tenant backend, or infrastructure applies
(single operator, local artifact only). A folder name or stack label is never
evidence. Hosting-dependent code or configuration in the gated change or
release — server/API handlers, database or tenant/account code, IaC, or hosted
deploy targets — counts as hosted evidence only when the approved requirements
or artifacts establish actual hosting dependence (for example a remote/externally
reachable service, remote database/tenant backend, deployed infrastructure or
hosted deploy target); a loopback-only handler, embedded/local database or
local-only deployment is not hosted evidence solely because of its technology
category. Actual hosting dependence conflicts with a local-only claim; follow the
`change-classification-gate` hosting-applicability rule. When hosting
applicability is unknown, silent or conflicting, that rule governs: do not
choose the local-only profile; apply the hosted floor and derive the verdict
from it — missing CI on the exact gated tree is NO-GO — name the unresolved
applicability as the evidence request, and ask the human to resolve it. A
conflict or an unknown never suspends the verdict. This is a derived summary of
the `change-classification-gate` rule; that section governs if they diverge.

The requirement text and IDs must predate the change under review and be human-approved through `human-approval-boundary`. Separate where the requirement evidence lives from where
the approval is anchored. When a merge-base exists, the requirement text and IDs must exist at the merge-base commit of the gated change (or an earlier commit), not only in the
gated diff, and the approval is anchored in an independent immutable approval record or a content-bound snapshot of the editable approval carrying the author, record id, server-side
creation timestamp and exact content hash, independently anchored (for example an external approval-register entry, or a gate-time human-approval-boundary confirmation captured as
an immutable confirmation ID or record retrievable independently of gate-output prose, not an in-repo file alone); a bare issue or PR comment id, an unanchored snapshot, or an
editable comment alone fails closed. A retained in-repo file with sha256 may quote the approval but is not the authoritative anchor. Record the merge-base commit beside the IDs.

When no merge-base exists — an unborn repository, an orphan branch, or unrelated history — the profile is unavailable unless both the requirement text/IDs and the approval are each
in an independent immutable record or a content-bound snapshot carrying the author, record id, server-side creation timestamp and exact content hash, independently anchored, with an independently verifiable timestamp before the change's first work; the gate-time route is not available. A bare issue or PR comment id, an unanchored snapshot, or an editable comment alone fails closed. "The change's first work" is the earliest separately established, independently verifiable server-side event attributable to work on the change itself (for example the first pushed or PR-visible commit, or PR creation where attributable to work), excluding the requirement and approval records and any record-only update.
A requirement or approval record cannot be the earliest external record establishing first work, and a PR update cannot establish commencement merely because its timestamp is independently verifiable. If that event cannot be established independently of those records, fail closed and treat the local-only variant as unavailable; record the source of that event. Record the absence of a
merge-base and its reason. A worktree file, a filesystem mtime or a note written by the gate agent is not evidence. A requirement written or edited in the same change, or authored
by the gate agent, is not evidence.

The approval record must name the human approver, the approval date, the requirement IDs and the approved local-only scope. If any field, the requirement-text location or the
approval anchor is missing, or the requirement exists only in the change, do not apply the profile: keep the hosted floor and return NO-GO where CI is missing, naming the exact
missing approval evidence.

Inside the profile only, record CI as `not applicable: local-only (<requirement
IDs>)` and require this evidence:

1. the artifact hash;
2. the opening command actually followed, with what it produced;
3. the validation results;
4. a persistence and recovery observation;
5. a rehearsed rollback, with the primitive and the rehearsal result;
6. a local data-at-rest security/privacy result — who can read the data at
   rest, checked and recorded.

The artifact-provenance dimension is separate from those six items and is mandatory and never `N/A` in both profiles. A hosted release retains the full chain artifact → commit → CI run; in the approved local-only no-CI profile, CI is recorded `not applicable: local-only (<requirement IDs>)` and only the CI-run ingredient is replaced. Artifact provenance is then evidenced only by observable artifact-to-release evidence: (a) the exact shipped artifact path and SHA-256, recomputed from the shipped file (a delegated read-only review accepts complete operator-supplied outputs only as operator-attested, records the capability gap and never claims to have computed the hash); (b) the release commit SHA and its tree that release-tree provenance verifies, or, when no release commit exists yet, the base HEAD and verified intended-file tree, with the future comparison recorded only as `PENDING`/NO-GO (stopped, mismatched or pending tree provenance means no GO); (c) a clean release checkout at the release commit — no tracked modifications and no untracked or ignored build input outside the recorded inventory — with a complete build-input inventory fixed before the build and every build input verified against the release tree/content; a dirty checkout, unknown input, or out-of-inventory input fails closed as NO-GO; (d) the recorded local build command and its output that produced that artifact from that release checkout; and (e) the recorded local launch/open/consumption of that same artifact path, with its SHA-256 rechecked after the action and still matching. A bare artifact hash, a release commit/tree without producing-command evidence, a dirty release checkout or unknown/out-of-inventory build input, an artifact whose hash changes between build and launch, or a fabricated/unsupported CI run or run id does not satisfy artifact provenance; missing or unknown evidence is NO-GO. These outputs evidence the existing artifact-provenance dimension, not a seventh local-only item.

Verdict rules inside the profile:

- all six evidenced; every other readiness dimension evidenced, except only tests, migrations, flags, docs/changelog and observability may be explicitly `N/A: <reason>`
  where the dimension is demonstrably inapplicable to this release with the observed basis stated (the rehearsed rollback remains mandatory and never `N/A`; approvals, artifact provenance and tree provenance are always evidenced, never
  `N/A`); the requirement IDs and requirement-text location, the independently anchored approval record or content-bound snapshot and the merge-base (or, when none exists, its absence and reason plus the independently anchored pre-change
  records and first-work timestamp source) recorded; the release commit exists; and tree provenance recorded with a matching `<release-sha>^{tree}` comparison → **GO**; a verified
  intended-file tree for an unborn HEAD or existing HEAD with uncommitted shipped changes whose post-commit comparison is still pending is recorded only as `PENDING` (NO-GO), not
  GO;
- any blocking fact missing or unverifiable → **NO-GO**, naming the exact evidence that flips it (unknown is never a pass);
- an outstanding nonblocking condition → **CONDITIONAL-GO** only with the condition, its closure evidence, an owner, a monitoring/closure plan and a date named; the release does
  not proceed until the condition is evidenced and the human authorizes through `human-approval-boundary`; missing closure evidence, an owner, a monitoring/closure plan or a date
  escalates to blocking → NO-GO.

Inside the profile, CI is the only dimension the profile replaces. Tests, migrations, flags, docs/changelog and observability keep their normal blocking status: each is
recorded with its evidence or as `N/A: <reason>` only where the dimension is demonstrably inapplicable to this release, with the observed basis stated. The rehearsed rollback is mandatory and never `N/A`. Approvals, artifact
provenance and tree provenance keep their normal blocking status and are always evidenced, never `N/A`. The gate records that `N/A` reason itself; `N/A` never waives or skips an
applicable check. The reason is part of the evidence table the human authorizes. GO on the six local-only items alone is not a GO; a missing or unknown non-CI dimension is NO-GO
with the evidence that flips it.

`CONDITIONAL-GO` means: no blocking dimension is failed or unknown; every
outstanding nonblocking condition is named with the evidence that closes it,
an owner, a monitoring/closure plan and a date; the release does not proceed
until each condition is evidenced and the human authorizes through
`human-approval-boundary`. It never converts an unknown into a pass. Any
unknown or failed blocking dimension is NO-GO. When every blocking dimension
is evidenced and a nonblocking condition remains, return CONDITIONAL-GO with
the condition, its closure evidence, an owner, a monitoring/closure plan and a
date.

The class of a nonblocking item is set by its nature, not by whether a date is attached. Canonical conditional item: condition, closure evidence, owner, monitoring/closure plan and
date. An item that must be completed or evidenced before the release proceeds is a conditional item even if no date was offered; missing closure evidence, an owner, a
monitoring/closure plan or a date is blocking → NO-GO. Canonical ship-with-awareness risk: risk, owner and monitoring plan. A ship-with-awareness risk is a residual risk the gate
accepts without a pre-release action; it needs an owner and a monitoring plan and is reported under risks under GO (or beside a CONDITIONAL-GO verdict). A risk missing an owner or
monitoring plan escalates to blocking → NO-GO. Omitting a date never converts a required pre-release action into a ship-with-awareness risk.

The verdict set is GO / CONDITIONAL-GO / NO-GO for every release, hosted or
local-only. Only the exact token `GO` authorizes a release; `CONDITIONAL-GO`
does not authorize shipping until every condition is evidenced and the human
authorizes through `human-approval-boundary`. Downstream automation must match
the verdict token exactly and must not treat any string ending in `GO` as
shippable.

The hosted CI floor is unchanged: required checks on the exact gated tree;
missing or not-run → NO-GO; unknown → NO-GO. Tree provenance applies to every
release, hosted included (see "Provenance Before the Owner Commits"); it is one
added blocking dimension, not a replacement for or relaxation of the hosted CI
floor.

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
   tested. A hosted release retains the chain artifact → commit → CI run, with
   auto-deploying merge verification of the build contract and actual artifact
   against the merged commit afterward; an untracked rebuild breaks the chain.
   For the approved local-only no-CI profile use the canonical artifact-to-release evidence above: exact artifact path and recomputed SHA-256; release commit/tree, or base HEAD plus verified intended tree with `PENDING`/NO-GO when no release commit exists yet; a clean release checkout at the release commit with no tracked modifications and no untracked or ignored build input outside the recorded build-input inventory, with the complete inventory fixed before the build and every input verified against the release tree/content (a dirty checkout, unknown input or out-of-inventory input fails closed as NO-GO); recorded local build command and output from the release checkout; and recorded launch/consumption of the same path with the SHA-256 rechecked unchanged. No run ID is required or fabricated; a bare hash, missing producing-command evidence, a dirty checkout or unknown/out-of-inventory build input, a changed hash or an incomplete release binding fails artifact provenance.
4. **Record release-tree provenance**: for every release, follow the "Provenance Before the Owner Commits" procedure for the repository's state and record the tree hash, its entry
   and filtered-blob verification, the temporary-index comparison, the comparison against the release commit's tree, and the baseline/after working-tree content, real-index and
   status check. For already-committed shipped changes, if the checkout HEAD is not the release commit, stop: record the release SHA or tag and the checkout HEAD, do not seed the
   index or claim a comparison, record tree provenance as not verified, and return NO-GO. A pending comparison is recorded only as `PENDING` (NO-GO), not GO; record the release
   commit and matching comparison that flips it. A delegated read-only review records only operator-attested outputs there, and `PENDING` never satisfies tree provenance.
5. **Assess test-signal meaningfulness for THIS change**: do the suites
   that ran actually exercise the changed surface (consult
   `test-coverage-mapper` output when available)? A green suite that never
   touches the changed module is recorded as weak signal, not readiness.
6. **Gate migrations**: any schema/data migration in scope requires
   `secure-migration-reviewer` evidence (deploy order, reversibility,
   lock risk). Unreviewed migration = No-Go.
7. **Verify the rollback path**: the runbook exists for this release
   shape, names its primitive (artifact redeploy, traffic flip, canary
   abort, flag kill), covers the migration's reversibility posture, and
   states rehearsal status. "Rollback = revert the commit" without the
   deploy/data story is a blocking finding.
8. **Check flags, docs, observability, approvals**: new behavior defaults
   safe (flag off unless decided otherwise, with the decision cited);
   user-facing changes documented with breaking changes called out;
   dashboards/alerts exist for the new surface and someone is on call;
   approvals match the change class and are recorded.
9. **Decide and report**: GO / CONDITIONAL-GO / NO-GO with the single biggest reason first; a CONDITIONAL-GO names every conditional item (condition, closure evidence, owner,
   monitoring/closure plan and date), and the release does not proceed until each condition is evidenced and the human authorizes through `human-approval-boundary`; where closure
   evidence, an owner, a monitoring/closure plan or a date is missing it is blocking → NO-GO; only the exact token `GO` authorizes release; blocking items each with the evidence
   that would flip them; ship-with-awareness risks (risk, owner, monitoring plan) with a missing owner or monitoring plan escalating to blocking → NO-GO; the full evidence table.
   Unknown on a blocking dimension is NO-GO — the gate's job is to convert unknowns into named evidence requests, and the release's closeout claims route to `ai-closeout-reporter`.

## Provenance Before the Owner Commits

This procedure records **release-tree provenance** for every release — the tree hash it is cut from and evidence that it matches
the intended files — using a temporary index under the OS temp root, **outside the worktree**, never `git stash create`.

The procedure is read-only toward the worktree, the real index and refs, not toward the object database: `git add` and `git write-tree` create loose objects in `.git/objects`.
Those objects are unreachable from refs, may persist in backups, and are not reliably removed by GC (including `--prune=now`); the durable evidence is the recorded tree hash and
its verification output, and re-verification after pruning re-runs the procedure. Every temporary-index add uses an explicit intended-file list fixed before any add; a pathless whole-worktree `git add -A` is never used. The intended-file inventory is the complete verified set for the applicable baseline, including indexed files and non-ignored untracked files in that baseline (for example `git ls-files --cached --others --exclude-standard`; staged/indexed paths included for an unborn HEAD; never an `--others`-only enumeration). Missing, inconsistent or unverifiable inventory is NO-GO. For a bounded shipment not claiming the whole worktree, the written intended-file list is the approved inventory; every selected entry must still be one of its exact file entries, any additional selected path is unexpected membership and NO-GO, and every omission is a recorded gap, never a pass. For a bounded shipment, do not seed from HEAD or the release commit: start from an empty temporary index, add only approved final-file entries, and record the result as a bounded-subset tree, not a release tree; release-tree provenance remains NO-GO unless the complete final set is established. The final-file set is the complete intended final state (the approved inventory; for a full-worktree claim the complete verified inventory including unchanged retained files); the complete change list separately identifies the changed final paths and the removal set. Only final-file paths are checked as exact repository-relative file entries and passed to literal-file `git add`; removal paths are not required to resolve as files. For an existing HEAD with uncommitted shipped changes, reconcile the removal set against the base-HEAD seed tree: it is every path present in the base-HEAD seed tree but absent from the intended final state, including paths staged as deleted in the real index (which need not appear in `git ls-files --cached --others`). For a base-seeded temporary index, remove a deletion or rename-source path by an explicit no-worktree-read index removal such as `git --literal-pathspecs update-index --force-remove -- <exact-path>` on the temporary index, require success and verify absence; never use `git add -A` or a literal add for deletion or rename-source entries. The pre-seeding reconciliation covers removals as well as present files; a missing or ambiguous removal set means no seed, no add, no tree hash and tree provenance MISSING/NO-GO. Absence from the cached inventory is not proof that a path is not in the base seed. For a committed release where checkout HEAD equals the release commit and the claim is full-worktree, do not pass deletions or rename sources to add after seeding from the release commit; add and verify final files only and verify removals absent.
Before any temporary-index seeding (`git read-tree`), `git add`, `git write-tree` or other index/object-writing operation, each final-file entry must resolve literally and exclusively as an exact repository-relative file entry (no glob/pathspec expansion or directory-wide selection; use literal path semantics such as `git --literal-pathspecs add -- <exact paths>` on exact final-file paths, or an equivalent exact-file resolver), and a non-object-writing and non-index-writing pre-seeding check using the same literal selection must show the complete uniquely resolved final-file set agreeing exactly with the approved inventory — the final-file set is the complete intended final state, not merely the change-list changed paths, so for a full-worktree claim it includes unchanged retained files; the pre-seeding reconciliation separately covers the removal set as specified above. A plain pathspec list such as `git add -A -- <intended list>` does not by itself establish literal membership and must not be used without that verified equality; later tree verification cannot substitute. For a full-worktree claim, validate every seed-tree entry's membership and mode/type before any seed, add or tree write, refusing every seed-tree entry that is neither in the approved final inventory nor in the explicitly reconciled removal set, and refusing every gitlink/submodule or unsupported entry. For an ignored staged path in an unborn repository, explicitly declare it unsupported and fail closed before any seed, add or tree write rather than losing tracked status through `read-tree --empty` and an ordinary add. Before any seed, add or tree write, record the mode/type of every seeded or inserted entry: regular-file blobs proceed under the rules below; symlink entries (mode 120000) must either have a defined no-follow verification of the link-target bytes against the recorded symlink blob/mode or be refused; gitlink/submodule entries (mode 160000) and any other unsupported mode/type are refused before any seed, add or tree write, with tree provenance MISSING/NO-GO. Apply this same before-write special-entry rule to every seeded or inserted entry. Ambiguity, expansion, unexpected membership, inability to verify or absence of an exact-file resolver/pre-seeding check is NO-GO before any temporary-index seeding or object-writing operation: perform no seed, no add, record no tree hash, and record tree provenance as MISSING/UNKNOWN (blocking).
A path not listed in the approved inventory is excluded whether Git calls it tracked or untracked; untracked status alone is neither inclusion nor exclusion. An explicitly intended new file (absent from the base HEAD/index, shown untracked at step 0, listed verbatim, non-ignored and non-sensitive) may be included only through the same literal exact-file resolution and pre-add equality check, in an unborn HEAD and in an existing HEAD with uncommitted shipped changes alike. A sensitive path is excluded even if listed (such a list is invalid), sensitivity is recorded with its basis (repository policy or gate inspection identifying credentials, secrets, keys, tokens, private configuration or local state/data), and an unclassifiable path is excluded. An untracked ignored path cannot be added explicitly and is a recorded gap; a tracked-but-ignored path in the shipment must be listed. Never add a path merely because it is present in the worktree.
An entire-worktree claim requires every path in the complete verified set to be named and none to be excluded, sensitive, unclassifiable or omitted; if it cannot satisfy that boundary, fail closed: record the conflicting paths and their basis, perform no add and record no tree hash for that claim, record tree provenance as MISSING (blocking), and return NO-GO. Continue only with a new written intended-file list fixed before any add that explicitly narrows the shipment and no longer claims the whole worktree; each omission is a recorded gap, never a pass; a shipment that genuinely requires a sensitive path remains NO-GO.
A checkout that cannot write `.git/objects` cannot run this procedure: record the capability gap and never report a pass that did not run. A writable clone or operator context is a valid fallback only for a shipment that is already committed; for an existing HEAD with uncommitted shipped changes or an unborn shipment, a read-only object store is a hard NO-GO because no other context can reproduce the intended uncommitted tree.

0. **Record the baseline before any temporary-index work.** Before resolving the real index, ensure no inherited alternate-index selection (for example an ambient `GIT_INDEX_FILE`) is in effect and record that fact; if it cannot be ruled out, fail closed. Resolve the real index with `git rev-parse --git-path index`; record its sha256 if it exists (`sha256sum`,
   `shasum -a 256` or equivalent) or record it absent, and record `git --no-optional-locks status --porcelain=v2`. Also record a deterministic working-tree content baseline: for
   every file in the explicit intended-file list and every path shown by that status output, record the file's SHA-256 over its bytes (or its absent state when deleted; for a
   symlink, its type and target without following the link), with no reliance on filesystem mtimes. An unobtainable content baseline is UNKNOWN → NO-GO. Step 7 recomputes and
   compares the real index hash, this working-tree content baseline and the status output. Porcelain or status alone is not a content baseline. Also resolve and record the complete verified final-file inventory for the applicable baseline — indexed files and non-ignored untracked files (for example `git ls-files --cached --others --exclude-standard`), with staged/indexed paths included for an unborn HEAD and never an `--others`-only enumeration — or the written intended-file list fixed before any add for a bounded shipment; the complete final-file inventory is the complete intended final state (for a full-worktree claim including unchanged retained files), not the change-list changed paths; missing, inconsistent or unverifiable inventory is NO-GO with tree provenance MISSING. Resolve the repository state, applicable inventory and change list before any temporary-index seeding; do not seed the temporary index (`git read-tree`) or perform any object-writing operation until the literal exact-file membership equality check has passed. Use that same real index for the before and after measurements and step 7; before and after must never refer to different indexes. For an existing HEAD with uncommitted shipped changes, reconcile the removal set against the base-HEAD seed tree and record it: every path present in the base-HEAD seed tree but absent from the intended final state, including paths staged as deleted in the real index (which need not appear in `git ls-files --cached --others`); remove those paths only from a base-seeded temporary index with an explicit no-worktree-read index removal such as `git --literal-pathspecs update-index --force-remove -- <exact-path>` on that temporary index, require success and verify absence; the full-worktree seed membership validation accepts a seed-tree entry only when it is in the approved final inventory or in this reconciled removal set; never pass removal paths to `git add`. The pre-seeding reconciliation covers removals as well as present files; a missing or ambiguous removal set means no seed, no add, no tree hash and tree provenance MISSING/NO-GO; absence from the cached inventory is not proof that a path is not in the base seed.
1. Create a private temporary directory (`mktemp -d`, mode 0700, where available) under the operating system's temporary root and
   outside the worktree, named with the project prefix: `<prefix>-<item>-<suffix>`.
2. Choose an index path inside it that is **initially absent**. Do not create or reuse an empty file: an existing empty index
   exits 128 with `fatal: index file smaller than expected`.
3. Set `GIT_INDEX_FILE` to that absent path and determine the repository state structurally, not by parsing localized error text.
   Require `git rev-parse --git-dir` to succeed. Read `git symbolic-ref -q HEAD`: if it prints a ref, a successful
   `git rev-parse --verify --quiet <ref>` means a commit exists and a failing one means unborn HEAD. If HEAD is detached,
   `git rev-parse --verify --quiet HEAD` must succeed for a commit; a failure there is a repository error, not an unborn HEAD. Any
   other command failure is a verification failure: record the error and stop. The temporary index selection applies only to the provenance procedure; the real index measured at step 0 and step 7 must remain the same index and is never replaced by this temporary path. Record each seeded or inserted entry's membership and mode/type before any seed, add or tree write; symlink entries (mode 120000) follow the special-entry rule below, and gitlink/submodule entries (mode 160000) or any other unsupported mode/type are refused before any seed, add or tree write with tree provenance MISSING/NO-GO. Apply the same before-write special-entry rule to every seeded or inserted entry.
4. **Unborn HEAD:** subject to the manual-only stop in Stop Conditions, and only after the literal exact-file resolution and non-object-writing, non-index-writing pre-seeding equality check above passes, if an ignored staged path exists in the unborn repository, explicitly declare it unsupported and fail closed before any seed, add or tree write rather than losing tracked status through `read-tree --empty` and an ordinary add. For a bounded shipment, record the resulting tree only as a bounded-subset tree, not a release tree; release-tree provenance remains NO-GO unless the complete final set is established. Run `git read-tree --empty`, then `git --literal-pathspecs add -- <the exact final-file entries>` (no glob/pathspec expansion or directory-wide selection), then `git write-tree`. `write-tree` needs no commit, so the check is not circular:
   record the tree hash, then verify the tree with `git ls-tree -r <tree>` against the final-file list; compare `GIT_INDEX_FILE=<idx> git ls-files -s` entry-for-entry with
   `git ls-tree -r <tree>`; and verify each regular-file blob entry's filtered working file with `git hash-object --path=<path> -- <path>` against the listed blob id. For a symlink entry (mode 120000), either verify the link-target bytes without following the link against the recorded symlink blob/mode or refuse it before any seed/add/tree write; refuse gitlink/submodule entries (mode 160000) and any other unsupported mode/type before any seed/add/tree write, with tree provenance MISSING/NO-GO. Use the explicit
   `--path` form so the filter choice matches the intended path; do not rely on an implicit filter mode. An unsupported entry must be refused before object or index writes, never accepted and verified later. That verification is the equivalence check for an unborn HEAD. Do not
   create an initial commit, a ref or a tag to obtain a comparison tree. After the owner makes the first commit, compare the recorded hash with `git rev-parse <release-sha>^{tree}`
   for the release commit and record that SHA. The comparison is a pre-release requirement: until the release commit exists and the comparison matches, the verdict is NO-GO; before
   the commit exists the comparison is recorded only as `PENDING` (NO-GO), never as a fabricated release SHA. A mismatch is blocking. If the owner never commits, the comparison
5. **Existing commit:** resolve the repository state, inventory, complete change list, final-file set and removal set before any temporary-index seeding. For already-committed shipped changes, record the release commit SHA (or tag resolution), the checkout HEAD and the base commit, and derive the complete change list (every added, modified, deleted or renamed path) with `git diff --name-status <recorded-base> <release-sha>` from the recorded base commit (the merge-base with the base branch when one exists; otherwise the base HEAD recorded at gate start). Split the complete change list into the changed final paths and the removal set (deleted and rename-source paths); the final-file set is the complete intended final state (the approved inventory; for a full-worktree claim the complete verified inventory including unchanged retained files), not only the change-list changed paths; only final-file paths are checked as exact file entries and passed to literal-file `git add`. For a full-worktree claim, validate every seed-tree entry's membership and mode/type before any seed, add or tree write, refusing every seed-tree entry that is neither in the approved final inventory nor in the explicitly reconciled removal set, and refusing every gitlink/submodule or unsupported entry. A bounded shipment does not seed from HEAD or the release commit: it starts from an empty temporary index, adds only approved final-file entries, and records a bounded-subset tree, not a release tree; release-tree provenance remains NO-GO unless the complete final set is established. If the shipped changes are already committed and the checkout HEAD is not the release commit, stop: record the release SHA or
   tag and the checkout HEAD, do not seed the index from HEAD or any other commit, do not claim a tree comparison, record tree provenance as not verified, and return NO-GO. Never seed from an unrelated HEAD; the release files must be the checkout files.

   When the shipped changes are already committed and the checkout HEAD equals the release commit, do not pass deletions or rename sources to add after seeding from the release commit. For a full-worktree claim, validate every seed-tree entry's membership and mode/type before any seed, add or tree write (refusing every unlisted, gitlink/submodule or unsupported entry), seed the temporary index from that release commit (`git read-tree <release-sha>`), add only the exact final-file entries with `git --literal-pathspecs add -- <the exact final-file entries>` (never deletion or rename-source paths), verify the removal set absent in the resulting tree, run `git write-tree`, and compare the recorded tree with `git rev-parse <release-sha>^{tree}`; a mismatch is blocking. For a bounded shipment, do not seed from the release commit: start from an empty temporary index, add only approved final-file entries, run `git write-tree`, and record the result as a bounded-subset tree, not a release tree; release-tree provenance remains NO-GO unless the complete final set is established.
   For still-uncommitted shipped changes, subject to the manual-only stop in Stop Conditions, record the base HEAD plus "no release commit yet" and use the written final-file list; never fabricate a release SHA or a release commit. Before any temporary-index seeding (`git read-tree`), add, `git write-tree` or other index/object creation, resolve each final-file entry in the applicable inventory literally and exclusively as an exact repository-relative file entry and run the non-object-writing, non-index-writing pre-seeding membership check above; the complete uniquely resolved final-file set (the complete intended final state, including unchanged retained files for a full-worktree claim; not merely the change-list changed paths) must agree exactly with the approved inventory. Separately reconcile the removal set against the base-HEAD seed tree as specified above. On any ambiguity, expansion, unexpected membership, inability to verify, missing or ambiguous removal set or absence of an exact-file resolver/pre-seeding check, perform no seed, no add, no tree write and record no tree hash, and record tree provenance as MISSING/UNKNOWN (blocking). Only after that equality and removal reconciliation passes, and after validating every seed-tree entry's membership and mode/type for a full-worktree claim (refusing every seed-tree entry that is neither in the approved final inventory nor in the explicitly reconciled removal set, and refusing every gitlink/submodule or unsupported entry), seed the temporary index for a full-worktree claim from the base HEAD, remove every removal-set path from the temporary index with an explicit no-worktree-read index removal such as `git --literal-pathspecs update-index --force-remove -- <exact-path>` on that temporary index, require success and verify absence, and never pass removal paths to `git add`; for a bounded shipment, do not seed from HEAD or the base commit, use an empty temporary index, add only approved final-file entries, and record the resulting tree as a bounded-subset tree, not a release tree (release-tree provenance remains NO-GO unless the complete final set is established). Then add only the exact final-file entries with `git --literal-pathspecs add -- <the exact final-file entries>` (not the removal set; no pathless whole-worktree `git add -A` and an entire-worktree shipment uses the complete verified inventory), and run `git write-tree`. Only paths named in the approved intended-file inventory may be added: untracked status alone neither includes nor excludes a path, unlisted paths are excluded whether tracked or untracked, sensitive paths are excluded even if listed, and any sensitive/excluded or membership failure is fail-closed with no seed, no add, no tree hash and MISSING/NO-GO. A tracked-but-ignored path included in the shipment must be named explicitly in the intended list; if omitted, the recorded tree differs from the release commit tree and is a recorded gap, never a pass. The special-entry mode/type rules above apply before any seed, add or tree write to every seeded or inserted entry.
   In the committed at-release-commit full-worktree branch, after seeding from that release commit, adding only final-file entries and verifying removal-set paths absent in the resulting tree, compare the recorded hash with `git rev-parse <release-sha>^{tree}`; a mismatch is blocking. When the shipped changes are still
   uncommitted, there is no commit tree for that state yet: verify the recorded tree with `git ls-tree -r <tree>`; compare `GIT_INDEX_FILE=<idx> git ls-files -s` entry-for-entry
   with it; verify each removal-set path is absent from the temporary index and tree; and verify each regular-file blob entry's filtered working file with `git hash-object --path=<path> -- <path>` against the listed blob id. Symlink entries (mode 120000) require the defined no-follow link-target verification against the recorded symlink blob/mode or refusal before any seed/add/tree write; gitlink/submodule entries (mode 160000) and any other unsupported mode/type are refused before any seed/add/tree write with tree provenance MISSING/NO-GO; every seeded or inserted entry's membership and mode/type was validated before writes. The future comparison with
   `git rev-parse <release-sha>^{tree}` is pending and is recorded only as `PENDING` (NO-GO) until the owner commits; never claim a comparison was performed. After the owner
   commits, a mismatch is blocking and withdraws any GO; if the owner never commits, the comparison stays `PENDING` and is never a GO.
6. Do not use `git stash create`: it fails with `You do not have the initial commit yet` when the repository has no commit.
7. Unset `GIT_INDEX_FILE`; verify the real `.git/index` hash, the step-0 working-tree content baseline (each recorded path's SHA-256, symlink type/target or absent state) and
   `git --no-optional-locks status --porcelain=v2` equal the step-0 baseline; record the before and after index hashes, working-tree content baseline and status lines. The before and after measurements and this step use the same real index recorded at step 0; they must never refer to different indexes.
8. **Retention at gate time; cleanup only after merge.** Retain the directory; do not remove it when the hash is recorded. The
   shared cleanup rule in `AGENTS.md` requires that no scratch created for a work item is deleted until the item's work is
   **completed AND the change is merged** to the repository's default branch; completion alone retains, and an abandoned,
   superseded or unmerged item keeps its resources. The rule applies to the Aegis source library and to a consumer repository
   alike — a local-only release is not an exception, and finishing this gate is not a merge. Until both conditions hold, record
   the canonical path, its owner and its purpose as retained and delete nothing. Resolve the canonical path and its containment at
   gate time where possible; record UNKNOWN for a field that cannot be determined, and MISSING if no retention entry exists at
   all, and retain the directory. A missing or UNKNOWN retention entry is a recorded process gap, not a release-blocking
   tree-provenance failure, and does not by itself change the verdict; it remains a recorded retention duty. After both conditions
   hold, clean up in one step: resolve the canonical path, verify it is under the canonical OS temp root, outside the worktree,
   and its final component matches `<prefix>-<item>-*`; audit the exact path; record the deletion in the project's cleanup ledger;
   then remove exactly that directory and touch no other path. If any check cannot be resolved, retain the directory and record it
   as UNKNOWN; do not delete.

**Delegated read-only review.** The same-named subagent has no shell and cannot run these steps. It accepts release-tree
provenance only as **operator-attested** evidence when the operator supplies: the recorded tree hash; the repository state, base
HEAD, checkout HEAD and release commit SHA or "no release commit yet"; the approved intended-file inventory, the final-file/removal-set split and removal-set reconciliation (including verified removal absence), and any bounded-subset declaration; a
non-object-writing pre-add result showing the complete uniquely resolved final-file set equals that inventory before any
write/object creation; the full-worktree seed-tree membership/mode-type validation result; the `git ls-tree -r <tree>` and `GIT_INDEX_FILE=<idx> git ls-files -s` listings;
`git hash-object --path=<path> -- <path>` results for every regular-file seeded or inserted entry, no-follow link-target evidence for symlink entries (or refusal evidence), refusal evidence for gitlink/other unsupported modes before any seed/add/tree write, and the seed-tree membership/mode-type validation and special-entry record for every seeded or inserted entry; the comparison result matching
`<release-sha>^{tree}`, the explicit `PENDING` token, or the operator-recorded stopped state with the release SHA/tag and
checkout HEAD and no comparison claimed; and the complete step-0 confirmation that no inherited alternate-index selection was in effect and the same real index's path and SHA-256,
`git --no-optional-locks status --porcelain=v2`, deterministic working-tree content baseline (raw-byte SHA-256 per intended
and status path, absent state for deletions, symlink type/target without following the link, no mtime reliance) and the
matching step-7 recomputation of working-tree content, real index and status. The reviewer checks the listing covers the
final files, each listed regular-file blob id equals its hash-object result, symlink entries have the required no-follow link-target verification or refusal evidence, unsupported entries (gitlinks and other modes/types) were refused before any seed/add/tree write, removal paths were never added and were verified absent, a bounded shipment was recorded only as a bounded-subset tree, full-worktree seed membership/mode-type validation and special-entry handling cover every seeded or inserted entry, the same real index was used before, after and at step 7, the
inventory/membership and removal results are complete, and state, comparison and before/after content evidence agree, then records
`operator-attested, not independently verified`, never claims to have run git or computed a hash, and never accepts
index/status-only or non-matching recomputation. Only a matching `<release-sha>^{tree}` comparison satisfies tree provenance;
a pending comparison is recorded only as `PENDING` (NO-GO) and never satisfies it; a stopped moved-HEAD state is NO-GO
and is not `PENDING`. A complete, internally consistent set with a matching comparison satisfies the dimension; a set that
records `PENDING` is NO-GO. Missing, inconsistent or contradictory output is UNKNOWN → NO-GO naming the missing item; a bare
hash or a claim that the procedure ran is not accepted. A reviewer with a shell runs the steps subject to the manual-only stop and records `verified`, including the full-worktree seed, final/removal-set, bounded-subset, special-entry and same-real-index checks. For
the approved local-only no-CI profile, the delegated artifact-provenance outputs are the canonical operator-attested
artifact-to-release evidence above; missing or inconsistent output is UNKNOWN → NO-GO, and the reviewer never claims to
have built, launched or hashed the artifact.

An unverifiable or missing tree provenance hash is blocking; unknown tree provenance stops the release. Conflicting or unknown
hosting applicability follows the `change-classification-gate` precedence rule: keep the hosted floor, return its verdict, and
name the conflict for the human — never pause without a verdict and never guess.

## Output Format

```
RELEASE READINESS — <release/version/scope>
Verdict: <token>
Reason: <single biggest reason>
Profile: <hosted | local-only — requirement IDs and requirement-text location
  (merge-base or earlier; or an independently anchored immutable/content-bound pre-change record when no
  merge-base); human approval through human-approval-boundary with approver,
  date and scope, anchored in an independent immutable approval record or a
  content-bound snapshot carrying author, record id, server-side creation
  timestamp and exact content hash, independently anchored (for example a
  gate-time human-approval-boundary confirmation captured as an immutable
  confirmation ID or record retrievable independently of gate-output prose); a
  bare issue/PR comment id, an unanchored snapshot, or an editable comment alone
  fails closed; merge-base and,
  when none exists, its reason plus the independently anchored requirement/approval records
  and first-work timestamp source; use the hosted floor when applicability is
  unknown or conflicting>
Evidence table:
  <dimension — artifact cited (link/path/run id) OR "MISSING: <what would
   provide it>" — pass/blocking/risk>
  (dimensions: CI on exact gated tree, artifact provenance (hosted chain artifact → commit → CI run; local-only canonical artifact-to-release evidence, never `N/A` or only the artifact hash), tree provenance,
   test signal, migrations, rollback path, flags, docs/changelog,
   observability, approvals; when the local-only profile applies: artifact
   hash, opening command followed and what it produced, validation results,
   persistence/recovery observation, rehearsed rollback, local data-at-rest
   result; the six items are separate from canonical artifact provenance)
Tree provenance: <verified | operator-attested, not independently verified |
  PENDING (NO-GO) | stopped (NO-GO) — the expected tree hash for the
  repository's state; when checkout HEAD equals the release commit, the release
  commit's tree (`<release-sha>^{tree}`) with the release SHA and checkout HEAD
  recorded and the temp index seeded from that release commit; when checkout
  HEAD is not the release commit for already-committed shipped changes, record
  the release SHA/tag and checkout HEAD, no tree verification or comparison,
  and NO-GO; for an unborn HEAD or an existing HEAD with uncommitted shipped
  changes, record the verified intended-file tree and `PENDING` comparison
  (NO-GO), with the release commit and matching comparison that flips it —
  plus the ref or branch the release is cut from, the baseline/after
  working-tree content, index and status check, and the procedure evidence |
  MISSING: <what would provide it>>
Blocking items: <each: what, why blocking, the exact evidence that flips it>
Conditional items: <each: condition, closure evidence, owner,
  monitoring/closure plan, date; missing closure evidence, an owner, a monitoring/closure plan or
  a date is blocking → NO-GO>
Ship-with-awareness risks: <each: risk, owner, monitoring plan; missing owner
  or monitoring plan escalates to blocking → NO-GO>
Rollback path check: <primitive named, migration posture covered,
  rehearsal status>
Not verified: <dimensions this review could not reach and why>
```

Inside the local-only profile only, CI appears in the table as `not applicable: local-only (<requirement IDs>)`; a hosted release never uses that wording. CI is the only dimension
the profile replaces: tests, migrations, flags, docs/changelog and observability may be `N/A: <reason>` only where demonstrably inapplicable with the observed basis
stated; the rehearsed rollback is mandatory and never `N/A`; approvals, artifact provenance and tree provenance are always evidenced, never `N/A`. A CONDITIONAL-GO is never a NO-GO relabelled: every conditional item it names is
nonblocking, owned and monitored, with the condition, its closure evidence, an owner, a monitoring/closure plan and a date; missing closure evidence, an owner, a monitoring/closure
plan or a date makes it blocking → NO-GO. Only the exact token `GO` authorizes release; `CONDITIONAL-GO` awaits closure and human authorization through `human-approval-boundary`.
Hosted releases use the same verdict set and tree-provenance dimension; their CI floor is unchanged. A residual risk with no pre-release action is a ship-with-awareness risk with a
risk statement, owner and monitoring plan; a missing owner or monitoring plan escalates to blocking → NO-GO. The `Verdict:` line carries exactly one selected token on its own line from the allowed tokens GO, CONDITIONAL-GO, NO-GO; an unexpanded placeholder, more than one token or extra alternatives is invalid and authorizes nothing. Consumers parse that line against the three exact
tokens; they exact-match one token and must not use substring or `endsWith("GO")` matching or treat `CONDITIONAL-GO` as shippable.

## Validation Checklist

- [ ] Every dimension cites a verifiable artifact or an explicit MISSING entry — zero dimensions passed on assertion ("should be",
      "usually is", "I'm told").
- [ ] CI evidence is from the exact shipping commit or, before an auto-deploying merge, the exact gated PR/merge-queue candidate;
      required-but-not-run checks and final-commit follow-up are recorded.
- [ ] Artifact provenance is mandatory and never `N/A` in either profile: a hosted release chains deploy → commit → CI run, with actual post-merge verification when an auto-deploying merge builds it;
      an authorized local-only no-CI release uses exact artifact path + recomputed SHA-256, release commit/tree (or base HEAD + verified intended tree with `PENDING`/NO-GO), a clean release checkout at the release commit (no tracked modifications; no untracked or ignored build input outside the recorded inventory) with a complete build-input inventory fixed before the build and every input verified against the release tree/content, recorded local build command/output and launch hash recheck, with no run id required or fabricated, and any bare hash, missing producing command, dirty checkout, unknown or out-of-inventory build input, changed hash or incomplete binding → NO-GO.
- [ ] Tree provenance follows the "Provenance Before the Owner Commits" procedure for every release and the repository's state: step 0 first checked that no inherited alternate-index selection (for example an ambient `GIT_INDEX_FILE`) was in effect and recorded that fact (fail closed otherwise), recorded the same real index's path/hash or absence, and used that index for before/after and step 7; `git --no-optional-locks status --porcelain=v2` and
      deterministic working-tree content baseline (raw-byte SHA-256 per intended and status path, symlink type/target, absent state, no mtime), and recorded the complete verified inventory of indexed files and non-ignored untracked files for the applicable baseline (staged/indexed paths included for an unborn HEAD; never an `--others`-only enumeration) or the written intended-file list fixed before any add; for an existing HEAD with uncommitted shipped changes, the final-file set (the complete intended final state) was distinguished from the removal set and the removal set was reconciled against the base-HEAD seed tree, including every seed-tree path absent from the intended final state and paths staged as deleted in the real index (which need not appear in the cached/untracked inventory); removal paths were not treated as file entries and were never passed to `git add`, but were removed from a base-seeded temporary index with an explicit no-worktree-read index removal such as `git --literal-pathspecs update-index --force-remove -- <exact-path>`, required to succeed, and verified absent in the resulting temp tree; the pre-seeding reconciliation covered removals and present files; a missing or ambiguous removal set meant no seed, no add, no tree hash and MISSING/NO-GO, and absence from the cached inventory was not treated as proof that a path is not in the base seed; for a committed release with checkout HEAD equal to the release commit, deletions and rename sources were not passed to add after seeding from that release commit, only final files were added and verified, and removals were verified absent;
      missing, inconsistent or unverifiable inventory was NO-GO with tree provenance MISSING; the repository state, inventory, change list and final-file/removal-set split were resolved before any temporary-index seeding; a non-object-writing and non-index-writing literal exact-file membership check showed the complete uniquely resolved final-file set equal to the approved inventory before any temporary-index seeding, add, tree write or object creation, with ambiguity, expansion, unexpected membership, inability to verify or absence of the exact-file/pre-seeding check producing no seed, no add, no tree hash and MISSING/NO-GO; for a full-worktree claim, every seed-tree entry's membership and mode/type was validated before any seed, add or tree write, refusing every seed-tree entry that was neither in the approved final inventory nor in the explicitly reconciled removal set, and refusing every gitlink/submodule or unsupported entry; for an ignored staged path in an unborn repository, the gate declared it unsupported and failed closed before any seed, add or tree write; for a bounded shipment, the temporary index started empty, only approved final-file entries were added, and the result was recorded as a bounded-subset tree, not a release tree, with release-tree provenance NO-GO unless the complete final set was established; before any seed, add or tree write, every seeded or inserted entry's mode/type was recorded and validated: regular-file blobs under the rules below, symlink entries (mode 120000) with defined no-follow link-target verification or refusal, and gitlink/submodule (mode 160000) or other unsupported modes/types refused before any index/object write with tree provenance MISSING/NO-GO, applying the same before-write special-entry rule to every seeded or inserted entry;
      an entire-worktree conflict with a sensitive, excluded, unclassifiable or omitted path failed closed with no add/no tree hash/MISSING and continuation only under a new written narrowed list; no pathless whole-worktree `git add -A`; sensitive-path exclusion and loose-object/backup implications were recorded;
      for an unborn HEAD or an existing HEAD with uncommitted shipped changes, the recorded tree was verified against the explicit final-file list, removal-set paths were absent from the temporary index and tree, the temporary index (`git ls-files -s`) matched `git ls-tree -r`, each regular-file blob entry's filtered working file (`git hash-object --path=<path> -- <path>`) matched, symlink entries (mode 120000) were verified by defined no-follow link-target comparison against the recorded symlink blob/mode or refused before writes, gitlink/submodule entries (mode 160000) or other unsupported modes/types were refused before writes with tree provenance MISSING/NO-GO, every seeded or inserted entry's membership and mode/type was validated before writes, base HEAD and "no release commit yet" were recorded (no fabricated release SHA), and the future comparison was recorded only as `PENDING`/NO-GO;
      only where the shipped changes are already committed and checkout HEAD equals the release commit did a full-worktree temp index seed from the release commit after validating every seed-tree entry's membership and mode/type, with the complete change list split into changed final paths and the removal set from `git diff --name-status <recorded-base> <release-sha>`, the final-file set being the complete intended final state (the approved inventory, including unchanged retained files), only final files added (deletions and rename sources never passed to add), removals verified absent, and the recorded tree equal the release commit's tree (`<release-sha>^{tree}`) with the release SHA and checkout HEAD recorded — the performed-and-matched post-commit comparison belongs only to this branch; a bounded shipment did not seed from HEAD or the release commit, started from an empty temporary index, added only approved final-file entries, and was recorded as a bounded-subset tree, not a release tree;
      where checkout HEAD is not the release commit for already-committed shipped changes, the gate stopped, recorded the release SHA/tag and checkout HEAD, did not seed or claim a comparison, recorded tree provenance as not verified and returned NO-GO (stopped, never PENDING); step 7 recomputed and matched the same step-0 real index, working-tree content and status baselines;
      a pending comparison was recorded only as `PENDING`/NO-GO, never GO (and an invalid inventory or failed membership check was never converted to `PENDING`); a read-only object store with uncommitted or unborn changes was a hard NO-GO; and `git stash create` was not used.
- [ ] Retention is recorded (canonical path, owner, purpose) or explicitly MISSING/UNKNOWN and retained; nothing was deleted
      before completion and merge; retention/cleanup is not a pre-merge verdict driver.
- [ ] A delegated read-only review used only complete, internally consistent operator-attested outputs (tree hash; state/base/release SHA or "no release commit yet"; approved inventory and pre-add membership result; ls-tree and ls-files listings; regular-file hash-object results plus symlink handling/refusal and unsupported-mode refusal evidence; same-real-index identity/no-inherited-alternate-index evidence; a matching comparison, explicit `PENDING`, or operator-recorded stopped state; and complete step-0/step-7 working-tree content, real-index and status evidence including raw-byte SHA-256 per intended/status path, symlink type/target, absent state and no mtime),
      recorded them as attested and not independently verified, checked the special-entry handling and same-real-index evidence, rejected index/status-only or non-matching recomputation as UNKNOWN/NO-GO, treated `PENDING` as NO-GO and never as satisfying provenance, and returned NO-GO with the missing output otherwise.
      For local-only artifact provenance it accepted only the canonical operator-attested artifact-to-release evidence and never claimed to have built, launched or hashed the artifact.
- [ ] Test signal was assessed against the changed surface, not just suite-level green.
- [ ] Migrations gated on `secure-migration-reviewer` evidence; rollback gated on the runbook artifact — neither re-reviewed
      inline here.
- [ ] Every unknown on a blocking dimension produced a NO-GO, not a pass.
- [ ] The local-only profile is applied only from approved requirement IDs that explicitly establish no hosted service, account/tenant backend or infrastructure. With a merge-base,
      the requirement text and IDs exist at the merge-base or earlier; the approval reference (human approver, date, IDs, approved scope) is human-approved through `human-approval-boundary` and anchored in an independent immutable approval record or a content-bound snapshot carrying the author, record id, server-side creation timestamp and
      exact content hash, independently anchored (for example an external approval-register entry or a gate-time human-approval-boundary confirmation captured as an immutable confirmation ID or record retrievable independently of gate-output prose, not an in-repo file alone); a bare issue or PR comment id, an unanchored snapshot, or an editable
      comment alone fails closed. With no merge-base (unborn, orphan or unrelated history), both the requirement text/IDs and the approval are each an independent immutable record or a content-bound snapshot carrying the author, record id, server-side creation timestamp and exact content hash, independently anchored, with independently verifiable pre-change
      timestamps before the change's first work, whose server-side source is recorded, and the gate-time route is unavailable; the absence and reason are recorded. A worktree file, mtime or gate-agent note was
      never evidence; a folder name or stack label was never evidence, and hosting-dependent artifacts were treated as a conflict that kept the hosted floor.
- [ ] Inside the local-only profile only, CI is recorded as `not applicable: local-only (<requirement IDs>)` and all six local-only evidence items are present, including the
      opening command followed with what it produced, the rehearsed rollback and the data-at-rest result. CI is the only replaced dimension: tests, migrations, flags,
      docs/changelog and observability may be N/A only with the observed inapplicability basis; the rehearsed rollback is mandatory and never N/A; approvals, artifact provenance and tree provenance are always evidenced, never N/A; local-only artifact provenance requires the canonical artifact-to-release evidence above, and the artifact hash alone is not sufficient.
- [ ] A CONDITIONAL-GO names the condition, closure evidence, owner, monitoring/closure plan and date; it does not proceed until the condition is evidenced and the human authorizes
      through `human-approval-boundary`; no unknown or failed blocking dimension was converted into it. An item required before release is a conditional item even when no date was
      offered; missing closure evidence, an owner, a monitoring/closure plan or a date is blocking → NO-GO. A residual risk with no pre-release action stays under GO only with its
      risk, owner and monitoring plan; missing an owner or monitoring plan escalates to blocking → NO-GO. Only the exact token `GO` authorizes release.
- [ ] The verdict is reported as a token-only `Verdict:` line (GO, CONDITIONAL-GO or NO-GO) with a separate `Reason:` line;
      consumers are warned to match the exact token, not any string ending in GO.
- [ ] Conflicting or unknown hosting applicability kept the hosted floor and produced its verdict — NO-GO where the hosted
      evidence is missing — with the conflict named for the human; an unverifiable or missing tree provenance hash produced NO-GO.
      Neither withheld the verdict.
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

- Before any temporary-index seeding (`git read-tree`), `git add`, `git write-tree` or other index/object-writing operation, stop unless a human explicitly invoked this manual-only skill and authorized the write; otherwise perform no write, record tree provenance MISSING/UNKNOWN and return NO-GO. The execution directions in the unborn-HEAD, existing-commit and delegated-review steps remain subject to this stop.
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
- The requirements conflict about hosting, a local-only claim conflicts with
  hosting-dependent artifacts or is not established by approved requirements,
  or the requirement/approval evidence is missing: with a merge-base, the
  requirement text/IDs are absent at the merge-base or earlier, or the approval
  lacks the human approver, date, IDs or scope, or lacks an independent immutable
  approval anchor (an independent immutable approval record or a content-bound
  snapshot carrying the author, record id, server-side creation timestamp and
  exact content hash, independently anchored) or a gate-time
  `human-approval-boundary` confirmation captured as an immutable confirmation
  ID or record retrievable independently of gate-output prose (a bare comment id,
  unanchored snapshot, or editable comment alone fails closed); with
  no merge-base, either the requirement text/IDs or the approval is not an
  independent immutable record or content-bound snapshot with an independently verifiable pre-change
  timestamp, or the first-work timestamp is unavailable → do not apply the
  local-only profile; keep the hosted floor from `change-classification-gate`
  and return its verdict (missing CI stays blocking → NO-GO), name the conflict
  or missing approval evidence and ask the human to resolve applicability; never
  extend the local-only CI exception to a hosted release and never withhold the
  verdict.
- Tree provenance is unverifiable, missing, or does not match the release
  commit's tree (`<release-sha>^{tree}`), or already-committed shipped changes
  have a checkout HEAD that is not the release commit (stop: record the release
  SHA/tag and checkout HEAD, do not seed or claim a comparison, return NO-GO), or
  the release commit does not exist yet and the comparison is recorded only as
  `PENDING` → NO-GO on that blocking dimension (unknown is not a pass); a pending
  comparison is never claimed as performed and is never a GO; a post-commit
  mismatch is blocking; stop the release rather than guess the tree. A delegated
  read-only review with missing or inconsistent operator-attested outputs is
  UNKNOWN → NO-GO naming the missing evidence; a pending comparison is recorded
  as `PENDING`/NO-GO and never satisfies tree provenance. A read-only object
  store with uncommitted or unborn shipped changes is a hard NO-GO; a writable
  clone is not a fallback for that state.

## Supporting Files

- `references/readiness-evidence.md` — the dimension-by-dimension evidence
  table template with pass/blocking criteria per dimension.
- `evals/evals.json` — trigger + behavior cases.
- `evals/trigger-evals.json` — discrimination within the delivery cluster
  (`ci-pipeline-architect`, `rollback-runbook-author`), against shipped
  `secure-migration-reviewer` / `code-reviewer`, and the skill-vs-subagent
  namespace note.
