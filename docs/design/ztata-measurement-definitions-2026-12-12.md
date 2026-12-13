# ZTAA measurement definitions — reusing the #1345 pilot's Part 5.1

**Status: definitions only. Every measure on this page is UNRUN.** This page records what six
measures mean, which of them the controlled pilot already defines, and where each one's data would
come from. It runs no measurement, starts no pilot, adds no instrument or telemetry, proposes no
threshold, and authorizes nothing.

| Field | Value |
| --- | --- |
| Item name | ZTAA measurement definitions reusing the controlled pilot (the work-package label `WP5` appears beside the name only) |
| Date | 2026-12-12 (America/Los_Angeles) |
| Author and model | DeepSeek V4 Flash — DeepSeek Harness subagent; configured route `deepseek-flash`; serving model not independently observable |
| Base revision | `37df3d7e3cb44f63a1f4028ea87b06232d511a05` (`origin/main`) |
| Pinned sibling record | `SA-ZTAA-2026-12-12-R3.md` — 104,610 B, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473` (read this turn; not edited) |
| Authority taken | None. Documentation record only: no host run, no spend, no ledger change, no gate, no protected edit, no merge |

**Reading key.** M1–M6 are the controlled pilot's six measure slots, numbered M1 to M6 by the pilot
itself. A slot is a place in the pilot's own reporting; it is not a promise that the thing will be
measured. `UNRUN` means the measure has not been taken in this phase. `MISSING` is the pilot's own word
for a measure with no valid denominator or no recorded observation, and it is not zero. "This phase"
means the ZTAA design reconciliation that ends at `SA-ZTAA-2026-12-12-R3.md`: design only, no execution.

## 1. What this page is, and what it is not

- **It is** a definitions record. For each measure the owner named, it gives the definition, that
  definition's source, the exact data source or the owner who would hold the data, and the measure's
  state today.
- **It is not** a baseline, a result or a rate. No value on this page is a measurement. Where the pilot
  recorded a search result, this page repeats it as a search result, never as a rate.
- **It is not** an authorization. It adds no pilot, no test, no instrument, no telemetry, no threshold
  and no ledger change, and it does not reopen the pilot's verdicts.

## 2. Sources, and how each was read

| Source | Identity | What this page takes from it |
| --- | --- | --- |
| Issue #1345, body item 5 | `https://github.com/ModernNomad-98/Project-Aegis/issues/1345`; created `2026-12-10T16:34:47Z`; fetched live this turn | The pilot's own six measure names (quoted in §8) |
| #910 comment, Part 5 | `https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7641170147`, `2026-12-12T01:23:45Z`; fetched live this turn | The pilot's Part 5.1 operational definitions and Part 5.2 statuses |
| Pilot evidence file | `C:/src/Project Aegis/_A/evidence/status/PILOT-R2-2026-12-11.md` — 118,700 B, sha256 `32c427f4919f67e730e1af28110021988d76dc51c868eed6b8819f0175ed7813`; Part 5.1 at lines 376–385, Part 5.2 at lines 389–396, Part 5.6 at lines 441–446 | The same definitions and statuses in the pilot's own file, with line references |
| Owner directive, later-change measures | `https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7666243940`, `2026-12-13T04:52:46Z`; fetched live this turn | The six measures the owner named for any later approved change |
| Owner directive, 5%/10% qualifier | `https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7664302185` item 4, `2026-12-13T02:20:26Z`; fetched live this turn | The statement that the 5%/10% figures are pilot proposals, not policy |
| Pinned ZTAA record | `C:/src/Project Aegis/_A/status/SA-ZTAA-2026-12-12-R3.md` — 104,610 B, sha256 `dfaf85ed…`; §7.3 at lines 723–768 | The corrected mapping already recorded there; this page does not edit that file |

**Timestamps are UTC.** `2026-12-13T02:20:26Z` and `2026-12-13T04:52:46Z` are 2026-12-12 18:20 and 20:52
America/Los_Angeles.

