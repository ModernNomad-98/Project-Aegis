# Closeout Report Template

Use all eight headings in this order. Replace the guidance and angle-bracket
placeholders with the report's actual content; do not copy those instructions
into the final report. Every section appears in every report. If nothing was
intentionally omitted, write exactly "None." in section 2. Section 2 is never
optional. **PR** means pull request; **CI** means continuous integration;
**URL** means web address; **SHA** (Secure Hash Algorithm) is a commit's unique ID; the **head** is the latest commit on the branch; a **diff** is the set of line changes; an **exit code** is the number a command returns, 0 meaning success; a **migration** is a recorded database schema change.

---

## 1. Summary

What changed and why, in a few sentences. Written against the original request.

## 2. Intentionally not done / omitted

> REQUIRED ALWAYS. Every requested or implied deliverable that was consciously
> skipped, delivered partially, or downgraded — each with its reason. If truly
> nothing was omitted, write exactly: **None.**

<!-- If something was omitted, add one bullet per omission with its reason
     and tracking location. Otherwise write exactly "None." and no bullet. -->

## 3. Files touched

Exact paths from `git diff --stat` / `git status`, not from memory. Curate to
what matters; link the PR/diff for the exhaustive list when it is long.

## 4. Tests & validation run

| Command | Result |
| --- | --- |
| `<command>` | `<actual output summary — failures verbatim>` |

<!-- When verification spans several surfaces, add both tables. -->

| Surface | Result (pass/fail) | Evidence |
| --- | --- | --- |
| `<endpoint / page / role / tenant>` | `<pass/fail>` | `<output or link>` |

| Negative path (must be refused or fail) | Observed | Evidence |
| --- | --- | --- |
| `<e.g. other tenant's record read>` | `<refused / NOT refused>` | `<output>` |

<!-- If a local preflight ran (a local copy of the CI checks, from local-ci-mirror-preflight *(manual-only)*), paste its evidence
     block here as recorded. -->

## 5. Evidence

One trace row per deliverable from the original request. Each evidence item
names its provenance: the command and its exit code, or the CI run link, on
the exact head commit SHA. A CI run on an older commit is not evidence for the
head. Migration proof and known skips are rows, not prose. A deliverable with
no check that proves it reads "not verified" and also appears in section 7.

| Request item | Files | Check that proves it | Evidence (commit SHA, command and exit code, or CI run) |
| --- | --- | --- | --- |
| `<deliverable from the request>` | `<paths>` | `<command or check>` | `<sha>: <command> exit 0`, or `<CI run link> on <sha>` |
| `<migration applied>` | `<migration file>` | `<migration proof>` | `<applied migration id> on <sha>` |
| `<deliverable with no proving check>` | `<paths>` | not verified | `<reason; see section 7>` |

Then any other outputs, links, screenshots and the PR URL — whatever lets a
human verify without rerunning everything.

**Destructive cleanup evidence (`AEGIS-DESTRUCTIVE-CLEANUP-001`).** If the task
ran a destructive cleanup, name the cleanup permit (issuer GitHub login and
immutable comment record, nonce, `one_use: true`, absolute checkout,
`created_at`, expiry, target project ID, exact resource IDs, volumes allowed),
the target-filtered pre-cleanup inventory, the before/after snapshots, and the
ledger row proving only the named resources disappeared. The issuer record must
have been fetched and verified at execution time (author and repository); an
unavailable fetch denies. A raw `supabase stop`, `docker rm`, `docker volume
rm`, prune or `docker compose down -v` command without a permit is a hard-stop
rule breach; the closeout cannot pass while it stands. Phase 2 adds a
PreToolUse hook; it is not wired yet.

**Remote-change evidence (required for push/ref/tag/branch/PR/comment/review/merge/check-run claims).**
The evidence must be a **remote read-back**: the exact command and its observed output, quoting the
remote ref and SHA (e.g. `git ls-remote <remote> <ref>`) or the provider/API JSON (PR/check/ref).
Local `git rev-parse` / `git log` / `git status` is supplementary only and is not remote
evidence; write UNVERIFIED when no remote read-back was performed.

**Review-coverage record (required for PR closeouts).** For **every provider, page and cursor** list:
provider; page/cursor link; reviewed `original_commit_id` (the commit the finding was written
against, not the re-anchored `commit_id`); concern/applicability; disposition (fixed | accepted |
disputed | duplicate | superseded | unresolved); evidence; uncertainty. Cover submitted reviews,
**inline review comments**/threads (resolved/outdated too, where exposed), conversation comments and
review-workflow/check annotations where exposed. A missing page, cursor or review is **not clean** -
record the access gap; never claim a pass/clean/complete review state from a partial read.

This section is the **review read-back** the closeout reports: enumerate the objects actually read
and the gaps, and link each finding.

## 6. Risks & known gaps

What could bite later; what is fragile; what depends on unverified assumptions.

## 7. Skipped validation

What this kind of change normally requires but was not run, and why. "Nothing skipped." is
an acceptable entry; absence of the section is not. Break skipped counts down
by reason (for example could not run in this environment, skipped by design, blocked), never a bare
total.

## 8. Next actions / handoff

The recommended next step, and anything the next person needs to know to pick
this up cold. Write "verified complete" without qualification only when no
recorded gap remains open.

<!-- When a phase is finished, add a completion-baseline anchor:
     "<work> is complete; do not treat as pending" — PR #<n>, merge commit
     <sha>, applied migration <id> where one applies. Merged or applied facts
     only; never open-PR state. -->
