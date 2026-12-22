# ZTAA measurement definitions — the #1345 pilot's six, and the three it does not define

**Status: definitions only. Every measure the owner named is UNRUN.** This page records what the six
measures mean, which definitions the controlled pilot already supplies and which this page writes, and
where each one's data would come from or who owns it. It runs no measurement, starts no pilot, adds no
instrument or telemetry, proposes no threshold, and authorizes nothing.

| Field | Value |
| --- | --- |
| Item name | Zero Trust Agent Architecture (ZTAA) measurement definitions reusing the controlled pilot (the work-package label `WP5` appears beside the name only) |
| Date | 2026-12-12 (America/Los_Angeles; document date) |
| Author and model | DeepSeek V4 Flash — DeepSeek Harness subagent; configured route `deepseek-flash`; serving model not independently observable |
| Base revision | `37df3d7e3cb44f63a1f4028ea87b06232d511a05` (`origin/main`) |
| Pinned sibling record | `SA-ZTAA-2026-12-12-R3.md` — 104,610 B, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473` (re-read 2026-12-13T22:48Z; not edited) |
| Authority taken | None. Documentation record only: no host run, no spend, no ledger change, no gate, no protected edit, no merge |
| Source re-read as of | 2026-12-13T22:48Z (the re-reads recorded in §2) |

**Evidence access.** Records named under `_A/` live outside this repository in the untracked evidence
tree; their sizes and hashes are recorded here where given, but repository readers cannot verify those
files from this change.

**Reading key.** M1–M6 are the controlled pilot's six measure slots, numbered M1 to M6 by the pilot
itself. A slot is a place in the pilot's own reporting; it is not a promise that the thing will be
measured. `UNRUN` means the measure has not been taken in this phase; it is also the state of an unexecuted
compatibility row, and a matrix with no executed row is `UNRUN`, not `MISSING` (§4.1). `MISSING` is
the pilot's own word for a measure with no valid denominator or no recorded observation, and it is not
zero. The definitions written at §4.1 use the same `MISSING` convention: a window-level aggregate with
no eligible observation is `MISSING`, not a numeric value. "This phase" means the ZTAA design
reconciliation that ends at `SA-ZTAA-2026-12-12-R3.md`: design only, no execution.

## 1. What this page is, and what it is not

- **It is** a definitions record. For each of the six measures the owner named, it gives a definition
  and that definition's source, names an owner — Project Aegis maintainers for all six measures, with
  the pilot lead as custodian for the pilot on M1, M5 and M6 — and, where a record path is established,
  the record that would hold the data (open record-path questions are surfaced in §9 items 1 and 5),
  and states the measure's state today.
  Three of the six mapped definitions are the pilot's, quoted exactly; three — latency, false
  denials and compatibility — have no pilot slot and are written on this page as definitions only
  (§4.1). A definition is not a measurement: none of the six has been taken.
- **It is not** a baseline, a result or a rate. No value on this page is a measurement. Where the pilot
  recorded a search result, this page repeats it as a search result, never as a rate.
- **It is not** an authorization. It adds no pilot, no test, no instrument, no telemetry, no threshold
  and no ledger change, and it does not reopen the pilot's verdicts.

## 2. Sources, and how each was read

| Source | Identity | What this page takes from it |
| --- | --- | --- |
| Issue #1345, body item 5 | `https://github.com/ModernNomad-98/Project-Aegis/issues/1345`; created `2026-12-10T16:34:47Z`; re-read 2026-12-13T22:48Z | The pilot's own six measure names (quoted in §8) |
| #910 comment, Part 5 | `https://github.com/ModernNomad-98/Project-Aegis/issues/910#issuecomment-7641170147`, `2026-12-12T01:23:45Z`; re-read 2026-12-13T22:48Z | The pilot's Part 5.1 operational definitions and Part 5.2 statuses |
| Pilot evidence file | `_A/evidence/status/PILOT-R2-2026-12-11.md` — 118,700 B, sha256 `32c427f4919f67e730e1af28110021988d76dc51c868eed6b8819f0175ed7813`; Part 5.1 at lines 376–385, Part 5.2 at lines 389–396, Part 5.6 at lines 441–446 | The same definitions and statuses in the pilot's own file, with line references |
| Owner directive, later-change measures | `https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7666243940`, `2026-12-13T04:52:46Z`; re-read 2026-12-13T22:48Z | The six measures the owner named for any later approved change |
| Owner directive, 5%/10% qualifier | `https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7664302185` item 4, `2026-12-13T02:20:26Z`; re-read 2026-12-13T22:48Z | The statement that the 5%/10% figures are pilot proposals, not policy |
| Work-package brief and Stage C authorization | `https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667920916` (WP5: "Definitions only, each with an owner. No new pilot, no run, no new telemetry.") and `https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667918419` ("No host runs, ledger changes, or measurement runs are authorized."); both re-read 2026-12-13T22:48Z | The scope this page must meet: one definition and one owner for every measure the owner named, and no run |
| Pinned ZTAA record | `_A/status/SA-ZTAA-2026-12-12-R3.md` — 104,610 B, sha256 `dfaf85ed…`; §7.3 at lines 723–768 | The corrected mapping already recorded there; this page does not edit that file |

**Timestamps are UTC.** `2026-12-13T02:20:26Z` and `2026-12-13T04:52:46Z` are 2026-12-12 18:20 and 20:52
America/Los_Angeles; the source re-read `2026-12-13T22:48Z` is 2026-12-13 14:48 America/Los_Angeles, the
next Pacific day after the document date.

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
intervention log). The five proposed items are the five "Scope and sequence" items in #1345; the pilot
records this as a "not located" result, not a measured 0/5 acceptance rate and not proof that no receipt
exists elsewhere, because no Stage A plan or Stage B ACCEPT for #1345 was located in the sources
searched, the full `_A/evidence` tree was not recursed, and the search remains open (Part 5.2, L391).

## 4. The six measures the owner named, mapped onto pilot slots

The owner's words (comment 7666243940): "Measure accepted work, latency, token/rework cost, false
denials, user interventions, and compatibility for any later approved change."

