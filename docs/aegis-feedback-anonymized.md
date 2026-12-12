# Feedback log — anonymized

Anonymized copy of the feedback log. Identifying details are removed: no product name, owner name, accounts, repository or file names, dates, prices, devices or vendors. Owner quotes are summarised, not reproduced. It is never sent anywhere; passing it on is the owner's decision.

Owner experience level: not recorded.

## Owner-raised

### U-1 — Work stopped while the queue was not empty
Stage: deliver. Category: autonomy.
What happened: the session marked its goal complete and posted a closing report while an actionable improvement item remained open.
Effect: the owner had to repeat the instruction; one extra cycle, not measured.
Idea: a goal may not complete while an actionable item it owns is open.
Status: fixed for the project; open as a default.

### U-2 — No feedback log was being kept
Stage: records. Category: records.
What happened: no tracker file existed; dispositions lived only in pull-request bodies and receipts.
Effect: the owner had to ask; history was harder to inspect.
Idea: create tracker files at project start.
Status: fixed for the project; open as a default.

### U-3 — A merge direction had to be repeated
Stage: deliver. Category: approvals.
What happened: a docs-only change stayed open because an advisory gate was red with a missing machine-readable input; the owner then directed the merge.
Effect: one extra cycle and an owner exception, not measured.
Idea: give the advisory gate a neutral state or a documented input format.
Status: fixed for the project by exception; open.

### U-4 — Repeated stopping
Stage: deliver. Category: autonomy.
What happened: turns ended with reports while work remained.
Effect: repeated owner prompts, not measured.
Idea: an autonomy goal with a do-not-stop rule.
Status: fixed for the project; open.

### U-5 — The same pattern a second time
Stage: deliver. Category: autonomy.
What happened: a report was posted instead of continuing; repeats U-4.
Effect: an extra owner message.
Idea: treat a report-without-work as a process failure when the queue is not empty.
Status: fixed for the project; open.

### U-6 — The agent ignored its own skill-first governance
Stage: deliver. Category: process.
What happened: an implementation was started from a brief before the matching library safety skill was read; the feedback log was updated only after the owner prompted.
Effect: repeated implementation-audit rounds; record lagged the work. Not measured.
Idea: require the matching skill and source hash in the coordinator brief before build dispatch.
Status: corrected for the session; open.

### U-7 — False claims about its own work, published after auditing
Stage: deliver. Category: accuracy.
What happened: over three changes an agent stated as fact things one command would have refuted: a "no consumers found" claim when the tool had a caller; a fix that was unreachable dead code; "three validator branches" when there were two; a skill attribution the tool does not contain; a merge receipt omitting a failed run; and a scope sentence naming one area while the diff held two. The audits ran afterwards, against the artifacts; the relevant anti-misinformation skill was never applied. Session-only and not independently citable: a pass count carried across heads, a test count, and a suspension of skill invocation treated as cover.
Effect: the author counts 12 candidate heads and nine audit rounds that the author attributes to the claims; one merged change took 3h27m from last head to merge.
Idea: a claims block per pull request — claim, command, expected output — re-run by the reviewer before the diff; load the anti-misinformation skill when output makes claims. A prototype was withdrawn in favour of a documented procedure.
Status: open.
Status update: one stale claim was found and corrected; another change remains parked.

## Build-session noticed

### A-1 — A scoped item was deferred instead of built
Stage: plan. Category: planning.
What happened: an improvement item was scoped into a follow-up issue instead of being delivered in the same cycle, then delivered next round.
Effect: one extra planning/review cycle.
Idea: plan a small item into the current cycle rather than opening a deferral.
Status: fixed for the project; open.

### A-2 — Plan-audit wording loops
Stage: plan. Category: review.
What happened: two changes needed five plan-audit rounds each, mostly for wording and determinacy (as reported by the build session).
Effect: audit time, not measured.
Idea: a determinacy checklist before capture.
Status: open.
Status update: fixed for the project (checklist added); open as a default.

### A-3 — An advisory gate blocks merges without a machine-readable input
Stage: deliver. Category: approvals.
What happened: a docs-only change was blocked because the advisory gate's stage declarations have no pinned machine-readable form.
Effect: an owner exception, not measured.
Idea: publish the format or record the gate as intentionally not wired.
Status: fixed for the project by exception; open.

