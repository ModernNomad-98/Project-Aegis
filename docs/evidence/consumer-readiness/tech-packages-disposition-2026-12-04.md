# TECH-01 to TECH-13 — disposition, 2026-12-04

**Status:** every package has a disposition: what it found, what closed, what remains, and which gate holds the remainder. UNRUN is named, never counted as a pass.

| Package | Finding | What closed | Evidence | What remains | Gate |
| --- | --- | --- | --- | --- | --- |
| TECH-01 reconciliation | Consumer claims vs records drift | One reconciliation record and the ledger refresh | `_eff/TECH-01-RECONCILIATION-2026-12-03.md`; PR #1260 | none known | — |
| TECH-02 host/reviewer | No distinct-model reviewer; Codex channel available | Advisory review channel used; independence limits recorded | `_eff/TECH-02-HOST-REVIEWER-2026-12-03.md` | a distinct-model reviewer | owner/provider |
| TECH-03 check planning | No repo-owned rule for prohibited identifiers; CP-09 FAIL | The CP-09 detection control (checker, 31 tests, fixtures) | `_eff/TECH-03-*`; PR #1264 | CI wiring of the checker | owner .github grant |
| TECH-04 contract inspection | Refusal codes partly unasserted | Coverage record; tests for 40, 21, 30 | PRs #1265, #1266, #1267; `docs/evidence/consumer-readiness/starter-refusal-coverage-2026-12-04.md` | **code 1, 32 and interruption have no execution** | none (documented) |
| TECH-05 dependency coverage | A missing supporting file is undetected by the validator; the harness heals it; no dependency-class distinction | Finding reported in the session investigation — **no record file exists** | (no `_eff/TECH-05` file; gap recorded here) | write the record and a validator rule | owner decision |
| TECH-06 J1 journey | Only stage 1 is reproducible locally | Stage 1 (install) reproduced at a clean head | PR #1259 evidence; `_eff/TECH-06-JOURNEY-2026-12-04.md` | stages 2–12 | human + host |
| TECH-07 FAST SAVE | Corrupt predecessor silently discarded; vacuous STOPPED; one testable claim | All three probe-confirmed and recorded; the one testable claim passes | `_eff/TECH-07-FAST-SAVE-2026-12-03.md` | fixes for the two defects, plus a host/adapter to test claims 2 and 5 | owner priority |
| TECH-08 UI journey | No UI in the repository; prototype passed 7/7 outside it | Prototype evidence recorded; no readiness claim | `_eff/TECH-08-UI-JOURNEY-2026-12-03.md` | a UI slice and its harness | owner choice |
| TECH-09 orchestrators | No trace contract, no per-hop artifact, prose-only skip, fail-closed unprovable, 25 cases unrun | Findings recorded | `_eff/TECH-09-ORCHESTRATORS-2026-12-03.md` | contract and cases | owner priority |
| TECH-10 beginner diagnostics | §7.2 had no next action; some codes unexecuted | The 14-row next-action column (PR #1263) and the refusal tests for 40/21/30 (PR #1266) | PRs #1263, #1266 | **code 1 has no fixture; code 32 remains documentation-only** | none (documented) |
| TECH-11 behavioural evaluation | Offline runner works; live needs a gate and keys | Runner inventory, census, offline dry-run; pilot-B case authored | PR #1269; `_eff/TECH-11-BEHAVIOURAL-EVAL-2026-12-04.md` | all live runs | gate + keys |
| TECH-12 hosts and enforcement | Only native Windows was exercised; WSL2 has no pwsh; VirtualBox present, not exercised | Windows qualified for the starter journey; **WSL2 Python lane qualified** — `validate-skills` 264/0 and `test_check_prohibited_identifiers` 31/31 in Ubuntu-24.04; VirtualBox recorded | PRs #1270, #1271; the host page now records the WSL2 Python-lane run | WSL2 PowerShell lane (needs `pwsh`), VirtualBox run | owner host choice |
| TECH-13 advanced delivery | Journeys untested; hosted lane deferred | Six-journey scope; **J-REC-1 executed slice PASS** (8 kernel tests; pause → kill → restart → resume; checkpoint digests), with **HOST TRACE and POWER-LOSS durability UNRUN**; **J-AI-1 offline fail-closed checks: 9 PASS, 1 N/A, 5 UNRUN**; the run used content from `4195762be010f6a809e2aa3390d398a23c8b7299`, and its two inputs were verified identical at `origin/main` `ecfbba92b7a5fcafe80638dc55f43b9b2f7903d8`: tree `ea9801fd52cc8b72640ce7dc2cc5b90788811c1c` scoped to `docs/profile/workflow-a`, and witness blob `22537c7c120d8f22c4c91897cdcf606010e06752` — the results transfer to that content, but the checks were **not re-run at ecfbba92**. **J-SaaS-1 local RLS qualification PASS** — restricted role saw 1 of 2 tenants' rows on the protected table while the unprotected twin returned both (non-vacuous, superuser confirmed the source rows), image `postgres:16-alpine` digest `aa6cb33c…`, schema `cf9b28ea…`, container and volume removed The five UNRUNs are the base pin (UNRUN in that run), **NC-6** (the over-ceiling refusal, which has no fixture), citation resolution (no corpus), the claims-index range (no output), and end-to-end replay (no implementation); the **1 N/A** is the fixtures-as-outputs check (they are inputs; the expected-fields-vs-schema check passed 62/62) | `_A/evidence/tech13-scope-2026-12-04/SCOPE.md`; `_A/evidence/tech13-jrec1-2026-12-04/RECORD.md`; `_A/evidence/tech13-jai1-2026-12-04/RECORD.md`; `_A/evidence/tech13-jsaas1-2026-12-04/RECORD.md` | J-DEP-1, J-MA-1, J-CON-1, J-AI-1's live half, and J-SaaS-1's hosted/platform half | hosted/spend and human grant; J-MA-1 also needs a distinct-model and second-platform lane; P-15 |

## Reading the table

- **Closed** means a merged artifact or a recorded run exists; the evidence column names it.
- **What remains** is not progress: each remainder is either UNRUN by design (32, interruption, hosted journeys) or gated on an owner decision named in the last column.
- **No package claims a journey, readiness or usability PASS** beyond the specific checks named.

## The one thing that would move the most rows

TECH-11's live evaluation: with the REAL_HOST gate renewed and both provider keys present, five cases would turn four UNRUN areas into measured ones. Several other rows also need a **run** before they can close — TECH-04 (code 32, interruption), TECH-06 (stages 2–12), TECH-07 (claims 2 and 5), TECH-10 (code 1), TECH-12 (WSL2 PowerShell lane, VirtualBox) and TECH-13 (the remaining five journeys). The rest need only a scope decision.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