| Owner's measure | Pilot slot | Why this slot, or why none |
| --- | --- | --- |
| Accepted work | **M1** — Accepted requirements | Both count accepted requirements against the requirements proposed for the pilot, and M1 names its denominator explicitly; a later approved change uses its own denominator under the explicit mapping described below. |
| Latency | **NO PILOT SLOT** | No M1–M6 measure defines latency. M5 records "wall and active time" as cost inputs per accepted requirement; it defines no latency denominator, no start, no end and no unit of work whose delay it measures. |
| Token / rework cost | **M5** — Token and rework cost | Same name and same content: tokens, wall and active time, rework rounds. |
| False denials | **NO PILOT SLOT** | M2 is **false-green** outcomes: a gate reports PASS while a defect remains. A false denial is the opposite failure, defined at §4.1: a refusal that would not have issued under the governing rule for that revision. Inverting M2's numerator would borrow an ID for something the pilot never defined. |
| User interventions | **M6** — Human interventions | M6 covers owner or coordinator actions that approve, change scope, correct a claim or unblock. Only owner or coordinator actions count: actions by any other user — a consumer, an outside contributor, a host operator — are outside M6, and this page defines no measure for them. |
| Compatibility | **NO PILOT SLOT** | No M1–M6 measure defines compatibility, records a compatibility observation, or names a denominator for it. |

**Three of the six measures have no pilot slot.** Latency, false denials and compatibility are **not**
measured by M1–M6 in any form. This page does not borrow a slot for them, does not invert M2, does not
treat M5's clock as latency, and does not call them "missing" in the pilot's sense: the pilot will never
fill them, because it never defined them.

**The pilot also defines three measures the owner did not name** — M2 false-green outcomes, M3 unique
security findings and M4 review coverage. They stay with the pilot. This page does not reassign their IDs
to the owner's measures.

**Pilot-scoped words do not carry over.** M1's "for the pilot", M5's "per accepted requirement" and
M6's "per audit run" remain pilot-only. Reusing those slots for a later approved change requires an
explicit mapping that names the slot, the change and captured revision, the accepting stage and
proposed-requirements denominator (M1), the accepted-requirement unit and
denominator (M5), the audit run (M6), and the instrument; without that mapping the later change needs
a new definition.
Pilot results do not transfer by reuse.

### 4.1 Definitions for the three measures with no pilot slot

A definition needs no pilot, no instrument and no run, so these three are defined here and stay
**UNRUN**. None borrows an M1–M6 slot. Each names its interval or comparison, its denominator, its
aggregation and its missing-value rule, so that a later authorized run has something exact to execute.
These definitions are this page's own; they are not the pilot's words and are not attributed to it.

