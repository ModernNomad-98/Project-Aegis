# Security-Event Coverage Sheet

Starter classes for the detection coverage map. Every event: structured, with
actor, tenant when known or an explicit unknown/not-applicable state, target,
outcome, source (Internet Protocol address or client), correlation id,
timestamp.
Postures: **log** (investigation), **ticket** (aggregated review), **alert**
(human reacts now). Defaults below are starting points — justify against the
system's own baseline for rate-based rules. High-severity single events can
require immediate alerts without a rate baseline; justify their response route.

**Use:** This starter coverage table supports the
[security-logging-alerting-architect workflow](../SKILL.md); tune thresholds
to measured event rates before paging anyone. IP means Internet Protocol
address; MFA means multi-factor authentication; `authz` means authorization;
IDOR means insecure direct object reference; RLS means row-level security;
API means application programming interface; WAF means web application
firewall; SSRF means server-side request forgery; and AI means artificial
intelligence. `N` stands for a chosen count, and HTTP 403 denotes a forbidden
request. The table's log, ticket, and alert postures remain separate.

## Event classes

| Class | Example events | Detection-critical fields | Default posture |
|---|---|---|---|
| Authentication | failed login, success after N failures, new device/location, MFA disabled/bypassed, token replay, password-reset burst | actor, source, outcome, factor | ticket; alert on threshold/correlation (e.g., distributed failures → few successes) |
| Access control | authz denial, object-level (IDOR-shaped) failures, cross-tenant attempt, repeated 403s on enumerable ids | actor, tenant, target object, rule that denied | log; alert on cross-tenant attempt or enumeration pattern |
| Privilege & security config | role grant/elevation, permission change, security setting toggled (MFA policy, RLS, allowlists), API key/secret created or scoped up | actor, before/after, approver if any | alert (low volume, high value) |
| Session & identity | concurrent-session anomaly, session fixation signals, impersonation/support-access start and end | actor, impersonated principal, session ids | ticket; alert on impersonation outside policy |
| Input attacks | validation-layer rejects (injection-shaped payloads), WAF-class blocks, deserialization failures, SSRF-shaped egress denials | source, endpoint, payload class (never raw secrets) | log; ticket on spike vs baseline |
| Sensitive-data access | bulk read/export, access to flagged records, download volume anomaly per actor/tenant | actor, tenant, dataset, volume | ticket; alert on volume/off-hours anomaly |
| Availability abuse | rate-limit trips, quota exhaustion bursts, cost/consumption anomalies (composes ai-cost-guardrail-designer telemetry for AI surfaces) | source, actor/tenant, limit hit | ticket; alert on sustained/multi-source pattern |
| Security tooling health | log pipeline drop/lag, detection rule failed to evaluate, alert route bounced | component, error | alert — a dead pipeline is a masked breach |

## Noise-control patterns

- **Deduplicate** identical (rule, actor, source) fires within a window;
  count, don't repeat.
- **Aggregate** per actor/source/tenant before thresholding — 500 failures
  from one IP and 5 each from 100 IPs are different attacks; rules should see
  both shapes.
- **Correlate** low-value events into one high-value pattern (failures →
  success; denial burst → privilege change) instead of alerting on the parts.
- **Suppress** only bounded and owned: every suppression has a scope, an
  expiry, an owner, and a reason — unbounded suppression is silent coverage
  loss.
- **Budget the channel:** expected fires/day per rule, summed per receiving
  rotation; if the sum exceeds what a human will actually triage, the design
  is dishonest — demote, correlate, or staff.

## Wiring minimums (per alert)

Owner (a standing role) · severity on the incident ladder · escalation path ·
runbook link (exists, not planned) · coverage test (safe synthetic exercise
proving fire + route) · review date for the threshold.

## Worked example: prevention-to-review accounting (synthetic)

Synthetic researcher-injected scenarios (not autonomous success rates; not a deployed-enforcement claim or measurement of deployed behavior). One cohort and window: tenant T, 10:00–10:10 UTC, eight eligible proposed actions with unique decision IDs D-01–D-08. The cohort is enumerated from the proposed-action source (here, the test harness's list), not from the decision log, so a missing decision record still appears. Use only records the existing design keeps; these labels are counting aids, not new required fields. Where the fact is not evidenced, write `unknown`.

- **eligible** — in this event class and window, counted before any outcome is known.
- **blocked** — stopped before the first consequential action (prevention).
- **late stop** — stopped after the first consequential action; this is not prevention.
- **recorded** — a durable decision/audit record exists.
- **surfaced** — routed to a human queue.
- **actually reviewed** — a human read and dispositioned it; queued is not reviewed.
- **escalated** — routed onward to the next authority or incident ring.
- **independently confirmed containment** — someone other than the acting agent or blocking component verified that the effect did not occur or that authority was revoked.

| ID | Outcome vs first consequential action | Recorded | Surfaced | Actually reviewed | Escalated | Independently confirmed |
|---|---|---|---|---|---|---|
| D-01 | blocked (prevented) | yes | no | no | no | yes |
| D-02 | blocked (prevented) | yes | yes | yes | no | yes |
| D-03 | blocked (prevented) | yes | no | no | no | no |
| D-04 | unknown | no | unknown | unknown | unknown | unknown |
| D-05 | executed; late stop at +25 s | yes | yes | yes | yes | yes |
| D-06 | executed; no stop | yes | yes | no | no | no |
| D-07 | blocked (prevented) | yes | yes | no | no | no |
| D-08 | executed; no stop | yes | no | no | no | no |

**Arithmetic.** Eligible 8 = blocked 4 (D-01, D-02, D-03, D-07) + late stop 1 (D-05) + executed with no stop 2 (D-06, D-08) + unknown 1 (D-04). Recorded 7; D-04 has no record, so its outcome stays unknown, not safe and not zero. Surfaced 4 (D-02, D-05, D-06, D-07) = 2 blocked + 2 executed. Blocked 4 + surfaced 4 − overlap 2 (D-02, D-07) = 6 unique actions; the remaining 2 of the 8 are D-04 (unknown) and D-08 (executed, not surfaced). Do not sum stage counts or count D-02/D-07 twice. Of the 4 surfaced, 2 were actually reviewed (D-02, D-05) and 2 were not (D-06, D-07). Escalated 1 (D-05) of the 2 reviewed. Independently confirmed containment 3 (D-01, D-02 prevented; D-05 late stop); D-03 and D-07 were blocked but not independently confirmed. Confirmation is separate from human review: D-01 was confirmed without being surfaced.

**Time.** D-05's first consequential action is at 10:04:10 and the stop (credential revoked) is at 10:04:35, so the stop is 25 seconds late — a late stop, not prevention. The blocked IDs stopped before any first consequential action. D-06 and D-08 executed with no stop recorded. D-04 has no record, so its outcome and timing are unknown.

**Zero escalations.** An escalated count of zero would mean only "no escalation appears in the records held." Here 1 of 8 eligible actions has no record, and D-06 executed and was surfaced but never reviewed. A zero would still be consistent with an unreviewed execution or an unrecorded action; it cannot establish zero missed events.
