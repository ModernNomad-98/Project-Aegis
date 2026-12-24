# REGISTERED BACKLOG — FULL AUDIT — 2026-12-11

**Audit time:** 2026-12-11 21:40 PST (2026-12-12 05:40 UTC)  
**Repository worktree audited:** `repository root` at HEAD `56e8dd583cc28079ce5fa63c9c2a6229acf35cb1`  
**Origin/main at audit:** `5974a952738979514a48d300d72099fb3fbb8ea3`  
**Evidence root:** `the local _A evidence root`  
**Status:** registered backlog of record for this date; legacy text is preserved, statuses are audited separately.

## 0. Method and scope

Scanned:
- The canonical `_A` backlog registers: ledger (items 1–57), additions (items 50–57), additions-2 (items 58–75), #1313, WS5 queue, AR-15 #2/#3.
- All tracked repository paths whose filename contains `backlog`, plus content-level `backlog` references outside `.claude/skills/`.
- Current open PR/evidence state needed to classify the active rows.

Rules used:
- **DONE** only where a source explicitly records closure/fix, or a current artifact proves the done condition.
- **OPEN** where the source says unfixed/unapplied, or no closure evidence was located.
- **SUPERSEDED** where a later item covers the same defect.
- **UNRUN/UNVERIFIED** where the source itself records it as not executed or not checkable.
- No item is marked done merely because time passed or because a related item closed.
- Historical repository registers are not given invented per-entry statuses; their register-level state is recorded.

## 1. Audit summary

| Register | Entries | Done | Superseded | Open/UNRUN | Notes |
|---|---:|---:|---:|---:|---|
| `_A` ledger + additions-2 | 75 | **8** | **1** | **66** | Items 23, 41–44, 48, 56, 58 done; item 49 partially superseded by 67 |
| #1313 findings | 5 | 0 | 0 | 5 | No issue created; all five listed as backlog |
| WS5 residual Highs | 7 | 0 | 0 | 6 open + 1 accepted | **Tracked by open issue #1324**; queue file stale |
| AR-15 #2/#3 | 2 | 0 | 0 | 2 | Accepted non-blocking; target next hash-moving revision |
| Tracked historical registers | 7 documents | — | — | — | Counts measured; no Dec-2026 entries; not revalidated per historical entry |
| Current open workstream | 13 items | — | — | — | Mixed statuses; see §8; not a completion count |

**Legacy completion:** 8/75 = **10.7%** explicitly done. This is not a release percentage.

## 2. Canonical source identities (at audit capture)

These are audit-time identities. Four `_A` sources were annotated after the 2026-12-11 21:40 register; the pre-correction queue identity was separately reproduced as 857 B / `876ced75…`. Current file bytes may differ.

| Source | Bytes | SHA-256 |
|---|---:|---|
| `BACKLOG-LEDGER-2026-12-08.md` | 16,061 | `79ac94aa0180989453bfc34a26c5da1d0d5be9c675414825c8a839cd2304e937` |
| `BACKLOG-ADDITIONS-2-2026-12-08.md` | 26,041 | `49065b98bd619230ac757633a54101432fd6a4a9bc8d8153e3ce80fc8720f185` |
| `BACKLOG-ADDITIONS.md` | 2,847 | `14aad27918180d53862e2ecc1086136eb09bcfa72d91efd69514c668daa3ec96` |
| `BACKLOG-1313-2026-12-07.md` | 2,165 | `36239c9282733eb9c3b14d66874ca5579e7590cad7ec43b30e034ec32b286d8b` |
| `QUEUE-WS5-BACKLOG.md` | 857 | `876ced756d98e2767b0c0a04cf7375cfa2aece915cbe7ea10cde403708212a6d` |
| `AR15-BACKLOG-2-3-2026-12-10.md` | 1,109 | `ffb2bae9092b1d35d2220ac4bf288cd2b37fe03b10166b475a7972c49ebc77eb` |