**Latency — change latency, open to merge.** The observation is the "open to merge" interval that
`docs/roadmaps/aegis-execution-metrics.md` records per merged change: the observed time from a change's
first publication as a pull request to its merge into the default branch — the pull request's
`created_at` to the instant the change entered the default branch (the merge commit's committer
timestamp — a merge commit has more than one parent — or, where the integration creates no merge commit, such as
a squash or rebase merge, the pull request's `merged_at`; both UTC). The log records the resulting
interval and a "Merged at UTC" time, not the raw pull-request `created_at` per merge; that time is the
log's "Merged at UTC" column (header at `docs/roadmaps/aegis-execution-metrics.md` L149 at the base
revision named above; later tables use the same column name). It is recorded in UTC at whole-second
resolution, in the date/time form that table uses (for example `2026-09-28 15:31:48`,
`2026-09-30T02:45:51Z`, `September 25, 23:48:29`, or a time-only `11:50:53` whose date comes
from the surrounding section). The recorded
interval is authoritative for the measure; the raw pull-request timestamps are provenance only, and the
measure does not require `created_at` to be present. The merge instant of record for placement is the
recorded "Merged at UTC" time; a merge-commit committer timestamp or pull-request `merged_at` is
provenance for the recorded entry, not a substitute placement key or a reason to recompute the recorded
interval. One observation is one merged change's recorded interval. Each report states the as-of time
at which the default-branch history, pull-request records and log were read (it may be later than the
window's end); the window's counts, aggregates and exclusions use the records present at that time, and
a later report with a later as-of time applies the records as they then stand and restates the
window's counts, aggregates and exclusions. Report each recorded interval in hours and minutes,
showing seconds for an interval under one
minute, as display precision only; then, over a stated observation window whose start and end are
named, report the count `n`, the median, and the 90th percentile by nearest rank (`ceil(0.90 × n)` over
the ascending list). A record is inside the window when its "Merged at UTC" time is at or after the
window's start and before its end, compared at whole-second resolution. The median is the middle
interval of an odd `n` and, for an even `n`, the mean of the two middle recorded intervals; compute the
median and the 90th percentile in seconds from the recorded intervals and round each aggregate to the
nearest minute, a tie rounding up. Beside `n`, report the excluded counts by reason: merges with no
pull request, merged changes with a pull request and no log record, records with no recorded "open to
merge" interval, records whose recorded interval is malformed or negative, and pull requests still open
when the window closed. A merged change that fits more than one of the first four reasons is reported
once, under the first that applies. Records with no recorded "Merged at UTC" time
cannot be placed in a window and are reported in a separate `unattributed` count, outside every
window's excluded counts and denominator, and are never counted as zero; a record with no recorded
"Merged at UTC" time is reported in `unattributed` only, even where the change it records also fits a
window exclusion reason. The recorded "Merged at UTC" time is the only placement key for a log record:
a merge instant derived from the default-branch history or pull-request records links a change to the
record but does not substitute for the record's own "Merged at UTC" time. Where a derived merge instant
would place the change in a different window from the record's recorded "Merged at UTC" time, the
recorded time alone determines the record's window membership; the derived instant is not a second
placement key and creates no separate exclusion. The interval includes review,
CI, queueing and waiting: it is not active labor, not a throughput rate, and not a model, host or
request-response latency.
Denominator: every change merged to the default branch inside the window whose "open to merge" interval
is recorded. The changes merged to the default branch are enumerated from the
default branch's history and pull-request records, not from the log alone; the log supplies the
recorded interval and "Merged at UTC" time for the changes it contains. That enumeration identifies
the changes merged to the default branch and their exclusion reasons; for a log record, the recorded
"Merged at UTC" time determines its window membership, and a log record with no recorded "Merged at
UTC" time remains in `unattributed` and is not placed in a window by a history- or pull-request-derived
merge instant. A merge with no pull request, a
merged change with a pull request and no log record, or a record whose "open to merge" interval is
missing, malformed or negative, is excluded from the denominator, is reported by reason, and is never
counted as zero; the excluded reason is recorded on each excluded observation. A record with no
recorded "Merged at UTC" time is reported in the `unattributed` count and excluded from every window's
denominator. A
pull request still open when the window closes is reported **open** and is outside the denominator. A
window with no eligible merge — or with no eligible merge whose interval is recorded — has `n = 0` and
its aggregate is **MISSING**, never 0 minutes and never a zero-length median; window-level **MISSING**
applies only when `n = 0`. Basis: the log's own definition and data rows: "the observed time
from PR creation to merge; it includes review, CI, queue and waiting and is not active labor"
(L138–139), recorded per merge, e.g. L155: "#475 … open to merge 15m18s".
**Owner: Project Aegis maintainers**, holding the delivery measurement log in which those intervals are
recorded; `AGENTS.md` L409–414 requires the coordinator to name and time each delegated item, and L419–421
requires the work-package measurement log to be kept in the execution measurements.

**False denials.** For one revision of one change, a *denial* is a recorded refusal: a failed required
check, a blocked gate, a `REVISE` or request-changes review verdict, or a scan `FAIL`, recorded against
that revision. The check, gate, review or scan that issued the refusal is the *refusing instrument*.
A denial is **false** only when a final adjudication entry establishes that the refusal would not
have issued under the governing rule for that revision, and the only change needed for the refusal to
be lifted is to the refusing instrument, its configuration or its evidence — not to the change's
content. The governing-rule safeguard applies to every ground: the refusal would not have issued under the
governing rule when (i) the condition the refusing instrument
names as its reason was not present at the revision it denied; (ii) the rule it cites did not
apply to that revision; or (iii) the refusing instrument applied a rule, threshold, path scope
or rule version other than the governing rule at that revision, and applying the governing rule
would not have required the refusal. The *governing rule* is the requirement stated for
that revision in the repository's policy — `AGENTS.md` or the document that states the requirement —
not the rule the refusing instrument happens to be configured with; where the two differ, the
refusing instrument is misconfigured and the governing rule controls. Where the policy states no
requirement, the configured rule is the governing rule and ground (iii) compares the rule the refusing
instrument applied with the configured rule; otherwise ground (iii) compares the rule it applied with
the policy's governing rule. Where the refusing instrument cites no rule, ground (ii) does not apply;
grounds (i) and (iii) are assessed against the requirement the record shows the instrument enforced.
For the correct class, the rule applied is that requirement; if the record shows none, the rule-applied
element is not established. Where the policy states no requirement and the record identifies no
configured rule, no governing rule is established: a final entry stating false or correct does not
establish that class, and the event is indeterminate under (iii) where the record establishes no
earlier class in the order.
A denial is **correct** when a final adjudication entry establishes that the refusal stands on the
revision's
own content: the condition was present at that revision under the governing rule, the rule applied,
and correcting the refusing instrument, its configuration or its evidence would not have changed
the outcome; or that the refusing instrument could not evaluate and the missing input was the
author's to supply. Without a final adjudication entry the event is never false or correct; it is
environment, transient or indeterminate under the rules below.

The five classes are exclusive and exhaustive. Finality is a gate decided before the ordered classes:
where more than one final entry remains after the supersession chain below is applied, the event is
**indeterminate** and no other class applies. Otherwise, with a single governing final entry or with
no final entry, the classes are applied in this order, and the first class the record establishes
governs: **false**,
**correct**, **environment**, **transient**, **indeterminate**. This order is prior to every
specific rule below: a specific rule does not assign its class where the record establishes an
earlier class in the order. An *earlier class* means a class earlier in that order than the class the
rule under consideration would assign; where a specific rule would assign **indeterminate**, the
earlier classes
are false, correct, environment and transient. A final entry's stated class that the record does not
establish does not establish that class and does not block a class later in the order that the record
does establish. An *environment outage* is a non-author outage or unavailability — an
infrastructure outage, a credential the author cannot provision, or an upstream service failure —
that prevented the refusing instrument from evaluating the revision. A denial is **environment**
when the record establishes an environment outage. Environment is established by the record of the outage or
unavailability, not by an adjudication entry; the absence of an adjudication entry is not evidence
of environment. Where a final entry records that the missing input was the author's to supply and
the record establishes no earlier class in the order, the correct class applies under its second
limb and the denial is not environment. An outage record that does not establish that the cause
was not the author's to remedy, or that the outage prevented the refusing instrument from
evaluating, does not establish an environment outage. If a final entry records environment on such
a record and the record establishes no earlier class in the order, the event is **indeterminate**
with the reason "outage unattributed". With no final entry, the cases are mutually exclusive: an
established environment outage makes the event **environment**; absent such an outage, a recorded
unchanged passing rerun makes it **transient**; absent both, it is **indeterminate** with the reason
"no recovery evidence". An environment denial is excluded from the false-denial rate, and its count
is reported beside the other counts.

A denial is **transient** only when all of these hold: (i) no environment outage is established;
(ii) no final adjudication entry establishes a class other than transient; and (iii) an unchanged
passing rerun is recorded — the same refusing instrument on the same denied revision, with no
change to the revision, the refusing instrument, its configuration or its evidence, ran again and
passed. Where the event records more than one run, the latest recorded run of that identity on that
revision must be the passing rerun; a later recorded failing run of that identity on that revision
defeats transient, whether or not the instrument, configuration or evidence changed. The rerun is the
recovery evidence, and the record must show it; a claimed but undocumented
outage does not establish an environment outage, and the absence of a final entry is not itself
recovery. A final entry that records transient without a recorded unchanged passing rerun does not
establish transient and, where the record establishes no earlier class in the order, falls under
(iii) of the indeterminate rule below. A transient denial is excluded from the false-denial
rate, and its count is reported beside the other counts.

An environment-outage record states the outage or unavailability, when it occurred, the revision and
refusing instrument it prevented from evaluating, and that the cause was not the author's to remedy.
An unchanged passing rerun record states the denied revision, the refusing instrument, the refusal and
the passing rerun, and identifies the revision, instrument, configuration and evidence shown unchanged
(for example by commit SHA, run id and content hash). A denial-event record carries the identity, denied
revision, cited rule, every run, any parent surface, any rename mapping, its state and any adjudication
entry it relies on.

A denial is **indeterminate** when (i) a final entry remains conflicting or unlinked under the
finality rule; (ii) a final entry records environment but the outage record does not establish an
environment outage and the record establishes no earlier class in the order; (iii) a final entry
states a class the record does not establish and the record establishes no earlier class in the
order; or (iv) no final entry exists, no environment outage is established, and no unchanged passing
rerun is recorded — reason "no recovery evidence". A missing record cannot show recovery: the absence of a
final entry and the absence of a rerun are gaps, not evidence of transience. The two content
classes are exclusive: where a final adjudication entry establishes that the cited rule did not
apply, the denial is **false** even if the named condition was present, provided the entry also
establishes that no separate valid reason for refusal existed; if a separate valid reason for
refusal existed, the refusal would still have issued under the governing rule and the denial is
**not false**; it is **correct** where the final entry establishes the elements of the correct
class, and otherwise **indeterminate** under (iii) of the indeterminate rule. A maintainer pull
request refused solely for lacking the outside-contributor security review is false only where a
final adjudication entry establishes that the cited rule did not apply and that no separate valid
reason for refusal existed, because that review "is required for OUTSIDE contributions only and is
not extended to the maintainer's or other agents' own PRs" (`AGENTS.md` L342–345).

Where a refusal cites more than one rule, the false and correct tests above apply to the cited rules
together: the denial is false only where none of the cited rules, as governed, would have required the
refusal and the other elements of false are established, including that no separate valid reason for
refusal existed; where a cited rule, as governed, required the refusal, the refusal would still have
issued and the denial is not false — it is correct where the final entry establishes the elements of
the correct class, and otherwise indeterminate under (iii) of the indeterminate rule.
For the correct class, where the cited rule did not apply but a separate valid reason for refusal
existed, or where a cited rule as governed required the refusal, the rule applied is the rule under
which the refusal would still have issued; the correct class's elements — the condition present, the
rule applied and no change to the outcome from correcting the instrument — are assessed under that rule.
This applies the ordered-class rule: where a cited rule, as governed, required the refusal, ground (iii)
is not established and the denial is not false.

The distinguishing record is an adjudication entry. Its required fields are: the denial; the
revision denied; the rule or rules cited (recorded as none where the identity has no rule); what the refusing
instrument observed; what was actually present; who decided; and the outcome. The **outcome** states
the class and whether a separate valid reason for refusal existed; where one existed, **what was
actually present** records its basis. No eighth field is added. Entries are ordered by the immutable
time at which the record that carries them was created, or by an explicit sequence the record states
where it carries more than one entry. That ordering metadata belongs to the record, not to the seven
adjudication fields; "later", "earlier" and "latest" below refer to that order. An entry is *final* only when a
maintainer marks it final and it states, or adopts by citation, those seven fields; a later entry that
supersedes an earlier final
entry may adopt the earlier entry's observation and presence fields by citing it, but must state or
adopt by citation the denial, denied revision and cited rule or rules, and must state its own decider and
outcome. A non-final entry never governs and never fills the gap left by a missing final entry. A
final entry governs the event when it is the only final entry, or when it is the latest entry in an
unbroken chain of explicit supersession in which each later final entry
explicitly states that it supersedes the earlier final entry and cites it. A final entry's stated
class governs only where the record establishes that class under the rules above; an environment
outcome therefore still requires a record of an environment outage. If more than one final entry
remains after that chain is applied — whether the finals conflict in outcome or are unlinked
because a later final does not explicitly state that it supersedes the earlier one and cites it —
the event is **indeterminate** with the reason "conflicting finals" where the outcomes differ or
"unlinked finals" where they agree, reported beside the counts and not resolved by preference,
recency or count. An event with no final entry is **environment** when the record establishes an
environment outage; absent such an outage, it is **transient** when an unchanged passing rerun is
recorded, and **indeterminate** with the reason "no recovery evidence" when none is recorded. A
final entry that records environment on a record that does not establish
an environment outage does not establish environment; it is indeterminate under (ii) only where the
record establishes no earlier class in the order. It is never false or correct without a final entry.

A denial identity is the stable identifier of the refusing instrument together with the rule it cites,
reported for the denied revision: **check** — the provider, check name, workflow path and job name, and
the rule the check cites; **review** — the review state family (the provider's request-changes
state, whatever its label, such as `REVISE` or request-changes), the
reviewer's identity or recorded role, and the rule the review cites; **gate** — the gating surface's
stable name (the branch-protection
rule, verdict gate, or gate workflow path and job name reported for the revision) and the rule the
gate cites; **scan** — the scan provider, scan name or tool, configured policy or rule-set identifier,
and the rule the scan cites. Where a refusing instrument cites more than one rule, the rules it cites
are carried together in its identity; one refusal is one event, not one event per cited rule. Where a
check, gate, review or scan cites no rule — as with the blocked gate with no child and no distinct
rule under Deduplication — its identity is the instrument fields listed above without a rule (for a
gate, the gating surface's stable name alone; for a review, its state family and the reviewer's
identity or recorded role). A run id,
attempt number, timestamp, transient event id or a run's display title is not part of an identity; the
check name, scan name or tool, workflow path, job name and the gate's stable name listed above are
the stable instrument fields. Where the record does not report a listed identity field, that field is
recorded as absent; no run id, attempt number, timestamp, transient event id or display title is
substituted for it. A renamed check, gate or scan is a new identity only when its rule or scope
changed as well; a rename that
preserves both is the same identity, and the denial-event record carries the mapping, which overrides
the name, workflow path, job and tool fields when the same identity is compared. A review identity has
no rename mapping: its state family, the reviewer's identity or recorded role and the rule it cites
are the identity. A scanner version is recorded on the
event as an attribute, not as a new identity unless the rule or scope changes.

**Deduplication.** A denial event is counted once per identity and denied revision; every run of that
identity on that revision is recorded on the event, and a second run is not a new event. Two review
refusals of the same revision for the same rule by different reviewer identities or recorded roles are
two identities and therefore two events. Under the **parent-child rule**, when a gate or a check blocks
or fails only because a child check, review or scan refused the same revision, and the gate's or check's
record identifies no rule or condition distinct from the child's — including where the gate or check
cites no rule of its own — the gate or check is recorded as a *parent* on the child's single event and
adds no event. A scan FAIL and a check that reports only that scan result, on the same revision and
with the check citing no rule or condition distinct from the scan's, are one event with both surfaces
recorded. A gate or check is a separate event only when it cites a rule or condition distinct from
every child's, or the record shows it would have refused even if the child had passed; its own identity
and rule (if any) then identify the event. If a gate is fully explained by two or more distinct child identities, each child
is counted once and the shared parent is recorded on each and adds none. Where the record does not
establish that a gate's refusal is fully explained by a child, the gate is recorded as its own event
with the relation noted. A blocked gate with no child and no distinct rule is its own gate event; a
scan FAIL with no check wrapper is its own scan event.

The recorded time of a denial event is the time of its first recorded refusal — the earliest recorded
run or refusing-instrument event for that identity and denied revision. An event belongs to the
observation window whose start is at or before that time and whose end is after it (start inclusive,
end exclusive, compared at whole-second resolution); every count in this measure is reported for that
window.

Measure: **false-denial rate = false ÷ (false + correct)**, reported over a stated observation window
whose start and end are named, with the counts of false, correct, environment, transient and
indeterminate and the total number of denial events (the sum of those five counts). Each report states
the as-of time at which the adjudication and supporting records were read (it may be later than the
window's end); the counts and rate use the governing final entries and the denial-event, outage and
rerun records present at that time. Evidence recorded after that time is not used in that report; a
later report with a later as-of time applies the record as it then stands and restates the window's
counts and rate. Environment,
transient and indeterminate are excluded from the numerator and the denominator. A window in which
false + correct = 0 — including a window with no denial events, or one in which every event is
environment, transient or indeterminate —
is **MISSING**, never 0% and never 100%.
**Owner: Project Aegis maintainers.** The searches recorded in §8 — a tracked-tree search for the
pattern `false[- ]denial` at 48a3c3c8, one file (this page), and a top-level filename-only search of
`_A/status` for "adjud", zero files — found no false-denial adjudication record. They do not search
`_A/status` content,
other untracked trees, issue or pull-request comments, or records that use other terms such as "denial
review", "gate exception" or "waiver"; no conclusion is drawn outside that scope. No existing
record-holder is identified by those searches: the record and its named holder are an owner decision
(§9 item 1). Until the owner names a holder and a record path, the definition stands and the measure is
UNRUN.

**Compatibility** is measured for one released Aegis revision `R`, as one matrix row per adoption path
in this version's row set (below). For this version, the row set is the five paths
`docs/aegis-adopt/README.md` documents at base revision `37df3d7e3cb44f63a1f4028ea87b06232d511a05`:
`adopt` with no host file, `adopt --cursor`, `adopt --copilot`, `adopt --gemini`, and `unadopt`. Those
five are the closed row set for this version, and the README list is its derivation. The row set is
fixed for this version: a path the README documents at a later revision, or a path it stops
documenting, changes no row here; any change to the row set takes a new version of this definition
that names its own row set and derivation. The commands for each row are those
`docs/aegis-adopt/README.md` documents for that path at the base revision named above; the tool at `R`
executes them. The `unadopt` row uses plain `adopt` with no host file; unadopt after
`adopt --cursor`, `--copilot` or `--gemini` is not in this version's row set, so a PASS on these rows
does not cover host-mode unadopt. The README line references, the `aegis.adopt/1` schema and the four
known `.aegis` files named in this definition are those at base revision
`37df3d7e3cb44f63a1f4028ea87b06232d511a05`; at a later `R`, the tool at `R` supplies its known `.aegis`
files and metadata schema. A release record adds no row. A row is
**PASS** when that path's documented commands complete successfully from a clean copy of this
repository at revision `R` and its read-only verification passes: for every adopt path, `doctor` exits
0 and prints `PASS` on the adopted copy; for `unadopt`, the sequence is plain `adopt` with no host file
-> `doctor` PASS -> `unadopt` exits 0, followed by all three tests (1)–(3); a failure of `adopt`,
`doctor` or `unadopt` in this sequence, or of any of the three tests, is **FAIL** at that step. The row
was executed, so its state is not **UNRUN**.
(1) **Removal** — the metadata in `.aegis/project.json` is read first; the marked Aegis block is removed
from `AGENTS.md`, `CLAUDE.md` and each enabled host file (the marker files); the known `.aegis` files
for the tool at `R` (at the base revision named above: `.aegis/bin/aegis-run`,
`.aegis/bin/aegis-run.cmd`, `.aegis/START-HERE.md`, `.aegis/project.json`) are removed; `.aegis/bin`
and `.aegis` are removed only when empty; for each marker file whose recorded
`blocks[path].created` in `.aegis/project.json` (schema `aegis.adopt/1`; `docs/aegis-adopt/README.md`
L64, L196–201, at the base revision named above) is true, the file is removed when block removal
leaves it empty — no empty adopt-created marker file may remain — and is kept with the remaining
current bytes when user content remains; a marker file whose recorded `created` is false is kept with
every remaining current byte,
including edits made after adoption; directories recorded in `.aegis/project.json`'s `created_dirs` are removed
when empty, and host directories not recorded there are preserved even when empty; empty `.aegis` and
`.aegis/bin` are removed whether recorded in `created_dirs` or not; retained user content, newline
style and file mode are preserved. Here a marker file is empty only when it has zero bytes (whitespace
counts as content), and a directory is empty only when it has no entries. An adopt-created marker file
whose bytes remaining after the marked Aegis block and the newline bytes adopt added are removed are
only whitespace is therefore not empty and is kept; a file whose remaining bytes are zero is removed
under (1) and is not a retained file with a baseline in (2). (2) **Absence** — a read-only
check finds no marked Aegis block in those files, no known `.aegis` file remains, no empty `.aegis` or
`.aegis/bin` directory remains, no empty adopt-created marker file remains, no empty directory
recorded in `created_dirs` remains, and the same read-only check verifies, against a baseline of each
retained file captured immediately before `unadopt` and recorded on the row — the file's bytes at that
moment with the marked Aegis block and only the newline bytes adopt added removed (its expected
post-unadopt bytes), together with its newline style and file mode — that the retained bytes equal
that baseline and the newline style and file mode are preserved.
(3) **Second no-op** — after the first `unadopt` has removed `.aegis/project.json` and the known
`.aegis` files and no marked Aegis block remains, a second `unadopt` exits 0 as the documented no-op
(`docs/aegis-adopt/README.md` L209–214 at the base revision named above) and changes no bytes and no
paths: it creates, removes or renames no file or directory, and the file set, directory set, bytes and
modes are identical.
There is no `doctor` after `unadopt`, because its condition is the adopted state. The row's state is
**FAIL**, naming the failing step and quoting its output, or **UNRUN** when the row was not executed.
This definition has no NOT APPLICABLE state, by definition: the rows are the closed five-path set
listed for this version, so
a path the adoption README does not document at the base revision named above is outside this version's
row set rather than excused inside it. No search result is needed for that choice, and none is claimed
here.
Compatibility is the **pass rate** over the rows executed: the number of PASS rows divided by the
number of executed rows, reported as the PASS count, the executed-row count and the percentage, always
with the full row list, every row's state, and `R`. An unrun row is never a pass and is outside the
denominator; a matrix with no executed row is **UNRUN**, never 0% and never 100%. A PASS is a result
at `R`, not a support or delivery claim.
**Owner: Project Aegis maintainers**, recorded as owner of the consumer-readiness programme record in
`docs/consumer-readiness/compatibility-matrix-v1.md` L9. That matrix answers a different question — which
consumer profiles and modes hold qualification evidence — and it has 0 qualified cells (L71); this
measure does not reuse its cells and does not qualify them.

## 5. Per-measure record: definition, data source or owner, state

Nothing in this table has been measured. The state column says so for all six.

| Owner's measure | Definition (and source) | Data source, and the owner who holds it | State |
| --- | --- | --- | --- |
| Accepted work | M1, quoted in §3 (Part 5.1, L380) | A Stage B ACCEPT receipt bound to a captured revision, counted over the requirements proposed for the pilot. The pilot custodian holds custody of the search and of the evidence it produced; no acceptance receipt was located in the searched sources (0 of 5): "lead holds custody" (#1345 comment 7642317241, `2026-12-12T02:25:15Z`). For a later change the independent accepting stage would hold the receipt, and none exists. **Owner: Project Aegis maintainers**, with the pilot lead as custodian for the pilot. No durable record path is established for M1 acceptance receipts; naming one is an owner decision (§9 item 5). | **UNRUN.** The pilot's only recorded string is the search-bounded "0 of 5 acceptance receipts located in the searched sources" (Part 5.2), which is not a rate and is not a measurement this page may use. |
| Latency | Written on this page at **§4.1** — change latency, open to merge: the recorded "open to merge" interval (derived from pull-request `created_at` to merge, including the no-merge-commit case; the recorded interval is the measure and the derivation is provenance only, §4.1), reported as the count, the median and the p90 by nearest rank over a named window. No pilot slot is borrowed. | The "open to merge" interval recorded per merge in `docs/roadmaps/aegis-execution-metrics.md` — definition at L138–139; the interval rows begin at L155, e.g. L155 records #475 at "open to merge 15m18s". The raw pull-request `created_at` is not recorded per merge, and this measure does not require it. **Owner: Project Aegis maintainers**, who hold that log; the coordinator writes each entry. No instrument is added. | **UNRUN — defined, not run.** The log records individual intervals. No median or p90 has been calculated for a named window. |
| Token / rework cost | M5, quoted in §3 (Part 5.1, L384) | **Partial data.** `docs/roadmaps/aegis-execution-metrics.md` L103–105 records wall time and says to "mark the split unavailable" when the runtime does not expose it, so wall-time records exist; but token, active-time and rework records and the accepted-requirement denominator are missing (the pilot records M5 as "MISSING for tokens, active time and rework", Part 5.2, L395), so no M5 value or rate exists. **Owner: Project Aegis maintainers.** Custodian (the pilot's named holder): the pilot lead — `PILOT-R2` §8.5, L573: "**Custodian:** the lead (DeepSeek lead agent) for this pilot, through review and disposition." The delivery measurement log (`docs/roadmaps/aegis-execution-metrics.md`, L103–105) is the existing wall-time record path; no durable record path is established for the missing token, active-time and rework records, and naming one is an owner decision (§9 item 5). | **UNRUN.** |
| False denials | Written on this page at **§4.1** — the five exclusive and exhaustive classes, their order, the governing-rule tests for false and correct, gate and scan identities, parent-child deduplication, the rate and the MISSING rule are all defined there. No pilot slot is borrowed; M2 defines the opposite failure and is not inverted. | The adjudication entry and its seven required fields, the finality, supersession, transient, environment and no-final rules, the five counts, and the scoped search statement are all defined at §4.1. **Owner: Project Aegis maintainers.** The record holder and record path remain open (§9 item 1). | **UNRUN — defined, not run.** No adjudication entry was found by the scoped searches; no count exists. |
| User interventions | M6, quoted in §3 (Part 5.1, L385) | **NONE today.** The pilot records M6 as "MISSING" with "No intervention log" (Part 5.2, L396), and states that the approval register records authority events, not interventions. M6 counts owner or coordinator actions only; any other user's action is outside it. **Owner: Project Aegis maintainers.** Custodian (the pilot's named holder): the pilot lead — `PILOT-R2` §8.5, L573: "**Custodian:** the lead (DeepSeek lead agent) for this pilot, through review and disposition." No durable intervention-record path is established; the approval register records authority events, not interventions; naming one is an owner decision (§9 item 5). | **UNRUN.** |
| Compatibility | Written on this page at **§4.1** — of one released revision with each adoption path documented for it, one row per path, PASS / FAIL / UNRUN, reported with the pass rate, the full row list and the revision. No pilot slot is borrowed. | The adoption paths and their commands in `docs/aegis-adopt/README.md` (adopt with no host file, `--cursor`, `--copilot`, `--gemini`, unadopt); per-path pass conditions are defined at §4.1: every adopt path needs `doctor` PASS on the adopted copy; the `unadopt` row needs plain `adopt` with no host file, `doctor` PASS, `unadopt` exiting 0, and the removal, absence and second-no-op tests (1)–(3), with no `doctor` after `unadopt`. **Owner: Project Aegis maintainers**, recorded as owner of the consumer-readiness programme record in `docs/consumer-readiness/compatibility-matrix-v1.md` L9. That matrix is not this measure and its 0 qualified cells are not reused. | **UNRUN — defined, not run.** No row has been executed. |

**Owner and record gaps.** For M1, M5 and M6, this page names **Project Aegis maintainers** as the
durable owner, with the pilot lead as custodian for the pilot. The record paths remain open: no
durable record path is established for M1 acceptance receipts, M5 token, active-time and rework
records, or M6 intervention records; M5's existing wall-time records are in the delivery measurement
log, with the active-time split marked unavailable when the runtime does not expose it. These
record-path gaps are surfaced as owner decisions in §9 item 5; the WP5 brief's "each with an owner"
requirement is met for all six measures, and the measures stay UNRUN.

**What the state column means, plainly.** All six measures now have a definition. Three have a pilot
definition but no value: the pilot's M5 is MISSING for tokens, active time and rework (its wall-time
records exist), M6 is MISSING, and its M1 is a bounded search result. Three
have a definition written at §4.1 and no pilot slot: latency, false denials and compatibility are written
here as measures for the first time, with latency reusing the delivery log's recorded "open to merge"
observation. No aggregate or rate exists for any of them; the delivery log records
individual "open to merge" intervals, but latency has no median or p90 for a named window. A definition
is not a measurement. **No measure on this page has been taken.**

## 6. If a later measurement run is ever authorized

- **It needs separate authorization.** A later measurement run — of M1, M5 or M6, or of any new
  instrument for latency, false denials or compatibility — requires its own authorization naming the
  actors, the instrument and its denominator, the data source, the evidence path and the model-call
  status. This page does not grant it, and the ZTAA design record does not grant it.
- **No new pilot and no new telemetry.** This page adds no pilot, executable test matrix, fixture, hook,
  log or metric. Reusing a pilot definition is not restarting the pilot.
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
- **A definition is not a run.** The three definitions at §4.1 are written; none has been executed. They
  needed no pilot, instrument or telemetry, and executing one still needs the separate authorization
  above. Until then each measure is defined and **UNRUN**.

## 7. Relationship to the pinned r3 record

`SA-ZTAA-2026-12-12-R3.md` is pinned at 104,610 B / sha256
`dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`. It was re-read 2026-12-13T22:48Z
and **not edited**; nothing on this page changes it.

- **What r3 §7.3 already records.** At that revision §7.3 carries the corrected mapping — M1 for
  accepted work, M5 for token/rework, M6 for interventions, and latency, false denials and compatibility
  marked as having no pilot slot — and records that the earlier, position-based table (M2 latency, M3
  token/rework, M4 false denials, M5 interventions, M6 compatibility) was false (r3 L727–728); that
  earlier table was re-read for this page in the r1 capture `_A/ztaa-sa-20261212/part3.md`, lines 33–40.
- **What this page adds.** The exact definitions with their own source lines, the per-measure data
  source and named owner, and an explicit state for each of the six. It does not restate r3's twelve
  acceptance rows, its proposed delta or its five-question answers.
- **What this page does not do.** It does not correct r3 by editing it, does not reopen the pilot, and
  does not change any stage, gate, threshold or bound field.

## 8. Verification for the page, its reviewed head and sources

The commands below record the verification checks for this page. The reviewed head named in the
commit list below is `48a3c3c8`; the verification block is not part of the page at that head and is
carried in the consolidated carrier commit `10963215`, whose parent is the base revision `37df3d7e`.
`10963215` is not a descendant of `48a3c3c8` and is not in the commit list's `37df3d7e..48a3c3c8`
range; the block post-dates the reviewed head in time and was not part of the content reviewed at
`48a3c3c8`. Their output is quoted as observed. This block
does not claim that every factual statement above has a quoted command check: statements not reproduced
here rest on the cited lines of the named
files. Where an excerpt is labelled "first of four matches" or "four relevant of 18", it is that
subset, not the command's complete output.

```
# commands run from a clone of ModernNomad-98/Project-Aegis; repository paths are relative
# to its root, and _A/ is the untracked evidence tree beside the checkout
git log --reverse --format='%H' 37df3d7e..48a3c3c8
  -> 2201843f110b10e3cc2bed361afd110f6343ce31   # the record's first commit
     be9d2f20ed1b020908410d47390428ffb8caaa30   # the definitions this page writes
     48a3c3c81c685b24e7f153618b4008079939bb4c   # the head they were reviewed at
git rev-parse 37df3d7e
  -> 37df3d7e3cb44f63a1f4028ea87b06232d511a05   # base, origin/main

# pinned ZTAA record
(Get-Item '_A/status/SA-ZTAA-2026-12-12-R3.md').Length -> 104610
Get-FileHash '_A/status/SA-ZTAA-2026-12-12-R3.md' -Algorithm SHA256
  -> dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473

# pilot evidence file
(Get-Item '_A/evidence/status/PILOT-R2-2026-12-11.md').Length -> 118700
Get-FileHash '_A/evidence/status/PILOT-R2-2026-12-11.md' -Algorithm SHA256
  -> 32c427f4919f67e730e1af28110021988d76dc51c868eed6b8819f0175ed7813
Select-String '_A/evidence/status/PILOT-R2-2026-12-11.md' -Pattern 'Custodian'
  -> 18 matches; four relevant of 18: L540 and L552 (table headers), L545 (the A-4 action row), and
     L573, the sentence shown: "- **Custodian:** the lead (DeepSeek lead agent) for this pilot, through
     review and disposition."

# the delivery log's "open to merge" interval, the latency observation's source
Select-String 'docs/roadmaps/aegis-execution-metrics.md' -Pattern 'observed time from PR creation to merge'
  -> four matches: L138, L261, L384, L668 (L668 is the second line of the definitional sentence that
     begins at L667). L261, L384 and L668 repeat the sentence; the first match, L138, is the second
     sentence of the L136–139 passage: "One PR, #475, merged with `gate-guard` failed on a protected
     path, under the owner exception named in its row. "Open to merge" is the observed time from PR
     creation to merge; it includes review, CI, queue and waiting and is not active labor."
Select-String 'docs/roadmaps/aegis-execution-metrics.md' -Pattern 'open to merge' -SimpleMatch
  -> 150 hits: 4 are the definitional sentence (L138, L261, L384, L667; the sentence spans L667–668)
     and 146 are interval-bearing lines: 145 interval table rows and one narrative line (L608, two intervals).
     L155 is a data row (#475): "| 2026-09-28 15:31:48 | 22m28s from #474 | ... open to merge 15m18s;
     active time not measured. |"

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

# the WP5 brief and the Stage C authorization
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7667920916 --jq .body
  -> "WP5 — Measurement definitions reusing #1345 (ACCEPT 7642317241). Definitions only,
      each with an owner. No new pilot, no run, no new telemetry."
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7667918419 --jq .body
  -> "No host runs, ledger changes, or measurement runs are authorized."

# custody, and the #910 status shorthand (a different string from the PILOT-R2 Part 5.2 quotes in §3)
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7642317241 --jq .body  -> "lead holds custody"
gh api repos/ModernNomad-98/Project-Aegis/issues/comments/7638965624 --jq .body  -> "M1 0 accepted/5 proposed", "M2–M6 missing"

# no false-denial adjudication record found by the searches performed
git grep -il -E 'false[- ]denial' 48a3c3c8
  -> docs/design/ztata-measurement-definitions-2026-12-12.md: one tracked file matches the phrase and it
     is this page. The search does not identify an adjudication record, and it does not cover records
     that use other terms.
Get-ChildItem '_A/status' -File | Where-Object Name -match 'adjud'
  -> 0 files with "adjud" in the top-level filename. Filename only: _A/ is untracked, no file content
     was searched, and nested files were not even searched by name; this is not evidence that no
     adjudication record exists.

# the three no-slot definitions' own bases
Select-String 'docs/aegis-adopt/README.md' -Pattern 'prints `PASS` only when'
  -> line 150: "`doctor` writes nothing. It exits 0 and prints `PASS` only when all of these"
Select-String 'docs/consumer-readiness/compatibility-matrix-v1.md' -Pattern 'Owner of the programme record'
  -> line 9: "**Owner of the programme record:** Project Aegis maintainers."

# r3 section 7.3, read not edited
Select-String '_A/status/SA-ZTAA-2026-12-12-R3.md' -Pattern '### 7\.3'
  -> line 723: "### 7.3 The measurement baseline for any later approved change — named, and currently UNRUN"
Select-String '_A/status/SA-ZTAA-2026-12-12-R3.md' -Pattern 'mapping was false'
  -> line 728: "that mapping was false, and Stage B finding **B1** is correct."

# the earlier position-based table that r3 corrects
Get-Content '_A/ztaa-sa-20261212/part3.md' | Select-Object -Skip 32 -First 8
  -> lines 33-40: the "Measure (owner's name) | Pilot slot" table with Latency | M2, Token / rework
     cost | M3, False denials | M4, User interventions | M5, Compatibility | M6
```

**Not run, and why.** No measurement was taken and no pilot test was executed, because this is a
definitions-only WP5 record; no execution host was contacted; no measurement or evaluation model call
was made for this page (the page is AI-authored, as the Author and model field says, and authoring
calls are not measurement or evaluation calls); no ledger, gate or approval record
was changed. The GitHub reads above are read-only API calls, not host runs. The pilot's own tests
(T-A, T-B, T-C) and host scenario 13 remain UNRUN exactly as the pilot left them.

## 9. Owner decisions (surfaced, not decided)

1. **Who holds the false-denial adjudication record.** §4.1's false-denial definition needs a record of
   final adjudication entries. The searches recorded in §8 found no such record, but they are term- and
   scope-limited and do not establish that none exists; whether one exists outside their scope is open.
   The measure's owner is Project Aegis maintainers, and the named holder of that record is still open.
   No default is set: until the owner names a holder and a record path, the measure stays defined and
   UNRUN. Consequence of naming one: denial events can be adjudicated and the rate computed under §4.1.
   For latency the equivalent record already exists — the delivery measurement log. For compatibility, the
   source and the tooling exist — the adoption paths and `doctor` — but there is no results record,
   because no row has been executed.
2. **Whether any later measurement run is authorized at all.** No run is authorized in this phase (Stage
   C authorization, comment 7667918419); whether a later run is authorized is an owner decision.
   Consequence: the six measures stay UNRUN past this phase, and a later change cannot cite a
   measurement it does not have.
3. **Whether "user interventions" means owner or coordinator actions only.** §4 maps the owner's measure
   to the pilot's M6, which counts owner or coordinator actions that approve, change scope, correct a
   claim or unblock. An action by a consumer, an outside contributor or a host operator is outside M6 and
   outside every other measure on this page. Consequence: if the owner means all user interventions, the
   six measures do not cover them and a further definition would be needed; this page writes none.
4. **Whether the three written definitions' scope choices are the intended ones.** §4.1 defines latency as
   change latency only — not model, host or request-response latency; compatibility over the adoption
   paths only — not every consumer profile or mode; and a denial as a failed required check, blocked gate,
   `REVISE` or request-changes review verdict, or scan `FAIL` only — not every review remark. Each
   choice fixes a population. Consequence: the owner
   confirms or changes each before any run; no run is authorized here, and none of the three is decided
   here.
5. **Record paths for M1, M5 and M6 (owner named; record paths open).** The WP5 brief (comment
   7667920916) requires "Definitions only, each with an owner." For M1, M5 and M6, §5 now names
   **Project Aegis maintainers** as the durable owner, with the pilot lead as custodian for the pilot
   (`PILOT-R2` §8.5, L573). Project Aegis maintainers is the durable owner role already named on
   this page for latency, false denials and compatibility, and recorded as owner of the
   consumer-readiness programme record at `docs/consumer-readiness/compatibility-matrix-v1.md` L9.
   No durable record path is established for M1 acceptance receipts, M5 token, active-time and
   rework records, or M6 intervention records; for compatibility no results record exists (item 1
   above). The delivery measurement log (`docs/roadmaps/aegis-execution-metrics.md`, L103–105) is the
   existing M5 wall-time record, with the active-time split marked unavailable when the runtime does
   not expose it; the approval register records authority events, not interventions. Naming the
   missing record paths is an owner decision and is not taken here. Consequence: the brief's "each
   with an owner" requirement is met for all six measures through the named owners, while the record
   paths remain open and the measures stay defined and UNRUN.

None of the five open decisions above is resolved here. This page
records the record-path gaps rather than filling them, and it does not convert an unanswered question
into an omitted measure.
