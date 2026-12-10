---
name: ai-closeout-reporter
description: 'Produce the end-of-task closeout report — what changed, what was intentionally NOT done or was omitted (always a dedicated section, "None" written explicitly when empty), files touched, tests and validation actually run with real results, a per-deliverable trace from request item to files, checks and evidence (commit SHA, CI run, logs, known skips), risks, skipped checks, and the recommended next action. Use when finishing a task, handing off work, opening or closing a pull request (PR), or when asked what was actually done. Scope reductions must be disclosed, never silent. Do NOT use to verify a closeout''s claims or audit a finished change''s process compliance (agent-governance-audit), design a cross-stage handoff protocol (phased-work-handoff-designer), write a lane''s pre-work guide (lane-authoring-guide), reconcile chat-only history against the repo (chat-backlog-reconciliation), assemble a promotion packet (promotion-packet-writer), or set screenshot-evidence policy (screenshot-evidence-planner).'
---

# Artificial Intelligence (AI) Closeout Reporter

**Reading key:** PR is pull request; CI is continuous integration, the
automated build-and-test run; SHA is Secure Hash Algorithm, and a commit SHA
names one exact commit. The head is the latest commit on the branch being reported. A diff is the set of line changes the work made. An exit code is the number a command returns; 0 means success. A migration is a recorded database schema change. Evals are evaluation cases, the test prompts a skill is checked against.

## Purpose

End every task, whether a person or an artificial intelligence (AI) agent did
it, with a report that lets a human trust — or correctly distrust — the work
without re-deriving it. The report's defining feature is mandatory
disclosure of scope reductions: a permanent "Intentionally not done / omitted"
section means anything consciously skipped is stated with its reason and made
visible, never discovered later by surprise.

## Use When

- Use when: finishing a task or a phase of work.
- Use when: handing work off, opening a pull request (PR) for review, or closing one out.
- Use when: asked "what did you actually do?" about completed work.
- Do NOT use when: writing a full terminal closeout for a mid-task progress update —
  that is a lighter status note; the live-read-back rule below still applies to ALL
  status reports, including progress and handoff notes.
- Do NOT use when: shaping a commit or staged diff — that is
  `reviewable-diff-discipline` *(manual-only)* (its parked items feed this report).
- Do NOT use when: verifying a closeout's claims (`agent-governance-audit`),
  designing a cross-stage handoff (`phased-work-handoff-designer`), writing a
  lane's pre-work guide (`lane-authoring-guide`), or reconciling chat-only
  history against the repository (`chat-backlog-reconciliation`).
- Do NOT use when: assembling a promotion packet (`promotion-packet-writer`)
  or setting screenshot-evidence policy (`screenshot-evidence-planner`);
  this skill reports one finished task.

## Inputs to Inspect

1. **The ORIGINAL request — re-read it.** The report is written against what
   was asked, not against what was done.
2. The actual diff and created files: `git status`, `git diff --stat`, the
   commit list.
3. Command outputs for every validation actually run (tests, builds, linters,
   validators).
4. Parked or out-of-scope items recorded during the work.
5. Approvals granted during the task, and their scope.
6. **Local resources the task created.** Every Docker container the task
   created, with its exact container ID, `<prefix>-<item>` name, Compose project
   and service, and its `aegis.project`, `aegis.item` and `aegis.owner`
   labels; every scratch path created or removed; every label-only exception
   (with its owner and review date) and deferred creation; and the cleanup
   ledger in `docs/project-state.md`. The audit is a read-only inventory by
   default; a deletion is reported only when cleanup was explicitly requested.
   A container or scratch item whose name, labels, owner, identity or merge
   state cannot be established is recorded as UNKNOWN, not omitted. Completion
   alone retains: an unmerged task reports its resources as retained, not
   deleted. A destructive cleanup is reported only with its
   `AEGIS-DESTRUCTIVE-CLEANUP-001` cleanup permit (issuer GitHub login and
   immutable comment record, nonce, `one_use: true`, absolute checkout,
   `created_at`, expiry, target project ID, exact resource IDs, volumes
   allowed), its target-filtered pre-cleanup inventory, its before/after
   snapshots and its ledger row. The permit's issuer record is verified at
   execution time by fetching the comment; an unavailable fetch denies. A raw
   `supabase stop`, `docker rm`, `docker volume rm`, prune or `docker compose
   down -v` command without a permit is a hard-stop rule breach: the closeout
   gate denies it, and in phase 2 a PreToolUse hook will deny it (that hook is
   not wired yet).

## Workflow

1. Re-read the original request; extract every explicit or implied deliverable
   into a checklist.
2. Mark each deliverable: done | partially done | intentionally not done |
   not applicable.