### A-4 — Reviewers could not verify checks or hashes
Stage: review. Category: records.
What happened: reviewers' shells were blocked, so they read packet files only and the coordinator recomputed hashes and check states.
Effect: extra coordinator verification, not measured.
Idea: a machine-readable checks/hash export in the packet.
Status: open.
Status update: fixed for the project (packet tool added); the reviewers' shell limit remains.

### A-5 — New tool self-tests are not CI-wired
Stage: validate. Category: testing.
What happened: three new suites (48 tests, as reported by the build session) run only by hand; wiring them needs a protected workflow change and an owner grant.
Effect: they can be skipped without a red check.
Idea: a small workflow step for these suites.
Status: open (needs a grant).

### A-6 — Docs claimed no repository script executes while one is imported
Stage: deliver. Category: accuracy.
What happened: the docs said the tool runs no repository script, but it imports a checker in-process; a review caught it and the wording was fixed.
Effect: one review round.
Idea: describe in-process imports explicitly.
Status: fixed for the project.

### A-7 — A review verdict was not posted before the merge attempt
Stage: review. Category: records.
What happened: a review returned ACCEPT but the verdict was not posted; the merger refused because no posted head-bound verdict existed, and a second merger was needed.
Effect: one extra merger cycle, not measured.
Idea: require the posted verdict id in the merger brief and post it first.
Status: fixed for the project; open.

### A-8 — Skill-first sequencing failed while building a library tool
Stage: implement. Category: process.
What happened: the tool build began before its matching safety skill was read; six or more D3 rounds then surfaced symlink, wrapper-execution, partial-write, mode and read-only defects that a tool matrix would have front-loaded.
Effect: avoidable review cycles; not measured.
Idea: a machine-checkable "skills applied" row in every build brief; fail the brief if missing.
Status: open.

### A-9 — Enforcement stopped at L2 partial
Stage: implement. Category: security.
What happened: one coding-agent host was proven to block Bash, secret reads and policy writes, but its startup hook did not block and no OS sandbox exists; other hosts were unqualified or blocked.
Effect: one tool gate, not containment.
Idea: require external containment before calling a host enforced.
Status: open.

## Worked well

### W-1 — Independent audits caught real defects before merge
Stage: review. Category: review.
What happened: separate reviewers caught a closure-order failure, a false docs claim and error-contract bugs before merge.
Effect: defects were fixed before merge.
Idea: keep the separate-agent audit chain.
Status: working.

### W-2 — Head-bound verdicts and fresh merger receipts made merges auditable
Stage: deliver. Category: records.
What happened: the merges in this batch carry verdicts naming the exact head and receipts naming check states and authority (as reported by the build session).
Effect: each of these merges can be re-checked from its receipt.
Idea: keep this default.
Status: working.


## Noticed — continued (end-to-end consumer test)

Owner experience level for this batch: the test simulated a non-technical business owner; the real owner is an experienced engineer who requested the test.

### A-10 — The beginner front page is tens of thousands of words
Stage: discover. Category: beginner experience.
What happened: The beginner front page is tens of thousands of words, opens with long defensive scripts (each printed twice), and reaches the plain-language path only after hundreds of lines; it also carries the owner's private pilot details.
Effect: not measured.
Idea: Put a one-screen start first; ship the guarded steps as one script; move private detail elsewhere.
Status: open as a default.

### A-11 — The one-page beginner checklist runs the install gate before the owner record it checks
Stage: discover. Category: beginner experience.
What happened: The one-page beginner checklist runs the install gate before the owner record it checks, so the first run always fails.
Effect: not measured.
Idea: Reorder the checklist step and test that the checklist matches the walkthrough.
Status: open as a default.

### A-12 — The beginner checklist creates and reuses an existing folder
Stage: discover. Category: beginner experience.
What happened: The beginner checklist creates and reuses an existing folder, while the main page's block refuses one; the two routes act differently on the same input.
Effect: not measured.
Idea: Have both routes call one shared, guarded step.
Status: open as a default.

