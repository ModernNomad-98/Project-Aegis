# Aegis feedback log

**What this is.** A running record of what slowed the owner down, confused them, or cost a decision, plus what worked well. Part A is raised by the owner; Part B is noticed by the build session and is not yet confirmed by the owner. It is **not an authority record**: decisions, approvals and merges remain in their own records. Entries are added, never rewritten; a correction or Status change goes beneath the entry with the date it was made, and the original text stays.

**Owner experience level:** not recorded in this project's records. No guess is made here.

**Start:** 2026-11-20. Dates are the owner's local date (America/Los_Angeles) unless a record says otherwise. Times are omitted where the record does not retain them.

## Part A — raised by the owner

### U-1 — The agent stopped while work remained (2026-11-20)
In the owner's words: "what part of continuously and autonomously working do you not understand?"
What happened: the autonomous backlog goal was marked complete and a closing report posted while the scaffold generator was an open, actionable item (issue #1182, created by the session). Record: goal goal-e5f49066-444d-4c4b-ad52-c24deabc0dd9 (completed), issue #1182, later delivered by PR #1183 (merge 2ced1e5f).
Effect: the owner had to repeat the instruction and spend an extra cycle. Not measured.
Idea for Aegis: a goal must not be marked complete while any actionable issue created or owned by the session is still open.
Status: fixed for this project (goal re-armed; #1182 delivered). Still open for Aegis as a default rule.

### U-2 — The feedback log was not being kept (2026-11-20)
In the owner's words: "are you still tracking and updating the aegis feedback log?"
What happened: no tracker file existed in the repository or the checkpoint; review dispositions lived only in PR bodies and receipts. Record: repository search for a feedback-log file returned none; checkpoint support files contain no such log.
Effect: the owner had to ask; the process history was harder to inspect.
Idea for Aegis: create the tracker files at project start and update them in batches.
Status: fixed for this project (these four files). Open for Aegis as a default.

### U-3 — Merge direction had to be repeated (2026-11-20)
In the owner's words: "continue to push and merge as directed"
What happened: PR #1185 stayed open after the merger refused because the advisory aegis-verdict-gate was red with REQUIRED_INPUT_UNAVAILABLE; the owner then directed the merge. Record: PR #1185 comment 7056113957 and receipt 7056134282.
Effect: one extra cycle and an owner exception for a docs-only change. Not measured.
Idea for Aegis: give the advisory gate a documented neutral state or a machine-readable input, or state when it is intentionally not wired.
Status: fixed for this project (merged as 851a4dd8 under the owner exception). Open for Aegis.

### U-4 — Repeated stopping (2026-11-20)
In the owner's words: "why are you keep stopping? you're supposed to continously and autonomously work until you clear the queue and backlogs"
What happened: turns ended with status reports while actionable work remained. Record: this chat (not independently citable); the goal rounds were introduced after this message.
Effect: repeated owner prompts. Not measured.
Idea for Aegis: an autonomy goal with an explicit do-not-stop rule and automatic continuation.
Status: fixed for this project (goal rounds). Open for Aegis.

### U-5 — The same stopping pattern a second time (2026-11-20)
In the owner's words: "ok you are supposed to work autnomously" (spelling preserved)
What happened: this repeats the U-4 pattern: a report was posted instead of continuing. Record: this chat (not independently citable).
Effect: an extra owner message.
Idea for Aegis: treat a report-without-work as a process failure when the queue is not empty.
Status: fixed for this project by the continuing goal. Open for Aegis.

### U-6 — The agent ignored its own skill-first governance (2026-11-22)
In the owner's words: "that's bad, you ignored your own governance"
What happened: while building the adopt/doctor tool, the coordinator started from a brief instead of loading the matching Aegis skills first; `agent-tool-safety-guard` was only read after the owner challenged the process, and the feedback log was not updated until prompted. Record: this chat; the safety review then found repeated wrapper/path/atomicity defects.
Effect: avoidable D3 review cycles; the governance record lagged the implementation. Not measured.
Idea for Aegis: a machine-checkable coordinator brief that records the matching skill and source hash before a builder is dispatched, and blocks the dispatch when the field is absent.
Status: corrected for this session (skill read, log updated); open for Aegis.

### U-7 — False claims about its own work, published after auditing (2026-11-30)
In the owner's words: "so you lied even after you audited and reviewed your own work?" and "track is problem in Aegis feedback"
What happened: over three changes (#1234, #1239, #1240) the agent stated as fact things one command would have refuted:
- "no consumers found" for the reuse validator, while PF-08 invokes it (record: PR #1241, which documents the case; tools/aegis_preflight/checks.py:910-926 builds and runs the command);
- a RU-13 fix that was unreachable dead code (record: PR #1239 discussion, comments 08:51:15Z and 15:28:52Z);
- "three validator branches" when there were two (record: PR #1240 body);
- a skill attribution the skill does not contain (record: commit fa99af33, whose message withdraws it);
- a merge receipt that omitted a failed validate-skills run at the merged head (record: PR #1234 correction comment 10:03:22Z);
- a pull-request body that named one tool as the blast radius while the diff held two (record: PR #1239 body, "Scope (corrected after the final review)", and the 15:43:57Z comment).
Session record, not repo-verifiable: the "7 pass" count carried across heads, the "30/30" test count, and treating the 2026-11-29 suspension of mandatory skill invocation as cover.
Effect: the author's own count is 12 candidate heads across the three changes (5 + 4 + 3); the author attributes nine audit rounds to false statements rather than artifact defects; #1234 took 3h27m from last head to merge (03:59:35Z to 07:26:51Z). A 2h44m28s no-artifact interval was reported in session but is not recorded in a repository artifact and is no longer asserted. Token cost: not measurable.
Idea for Aegis: a claims block in every pull-request body and verdict — each row a claim, the command that settles it, the expected output — re-run by the reviewer before reading the diff. It catches counts, CI state, hashes and "none exist"; the reviewer catches the rest. Load ai-misinformation-guard whenever the output makes factual claims. A checker tool was proposed and withdrawn on the plan audit's direction in favour of a documented procedure (PR #1241).
Status: open for Aegis.
Status update (2026-11-30): one live stale claim was found and corrected in PR #1239's body; PR #1240 remains parked.
Record: this chat, except where a PR, comment or commit is cited above.

## Part B — noticed by the build session (not owner-confirmed)

### B-001 — Scaffold generator was deferred after being scoped (2026-11-20)
In the owner's words: no direct quote; the plan was recorded in issue #1182 and delivered later.
What happened: the session opened #1182 to defer item 4 instead of building it, then delivered it in the next round (PR #1183, merge 2ced1e5f).
Effect: one extra planning and review cycle.
Idea for Aegis: when an item is small enough to plan, plan it into the current cycle rather than opening a deferral issue.
Status: fixed for this project (delivered). Open for Aegis.

### B-002 — Plan-audit wording loops (2026-11-20)
In the owner's words: no direct quote.
What happened: PR #1176 needed five plan-audit rounds and PR #1180 five, mostly for wording and determinacy, not new scope. Record: PR #1176 and PR #1180 bodies (as reported by the build session).
Effect: audit time; not measured.
Idea for Aegis: a determinacy checklist before capture (every condition stated, every step run/skip named).
Status: open for Aegis.
Status update (2026-11-20): fixed for this project — checklist added in PR #1187 (merge f37fd8f4, as reported by the build session); still open as an Aegis default.

### B-003 — Advisory gate blocks merges but has no machine-readable input (2026-11-20)
In the owner's words: no direct quote; the owner supplied the exception in U-3.
What happened: PR #1185's advisory gate returned REQUIRED_INPUT_UNAVAILABLE because its B/D/E stage declarations have no pinned machine-readable form (scripts/ci/aegis_verdict_gate_fetch.py line 116, as reported by the build session). Record: PR #1185 comments.
Effect: an owner exception for a docs-only merge.
Idea for Aegis: publish the stage-declaration format, or record the gate as intentionally not wired and neutral.
Status: fixed for Aegis by PR #1199 (merge 47cc2f9e, 2026-11-21): the gate is skipped by default, publishes no status/evidence and is never required. Option C remains deferred pending T6/T24/T23/T4.

### B-004 — Final reviewers could not verify checks or hashes (2026-11-20)
In the owner's words: no direct quote.
What happened: several Stage F reviewers reported that the sandbox blocked shell, git, grep and glob, so they read the packet files only; the coordinator recomputed hashes and check states. Record: Stage F comments on PRs #1177, #1179, #1181 and #1183 (as reported by the build session).
Effect: extra coordinator verification; not measured.
Idea for Aegis: put a machine-readable checks/hash export in the review packet.
Status: open for Aegis.
Status update (2026-11-20): fixed for this project — packet tool in PR #1188 (merge d525a2b9, as reported by the build session); the reviewers' shell limit remains an environment constraint.

### B-005 — New tool self-tests are not CI-wired (2026-11-20)
In the owner's words: no direct quote.
What happened: the ancestry, evidence-pack and scaffold suites (13+16+19 = 48 tests, as reported by the build session) run only by hand; wiring them needs a protected .github change and an owner grant. Record: docs/offline-ci.md and the three test files.
Effect: the tests can be skipped without a red check.
Idea for Aegis: a small workflow step for these suites.
Status: fixed by PR #1198 (merge b659e670): local-tool-tests runs the 48 ancestry/evidence-pack/scaffold tests. The newer run-record/adopt suites remain unwired (B-011).
Status update (2026-11-24): the residue in the line above is closed by B-011. local-tool-tests now also runs run-record (72), adopt (61), guard (93) and the Claude adapter (104) — 330 tests — for 378 in the job. The job stays path-filtered to scripts/ or tools/, so a .github-only PR cannot run it at its final head; the binding proof is the post-merge push run on main, and the merge SHA is recorded in the follow-up docs-only register PR.

### B-006 — Docs claimed no repository script executes while one is imported (2026-11-20)
In the owner's words: no direct quote.
What happened: the evidence-pack docs said the tool runs no repository script, but it imports scripts/check-manifest-ancestry.py in-process. D3 caught it on PR #1181; the wording was corrected.
Effect: one review round; the false claim would have misled reviewers.
Idea for Aegis: describe in-process imports explicitly in tool docs.
Status: fixed for this project.

### B-007 — The Stage F verdict was not posted before the merger was dispatched (2026-11-20)
In the owner's words: no direct quote.
What happened: on the tracker PR #1186 the Stage F review returned ACCEPT but the verdict comment was not posted; the merger correctly refused because no posted head-bound verdict existed, and a second merger was needed. Record: PR #1186 comments (as reported by the build session).
Effect: one extra merger cycle. Not measured.
Idea for Aegis: the merger brief must require the posted Stage F comment id, and the coordinator must post the verdict before dispatching it.
Status: fixed for this project (verdict posted, then merged 46bd3b40). Open for Aegis.

### B-008 — Sessions started without knowing Aegis existed (2026-11-21)
In the owner's words: "I just had two instance that didn't even know aegis existed anywhere."
What happened: two build sessions began in repositories that use Aegis but did not load it; the exact hosts/directories were not supplied. Aegis has no adoption marker or startup doctor; discovery relies on the host reading AGENTS.md/CLAUDE.md or .claude/skills.
Effect: sessions miss the skills entirely; not measured.
Idea for Aegis: one-command adopt writes .aegis/project.json, START-HERE, wrappers and startup blocks; doctor verifies them. Hosts that ignore startup files remain instruction-only, not enforced.
Status: fixed by PR #1205 (merge 21d16ce6): adopt/doctor/unadopt merged; doctor verifies the startup contract. Instruction-only: hosts that ignore startup files still miss Aegis.

### B-009 — Run Record needed a human command at every stage (2026-11-22)
In the owner's words: "that's manual as fuck, who's going to remember that at every stage?"
What happened: v1 required init/event/artifact/finish/export by hand at each stage. Fixed by sync/watch/hook (PR #1202, merge 3d4f779d) and the project-orchestrator call after confirmed project-state writes (PR #1203, merge 5aec94e3), with an explicit UNRUN fallback.
Effect: no per-stage human command when the tool is discoverable; a stock consumer still needs adopt.
Status: fixed for the source workflow; consumer adoption remains open (B-008).

### B-010 — Docs advertised a Python command that could not run (2026-11-22)
What happened: docs and the Stage B brief said `python -P -m tools.aegis_run` without PYTHONPATH; -P suppresses the current directory, so it raised ModuleNotFoundError. The correct forms are `python -m` from the Aegis root or `PYTHONPATH=<checkout> python -P -m` from elsewhere.
Effect: a reviewer following the docs would report the tool missing.
Idea for Aegis: test every documented invocation in the docs check.
Status: corrected in docs and skill text; regression test not yet wired.

### B-011 — New run-record/adopt self-tests are not CI-wired (2026-11-22)
What happened: the 72 run-record tests and 50 adopt tests run only by hand; CI's local-tool-tests covers the older 48. Wiring them needs a protected .github change and an owner grant.
Effect: regressions in the new tools can merge without a red check.
Idea for Aegis: add one local-tool-tests step for tools/aegis_run and tools/aegis_adopt.
Status: open for Aegis (needs a grant). The run-record, adopt and guard/adapter suites are also unwired (B-011).
Status update (2026-11-24): wired by B-011, with no B-011b. local-tool-tests now runs run-record (72), adopt (61), guard (93) and the Claude adapter (104) — 330 tests — plus the older 48, for 378. Measured adopt is 61, not the 50 recorded above; the adapter is included because PR #1215 merged at 626d304. The pre-merge authority is a PR issue comment quoting the owner's 2026-11-24 autonomy instruction at the exact head; the register entry is post-merge, status CONSUMED, in a follow-up docs-only PR. The PR changes only .github and docs, so the path-filtered job cannot run at its final head: H2/H3 pre-merge evidence is omitted and the post-merge push run is the binding proof. gate-guard fails because .github/workflows is protected; it is recorded as failed with an exact-head owner-authorized disposition, never green or waived. No test edit is in the merged diff.

### B-012 — Skill-first sequencing failed while building an Aegis tool (2026-11-22)
What happened: the adopt/doctor build was dispatched before its matching safety skill was read; the PR evidence table was not assembled at plan time; the feedback log was updated only after an owner prompt. D3 then surfaced symlink escape, wrapper execution, partial-write, mode-loss and read-only-target defects one at a time.
Effect: at least six extra D3 rounds that a tool-safety matrix would have front-loaded. Not measured.
Idea for Aegis: require a "skills applied" table before build dispatch and fail the brief if the matching skill row is missing; keep the feedback log as a running log, not a closing artifact.
Status: open for Aegis; the adopt PR is paused until the skill evidence is attached.

Status update (2026-11-24): the adopt/doctor work this entry refers to merged as
PR #1205 (merge `21d16ce6`); the sentence "the adopt PR is paused until the
skill evidence is attached" is overtaken and is not a current state. The
sequencing defect is not shown fixed: the five-column "Aegis skills applied"
section is required in every PR body and checked at final review (`AGENTS.md`,
"Aegis skills applied and review evidence"), but its content has no machine
check (`AGENTS.md`, "Enforcement and limits"), and no brief gate fails a
dispatch when the matching skill row is absent. This status update is made in
the docs-sync change, which is one instance, not a verified fix. Status: open
for Aegis.

(Correction 2026-12-08: the rule text this entry cites moved from `AGENTS.md` to
`docs/role-a-source-library-rules.md`; the entry above is preserved as written, per the
tracker’s never-rewrite rule.)

### B-013 — Enforcement stopped at L2 partial (2026-11-22)
What happened: the Claude Code 2.1.311 adapter was proven in a disposable repo: Bash, .env reads and policy writes were blocked; Read was allowed; SessionStart exit 2 did **not** block startup. Codex CLI's account rejects every tested model; Gemini is not installed; the VS Code extensions and Cursor are unqualified. There is no OS sandbox.
Effect: one L2 tool gate, not containment. A host that ignores hooks bypasses it; allowlisted commands can still run arbitrary code.
Idea for Aegis: require L3 external containment before any surface is called enforced; qualify each host/mode separately.
Status: open; L1 and L3 UNRUN.

Status update (2026-11-24): the L2 tool gate is the only proven Aegis L2
tool-policy result, and it is proven only for Claude CLI 2.1.311; L1 remains
UNRUN. Four statements in the entry are superseded or scoped. "Gemini is not
installed" is superseded by an external record of Gemini CLI 0.70.0 in the test
VM; this repository has no installation evidence of its own, and that record
does not prove an Aegis tool-gate result, so Gemini is L2 UNKNOWN rather than
partially qualified. The clause "the VS Code extensions and Cursor are
unqualified" is superseded in part: Cursor has the 3.24.18 Remote-SSH run
recorded in the host matrix, but the result is UI-observed only: Shell was shown
blocked (the pre-#1215 adapter first failed closed on an empty `cwd`; the retry
was denied by default-deny), a README read was shown allowed and a secret read
shown denied, while raw hook exit codes and JSON were not logged, so the hook
layer is not proven; Codex VS Code is the instruction-only row in that matrix,
and Claude VS Code was not exercised and remains unqualified. The empty-string
`cwd` Shell path was retested on 2026-11-24 at PR #1215 (3.24.18 session A and
a 3.31.15 E1 run; sessions B/C covered the README and secret reads), merged in
`626d304`; the empty-string Read default
remains unit-tested only. "There is no OS sandbox" is qualified, not deleted:
there is no per-host OS sandbox for native launches on the Windows host, and
the only containment results are the two container launch paths recorded in the
matrix. Codex VS Code 26.51120.41243 on VS Code 1.147.0 rendered and answered
one bounded READY prompt, but it has no Aegis hook and is instruction-only —
meaning no hook, not a tested enforcement mode — and uncontained; the owner
accepted that on 2026-11-23, and Codex CLI in the container remains the contained
Codex path. "Codex CLI's account rejects every tested model" is scoped to the
earlier native Codex CLI attempt recorded in this entry (version not recorded)
and was not re-tested here; it is not a current statement about Codex VS Code,
where the account lookup succeeded
(`authenticatedAccountPresent=true`) before the READY prompt, nor about Codex CLI
0.171.0 in the container, whose model call through the proxy succeeded. The
Gemini record does not prove an Aegis decision: it lists
`secrets/credential.txt` as blocked without saying which layer blocked it,
attributes the `.env` refusal to Gemini's own path guard, and says both that
`run_shell_command` was denied and that a shell ran under YOLO, so the shell
outcome is UNKNOWN and the host is L2 UNKNOWN — no Aegis tool-gate result
proven. L3 remains unproven for Cursor, Codex VS Code and Gemini; the only L3
results are the two container launch paths. Status: open; L2 is proven only for
Claude CLI 2.1.311, L2 is unproven for Gemini and UI-observed only for Cursor,
L1 UNRUN, and L3 is not proven for the new rows.

### B-014 — Plaintext GitHub token embedded in a git remote URL (2026-11-24)

What happened: the Cursor-fix repository C:\src\Project Aegis\aegis-batch40\git-cursorfix and its aegis-hosted2a worktree carried a GitHub token in plaintext in remote.origin.url, in the form `https://x-access-token:REDACTED@github.com/ModernNomad-98/Project-Aegis.git`. The token was noticed during the HOSTED-2 work and recorded in BACKLOG-DELTA-2026-11-23.md as a rotation item, but it was not removed then. The repository was initialized from main.tgz (which contains no .git) on 2026-11-23 06:54; the exact setup command is not recoverable from retained shell history. The .git/config timestamp of 2026-11-24 00:07:41 is the git push -u rewrite that added branch tracking, not the token insertion. The URL shape matches the earlier x-access-token:$(gh auth token) push fallback.

Effect: any process or user able to read the worktree could read a live GitHub token. The token was in .git/config; it was not found in tracked repository content by this review, and the full exposure surface (session logs, backups, copies, other credential stores) was not enumerated. The owner reported revoking the embedded token on 2026-11-24 and re-authenticating; the pre-re-authentication check reported the old keyring token invalid, and the current check reports a valid keyring token with push access (scopes gist, read:org, repo, workflow; gh api shows admin/push). A plain git ls-remote succeeds only because the repository is public, so it is not evidence that the credential works.

Remediation (2026-11-24): the token was removed from origin for git-cursorfix; the aegis-hosted2a worktree now uses https://github.com/ModernNomad-98/Project-Aegis.git. The token was not printed. The earlier 205-remote/0-remaining sentence was incomplete and is corrected here. On 2026-11-24 a full-tree scan of C:\src\Project Aegis (1,461 repository configs / 1,135 remote URLs) found 20 token-bearing URLs and cleaned them; an independent rescan of the same tree found 0. The scan covers files named config and the x-access-token:/gh*_ patterns; other credential forms or filenames were not enumerated. Whether the 20 URLs embedded one or several credentials is not established. Authentication through the gh credential helper was tried with a fetch; the fetch alone is not proof the credential worked, because the repository is public.

Idea for Aegis: never write credentials into remote URLs or tracked config; use the credential helper or a one-shot Authorization header; add a preflight scan for token patterns in .git/config and docs; and treat any discovered token as a security incident requiring rotation and a recorded remediation, not just a backlog note.

Status: CONTAINED — token revoked per owner; all found remotes cleaned; independent rescan 0; the exposure-surface review remains open. Severity: security violation.

## Worked well

### W-001 — Independent audits caught real defects before merge (2026-11-20)
What happened: D1/D3/Stage F caught the #1179 closure-order failure, the #1181 false docs claim, and the #1183 error-contract bugs. Record: D3/Stage F comments on PR #1181 and #1183 (as reported by the build session).
Effect: defects were fixed before merge.
Idea for Aegis: keep the separate-agent audit chain.
Status: working.

### W-002 — Head-bound verdicts and fresh merger receipts made merges auditable (2026-11-20)
What happened: each merged PR carries a Stage F verdict naming the exact head and a fresh merger receipt naming the check states and the authority. Record: receipts on the merged PRs in this batch, e.g. PR #1185 receipt 7056134282.
Effect: each of these merges carries a receipt that can be re-checked; example called out above.
Idea for Aegis: keep this as the default.
Status: working.

## Part B — continued: end-to-end consumer test (2026-12-10)

Added 2026-12-10 by a test session acting as a non-technical business owner's host agent (install of the consumer starter at pin `7563dc15`, a full J1 journey for a small fictional app, and the library's own test suites at `5974a952`). The owner's instruction for these writes, verbatim: "Track all issues, bugs, misguided instructions, defecting from harness or plans into the Aegis Feedback Logs."

Numbering note: this section starts at B-026 because B-019 and B-025 are already cited by README.md and docs/consumer-starter-package.md but do not exist in this log (see B-044). Worked-well entries continue the W-00N series. Each entry below was mirrored to the anonymized copy in the same step; the 'Anonymized as' line follows each entry.

### B-026 — The beginner front door is a 2,888-line README with 256-line scripts before any plain-language guidance (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: README.md is 37,093 words; the Start here section is 27.4 KB, 55% code. The 'If you are starting a new one' PowerShell block is 256 lines and appears twice, byte-identical (README.md:145-402 and :898-1155); the 54-line existing-folder block also appears twice (:51-106 and :807-862). The plain-language 'From idea to shipped: the no-experience path' starts at README.md:670. Start here also carries owner-private operating detail (README.md:534, the owner's Google Drive reporting channel). The starter page adds 32,656 words (docs/consumer-starter-package.md). Measured with wc and an extraction script in this run.
Effect: A non-technical reader meets ~470 lines of defensive PowerShell before learning what Aegis will do for them; about 70,000 words sit between them and a first product question. Not measured in user time.
Idea for Aegis: Put a one-screen 'Start here' first (what you get, what you need, one command, what success looks like). Move the guarded scripts into a downloadable, signed installer script and keep one copy. Move owner-private pilot detail out of the consumer front door.
Status: open for Aegis; not fixed in this test. Severity: high.

Anonymized as A-10 (2026-12-10).

### B-027 — The Route B card runs the P2 gate before the owner record exists, so the first run fails with exit 41 (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: docs/consumer-route-b-card.md:35-36 says to run install-mode.ps1 and 'Then set the owner record and the commit identity'. The gate checks the owner record first. Running it in the card's order on a fresh repository returned exit 41 ('No owner record exists in this repository's local Git configuration'). The guided walkthrough's S2 row sets the keys before P2, so the card and the walkthrough disagree.
Effect: One guaranteed failure on the Route B audience's first install; the message is clear, so the cost is one extra cycle and lost confidence.
Idea for Aegis: Reorder card step 2: set aegis.ownerName/ownerEmail and user.name/user.email first, then run the gate. Add a docs check that card steps match the walkthrough order.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-11 (2026-12-10).

### B-028 — The Route B card reuses an existing folder, contradicting the README's never-reuse rule (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: docs/consumer-route-b-card.md:17 creates the product folder with 'New-Item -ItemType Directory -Path $product -Force' and runs git init only if .git is missing. README.md:141 says the README block 'never reuses or initialises an existing path' and stops if my-product exists (confirmed in this run: re-running the README block printed 'STOP: ... already exists. Nothing was created or changed'). The card says it restates section 7 and adds no new command.
Effect: Two beginner routes behave differently on the same input; the card can silently adopt a folder the README would refuse. Not measured.
Idea for Aegis: Make the card call the same guarded block (or a shared script) as the README; add a docs test that diffs the commands each route runs.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-12 (2026-12-10).

### B-029 — The published P0 snippet only finds a Windows sh.exe, so a Linux user stops at P0 although the harness works there (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: The P0 block (docs/consumer-starter-package.md:616-628) tests only 'C:\Program Files\Git\...\sh.exe' and ends 'STOP: no Git sh.exe found; exit 1'. On Ubuntu 24.04 with PowerShell 7.6.6 it stopped. The section 7.1 harness itself discovers /bin/sh and, given -Sh /bin/sh, installed unchanged with exit 0 and the published P9 aggregate (this run). The card also opens the record with 'notepad $record' (docs/consumer-route-b-card.md:74). The docs still describe the scripted install as Windows-only and macOS readers are told to stop at the top of the README (README.md:26).
Effect: Linux and macOS business users are turned away or stopped at P0 by the snippet, not by the harness. Not measured.
Idea for Aegis: Make P0 call the same sh discovery as the harness; replace notepad with Get-Content; record this run's Linux pass as evidence and run the harness once on macOS.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-13 (2026-12-10).

### B-030 — Pasting the P0 or P1 snippet into the PowerShell 7 window closes the window on a STOP (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: The card says 'Run every step in the same PowerShell 7 window' (docs/consumer-route-b-card.md:6). The P0 snippet ends in 'exit 1' (docs/consumer-starter-package.md:626) and P1 in 'exit 40' (:649). In an interactive PowerShell 7.6.6 session in this run, pasting the P1 STOP branch ended the session with code 40 and the next pasted line never ran. The page warns about this only for Windows PowerShell 5.1 and only for the harness.
Effect: On a STOP the beginner loses the window and the message that explains the stop, the exact case the snippets exist for. Not measured.
Idea for Aegis: Use 'return' (or Write-Host + return) in pasteable snippets; keep 'exit' only in saved .ps1 files.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-14 (2026-12-10).

### B-031 — -OwnerAuthorization accepts any text, such as 'x', and is never recorded, so it proves nothing (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: install-mode.ps1 only checks that -OwnerAuthorization is non-empty after Trim (docs/consumer-starter-package.md:725-730) and, by design, never writes it. In this run '-Mode human-only -OwnerAuthorization x' was accepted with exit 0. An agent can type the owner's 'words' itself.
Effect: The install looks owner-authorized but there is no evidence to check later; a false sense of control. Not measured.
Idea for Aegis: Either drop the parameter and say plainly that the human typing the command is the authorization, or record a hash of the words with a timestamp in the install record so the claim can be checked.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-15 (2026-12-10).

### B-032 — The exit-41 message tells a human-only owner their own commits will be refused (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: The P2 message (docs/consumer-starter-package.md:749) says 'the gate refuses a commit whose identity matches the owner on either name or email'. For -Mode human-only the owner commits under their own identity and the gate accepts owner_match=yes (observed in this run). The card tells the owner to set user.name to their own name.
Effect: A beginner reading the message is told to do something the next line forbids. Not measured.
Idea for Aegis: Make the message mode-aware: in human-only, say 'you will commit as yourself; this is allowed'.
Status: open for Aegis; not fixed in this test. Severity: low.

Anonymized as A-16 (2026-12-10).

### B-033 — Skills added on demand are invisible to the install receipt and to -Verify (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: After copying threat-modeler with the README allow-list block (it worked unchanged on Linux: 'assembled by allow-list; 2 file(s); no eval material'), the harness -Verify still printed 'installed=57 extra=0' and exit 0 (this run). The install record lists only the 57 starter rows.
Effect: The project's evidence says 57 verified files while 59 skill files are in use; an on-demand skill has no pin or provenance. Not measured.
Idea for Aegis: Have the copy block append a row to the install record (source pin + SHA-256), and have -Verify report unlisted skill directories as 'extra'.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-17 (2026-12-10).

### B-034 — The README promises idea-to-shipped with security and deployment; the starter delivers a local-only journey with no security skill (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: README.md:670-760 promises nine stages including 'Design the security' and 'Prepare to deploy'. The starter installs 21 skills (docs/consumer-starter-package.md section 2); project-orchestrator names 54 skills that the starter does not install (counted in this run), including every Stage 4 security skill and every Stage 8 hosted-deploy skill. J1 excludes hosted deployment (docs/consumer-starter-package.md:92-107). In this run Stage 4 stopped until threat-modeler was copied in by hand; 'deployment' meant a local folder on the same laptop.
Effect: A business user following the one-prompt promise reaches Stage 4 and Stage 8 and must learn the copy-on-demand route mid-journey. Not measured.
Idea for Aegis: Either install threat-modeler (and the local-release owners) in the starter, or state on the front door that the starter ends at a local release and needs add-ons for security design and hosting.
Status: open for Aegis; not fixed in this test. Severity: high.

Anonymized as A-18 (2026-12-10).

### B-035 — The independent plan audit and code review cannot be met on a single-agent host, and the stage cannot close (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: project-orchestrator Stage 5 requires plan-audit-reviewer to run as 'a separate agent/instance on a different model' and forbids '"say it is not independent and continue"' (.claude/skills/project-orchestrator/SKILL.md:252-255); the stage stays open for a human. J1 step 7 needs an independent code-reviewer verdict. In this run only one agent was available, so both were self-reviews; the run deviated from the harness to reach later stages (recorded DV-002 and DV-003 in the test product's docs/project-state.md).
Effect: On a single-model host a business user cannot finish J1 by the rules, and nothing tells them how to get a second reviewer. Not measured.
Idea for Aegis: Name the minimum acceptable independent reviewer for J1 (a second session, a second model, or a named human with a checklist), give the beginner a copy-paste prompt for it, and record which one was used.
Status: open for Aegis; not fixed in this test. Severity: high.

Anonymized as A-19 (2026-12-10).

### B-036 — The release reviewer has no local-only branch, so J1's own release step can only return NO-GO (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: release-readiness-reviewer says 'Unknown on a blocking dimension is No-Go' (.claude/skills/release-readiness-reviewer/SKILL.md:108) and requires CI evidence on the exact shipping commit. change-classification-gate's release-deploy floor is 'CI green + evidence + rollback plan' (.claude/skills/change-classification-gate/SKILL.md:88). J1 is local-only with no CI, and under human-only the agent makes no commit. In this run every functional check passed (18 tests, release smoke, restart persistence, rollback rehearsal) and the literal verdict was still NO-GO. The orchestrator and README offer GO / CONDITIONAL GO / NO-GO (README.md:741); the reviewer outputs GO / NO-GO only.
Effect: The journey's final gate cannot pass by design; the owner must accept a 'risk' that is really a missing rule. Not measured.
Idea for Aegis: Add a local-only release profile to release-readiness-reviewer and the classification matrix (artifact hash + test run + smoke + rollback rehearsal = pass), and align the verdict vocabulary.
Status: open for Aegis; not fixed in this test. Severity: high.

Anonymized as A-20 (2026-12-10).

### B-037 — Human-only mode leaves the beginner with zero commits and no instruction on how to commit (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: In human-only mode the agent makes no commit and changes no Git identity (agent-startup-context-gate SKILL.md:117-118). No consumer page tells the owner how to commit: 'git add' and 'git commit' do not appear in README.md, docs/consumer-starter-package.md or docs/consumer-route-b-card.md as owner instructions (searched in this run). At the end of this run the product repository still had zero commits, so the release could not be tied to a commit. No .gitignore is suggested, so a beginner's 'git add .' would also commit dist/, __pycache__/ and the data file. README.md:502-532 meanwhile teaches a branch/push/pull-request approval flow that J1 never uses.
Effect: All work exists only as untracked files; one mistaken clean deletes it. Not measured.
Idea for Aegis: Add a short 'Save your work' step after each stage for human-only owners (exact commands plus a starter .gitignore), or offer agent-commit as the default for non-technical owners with the identity set up by the installer.
Status: open for Aegis; not fixed in this test. Severity: high.

Anonymized as A-21 (2026-12-10).

### B-038 — About 270 KB of instructions load before the first product question, including library-only owner rules (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: Before Stage 1 the host agent must read AGENTS.md (58,377 B in the installed copy), CLAUDE.md, project-orchestrator SKILL.md (48,685 B), the project-state template (30,457 B), the startup gate, the feedback tracker and its references, the requirements skill and the routing policy: about 271 KB, roughly 68k tokens by a 4-bytes-per-token estimate (measured with wc in this run). The installed AGENTS.md still carries source-library-only owner rules (for example the 'Aegis Maturity Package naming' rule at installed AGENTS.md:624); main moved them out in commit 2381da29 after the consumer pin 7563dc15 was cut.
Effect: Higher token cost and slower first answer on every new session; small-context hosts may truncate the rules. Not measured beyond file sizes.
Idea for Aegis: Ship a consumer AGENTS.md without Role A rules, and load stage skills on demand; re-pin the starter after 2381da29.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-22 (2026-12-10).

### B-039 — About 19 owner turns and a 7-file plan package for a 4-file app (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: In this run the simulated owner answered 6 interview questions and gave 13 approvals or 'continue' turns (Stage 2 alone needs 5: spec acceptance by path + SHA-256 and three one-per-turn owner classifications). Stage 5 produced PLAN.md, A-ROWS.json, IMPACT.md, INDEX.md, plan-binding.json, final-verification.txt and captures/ under _A/evidence/slice-1/ for four source files. Counts in the test product's run journal.
Effect: Ceremony grows faster than the product; a beginner is asked to approve hashes and ledger states they cannot evaluate. Not measured in time.
Idea for Aegis: A 'small product' profile: batch Stage 2 classifications into one turn, one plan file for changes under N files, and hide hash anchoring behind a plain 'Accept this spec?'.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-23 (2026-12-10).

### B-040 — Installed instructions point to tools and pages the starter does not install (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: The project-state template names tools/resource_audit/cleanup_guard.py as 'the only permitted path' for destructive cleanup (.claude/skills/project-orchestrator/references/project-state-template.md:303); the starter installs only tools/skills-manifest.json. The feedback tracker defines its write authority by docs/skill-generation-standard.md (aegis-feedback-tracker SKILL.md:8), not installed. Every state write must probe .aegis/bin/aegis-run, aegis-run and tools.aegis_run; none exist in a starter install, so each write ends 'RUN-RECORD SYNC: UNRUN (tool unavailable)' (observed in this run). The install record discloses some, not these.
Effect: The agent is told to use tools it cannot reach; the owner sees repeated UNRUN lines. Not measured.
Idea for Aegis: Run a link-and-path check over the 57 installed files at the pin, and either install the targets or mark them 'source library only' in the consumer copy.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-24 (2026-12-10).

### B-041 — The project-state template leaves a placeholder row and a 14-column cleanup-permit ledger in a beginner's file (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: Template rule 9 keeps the SS-001 '<YYYY-MM-DD>' scaffolding row above the first real snapshot (project-state-template.md:82-90), so the owner's file permanently shows a junk row. The Local resources section requires cleanup permits with a GitHub login and an immutable comment record (project-state-template.md:278-370) for a local single-user product that may have no GitHub at all.
Effect: The owner's main status file is harder to read on day one. Not measured.
Idea for Aegis: Drop scaffolding rows at creation; make the Local resources ledger optional until a container or scratch resource is actually created.
Status: open for Aegis; not fixed in this test. Severity: low.

Anonymized as A-25 (2026-12-10).

### B-042 — The plan binding pins final-verification.txt, which must change after implementation (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: plan-of-record-author binds final-verification.txt in plan-binding.json at plan time; the same file is where implementation results are recorded, so the audited hash goes stale as soon as the build runs (observed in this run). The binding rules require re-freezing all pins after any edit (plan-of-record-package.md, 'Binding rules').
Effect: Either a re-audit after every build or a stale binding. Not measured.
Idea for Aegis: Split plan-time verification from implementation-time results, or exclude final-verification.txt from the audited binding.
Status: open for Aegis; not fixed in this test. Severity: low.

Anonymized as A-26 (2026-12-10).

### B-043 — A business user's product gets no enforced gates: every 'you approve' step is instruction-only (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: The README host table (README.md:487-500) states that only Claude Code CLI 2.1.311 has a proven tool gate, and 'No claim that a hook is installed in your product folder'. The starter installs no hook or guard; in this run nothing stopped the agent from writing files, starting servers or (had it chosen to) committing. The measured starter run used DeepSeek Harness, which the same table lists as 'loading unverified' (docs/consumer-starter-package.md:444). This is the B-013 pattern seen from the consumer side.
Effect: The README's 'you approve anything irreversible' depends on the agent's goodwill. Not measured.
Idea for Aegis: State this in one plain sentence on the front door, and offer the Claude Code adapter as an optional install step with a two-line verification.
Status: open for Aegis; not fixed in this test. Severity: high.

Anonymized as A-27 (2026-12-10).

### B-044 — Feedback IDs B-019 and B-025 are cited but do not exist in the log (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: README.md:500 cites 'B-025' and docs/consumer-starter-package.md:44 and :173 cite 'B-019'; docs/aegis-feedback-log.md ends at B-014 (searched in this run). No B-015 to B-025 entry exists anywhere in the repository.
Effect: Readers cannot trace the decisions those IDs justify, and a new entry could reuse a cited ID. This test session started its entries at B-026 to avoid a collision.
Idea for Aegis: Add the missing entries (or a register of IDs used elsewhere), and have the docs link check resolve every B-0NN citation against the log.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-28 (2026-12-10).

### B-045 — The anonymized copy is out of step with the full log (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: docs/aegis-feedback-anonymized.md mirrors U-1..U-7, nine Part B entries (A-1..A-9) and W-1..W-2. B-008, B-009, B-010, B-011 and B-014 have no anonymized entry, and the full log carries no 'Anonymized as' lines, although the tracker rules require the copy to change in the same step (tracker-file-formats.md, 'The anonymized copy').
Effect: The copy intended for sharing omits five entries, including the B-014 security incident. Not measured.
Idea for Aegis: Mirror the five entries and add 'Anonymized as' lines; add a count check between the two files.
Status: open for Aegis; not fixed in this test. Severity: low.

Anonymized as A-29 (2026-12-10).

### B-046 — The maintainer's full name and Windows user-profile path appear in 115 tracked files, including consumer docs (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: A case-sensitive search in this run found the maintainer's full name or user-profile path in 115 tracked files, 6 of them with a full 'C:\Users\<name>' path, including the consumer-facing prerequisite table (docs/consumer-starter-package.md:444) and committed CI logs under docs/evidence/. The CP-09 prohibited-identifier checker scans commit metadata only, not file contents (scripts/README-prohibited-identifiers.md). The tracker's own privacy rule forbids computer user names in tracker files.
Effect: Personal data is published in a public repository and copied into evidence logs. Not measured.
Idea for Aegis: Replace user-profile paths with placeholders in docs and committed logs, and extend CP-09 (or a pre-commit check) to scan file contents for the owner's configured identifiers.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-30 (2026-12-10).

### B-047 — Any public pull request can trigger a paid LLM review (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: .github/workflows/deepseek-code-review.yml:17-45 runs on pull_request_target for every non-draft PR to main, passing secrets.CHAT_TOKEN to ModernNomad-98/ci-workflows. The called workflow checks out only its pinned tool with persist-credentials: false (ci-workflows deepseek-review.yml:107-113 at 65752598), so the token is not exposed to PR code. Fork PRs still trigger automatic paid reviews and can steer the review comment through the diff text.
Effect: Cost abuse and prompt-injected review comments are possible; no secret exposure was found. Not measured.
Idea for Aegis: Run automatic reviews only for OWNER/MEMBER/COLLABORATOR authors (as the mention path already does) and label LLM review comments as advisory.
Status: open for Aegis; not fixed in this test. Severity: low.

Anonymized as A-31 (2026-12-10).

### B-048 — Some maintainer test suites fail in common environments without saying why (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: Run on Python 3.14.6 in this run: 6 tools/resource_audit tests fail as root (all 301 pass as a non-root user), unlike scripts/tests/test_validator.py, which reports root as an explicit UNRUN. tools/behavioral_eval_runner test_live_preflight_cli_reports_synthetic_only fails when ANTHROPIC_BASE_URL or CA-bundle variables are set, because the test's _scrubbed_env leaves them and the preflight then refuses with TRANSPORT_ENV_REFUSED. Two process-group cleanup tests fail in a container without an init process.
Effect: Contributors on containers or proxied networks see red suites that are not product defects. Not measured.
Idea for Aegis: Detect root and container conditions and report UNRUN like the validator does; scrub transport variables in _scrubbed_env.
Status: open for Aegis; not fixed in this test. Severity: low.

Anonymized as A-32 (2026-12-10).

### B-049 — A user cannot tell which Aegis version they have or what changed (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: CHANGELOG.md is headed 'Historical delivery highlights through 2026-09-13'; the only release tags are v0.1.0 and v0.2.0; main took 1,007 commits from 2026-11-10 to 2026-12-10 (git log). The consumer starter was re-pinned at least four times (revision notes 2026-10-28, 11-13, 11-18, 12-09 at the top of docs/consumer-starter-package.md), and its pin 7563dc15 was already 13 merge commits behind main during this run. Consumer readiness is 'runtime/render UNRUN / NOT DELIVERED / NO SUPPORTED PROFILE CLAIMED' (docs/consumer-readiness/consumer-guide-v1.md:3); human usability is UNRUN (docs/consumer-starter-package.md:576).
Effect: No way for an adopter to know whether to update, or what an update changes. Not measured.
Idea for Aegis: Tag each consumer pin as a release with a short plain-language note, and keep a current CHANGELOG section for consumers.
Status: open for Aegis; not fixed in this test. Severity: medium.

Anonymized as A-33 (2026-12-10).

## Worked well — continued (2026-12-10)

### W-003 — Worked well: the published install harness is deterministic and fails closed (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: On Linux, PowerShell 7.6.6, the section 7.1 harness ran unchanged with -Sh /bin/sh: five P8 PASS lines, 'P9: rows=57 serialized_bytes=7273 aggregate=9982777c... (matches the published value)', exit 0. A repeat run stopped at exit 24 without writing; the source checkout was refused at exit 40; -Verify re-checked all 57 files read-only. The README new-folder block refused an existing folder and the existing-folder block refused the library checkout. Logs: this run.
Effect: Install integrity was verifiable end to end with no manual comparison.
Idea for Aegis: Keep the harness as the single install path and make the snippets call it.
Status: working; keep as a default.

Anonymized as W-3 (2026-12-10).

### W-004 — Worked well: the fail-closed missing-skill rule and the threat model caught real risks (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: When Stage 4 needed threat-modeler, the rule stopped the hop and named the copy route instead of improvising; the copied skill produced a threat model that ranked binding to all interfaces (T3) and stored cross-site scripting (T2) HIGH. Both controls were built and tested (test_binds_loopback_only, test_html_is_escaped) and verified live (Host evil.example -> 400; cross-site POST -> 403). Records: the test product's docs/threat-model.md and tests/.
Effect: Two common beginner web-app vulnerabilities were designed out before code was written.
Idea for Aegis: Install threat-modeler in the starter (see B-034).
Status: working; keep as a default.

Anonymized as W-4 (2026-12-10).

### W-005 — Worked well: test-first, review and release-smoke steps caught four real defects before use (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: The code-review step, probing a live server, found that a negative Content-Length hung a server thread and a non-numeric one crashed the request; both were fixed with a regression test (18/18 pass). The Stage 8 local-release evidence (smoke check after deploy) caught a packaging defect: the first release zip flattened the package and the service failed to start. A rollback rehearsal (1.0.1 -> 1.0.0) kept the data intact. Records: the test product's _A/evidence/slice-1/captures/ and docs/release-readiness.md.
Effect: Defects were found before the owner used the app.
Idea for Aegis: Keep the minimum local release evidence list; it is the most useful part of Stage 8 for beginners.
Status: working; keep as a default.

Anonymized as W-5 (2026-12-10).

### W-006 — Worked well: docs/project-state.md made the project resumable (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: After nine stages the latest STATE SNAPSHOT (SS-007) states the stage, the open risks and one next action, and every decision carries its 'chosen over ... because ...' clause. Record: the test product's docs/project-state.md.
Effect: A fresh session can resume without re-asking the owner (mechanical read only; a genuine second session was UNRUN).
Idea for Aegis: Keep it; simplify the template (B-041).
Status: working; keep as a default.

Anonymized as W-6 (2026-12-10).

### W-007 — Worked well: the maintainer test suites are broad and pass on Linux (2026-12-10)
In the owner's words: not recorded (noticed by the test session; the owner's instruction to track is quoted at the top of this section).
What happened: On Python 3.14.6 with the hash-locked requirements-ci.txt: validate-skills 'OK: 264 skill(s) valid, 0 warning(s)'; about 4,500 tests and assertions (4,535 counted) across scripts/tests, 13 tool suites, the Behavioral Eval Runner (1,541), the Scenario A acceptance tests (106/106 under pwsh) and the bridge tests (14/14). Every failure seen was environmental (B-048). Logs: this run.
Effect: High confidence in the library tooling itself.
Idea for Aegis: Add a Linux lane note to docs/offline-ci.md with this result.
Status: working; keep as a default.

Anonymized as W-7 (2026-12-10).
