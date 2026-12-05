# Gated live configuration templates

This directory holds the JSON runtime configuration templates for the gated
Behavioral Eval Runner (BER) live package. A template is a *setting record*, not
a bill: the package validates it, the committed owner gate bounds it, and the
cost meter enforces the smallest of the config ceiling, the gate ceiling and the
provider cap in integer cents before every call.

## The templates

| File | Used by | Spend class | `max_output_tokens` | Ceiling | Shape |
| --- | --- | --- | --- | --- | --- |
| `dry-run-config.json` | `live-dry-run` (synthetic gate, mock transport) | build-only / no-spend | 512 | 15000 cents | 20 cases x 2 arms x 3 runs x 2 vendors |
| `pilot-a-live-config.json` | `eval-run` full Pilot A dispatch | live | 16384 | 12000 cents | 20 cases x 2 arms x 3 runs x 2 vendors |
| `pilot-a-smoke-config.json` | `eval-smoke` single-case gate | live | 16384 | 200 cents ($2.00 hard cap) | one case, one arm, one run, one vendor |
| `pilot-a-trial-config.json` | bounded trial template (owner-approved) | live | 16384 | 12000 cents | 20 cases x 2 arms x 1 run x 2 vendors (workflow narrows) |

The single-case smoke template's output cap is **16384**, re-adopted by the owner on
**2026-12-04** so the smoke exercises the same budget the trial requires and the
`eval-run` gate can accept its proof. It was **4096** from the owner's 2026-11-10 line
("authorize the smoke-config change to max_output_tokens 4096 and one final bounded
attempt"), a value that did produce the first citable live smoke; 16,384 had never
produced a successful live smoke before this re-adoption — the two 2026-11-10 runs
that used it halted pre-judge, one with HTTP 400 — so the first dispatch at 16384 is
the acceptance test. The full-live and trial templates already use 16384.

## Build-only and live settings are different classes

A template authored for a build-only or dry-run package has **never** had its
spend-affecting values reviewed as live settings. The 2026-10-30 Pilot A
failure is the proof: the first live dispatch reused the build-only
`dry-run-config.json` with `max_output_tokens` 512, the subject response was
truncated at the provider stop reason, and the run halted fail-closed after one
call ($0.08). Preflight made no call by design, so it could not catch this.

Two independent guards now fail closed before any credential is resolved or any
call is reserved (`live/pipeline.py`):

1. a live verb refuses the build-only dry-run template **by resolved path and by
   the `dry-run-config.json` filename** (`DRY_RUN_CONFIG_REFUSED`);
2. a live verb refuses any config whose `max_output_tokens` is below
   `MIN_LIVE_MAX_OUTPUT_TOKENS` = 4096 (`LIVE_OUTPUT_TOKENS_TOO_LOW`). The floor
   also catches a renamed or staged copy of a build-only template.

## Required live-setting review before the first live dispatch

Any file merged under a build-only/no-spend label and later referenced by a live
dispatch must receive a fresh **live-setting review** before that first dispatch.
Preflight does not satisfy this review, because preflight makes no call.

A review record must contain:

- the named reviewer (a fresh independent reviewer, not the author);
- the review date and the exact 40-character candidate head SHA;
- every reviewed config path with its sha256 and its source class;
- an explicit **PASS or REVISE on each spend-affecting value**, never a single
  overall PASS;
- the reasoning that binds the values to the unchanged owner caps;
- the reviewer signature/disposition.

The spend-affecting values are:

`spend_ceiling_cents`, `max_output_tokens`, `runs_per_case`, `subject_vendors`
(the number of billed subject routes), `max_input_bytes`,
`request_timeout_seconds`, the `judge_allowlist` entries (which vendor/model is
allowed to be billed as a judge), and the pinned model/price table the config
round-trips against (`price_table`, `owner_limits`) — the owner-approved 2026-10-31
pricing repair pins the documented standard rates (anthropic 200/1000, openai
1000/5000 cents per MTok) as the conservative reservation basis.

## Required gate before a full Pilot A dispatch

`eval-smoke` (`.github/workflows/eval-smoke.yml`, `workflow_dispatch` only) runs
exactly one subject call and one judge call on one committed case, hard-capped
at 200 integer cents ($2.00) inside the unchanged 12,000-cent aggregate, and
publishes a proof artifact only when the judge finishes
(judge terminal finish reason recorded in the run evidence). A full Pilot A
`eval-run` dispatch is required to run only after `eval-smoke` passed on the
same exact head; the full dispatch refuses when no passing proof at that head
exists.