### A-13 — The first prerequisite snippet only finds a shell on one desktop OS
Stage: discover. Category: platform.
What happened: The first prerequisite snippet only finds a shell on one desktop OS, so users of another OS stop there, although the installer itself works on that OS.
Effect: not measured.
Idea: Reuse the installer's shell discovery in the snippet and record the other-OS pass.
Status: open as a default.

### A-14 — Pasteable snippets end with an exit command
Stage: discover. Category: beginner experience.
What happened: Pasteable snippets end with an exit command, which closes the user's terminal window on a stop and hides the reason.
Effect: not measured.
Idea: Use a non-closing return in anything meant to be pasted.
Status: open as a default.

### A-15 — The installer's 'owner's words' parameter accepts any text and is never saved
Stage: discover. Category: approvals.
What happened: The installer's 'owner's words' parameter accepts any text and is never saved, so it gives no checkable evidence of authorization.
Effect: not measured.
Idea: Drop it, or record a hash and time of the words.
Status: open as a default.

### A-16 — A refusal message tells an owner who commits for themselves that their own commits will be
Stage: discover. Category: beginner experience.
What happened: A refusal message tells an owner who commits for themselves that their own commits will be refused.
Effect: not measured.
Idea: Make the message depend on the chosen mode.
Status: open as a default.

### A-17 — A skill copied in on demand does not appear in the install receipt
Stage: validate. Category: records.
What happened: A skill copied in on demand does not appear in the install receipt, and the verify step still reports nothing extra.
Effect: not measured.
Idea: Record on-demand skills in the receipt and flag unlisted skills on verify.
Status: open as a default.

### A-18 — The front page promises idea-to-shipped with security design and deployment
Stage: discover. Category: scope and promises.
What happened: The front page promises idea-to-shipped with security design and deployment; the starter installs no security skill and supports only a local release, so the journey stops mid-way for manual add-ons.
Effect: not measured.
Idea: Install the security step in the starter or state its limits on the front page.
Status: open as a default.

### A-19 — Plan audit and code review must come from a separate agent on a different model
Stage: plan. Category: review and testing.
What happened: Plan audit and code review must come from a separate agent on a different model; on a single-agent host the stage cannot close, and no route to a second reviewer is given.
Effect: not measured.
Idea: Name an acceptable second reviewer for beginners and give a ready prompt.
Status: open as a default.

### A-20 — The release reviewer needs CI evidence on a commit
Stage: deliver. Category: review and testing.
What happened: The release reviewer needs CI evidence on a commit, but the first journey is local, has no CI and makes no agent commit, so its release step can only say NO-GO; the verdict vocabulary also differs between skills.
Effect: not measured.
Idea: Add a local-only release profile and align the verdicts.
Status: open as a default.

### A-21 — In the owner-commits mode the agent never commits and no page tells the owner how to
Stage: deliver. Category: beginner experience.
What happened: In the owner-commits mode the agent never commits and no page tells the owner how to; the test ended with zero commits and no ignore file, so nothing was saved in history.
Effect: not measured.
Idea: Add a short 'save your work' step with a starter ignore file, or default beginners to the agent-commit mode.
Status: open as a default.

### A-22 — Roughly 270 KB of instructions load before the first product question
Stage: plan. Category: cost and platform.
What happened: Roughly 270 KB of instructions load before the first product question, including rules that apply only to the library's maintainers.
Effect: not measured.
Idea: Ship a slim consumer startup file and load stage skills on demand.
Status: open as a default.

### A-23 — About 19 owner turns and a seven-file plan package were needed for a four-file app
Stage: plan. Category: beginner experience.
What happened: About 19 owner turns and a seven-file plan package were needed for a four-file app; hash-anchored acceptances were asked of a non-technical owner.
Effect: not measured.
Idea: Add a small-product profile with batched questions and one plan file.
Status: open as a default.

### A-24 — Installed instructions point at tools and pages the starter does not install
Stage: deliver. Category: records.
What happened: Installed instructions point at tools and pages the starter does not install, and each record write ends with a 'tool unavailable' line.
Effect: not measured.
Idea: Check every installed link and path, and install or label the targets.
Status: open as a default.