3. Everything not fully done goes into "Intentionally not done / omitted" with
   its reason — including quiet downgrades (asked for 10, delivered 6).
4. List files touched from git output, not from memory.
5. Record validation with the actual commands and their actual results —
   failures verbatim. Anything this kind of change normally requires that was NOT run
   goes under "Skipped validation" with the reason.
   - When verification spans several surfaces (endpoints, pages, roles,
     tenants), report a per-surface pass/fail table AND a negative-path table
     (what must be refused or fail, and whether it did).
   - Decompose skips: every skipped check or skipped-test count broken down
     by reason, never a bare total.
   - When a local preflight ran (a local copy of the CI checks, from `local-ci-mirror-preflight` *(manual-only)*),
     include its evidence block in section 4 as recorded, not paraphrased.
6. **Report local resources.** List every Docker container the task created
   with its exact container ID, `<prefix>-<item>` name, Compose project and
   service, and its `aegis.project`, `aegis.item` and `aegis.owner` labels;
   every scratch path created and removed; every label-only exception (with
   owner and review date) and deferred creation; the read-only audit performed
   (ownership, merge, canonical containment, dependencies, uncommitted work,
   evidence); any explicit cleanup and the immediate identity recheck before
   each deletion; and the cleanup-ledger path in `docs/project-state.md`.
   Report a deletion without a pre-deletion ledger row, merge evidence or an
   explicit cleanup action as a rule breach. A destructive cleanup
   additionally names its `AEGIS-DESTRUCTIVE-CLEANUP-001` permit (issuer
   GitHub login and immutable comment record, nonce, `one_use: true`, absolute
   checkout, `created_at`, expiry, target project ID, exact resource IDs,
   volumes allowed), its target-filtered pre-cleanup inventory and its
   before/after snapshots proving only the named resources disappeared. The
   issuer record is verified at execution time by fetching the comment; an
   unavailable fetch denies. A raw cleanup command without a permit is a
   hard-stop rule breach and the closeout cannot pass while it stands, and
   phase 2 will add a PreToolUse hook (not wired yet). If the task is
   complete but unmerged, report every resource as retained. If nothing was
   created, write "None."
7. Build the per-deliverable trace in section 5: one row per deliverable from
   step 1, naming the request item, the files that serve it, the check that
   proves it, and the evidence item. Each evidence item carries its
   provenance: the command and its exit code, or the CI run link, tied to the
   exact head commit SHA. Migration proof and known skips are rows, not
   prose. A deliverable with no proving check reads "not verified" and also
   appears under "Skipped validation"; it is never marked done.
8. State risks and known gaps. Write an unqualified "complete" / "verified
   complete" only after every recorded gap is closed; otherwise qualify the
   claim and name the open gaps.
9. Recommend the next action. When a phase is finished, add a
   completion-baseline anchor: "<work> is complete; do not treat as pending",
   pinned to immutable evidence (merged PR number, merge commit SHA — the
   Secure Hash Algorithm identifier of the merge commit — and
   applied-migration identifier) so later sessions do not re-open or redo it.
   Anchor only merged or applied facts, never open-PR state.
10. Run the Validation Checklist, then deliver the report as the final message
    (or as a file if asked), following
    [assets/closeout-template.md](assets/closeout-template.md).


## Live read-back for every GitHub/remote-change claim

This rule applies to ALL status reports - progress, handoff, PR body, closeout and
chat status - not only terminal closeouts. Any claim that a GitHub or remote change was
made (PR/comment/review/merge/label/check-run/commit push or ref update) must quote the
live read-back: the exact command and the observed output, including the observed
head/ref. A prior action, intention or cached memory is not evidence. When no successful
read-back was performed, write UNVERIFIED and do not claim the change.

Per-claim live-read-back inventory (quote command plus observed output):

- PR claim: gh pr view <n> --json number,state,headRefOid,baseRefOid,isDraft,mergeCommit --jq '.' - quote observed number/state/headRefOid/mergeCommit.
- PR comment claim: gh api repos/{owner}/{repo}/issues/<n>/comments --paginate --jq '.[] | {id,user:.user.login,created_at,body}' - quote the matching id/body excerpt.
- Review claim: gh api repos/{owner}/{repo}/pulls/<n>/reviews --paginate --jq '.[] | {id,user:.user.login,state,commit_id,submitted_at}' - quote id/state/commit_id.
- Merge claim: gh pr view <n> --json state,mergeCommit,mergedAt,headRefOid - quote exact mergeCommit/mergedAt/head.
- Label claim: gh api repos/{owner}/{repo}/issues/<n>/labels --jq '.[].name' - quote observed labels.
- Check-run claim: gh api repos/{owner}/{repo}/commits/<sha>/check-runs --jq '.check_runs[] | {name,status,conclusion,head_sha}' - quote name/status/conclusion/head_sha.
- Push/ref/tag/branch claim: re-read the remote and quote the exact ref and SHA - `git ls-remote <remote> <ref>` (quote the observed ref and SHA) or a provider/API read-back such as PR/check/ref JSON. Local `git rev-parse` / `git log` / `git status` output may be recorded as supplementary context only and is never proof of remote state. No remote read-back => UNVERIFIED, never a push/ref claim.

