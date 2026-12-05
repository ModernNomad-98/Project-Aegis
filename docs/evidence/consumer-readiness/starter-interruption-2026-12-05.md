# Starter interruption — executable cases, 2026-12-05

**Status:** three executable cases added and run on the owner's Windows host. **Result: 3 tests, 0 failures, 0 skips, all three landed on attempt 1 in the final full-suite run (56.1 s).** This record is the run evidence for the tests; it is not a readiness, journey or delivery claim.

## What runs

| Case | What it does | Expected |
| --- | --- | --- |
| **T-I1** | Kills the published 7.1 harness after row 40's copy (row 40 = `.claude/skills/test-plan-designer/references/qa-scenario-extensions.md`, row 41 = `.../test-plan-template.md`) and reruns it | Exactly 40 byte-identical rows, rows 41–53 absent, no record; rerun exits **0** with 53 rows, the `P9: install record written:` and `OK: 53 installed files` lines |
| **T-I2** | The same kill, then one installed skill file (row 40) is rewritten with different bytes | Rerun exits **31**, stderr names `exit 31` and `existing installed file differs from the pinned source:`; no record; every target file byte-identical to its post-kill state |
| **T-I3** | Kills the harness when the P9 temp leaf appears in the record directory | 53 byte-identical rows, **no regular file at `-RecordPath`**, any leftover is a `*.tmp` sibling; rerun exits **0** and writes the record |

The harness is the published block, extracted by the sibling module's `_starter_fenced_block`, run as a child `pwsh` with an explicit gate. Nothing in `docs/consumer-starter-package.md` is edited (option B: test-side machinery only).

## Host, commands and measured result

- **Host:** native Windows (Windows NT 10.0.26200), PowerShell 7, Python 3.14.7, git 2.55.0. **Base:** `41471b2f6277a3a30e776d0a10eed5dc8e9c7141`; the Stage C candidate is that base plus the commit that adds this file (exact head recorded in the PR body and in the Stage D/E records).
- **Pinned source:** `191dbcd5a6f84ab531df1063093830261f936f09`, tree `675dd8c622fa6370e01a0a764becbb9b3e012a7d`, 53 rows, aggregate `889d032d…`.
- **Command:** `python -P scripts/tests/test_starter_interruption.py -v`.
- **Final measured run:** `Ran 3 tests in 56.121s` — **OK**, exit 0; T-I1, T-I2 and T-I3 each printed `landed on attempt 1`.

## Mechanism (and why it is not a sleep-then-kill)

`scripts/tests/starter_interrupt.py` starts the child with `CREATE_SUSPENDED`, assigns it to a job object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, proves membership with `IsProcessInJob`, and resumes it with `NtResumeProcess(process handle)` — the handle `Popen` exposes (no thread handle is assumed). A failed assignment terminates the suspended child before raising. The killed run is throttled with `JobObjectCpuRateControlInformation` (ENABLE | HARD_CAP, 10%) and single-stepped (resume → 1 ms slice → suspend) so the band predicate is tested between row copies; each test asserts its band before termination. Termination is `TerminateJobObject`, and the job's known-process tree is read back with `JobObjectBasicProcessIdList`; a non-empty list after termination is a failure.

## Retry, skip and flakiness

- At most **3 attempts** per case, each on a fresh target; every miss is printed with the observed row count and is never a pass. After 3 misses the case is **SKIP** with the counts, and this record would carry **UNRUN** for it.
- **Measured flakiness:** the first T-I1 run needed 3 attempts because the trigger hashed row 40 while `Copy-Item` held it open (`Permission denied`, a transient read error) and classified the slice as a miss. Fixed by treating an unreadable in-progress file as “not yet in band”. After the fix, each case landed on attempt 1 (T-I1 3/3 attempts after the fix: T-I1, T-I2, T-I3, then a repeat of T-I1 and the full suite — 6/6 landed on attempt 1 overall).
- No attempt produced a false pass: a miss terminates the child and discards the target.

## UNRUN / NOT CHECKED

- **UNRUN by design on other hosts:** WSL2 and VirtualBox are not run here; the executor is Windows-only and the module skips elsewhere.
- **UNRUN when a host lacks pwsh 7, git, sh or the pinned commit:** the case prints `SKIP: <reason>`, recorded skipped, never passed.
- **NOT CHECKED:** no CI job runs this module (none runs its sibling); the module is manual-only. Power-loss and truncated-write semantics are not tested (a truncated row is rejected by the band check). Exit 25 is not provoked.

## Read set (six files, per Stage B P2-1)

`docs/delivery-workflow.md` (109,597 B blob), `.claude/skills/plan-of-record-author/SKILL.md` (14,605 B), `docs/evidence/consumer-readiness/starter-refusal-coverage-2026-12-04.md` (5,121 B), `scripts/tests/test_starter_refusals.py` (23,948 B), `docs/consumer-starter-package.md` (198,503 B blob), `scripts/tests/test_validator.py` (547,095 B blob). The four listed with line anchors are byte-identical at `213c5887`, `59f4d950` and `7ca4b16a`; the package and validator-test files are the two CRLF-expanded working-tree sizes.

## Authority and protection

- **Owner option B, 2026-12-05** (checkpoint line `_eff/CHECKPOINTS/FAST-SAVE-2026-12-05T1625Z/01-GOALS-PLANS-DIRECTIVES.md` L18): “Interruption executor (option B) … APPROVED, NOT STARTED … design + implement kill-at-row-40 tests; flag flakiness”.
- `scripts/tests/**` is gate-guard protected: this change uses the standing **AEGIS-APR-140** exception. **gate-guard is expected RED on the PR and is recorded as failed with that authorised disposition — never green.** APR-140 conditions (a)–(f) are carried to Stage F: no validator check added/removed/weakened; protected-path pattern and required-check list re-derived there; gate-guard the only failed check; no `.github/` change; exact head/body binding; merge receipt.
- Plan of record: `_A/evidence/interruption-executor-2026-12-05/PLAN.md`, 26,386 B, sha256 `bf685a50ebfedf947267d1d8c167c4b9626d38106ae129a758d87af4acc5c525` (Stage B ACCEPT, issue #910 comment 7443999273).

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable) — Stage C implementation recording only; not an approval, auditor, reviewer or merger.