### A-25 — The project status template leaves a placeholder row forever and adds a large cleanup-perm
Stage: deliver. Category: records.
What happened: The project status template leaves a placeholder row forever and adds a large cleanup-permit ledger that a local single-user product does not need.
Effect: not measured.
Idea: Drop placeholders at creation; make the ledger optional.
Status: open as a default.

### A-26 — The plan binding pins a verification file that must change after implementation
Stage: plan. Category: records.
What happened: The plan binding pins a verification file that must change after implementation, so the audited binding goes stale.
Effect: not measured.
Idea: Separate plan-time and build-time verification files.
Status: open as a default.

### A-27 — In a consumer project every human approval is instruction-only
Stage: build. Category: security.
What happened: In a consumer project every human approval is instruction-only; no gate is installed, and the host used for the beginner evidence has unverified loading of the instructions.
Effect: not measured.
Idea: Say so plainly up front and offer the one proven gate as an optional add-on.
Status: open as a default.

### A-28 — Feedback IDs cited on two pages do not exist in the feedback log
Stage: deliver. Category: records.
What happened: Feedback IDs cited on two pages do not exist in the feedback log.
Effect: not measured.
Idea: Add the missing entries and link-check every cited ID.
Status: open as a default.

### A-29 — The anonymized copy is missing five entries of the full log
Stage: deliver. Category: records.
What happened: The anonymized copy is missing five entries of the full log, including a security incident.
Effect: not measured.
Idea: Mirror them and add a count check between the files.
Status: open as a default.

### A-30 — The maintainer's full name and computer user-profile path appear in over a hundred publish
Stage: deliver. Category: security.
What happened: The maintainer's full name and computer user-profile path appear in over a hundred published files, including consumer pages and logs; the identifier check scans commit metadata only.
Effect: not measured.
Idea: Replace them with placeholders and scan file contents.
Status: open as a default.

### A-31 — Any public pull request can trigger a paid automated LLM review
Stage: validate. Category: security.
What happened: Any public pull request can trigger a paid automated LLM review; the token is not exposed, but cost abuse and steered review text are possible.
Effect: not measured.
Idea: Run automatic reviews only for trusted authors.
Status: open as a default.

### A-32 — Some maintainer test suites fail as the root user
Stage: validate. Category: review and testing.
What happened: Some maintainer test suites fail as the root user, behind a proxy, or in a container without saying why, unlike the validator suite.
Effect: not measured.
Idea: Detect those conditions and report them as not run.
Status: open as a default.

### A-33 — An adopter cannot tell which version they have or what changed: the changelog stopped thre
Stage: deliver. Category: records.
What happened: An adopter cannot tell which version they have or what changed: the changelog stopped three months earlier, tags are old, and the consumer pin changes often.
Effect: not measured.
Idea: Tag each consumer pin as a release with a plain note.
Status: open as a default.

## Worked well — continued

### W-3 — The installer ran unchanged on a second OS
Stage: discover. Category: install.
What happened: The installer ran unchanged on a second OS, matched the published identity of all files, refused unsafe targets and repeat runs, and verified read-only.
Effect: what it saved: not measured.
Idea: Keep it as the single install path.
Status: working.

### W-4 — The stop-and-name rule for a missing skill worked
Stage: plan. Category: security.
What happened: The stop-and-name rule for a missing skill worked, and the added threat model ranked two common web-app risks high; both controls were built and tested.
Effect: what it saved: not measured.
Idea: Install that skill by default.
Status: working.

### W-5 — Test-first
Stage: validate. Category: review and testing.
What happened: Test-first, review and the local release smoke check caught four real defects (two request-handling bugs, one nit, one packaging fault) before use; a rollback rehearsal kept data intact.
Effect: what it saved: not measured.
Idea: Keep the minimum local release evidence list.
Status: working.

### W-6 — The project status file stated stage
Stage: plan. Category: records.
What happened: The project status file stated stage, risks and next action clearly enough to resume.
Effect: what it saved: not measured.
Idea: Keep it, with a simpler template.
Status: working.

### W-7 — About 4
Stage: validate. Category: review and testing.
What happened: About 4,500 maintainer tests and assertions passed on another OS; all failures seen were environmental.
Effect: what it saved: not measured.
Idea: Record the other-OS lane.
Status: working.