**Local state is not remote evidence.** A local repository can be ahead of or behind the
remote, contain unpushed commits, or be a stale clone, so `git rev-parse`, `git log`,
`git status` or a local branch listing proves only local state. After any push/ref/tag/branch
change, re-read the remote (or the provider API) and record the exact ref, SHA and observed
path plus the read-back time; local read-back is supplementary context only. If no remote
read-back was possible, write UNVERIFIED and do not claim the change.

Rule: every claim quotes command and observed output; missing or negative read-back
=> UNVERIFIED, never a claim.

## Implementation-PR body requirement

Every implementation PR body carries exactly one five-column Aegis-skills-applied
table: Skill and source revision | Actor / role | Purpose | How applied | Result, evidence,
and limitations.

It also carries a PR-body review-evidence disposition record covering **every provider, page and cursor** of
review feedback: submitted reviews; **inline review comments** and review threads (including resolved and
outdated threads, with `original_commit_id` where the provider exposes it); PR conversation comments;
review-workflow runs and check annotations where the provider exposes them. For each substantive finding
record: provider, link, reviewed `original_commit_id` (the commit the finding was written against -
not the re-anchored `commit_id`), concern and applicability, disposition (fixed | accepted | disputed |
duplicate | superseded | unresolved), evidence, uncertainty. Access gaps are explicit: **missing reviews are not clean** - a missing review,
page or cursor is reported as an access gap; an unavailable review or a usage-limit
response is never a clean review. **Never claim a pass, clean or complete review state** from a partial
read; record what was read, what was not, and the OPEN items. This SKILL states the requirement; D/F
stages verify the actual PR body. The authoritative owner rule is docs/role-a-source-library-rules.md, item 4 of the
"Source-library owner rule: Aegis skills applied and review evidence" section (review feedback from every provider); the merge-gate
requirement is docs/delivery-workflow.md MG2 (a posted SD-F verdict comment naming the exact head and
bound-fields hash, accepted, and its comment ID recorded in the merge receipt). Pointers only - do not
restate the owner rule. **Review read-back** means the per-object enumeration above, not only the
submitted-reviews list.

## Output Format

All eight sections, in order, every time
(template: [assets/closeout-template.md](assets/closeout-template.md)):

```
CLOSEOUT REPORT
1. Summary — what changed and why
2. Intentionally not done / omitted — REQUIRED ALWAYS; "None." must be explicit
3. Files touched — exact paths, from git
4. Tests & validation run — command → actual result (failures verbatim);
   per-surface + negative-path tables; preflight evidence block if one ran
5. Evidence — per-deliverable trace (request item → files → check →
   evidence with commit SHA or CI run); outputs, links, screenshots, PR
6. Risks & known gaps
7. Skipped validation — what wasn't run, and why
8. Next actions / handoff — incl. completion-baseline anchor when a phase ends
```

**Local resources item (required in section 5).** Section 5 also reports
containers created (exact ID, name, Compose project/service and the three
`aegis.*` labels), scratch created or removed, label-only exceptions (with
owner and review date), deferred creations, the read-only audit performed, any
explicit cleanup with its immediate identity recheck, and the cleanup-ledger
path. A deletion with no pre-deletion ledger row, merge evidence or explicit
cleanup action is a rule breach. A destructive cleanup also names the
`AEGIS-DESTRUCTIVE-CLEANUP-001` permit (issuer login and immutable comment
record, nonce, `one_use: true`, checkout, `created_at`, expiry, target and
exact IDs), its target-filtered pre-cleanup inventory and its before/after
snapshots; the issuer record is verified at execution time by fetching the
comment, and an unavailable fetch denies. A raw cleanup command without a
permit is a hard-stop breach, not a pass. A completed but unmerged item retains
its resources, and a resource whose owner, merge state, canonical containment
or dependency is UNKNOWN is listed as retained.

## Validation Checklist

- [ ] Section 2 present even when empty — "None." written explicitly.
- [ ] Every deliverable from the ORIGINAL request accounted for in section 1
      or section 2.
- [ ] File list generated from git, not recalled.
- [ ] Every validation claim backed by a command actually run this session —
      no "tests pass" without output.
