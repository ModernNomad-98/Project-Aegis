# Starter refusal and interruption coverage — 2026-12-04

**Status:** coverage record for the starter guide's refusal codes and interruption path. It states what evidence exists behind each one, and marks UNRUN where none does. This is a coverage record, not a test suite; it points to existing test code (`test_validator.py`, `scripts/tests/test_starter_refusals.py`), whose #1288 closure proof is static, and makes no readiness, J1 or usability claim.

## 1. Refusal codes

The guide's §7.2 table lists 14 codes. The evidence column names the in-repo record or test that backs each; `test_validator.py` is `scripts/tests/test_validator.py`.

| Code | Meaning | Evidence behind it (in-repo) |
| --- | --- | --- |
| 1 | Prerequisite failure | The published harness prints `exit 1: no sh at <path>`; the guide documents both that string and the prerequisite snippet's `STOP: no Git sh.exe found`. `test_missing_sh_exits_1` re-runs it against a nonexistent `-Sh`: exit **1**, stderr names `exit 1`, `no sh at` and the missing path, and **no install record** is written. |
| 20 | Destination collision | Asserted in `test_validator.py` (the 20/22/23/24/25/41/42/43 group). |
| 21 | Unsafe or missing source path | The v1 record's AC-07 (CASE evidence; candidate `534d6bbf`, pin `ffb040c7`) and now asserted end-to-end by `scripts/tests/test_starter_refusals.py` (exit 21). |
| 22 | Startup-file conflict | Asserted in `test_validator.py`. |
| 23 | Unsafe destination path | Asserted in `test_validator.py`. |
| 24 | Install record path cannot be used | Asserted in `test_validator.py`. |
| 25 | Record could not be written atomically | Asserted in `test_validator.py`. |
| 30 | Closure, count or eval-material failure | The v1 record's AC-06 and now asserted by `scripts/tests/test_starter_refusals.py` (an empty `evals/` directory reaches P7's exit 30). |
| 31 | Pin or byte mismatch | The v1 record's AC-09 (CASE `pin-mismatch`); it is not in the test_validator group. |
| 32 | Missing sibling dependency | **PROVED UNREACHABLE — static corpus-closure proof** (guide §7.2; P8 item 4). `TestSiblingClosure` (#1288, `615fd30b`) asserts all 41 packaged skill files are closed over the 20 packaged skills, that the exit-32 Stop-Step follows the aggregate and pin-count checks, and mutates a referenced sibling to prove non-vacuity. **Static: it does not execute 32**; the module is manual-only (no CI job runs it). |
| 40 | Wrong repository role | The v1 record's AC-12, #1259's text change, and now asserted by `scripts/tests/test_starter_refusals.py` (the P1 block exits 40 on a four-landmark target). |
| 41 | Owner record missing | Asserted in `test_validator.py`. |
| 42 | Commit identity missing or owner-matching | Asserted in `test_validator.py`. |
| 43 | Install mode or owner authorization not stated | Asserted in `test_validator.py`. |

## 2. Interruption

The earlier transition record holds three real suspend-and-kill runs — **K1** (kill at the 40/41 boundary, rerun exits 0), **K1b** (the same kill, then a divergent partial; rerun 31) and **K2** (kill during the P9 record write; no record at the declared path, rerun 0). They ran at head `701ebc7c`, pin `ffb040c7`, on the earlier 39→41 transition. The record is PROPOSED and its §9 says W7 was not performed.

**The 53-file interruption cases are now executed** by `scripts/tests/test_starter_interruption.py` (T-I1: kill between row 40 and row 41, rerun exits 0 and completes; T-I2: the same kill plus one rewritten skill file, rerun exits 31; T-I3: kill in the P9 temp→rename window, no record, rerun exits 0). The K runs above remain the older 39→41 history; the new module drives the current 53-file pin through `scripts/tests/starter_interrupt.py` and records each result — or its declared SKIP/UNRUN — in `starter-interruption-2026-12-05.md`.

## 3. Checks that were run and passed

- **Guard exit literals 0/10/2/3:** checked by a one-off probe against `tools/aegis_guard/cli.py`; they are **not pinned by a test** — the suite uses the `cli.EXIT_*` constants, so a literal drift would not be caught.
- **Tracked-tree no-hooks scan:** 0 active hook surfaces in the checkout; this is a source-tree claim only, not a host-level guarantee.
- **Adopt → edit → unadopt unrelated-file survival:** `src/keep.txt` stayed byte-identical; 61 adopt tests pass.
- **Refusal tests:** `scripts/tests/test_starter_refusals.py` executes 21, 30 and 40 wherever pwsh 7, git, sh and the pinned commit are available; it prints SKIP otherwise. 32 is proved unreachable by corpus closure (static, not executed); interruption is executed by `scripts/tests/test_starter_interruption.py` (three cases, manual-only, no CI job runs it), with the run record in `starter-interruption-2026-12-05.md`; a host without pwsh 7, git, sh or the pinned commit prints SKIP with the reason, never a pass.

## 4. Limits

- This is a coverage record; the corpus-closure proof is test code (#1288) and it does not execute 32.
- The 53-file cases remain **UNRUN** where stated above, and the 32 result is a **static proof, not an execution**; the v1 evidence is for the earlier 39→41 package, not the current pin.
- No readiness, J1, usability or delivery claim follows.

## 5. Sources (in-repo)

- `docs/consumer-starter-package.md` §7.2 and the P1/exit-1 text.
- `docs/evidence/consumer-readiness/local-starter-v1.md` — the v1 record: AC-01, AC-06, AC-07, AC-09 and AC-12 (codes 21, 30, 31, 40).
- `docs/evidence/consumer-readiness/local-starter-transition-current-head-v1.md` — K1/K1b/K2, head `701ebc7c`, pin `ffb040c7`.
- `tools/aegis_guard/cli.py`; `scripts/tests/test_validator.py`; the adopt test suite.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
