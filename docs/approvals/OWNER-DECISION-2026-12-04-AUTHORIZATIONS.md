# Owner authorizations recorded — 2026-12-04

**Status: a disclaimed recording, not a grant.** This page records two decisions the owner took in chat on 2026-12-04, so that the merged changes they authorized are no longer missing a record. It creates no new authority, and where it and the [approval register](APPROVAL_REGISTER.md) differ, the register governs. **The approval register is unchanged and authoritative; this page cures no missing approval and creates no register entry.**

**Source.** 2026-12-04, in the session: the owner was asked "Everything left in the consumer-experience backlog needs a decision or a credential from you. Which should I take? (Pick any; skip to leave it parked.)" and selected two of the five offered options, quoted verbatim below: **"Feedback text fixes (ai-agentic)"** (described as "Approve editing the orchestrator/AGENTS text for recommendation-first, plain words, progress line, exact user words — behaviour-level instructions, so the gate requires your line.") and **"Missing-dependency live case"** (described as "Authorize authoring one live case so the missing-dependencies area can be measured."). The selections are the authorizing act; the conversation — not this page — is the source. **No transcript file exists:** the quotes are recorded here as captured in-session and are **unverified against a transcript**, under the register's chat-instruction convention that a current direct instruction is valid source evidence before transcription. **Precedence:** these selections predate the merges they cover (#1268 merged at 06:49:28Z and #1269 at 07:23:09Z on 2026-12-04), so the authorization precedes the changes it covers.

## A1 — ai-agentic feedback text fixes

**Quoted selection:** "Feedback text fixes (ai-agentic)".

**Covered change:** merged as **#1268** (head `494e6ed3`, merge `1633a908`): `.claude/skills/project-orchestrator/SKILL.md`, its new `references/answer-shape.md`, and the refreshed `tools/skills-manifest.json`.

**Scope:** the six answer-shape rules and the manifest refresh needed to keep `validate-skills` and T36 green.

**Not covered:** any other skill or agent instruction; any future ai-agentic change; any behaviour or tool-grant change beyond the six rules.

## A2 — pilot-B missing-dependency live case

**Quoted selection:** "Missing-dependency live case".

**Covered change:** merged as **#1269** (head `a357809c`, merge `c0a35966`): `tools/behavioral_eval_runner/live/pilot-b/` — README, manifest and one authored case.

**One-time, one head, spent.** It authorizes no future protected-path change and no live run; the case remains `runnable: false` until a gate names pilot-b and provider keys exist.

### Merge mechanism — not owner-authorized

The gate-guard **manual-review exception** at the #1269 merge was exercised under an **unverified interpretation of A2**, not under A2 itself: **A2 does not authorize the merge mechanism.** The owner's words cover **authoring the case**, not the merge mechanism. That step is recorded as an **interpretation** and is **unverified by explicit owner wording**; D131 records the same interpretation.

## Ledger status

**D131** in the [reconciliation record](../reconciliation/step-0-reconciliation-v4.md) names this file and records the same interpretation. **Append-only:** this page adds no coverage snapshot and no `rows_sha256` binding, because it records decisions rather than a coverage row; the D-list entry is the append-only ledger record. D130 is unused: it was reserved by the withdrawn FP-1 amendment package at `_A/evidence/workflow-fast-path-2026-12-04/WITHDRAWN.md`, so the list continues at D131.

**No approval, merge authority, CI-green claim, consumer change or readiness claim is created by this page.**

## What this page does not do

1. It grants no future authority.
2. It does not retroactively bless the process deviations recorded in the retro audit (the undocumented fast path); those stay disclosed.
3. It does not claim CI was green where it was not: `gate-guard` failed on #1269 and was merged under the manual-review exception this page records.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
