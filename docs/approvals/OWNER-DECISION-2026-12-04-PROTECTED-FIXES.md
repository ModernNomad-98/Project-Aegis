# Owner authorization recorded — protected-path fixes, 2026-12-04

**Status: a disclaimed recording, not a grant.** It records a decision the owner took in chat on 2026-12-04 so the change it authorizes is not missing a record. It creates no future authority; where it and the [approval register](APPROVAL_REGISTER.md) differ, the register governs, and **no register entry is created**.

**Source — the request and the reply, quoted together.** The lead asked, in the list of remaining owner items: **"protected path (`tools/`): one new one-time exception for the pilot-B note fix and the TECH-07 defects — A2 is spent and says so"**. The owner replied: **"protected-path fixes - authorized"**. Read together, the authorization covers the one-time exception the request asked for; it does not, by itself, name a merge mechanism, and the paragraph below separates the two.

## What this authorizes

**One change, one head, spent.** A single pull request that corrects two records under the protected `tools/behavioral_eval_runner/` path:

1. `live/pilot-b/manifest.json` — the `dataset_digest_note` named the superseded head `65ad3e98`, which is not in merged history; corrected to the case commit `a357809c` (merged as `c0a35966`).
2. `live/pilot-b/README.md` — the claim that an inventory grep across all 20 Pilot A prompts found no missing-dependency scenario is not literally reproducible (pilot-a-09 contains "missing rows"); replaced with the accurate statement.

**On the gate-guard exception.** `tools/behavioral_eval_runner/` is a protected path, so the merge will show `gate-guard` failed. The owner's reply authorizes the corrections; whether it also authorizes the manual-review merge is **not stated in owner wording**. The lead's request framed the exception as part of the fix; this record relies on that framing for nothing. **The merge is UNRUN** — unconditionally — until the owner states explicit wording naming the failed `gate-guard` check and the head. No reviewer may substitute for that wording.

## What it does not cover

- Any other protected-path change, including the TECH-07 code fixes (still open).
- Any future change under `tools/`, `scripts/`, `.claude/`, `.github/` or other protected paths.
- Any live run; pilot-b stays `runnable: false` until a gate names it and provider keys exist.

**Ledger:** D132 in the [reconciliation record](../reconciliation/step-0-reconciliation-v4.md) names this file.

**No approval, merge authority, CI-green claim, consumer change or readiness claim is created by this page.**

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