## 3. `_A` legacy entries 1–75

Status abbreviations: **DONE**, **OPEN**, **SUPERSEDED**, **UNRUN**.

| # | Status | Audit evidence |
|---:|---|---|
| 1 | OPEN | WS5 design contradiction; ledger :25; no closure evidence. |
| 2 | OPEN | Marker phase omits revert; ledger :26. |
| 3 | OPEN | “Shared or published” has no step; ledger :27. |
| 4 | OPEN | PI-N12/§15 restore re-hash contradiction; ledger :28. |
| 5 | OPEN | Rollback ref-before-tree assumption; ledger :29. |
| 6 | OPEN | “Install scripts do not exist” false claim; ledger :30; no current correction located. |
| 7 | OPEN | DeepSeek review mediums 8–14 residual; ledger :31. |
| 8 | OPEN | Verify-mode refusal count 1 vs 21/23/30/31/32; ledger :34. |
| 9 | OPEN | HELPER-receipt order WARN not FAIL; ledger :35. |
| 10 | OPEN | HELPER-aggregate header says exit 2, observed 3; ledger :36. |
| 11 | OPEN | E9 restore not in try/finally; ledger :37. |
| 12 | OPEN | E10 ancestor-only guard; ledger :38. |
| 13 | OPEN | §5 verbatim stop list is subset; ledger :39. |
| 14 | OPEN | Block exit code not captured; ledger :42. |
| 15 | OPEN | Absence scope excludes shell history/%TEMP%/harness logs; ledger :43. |
| 16 | OPEN | `_stage-` relocation undocumented; ledger :44. |
| 17 | OPEN | UNRUN omissions; ledger :45. |
| 18 | OPEN | Step-ledger E6.3 cites L86–L141, rows start L88; ledger :46. |
| 19 | OPEN | Inventory carries no sizes; ledger :47. |
| 20 | OPEN | Authorization record value lacks digest proof; ledger :48. |
| 21 | OPEN | CLAUDE.md items 1–6 not labelled non-normative; ledger :51. |
| 22 | OPEN | #1323 eval case prompts narrower than assertions; ledger :54. |
| 23 | **DONE** | Percentage metric retired; ledger :174. |
| 24 | OPEN | 27c spend split unreconciled; ledger :58. |
| 25 | OPEN | `expect.python` == `expect.adapter`; ledger :65. |
| 26 | OPEN | B1 normalization reproducers not T1 vectors; ledger :66. |
| 27 | OPEN | Benign traversal deny/allow mismatch; ledger :67. |
| 28 | OPEN | `dx1`/`dx2` floor n/a, ports UNRUN; ledger :68. |
| 29 | OPEN | Port-stricter zones unregistered; ledger :69. |
| 30 | OPEN | `_guard_policy` adds tool to allowed_tools; ledger :70. |
| 31 | OPEN | Four named vacuous tests; ledger :71. |
| 32 | UNRUN | Native-host 8.3/junction/ACL evidence open; ledger :72. |
| 33 | OPEN | Stale-file removal best-effort exits 0; ledger :75. |
| 34 | OPEN | Failed install deletes good line file; doctor reads absence as INFO; ledger :76; no closure evidence. |
| 35 | OPEN | Adapter gate omits V7-blank/V9/V10; ledger :77. |
| 36 | OPEN | Second `_read_json_object` OSError warn path; ledger :78. |
| 37 | OPEN | Casefold over-strict on case-sensitive FS; ledger :79. |
| 38 | OPEN | Import-boundary test static/unfireable mock; ledger :80. |
| 39 | OPEN | `-OwnerAuthorization` on child command line; ledger :83. |
| 40 | OPEN | P0 idempotent re-run can re-bind grant id; ledger :84. |
| 41 | **DONE** | Explicitly fixed (ledger :153). |
| 42 | **DONE** | Explicitly fixed; digest construction stated (ledger :154). |
| 43 | **DONE** | Explicitly fixed (ledger :155). |
| 44 | **DONE** | Explicitly fixed (ledger :156). |
| 45 | OPEN | WS2 C7.8 UNRUN on dirty candidate tree; ledger :91. |
| 46 | OPEN | WS6 citation blurbs blob-pinned; ledger :92. |
| 47 | OPEN | WS6 merge committer date 1s before mergedAt; ledger :93. |
| 48 | **DONE** | `INDEX.md` lag corrected; ledger :152. |
| 49 | SUPERSEDED (partial) | `.env::$DATA` no longer reproduces at current head; item 67 supersedes that claim; ledger :100, additions-2 :60. |
| 50 | OPEN | 91 gate can mask demonstrated commit; design decision required; ledger :179. |
| 51 | OPEN | `-RunRoot` structurally unusable; ledger :180. |
| 52 | OPEN | Commit stop sends wrong repair; ledger :181. |
| 53 | OPEN | `P0: date=` re-stamped each rewrite; ledger :182. |
| 54 | OPEN/UNRUN | “record missing” drift branch not exercised; ledger :183. |
| 55 | OPEN | Snapshot rename dangles citations; ledger :184. |
| 56 | **DONE** | Three citation defects corrected; ledger :185. |
| 57 | OPEN | Eval schema cannot express machine predicate; 404 schema; 0/181 QA assertions; ledger :186. |
| 58 | **DONE** | Bare-repository stop closed by docs N1 fix; additions-2 :17. |
| 59 | OPEN | “Means exactly one thing” overclaim; additions-2 :18. |
| 60 | OPEN | Cannot-be-opened cause list incomplete; additions-2 :19. |
| 61 | OPEN | GIT_DIR override can print OK; additions-2 :20. |
| 62 | UNRUN | Dangling symlink destination UNRUN on host; additions-2 :21. |
| 63 | OPEN | WS3 Windows sh port 20/84; fix in flight; additions-2 :21. |
| 64 | OPEN | Step 1 OK not P1 role probe; additions-2 :22. |
| 65 | OPEN | N1 fix narrow false STOP in .git; additions-2 :24–41. |
| 66 | OPEN | sh sha256sum backslash filename robustness; additions-2 :43–44. |
| 67 | OPEN | JSON guard allows `.env:$DATA`/named streams; additions-2 :45–60. |
| 68 | OPEN | Guard floor does not cover Aegis control plane; owner decision needed; additions-2 :62–67. |
| 69 | OPEN | 8 MiB stdin cap implemented 3x, tested 0x; additions-2 :68–70. |
| 70 | OPEN | Fifth `locals()` vacuous test unlisted; additions-2 :74–76. |
| 71 | OPEN | WS1 README Step 1/Step 2 UX findings; additions-2 :78–89. |
| 72 | OPEN | 18 PR #1327 backlog rows F6–F21/F24/F29; additions-2 :91–118. |
| 73 | OPEN | Hard-link containment limit (inode identity track); additions-2 :120–128. |
| 74 | OPEN | ps1 one-element command array unwrap, needs triage; additions-2 :130–136. |
| 75 | OPEN | T9 exact-count guardrail absent; additions-2 :138–141. |

