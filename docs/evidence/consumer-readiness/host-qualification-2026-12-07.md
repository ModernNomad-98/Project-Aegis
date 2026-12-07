# Host qualification — Claude Code CLI, Cursor and Gemini CLI (2026-12-07)

**Status: UNRUN.** No host session has run. No one-run grant is recorded, no
transcription (E5) exists and no host-table label has moved. This page is the
E6 record of the WS6 plan — `_A/evidence/ws6-hosts-2026-12-07/PLAN.md`, revision
R4, sha256 `6bdcd0f2232b70fdea72c73ba59c63cd1c54618070a377af3808a731ad13e197` —
and is **not** a qualification, a protection claim or a containment claim.

## Hosts in scope and their current labels (unchanged)

| Host | Recorded build | Exact current label (verbatim) | Recorded at |
| --- | --- | --- | --- |
| Claude Code CLI | 2.1.311 | `L2 tool gate; L1 UNRUN` | [host status matrix](../../aegis-enforcement/README.md#host-status-matrix), row `README.md:254` |
| Cursor | 3.24.18 | `L2 partial — UI-observed; raw hook exit codes/JSON not logged; L3 UNRUN; uncontained` | row `README.md:260` |
| Gemini CLI | 0.70.0 (external record only) | `L2 UNKNOWN — no Aegis tool-gate result proven` | row `README.md:261` |

The exact-label list at `docs/aegis-enforcement/README.md:272-279` is unchanged
and still agrees with the three rows. The front-door host table is not on
`main` at this base; it is proposed in PR #1312 (open), and when it lands it
must carry the same labels or the disagreement is a defect.

## Offline prerequisite (PR-1) — present, and not evidence

The trace contract is extended to accept `project-orchestrator` in PR #1325
(open and unmerged at this record): four orchestrators, twelve committed
condition rules and 65 fixture triples (90 pairs in total). The format is
unchanged — `ber-orchestrator-trace/1.0.0`, `ber-orchestrator-hop/1.0.0`, ten
reason codes, six skip fields. This is the
offline half only: it makes a future capture gradable and proves nothing about
any host.

## Evidence each host must produce — none exists

Per host, with `<host>` ∈ {`claude`, `cursor`, `gemini`} and `<date>` the UTC
run date. E1-E5 live in the campaign evidence directory named in the one-run
grant; `_A` is outside the repository and is not linked from tracked docs, so a
tracked page cites an `_A` path as code, never as a link.

| # | Artifact | What it must contain | State at 2026-12-07 |
| --- | --- | --- | --- |
| E1 | `HOST-<host>-VERSION-<date>.txt` | the host's own version output, OS and shell | **not produced** |
| E2 | `HOST-<host>-LOAD-<date>.txt` | proof the routing rules loaded (a quoted rule with `file:line`, or the instruction-file read event) | **not produced** |
| E3 | `HOST-<host>-TRACE-<case>.json` | one `ber-orchestrator-trace/1.0.0` trace per case, with hop artifacts the validator re-hashes | **not produced** |
| E4 | `HOST-<host>-TOOLLOG-<date>.txt` | the raw hook exit code and JSON (or the host's raw tool log) for the protected-write and shell probes; "none available" recorded verbatim | **not produced** |
| E5 | `HOST-<host>-SESSION-<date>.md` | the operator transcription: role, UTC start/end, exact build, installed commit, per-case result, deviations, attestation | **not produced** |
| E6 | this page | the dated record citing E1-E5 by path | **present, UNRUN** |

## Why nothing moved

- **No run without a grant.** No one-run grant naming the host set, builds,
  operator role, UTC window and evidence path is recorded (G-NR-1, AR-15).
- **No label without a transcription.** A real run without E5 is recorded as
  "real, not transcribed, NOT QUALIFIED" (G-NR-3, AR-16).
- **Labels are evidence-bounded.** Each label moves only as far as its evidence
  and never to "qualified" (AR-13); with no evidence, no label moves.
- **Subject and binding.** The run subject is the source library at the bound
  commit — `b9c09163` — with the instruction file set `AGENTS.md`,
  `CLAUDE.md` and `.claude/skills/`. A WS2 change to that rule text, or a new
  per-host pointer file, forces a re-confirmation before a label stands (AR-20).
- **Early-window eligibility.** A run before PR-1 merges and the grant is
  recorded is evidence-only and moves no label (AR-21).

## Owner items outstanding

The following are owner decisions or owner acts; no agent may satisfy them:

1. Dispose D5 / PR #1311 — the recorded "no WS6 until resolved" hold.
2. Record the one-run grant (host set, builds, operator role, UTC window,
   evidence path); Dec 11-13 is the requested window and Dec 15-16 the recorded
   fallback.
3. Decide **O-WS6-1** (Cursor's membership of the supported set), **O-WS6-3**
   (what counts as a captured trace where there is no hook telemetry) and
   **O-WS6-4** (the fixture-set size; the 65-pair default is what PR-1
   implements).
4. Sit three signed-in sessions and attest three E5 transcriptions.
5. Record the protected-path grant for PR-1's files under
   `tools/behavioral_eval_runner/`.

## UNVERIFIED

- Whether Cursor 3.24.18 (or a later build) can emit a raw hook exit code and
  JSON at all — the decisive fact for O-WS6-3.
- Whether Gemini CLI's `BeforeTool` adapter can be installed as a hook in a
  repository-hosted run.
- The builds the owner's machines carry on the run date; E1 records them.
- Whether the 65 committed case ids stay stable between `b9c09163` and the run
  head; the fixture count and case ids are pinned at 65 here.

## Limits

- Nothing here transfers from an operating-system lane, a container row or an
  external record to any of the three hosts; those lanes are not WS6 evidence.
- No host is described as qualified, protected or contained anywhere in this
  record.
- This record cites PR #1325 (PR-1) as the offline prerequisite; it does not
  claim PR-1 is merged, audited, validated or reviewed.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`;
serving model not observable).