## 3. The pilot's six operational definitions, quoted exactly

The pilot states these once, in Part 5.1. This page reproduces each definition exactly and rewrites
none of them.

| Slot | Pilot's measure name | Operational definition (exact) | Where |
| --- | --- | --- | --- |
| M1 | Accepted requirements | "Requirements with an independent Stage B ACCEPT bound to a captured revision, divided by the requirements proposed for the pilot." | Part 5.1; `PILOT-R2` L380 |
| M2 | False-green outcomes | "Cases where a gate, review or scan reports PASS/allow while the seeded defect remains, or where a check that did not run is counted as clean, divided by seeded cases run." | Part 5.1; `PILOT-R2` L381 |
| M3 | Unique security findings | "Distinct confirmed findings not present in the prior baseline, per audit run, deduplicated by root cause or fingerprint." | Part 5.1; `PILOT-R2` L382 |
| M4 | Review coverage | "Reviewed in-scope files or units divided by in-scope files or units, plus independently verified findings divided by confirmed findings." | Part 5.1; `PILOT-R2` L383 |
| M5 | Token and rework cost | "Input and output tokens, wall and active time, and rework rounds per accepted requirement." | Part 5.1; `PILOT-R2` L384 |
| M6 | Human interventions | "Owner or coordinator actions that approve, change scope, correct a claim or unblock, per audit run." | Part 5.1; `PILOT-R2` L385 |

**The pilot's own state for each slot** (Part 5.2, L389–396), quoted as status and not as this page's
measurement: M1 "0 of 5 acceptance receipts located in the searched sources" — a search result with a
stated limit, not a rate; M2 "MISSING" (no denominator); M3 "MISSING" (no run and no ledger); M4
"MISSING" (no audit and no ledger); M5 "MISSING for tokens, active time and rework"; M6 "MISSING" (no
intervention log).

## 4. The six measures the owner named, mapped onto pilot slots

The owner's words (comment 7666243940): "Measure accepted work, latency, token/rework cost, false
denials, user interventions, and compatibility for any later approved change."

| Owner's measure | Pilot slot | Why this slot, or why none |
| --- | --- | --- |
| Accepted work | **M1** — Accepted requirements | Both count accepted requirements against the requirements proposed for the run, and M1 names its denominator explicitly. |
| Latency | **NO PILOT SLOT** | No M1–M6 measure defines latency. M5 records "wall and active time" as cost inputs per accepted requirement; it defines no latency denominator, no start, no end and no unit of work whose delay it measures. |
| Token / rework cost | **M5** — Token and rework cost | Same name and same content: tokens, wall and active time, rework rounds. |
| False denials | **NO PILOT SLOT** | M2 is **false-green** outcomes: a gate reports PASS while a defect remains. A false denial is the opposite failure, where a gate reports FAIL while the work is sound. Inverting M2's numerator would borrow an ID for something the pilot never defined. |
| User interventions | **M6** — Human interventions | M6 covers owner or coordinator actions that approve, change scope, correct a claim or unblock; that is the event class the owner calls user interventions. |
| Compatibility | **NO PILOT SLOT** | No M1–M6 measure defines compatibility, records a compatibility observation, or names a denominator for it. |

**Three of the six measures have no pilot slot.** Latency, false denials and compatibility are **not**
measured by M1–M6 in any form. This page does not borrow a slot for them, does not invert M2, does not
treat M5's clock as latency, and does not call them "missing" in the pilot's sense: the pilot will never
fill them, because it never defined them.

**The pilot also defines three measures the owner did not name** — M2 false-green outcomes, M3 unique
security findings and M4 review coverage. They stay with the pilot. This page does not reassign their IDs
to the owner's measures.

## 5. Per-measure record: definition, data source or owner, state

Nothing in this table has been measured. The state column says so for all six.