**Done evidence index:** items 23, 41, 42, 43, 44, 48, 56, 58. Item 49 is superseded, not counted as done.

## 4. #1313 non-blocking findings

Source: `BACKLOG-1313-2026-12-07.md` (2,165 B, `36239c92…`). External verdict 3 ACCEPT at `bd4f1fe`; no issue created because owner permission is not recorded.

| ID | Status | Finding |
|---|---|---|
| #1313-1 | OPEN | EOL “setting in effect” cannot evidence autocrlf-only artifact; add config read or declare drift. |
| #1313-2 | OPEN | Pre-existing EOL fixture does not state required setting. |
| #1313-3 | OPEN | No CRLF→LF or wrong-direction fixtures. |
| #1313-4 | OPEN | Attribute-driven restores then refusal is safe but unstated. |
| #1313-5 | OPEN | I-12 “nothing overwritten without marker” inconsistent with exact-state wording. |

## 5. WS5 residual Highs

Source: `QUEUE-WS5-BACKLOG.md` (857 B, `876ced75…`) and `_A/evidence/ws5-native-2026-12-07/BACKLOG-ID-REQUEST.md`. The queue file is **stale**: the request record says the request was **GRANTED**, and live issue **#1324 is OPEN** and tracks the seven findings. The issue body records six residual/open findings and one accepted method limitation (#3, git checkout-index byte-preservation). No code fix is claimed.