- [ ] Failures and skips reported verbatim, not smoothed over.
- [ ] No claim exceeds the evidence (e.g., "evals present and well-formed" is
      not "evals pass").
- [ ] Every delivered item has a trace row naming its files, check and
      evidence.
- [ ] Every evidence item names its commit SHA or CI run; a run on an older
      commit is not evidence for the head.
- [ ] Multi-surface work has per-surface pass/fail and negative-path tables;
      skips are decomposed by reason.
- [ ] "Complete" is unqualified only when no recorded gap remains open.
- [ ] Any completion-baseline anchor cites merged/applied evidence (PR, SHA,
      migration), not in-flight state.
- [ ] Push/ref/tag/branch claims quote a **remote read-back** (the exact remote ref + SHA, or
      provider/API JSON); local `git rev-parse`/`git log`/`git status` is supplementary only, and no
      successful remote read-back means UNVERIFIED, never a claimed push/ref.
- [ ] Review coverage enumerates every provider, page and cursor (submitted reviews, inline
      review comments/threads with `original_commit_id` where exposed, conversation comments,
      review-workflow/check annotations where exposed); a missing page/cursor/review is recorded as
      NOT clean, and no pass/clean/complete review state is claimed from a partial read.
- [ ] Section 5 reports local resources: exact container IDs, `<prefix>-<item>`
      names, Compose project/service, the three `aegis.*` labels, scratch paths,
      label-only exceptions with owner and review date, deferred creations, the
      read-only audit, any explicit cleanup with an immediate identity recheck,
      and the cleanup-ledger path; completed-but-unmerged and UNKNOWN items are
      listed as retained.
- [ ] Every destructive cleanup names its `AEGIS-DESTRUCTIVE-CLEANUP-001`
      permit (issuer login and immutable comment record, nonce, `one_use: true`,
      checkout, `created_at`, expiry, explicit target and exact IDs), its
      target-filtered inventory and its before/after proof; the issuer record
      was fetched and verified at execution time; a raw command with no permit
      is reported as a hard-stop breach, never as a completed cleanup.

## Gotchas

- Silent scope reduction is the incident class this skill exists to prevent:
  partial delivery reported as complete because nothing forced the omission to
  be stated. Mandatory section 2 is that forcing function.
- Reports drift toward describing what WAS done; only auditing against the
  original request surfaces what wasn't.
- The classic honesty failures: "validated" with no runner, "tests pass"
  without running them, and failures summarized into vagueness.
- A closeout listing 40 files "for completeness" hides the 3 that matter —
  be exact but curated, and point to the PR/diff for the full list.
- "12 skipped" hides whether 11 could not run in this environment and 1 was the check
  that mattered; only a per-reason breakdown shows it.
- Separate lists of files, checks and evidence do not show which test proves
  which requested item, or which commit a green run came from; the trace row
  does.
- Finished work with no pinned evidence invites a later session to re-open
  or re-implement it; the anchor is the report's defense against that.
- "Completed" is not "merged": cleanup waits for the merge, so a completed task
  with unmerged work reports its containers and scratch as retained.
- A matching name is not ownership: the exact ID and the three labels are the
  audit handle, and a missing label makes the resource UNKNOWN, not owned.
- `--no-backup` is not a backup decision: it deletes the target stack's data
  volumes. A stop with volumes preserved and a volume deletion are separate
  approvals, and a default/config-derived target is never acceptable.
- A destructive cleanup that "worked" is still a hard-stop breach when it
  ran as a raw command with no permit, no target-filtered inventory and no
  before/after proof.

## Stop Conditions

- Asked to write a closeout claiming validation that did not happen → refuse;
  report the actual state (the skipped-validation section exists for exactly
  this).
- The actual diff contains changes the task cannot explain → stop; investigate
  or escalate before reporting.
- Asked to list CI as passed when the only CI run is on an older commit than
  the reported head → refuse; the trace row names both SHAs and marks the
  check "not verified" for the head.
- Unable to determine whether a requested deliverable was completed → say so
  explicitly in the report rather than guessing a status.
- Asked to close out a destructive cleanup with no permit, no explicit target,
  no target-filtered inventory or no before/after proof → refuse to call it
  complete; record the breach.

## Supporting Files

- [assets/closeout-template.md](assets/closeout-template.md) — copyable report
  template with all eight sections and the per-deliverable trace table.
- `evals/evals.json` — trigger + behavior cases, including mandatory
  scope-reduction disclosure and the per-deliverable trace.
- `evals/trigger-evals.json` — discrimination against the neighbours that
  route toward this skill: `agent-governance-audit`,
  `phased-work-handoff-designer`, `lane-authoring-guide`,
  `chat-backlog-reconciliation`, `promotion-packet-writer`, and
  `screenshot-evidence-planner`.