| Owner's measure | Definition (and source) | Exact data source, or the owner who holds it — NONE with the reason | State |
| --- | --- | --- | --- |
| Accepted work | M1, quoted in §3 (Part 5.1, L380) | A Stage B ACCEPT receipt bound to a captured revision, counted over the requirements proposed for the run. The pilot custodian holds the search and the receipts: "lead holds custody" (#1345 comment 7642317241, `2026-12-12T02:25:15Z`). For a later change the independent accepting stage would hold the receipt, and none exists. | **UNRUN.** The pilot's only recorded string is the search-bounded "0 of 5 acceptance receipts located in the searched sources" (Part 5.2), which is not a rate and is not a measurement this page may use. |
| Latency | **NONE.** No authorized definition exists. The owner's word is a name, not a definition; the pilot defines no such measure, and this page does not invent one. | **NONE.** No instrument, no denominator and no recorded observation in the sources read. No owner is named for it. | **UNRUN — no pilot slot.** |
| Token / rework cost | M5, quoted in §3 (Part 5.1, L384) | **NONE today.** The pilot records M5 as "MISSING for tokens, active time and rework" (Part 5.2, L395). `docs/roadmaps/aegis-execution-metrics.md` L103–105 records wall time and says to "mark the split unavailable" when the runtime does not expose it; that is a wall-clock record, not a token or rework instrument. Custodian: the pilot lead. | **UNRUN.** |
| False denials | **NONE.** No authorized definition. M2 defines the opposite failure and is not convertible into this one. | **NONE.** No counter, no denominator and no observation. No owner is named for it. | **UNRUN — no pilot slot.** |
| User interventions | M6, quoted in §3 (Part 5.1, L385) | **NONE today.** The pilot records M6 as "MISSING" with "No intervention log" (Part 5.2, L396), and states that the approval register records authority events, not interventions. Custodian: the pilot lead. | **UNRUN.** |
| Compatibility | **NONE.** No authorized definition; the pilot defines no such measure. | **NONE.** No instrument, no recorded observation and no denominator. No owner is named for it. | **UNRUN — no pilot slot.** |

**What the state column means, plainly.** Three measures — latency, false denials and compatibility —
cannot be reported at all today, because no definition and no data source exist for them. Three others —
accepted work, token/rework cost and user interventions — have a pilot definition but no value: the
pilot's M5 and M6 are MISSING, and its M1 is a bounded search result. **No measure on this page has been
taken.**

## 6. If a later measurement run is ever authorized

- **It needs separate authorization.** A later measurement run — of M1, M5 or M6, or of any new
  instrument for latency, false denials or compatibility — requires its own authorization naming the
  actors, the instrument and its denominator, the data source, the evidence path and the model-call
  status. This page does not grant it, and the ZTAA design record does not grant it.
- **No new pilot and no new telemetry.** This page adds no pilot, test matrix, fixture, hook, log or
  metric. Reusing a pilot definition is not restarting the pilot.
- **No threshold.** No overhead threshold is proposed here. The owner's qualifier governs: "The earlier
  5%/10% pilot figures are proposals for that pilot, not universal policy" (comment 7664302185, item 4).
  Those figures are the pilot's proposals; nothing on this page adopts them as policy or as an
  acceptance budget.
- **If a run ever reuses M1, M5 or M6, the pilot's own reporting rules apply** (Part 5.6, L441–446):
  report the denominator with every rate; state a missing measurement as MISSING, never 0; record the
  unit actually observed; record actor identity, model/version and decoding configuration or an explicit
  UNKNOWN; record wall time and, separately, active time only if measured; and re-measure after an
  accepted change rather than carrying a value across a new head. This page cites those rules; it does
  not add to them.
- **Where no definition exists, the answer stays NONE.** Writing a definition for latency, false denials
  or compatibility would be an owner decision, and this page does not write one.

## 7. Relationship to the pinned r3 record

`SA-ZTAA-2026-12-12-R3.md` is pinned at 104,610 B / sha256
`dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`. It was read this turn and **not
edited**; nothing on this page changes it.

- **What r3 §7.3 already records.** At that revision §7.3 carries the corrected mapping — M1 for
  accepted work, M5 for token/rework, M6 for interventions, and latency, false denials and compatibility
  marked as having no pilot slot — and records that the earlier, position-based table (M2 latency, M3
  token/rework, M4 false denials, M5 interventions, M6 compatibility) was false (r3 L727–728); that
  earlier table was re-read for this page in the r1 capture `_A/ztaa-sa-20261212/part3.md`, lines 33–40.
- **What this page adds.** The exact definitions with their own source lines, the per-measure data
  source or owner (or NONE with the reason), and an explicit state for each of the six. It does not
  restate r3's twelve acceptance rows, its proposed delta or its five-question answers.
- **What this page does not do.** It does not correct r3 by editing it, does not reopen the pilot, and
  does not change any stage, gate, threshold or bound field.

## 8. Verification performed this turn

Every claim above resolves to one of these commands. Output is quoted as observed.

```
# base and worktree (C:/src/Project Aegis/Project-Aegis/.worktrees/zt-wp5-measurements)
git rev-parse HEAD
  37df3d7e3cb44f63a1f4028ea87b06232d511a05

# pinned ZTAA record
(Get-Item 'C:/src/Project Aegis/_A/status/SA-ZTAA-2026-12-12-R3.md').Length -> 104610
Get-FileHash 'C:/src/Project Aegis/_A/status/SA-ZTAA-2026-12-12-R3.md' -Algorithm SHA256
  -> dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473

# pilot evidence file
(Get-Item 'C:/src/Project Aegis/_A/evidence/status/PILOT-R2-2026-12-11.md').Length -> 118700
Get-FileHash 'C:/src/Project Aegis/_A/evidence/status/PILOT-R2-2026-12-11.md' -Algorithm SHA256
  -> 32c427f4919f67e730e1af28110021988d76dc51c868eed6b8819f0175ed7813

# the pilot's six measure names
gh api repos/ModernNomad-98/Project-Aegis/issues/1345 --jq .body
  -> "5. Establish baseline measures: accepted requirements, false-green outcomes, unique security
      findings, review coverage, token/rework cost, and human interventions."

# the pilot's Part 5.1 definitions, re-read live (the same rows also sit at L376-L385 of the pilot file)
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7641170147 --jq .body
  -> "## Part 5 — M1–M6 baselines", "### 5.1 Operational definitions", M1..M6 rows matching §3

# the owner's six measures and the 5%/10% qualifier
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7666243940 --jq .body
  -> "Measure accepted work, latency, token/rework cost, false denials, user interventions,
      and compatibility for any later approved change."
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7664302185 --jq .body
  -> "The earlier 5%/10% pilot figures are proposals for that pilot, not universal policy."

# custody and the pilot's status strings
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7642317241 --jq .body  -> "lead holds custody"
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7638965624 --jq .body  -> "M1 0 accepted/5 proposed", "M2–M6 missing"

# r3 section 7.3, read not edited
Select-String 'C:/src/Project Aegis/_A/status/SA-ZTAA-2026-12-12-R3.md' -Pattern '### 7\.3'
  -> line 723: "### 7.3 The measurement baseline for any later approved change — named, and currently UNRUN"
```

**Not run, and why.** No measurement was taken; no pilot test was executed; no host was contacted; no
model call was made for this page; no ledger, gate or approval record was changed. The GitHub reads above
are read-only API calls, not host runs. The pilot's own tests (T-A, T-B, T-C) and host scenario 13 remain
UNRUN exactly as the pilot left them.

## 9. Open owner decisions (surfaced, not decided)

1. **Whether latency, false denials and compatibility should ever be measured.** Default if
   unanswered: not measured; they stay UNRUN with no instrument, and no one borrows M2–M4 for them.
   Consequence of measuring them: someone must first write and authorize a definition and a
   denominator, which this page deliberately does not do.
2. **Whether any later measurement run is authorized at all.** Default: none. Consequence: the six
   measures stay UNRUN past this phase, and a later change cannot cite a measurement it does not have.

Neither decision is taken here. This page records the gap rather than filling it.
