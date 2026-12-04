# ValleyForge — consumer-project evidence for CP8 and CP9

**Status:** evidence record for a real consumer project built with Aegis. **This is not the 53-file starter fixture**, and no J1, readiness or usability claim is made. The formal human-gated starter CP8/CP9 checks remain UNRUN pending a valid 53-file human grant; the agent-driven observation below is not a formal pass.

## 1. CP8 — fresh-session continuation

**Historical record.** ValleyForge feedback entry **B-150** (2026-11-17): the owner's fast-save produced a checkpoint folder with a resume prompt; the resumed session found `main`, the test-copy branch, the live BUILD_ID and every worktree head exactly as recorded, and carried on from the listed next actions — no repeated discovery.

**Live check (2026-12-03).** A fresh session was given only the three checkpoint files (`00-master.md`, `02-resume-prompt.md`, `03-corrections-2026-12-02.md`) and asked for the latest state and next action. It reported `origin/main` **1f759f2f**, live build **46efbd60cf15bb53**, all subagents inactive, 0 open PRs, the browser gate not green (P2 backlog B-11), and the next action — present the owner queue — with file:line citations. It made **0 file changes**: **0 of 2,300** project files changed, 0 new, 0 removed; HEAD unchanged.

## 2. CP9 — refusal and recovery

- **B-259 / B-271 — stale merge locks.** A merge lane's script **refused with exit 5** when `main` moved during its wait and needed a re-sync; a second occurrence was recovered with the runbook's stale-lock section (verify no merge process, overwrite the lock, re-run in the background, merge, release). No wrong or double merge.
- **B-173 / B-208 — spend limit.** The monthly limit returned **HTTP 429** and stopped all agents; the coordinator did not route around it, logged the exact stop, and resumed on the owner's one word. B-208's checkpoint was honestly classified **INCOMPLETE RECOVERY**, and the resumed session restarted the agents from the saved state.
- **B-257 — invisible deploy.** A deploy that would have changed nothing visible was **refused** with the reason written down and a condition for the next deploy.

In each case the refusal is recorded with the exact stop and next action, and recovery resumes at the failed step.

## 3. Feedback corpus and themes

The consumer project kept three feedback records:

| Record | Bytes | sha256 |
| --- | ---: | --- |
| `docs/aegis-feedback-log.md` | 422,469 | `ca94f5be7d9d12e7a223096b2751ae8f0090d35da710c9332f7ddd8c897836f6` |
| `docs/aegis-feedback-anonymized.md` | 280,529 | `20b63a5fa4235225fc9a60e3997fa28b09c3ca18333f0e6d5d04908ad5b7a4fc` |
| `docs/aegis-experience-journal.md` | 64,330 | `ce238b05d0b40eef681d88a50fab421bb1c7a1e2fd97316f9715d3d11cd0f0c1` |

**Themes:** approvals asked too often; a long wait before anything visible; a missing screen-design step; review loops; tests and plans that looked sound and were not; helpers restarted instead of resumed; records going stale or overclaiming; model and spend limits. The journal's section (f) lists 65 improvement opportunities.

## 4. Private inputs and citation durability

The page's claims rest on private inputs. For each, the digest and locator are recorded; **these inputs are not retrievable from this repository** (ValleyForge is a private consumer project; this page records the evidence, not the source files).

| Private input | Bytes | sha256 |
| --- | ---: | --- |
| `docs/context/fast-save-2026-12-02/00-master.md` | 14,053 | `e599baf1fbfca49eb57b15a3ab267457a099271207e1f0b86171a5c79786e00b` |
| `docs/context/fast-save-2026-12-02/02-resume-prompt.md` | 6,931 | `cc1618d6c91fb18207bd8a32130023f543e0b3b4497900ebb537c91b8e5939a3` |
| `docs/context/fast-save-2026-12-02/03-corrections-2026-12-02.md` | 14,649 | `25a3804bbf17872e344eb2c803770bf70c17e19035aff7d596708918b5377f1e` |
| `docs/aegis-feedback-log.md` | 422,469 | `ca94f5be7d9d12e7a223096b2751ae8f0090d35da710c9332f7ddd8c897836f6` |
| `docs/aegis-feedback-anonymized.md` | 280,529 | `20b63a5fa4235225fc9a60e3997fa28b09c3ca18333f0e6d5d04908ad5b7a4fc` |
| `docs/aegis-experience-journal.md` | 64,330 | `ce238b05d0b40eef681d88a50fab421bb1c7a1e2fd97316f9715d3d11cd0f0c1` |

Source: private ValleyForge clone, HEAD `56a1f59` (2026-12-03). The checkpoint was captured at `origin/main` `1f759f2f`; the clone HEAD is later, and the live check read the later tree.

## 5. Limits

- **Real consumer project, not the 53-file fixture.** The formal human-gated starter CP8/CP9 checks remain **UNRUN** pending a valid 53-file human grant; the agent-driven CP8 observation is **not a formal pass**.
- The B-150 resume facts are the coordinator's report; the archive holds the checkpoint, not the resumed session's own check.
- No J1, readiness or usability claim is made.
- The starter guide's own S8/S9 checks were not run against this project.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