| ID | Status | Disposition |
|---|---|---|
| WS5-H1 | OPEN | New receipt path not materialized/verified; follow-up acceptance pending. |
| WS5-H2 | OPEN | Index/worktree updates underspecified; deterministic repair pending. |
| WS5-H3 | ACCEPTED LIMITATION | checkout-index byte-preservation disputed; accepted as method limitation, not fixed. |
| WS5-H4 | OPEN | No byte-preserving stage-install commit procedure. |
| WS5-H5 | OPEN | Rollback does not fully restore pre-upgrade state. |
| WS5-H6 | OPEN | Stage-diff path set not NUL-safe. |
| WS5-H7 | OPEN | Literal-pathspec discipline missing on path-bearing commands. |

Tracking: [issue #1324](https://github.com/ModernNomad-98/Project-Aegis/issues/1324), OPEN. The older queue’s “no issue has been created” statement is superseded.

## 6. AR-15 #2/#3

Source: `AR15-BACKLOG-2-3-2026-12-10.md` (1,109 B, `ffb2bae9…`). Bound to v1 `77a939e9`/`37b05e69`; Fable ACCEPT `7596642966`; no code change.

| ID | Status | Disposition |
|---|---|---|
| AR15-#2 | OPEN | PI-16/I-9 “stops recovery” vs 5.4 recovery-continue wording; fix in next hash-moving revision. |
| AR15-#3 | OPEN | 5.4 diagnostic names only autocrlf/one attributes rule; broaden to filters/working-tree-encoding/byte mismatches. |

## 7. Tracked historical backlog registers (register-level audit)

These seven documents were counted at the audited worktree. **No Dec-2026 dated entries were found in any of them.** They have no machine-readable per-entry status; individual historical entries are therefore **HISTORICAL/UNVERIFIED**, not marked done.

| Document | Lines | Headings | Bullets | Dec-2026 hits | Audit status |
|---|---:|---:|---:|---:|---|
| `docs/roadmaps/aegis-backlog-forecast.md` | 5,220 | 83 | 8 | 0 | Historical; not revalidated |
| `docs/roadmaps/aegis-documentation-readability-backlog.md` | 6,402 | 77 | 173 | 0 | Historical; not revalidated |
| `docs/roadmaps/behavioral-eval-runner-backlog.md` | 4,543 | 97 | 1,097 | 0 | Historical; not revalidated |
| `docs/roadmaps/resumable-control-plane-backlog.md` | 1,699 | 47 | 0 | 0 | Historical; not revalidated |
| `docs/roadmaps/consumer-readiness-programme/registers/C&C-BACKLOG-PREPLAN-REV3-2026-11-11.md` | 395 | 26 | 117 | 0 | Historical; not revalidated |
| `docs/roadmaps/consumer-readiness-programme/registers/EXP-BACKLOG-PREPLAN-REV2-2026-11-11.md` | 280 | 18 | 6 | 0 | Historical; not revalidated |
| `docs/evidence/backlog-status-reconciliation-2026-09-12.md` | 84 | 4 | 4 | 0 | Historical; not revalidated |

Related readability context, not a backlog register: `docs/evidence/documentation/ber-backlog-readability-2026-09-23.md`, `control-plane-backlog-readability-2026-09-23.md`, `documentation-backlog-current-reading-2026-09-23.md`.

## 8. Current open workstream (not legacy backlog)

| Item | Status | Evidence / blocker |
|---|---|---|
| #1348 / #1353 — consumer guide 54→57 | **DRAFT, CI GREEN, F REVISE** | #1353 head `7b370b75`; validate-skills/gate-guard/changes pass; F body defects; body unfixed; no merge. |
| WS7 / #1354 — S8a docs | **DRAFT, CI GREEN, F NO POSTED VERDICT** | #1354 head `69edbe77`; body fixed; CI pass; no posted F; app-run OPEN; real 0/3. |
| #1347 — AR-15 published page | **PUBLISHED, REVISE; PUBLICATION HELD** | head `55c6de5b`; local candidate `54e3a102`; harness/step 5/6 PASS; new publication decision required. |
| #1349 — BUR-13a | **PARKED** | second overrun; formal D/F UNQUALIFIED; no extension. |
| #1350 — BUR-4 | **FORMAL PASS, DRAFT** | formal T14-D5 PASS `7641049210`; #1350 draft; merge declined/held. |
| #1351 — BUR-0 | **D1 HOLD; PLAN ACCEPTED** | B2 ACCEPT `7643500952`; tracker writer/tree proposed; owner one-session approval WAITING; no merge. |
| BUR-10 | **C3 UNRUN / C6 DEFERRED** | 0 hosts/operators/consents; only owner direct channel. |
| BUR-12 | **BLOCKED** | waits merged BUR-0 landing. |
| BUR-14 | **ACCEPTED** | Dec 12 10:51:12 PST readiness. |
| #1345 docs | **PARKED** | local `1b7dc2f6`; content PASS; two unsigned commits; no human DCO submitter/exception. |
| WS7 real | **0/3** | no contacts/consents/slots; app-run OPEN/UNRUN. |
| Top-five roadmap | **DISPATCH ONLY** | `36b25054…`; no executable Stage B; each item needs its own Stage A/B. |
| #910/#1352 inbox | **#1352 ACTIVE** | #910 comment cap; #1352 is the coordination inbox. |

**Open PRs at audit:** #1347 `55c6de5b`, #1348 `6055c4b0`, #1349 `05897392`, #1350 `6a89ed6d`, #1351 `89e6a603`, #1353 `7b370b75`, #1354 `69edbe77`. All unmerged.

## 9. Audit conclusions

1. **Only eight legacy items are explicitly done.** No later evidence was located for the other 66 open/unrun entries; none was marked done by inference.
2. **The ledger is split and incomplete as a register:** the seven standing historical docs do not mirror the `_A` status and have no Dec-2026 entries.
3. **#1313, WS5 and AR-15 residuals remain open.** No GitHub issue was created for #1313 or AR-15; WS5 is tracked by open issue #1324 under MONITOR 7486023367.
4. **Current workstream is held, not complete.** #1353/#1354 are draft; #1349/#1351/BUR-10/BUR-12/#1345/WS7/AR-15 publication are blocked or held.
5. **No merge, signature, host run or new spend was made by this audit.**

## 10. Limits

- The audited worktree is `ws3-tests` at HEAD `56e8dd58`; the worktree is 12 commits behind its upstream `origin/ws3/ci-guard-tests-dual-os`, while `HEAD..origin/main` `5974a952` is **83 commits** (17 first-parent). The audit did not fetch or modify tracked content; it wrote only the untracked audit-time register.
- The legacy register is outside the repository (`_A`); a repo-only reader cannot see it.
- Seven historical backlog documents were counted at register level only. Their thousands of historical bullets lack machine-readable status; marking them individually done would require their owning programmes' records, which are not present here.
- No issue was closed or merged by this audit; PR #1355 is the register itself.

---
*Generated 2026-12-11 21:40 PST. Supersedes the status layer of `BACKLOG-LEDGER-2026-12-08.md` for this date; the legacy text remains unchanged.*

