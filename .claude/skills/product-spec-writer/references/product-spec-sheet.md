# Product Spec Sheet

Detail for [product-spec-writer](../SKILL.md). Read on demand.
ADR means architecture decision record; UI is user interface; QA is quality
assurance; `p95` is the 95th-percentile observed value.

## Spec template

```
# <Feature> — Product Spec

Spec state: DRAFT | READY FOR OWNER REVIEW  (see Completeness check)

## Plain summary
<for the person accepting it, in everyday words: what is in, what is left
out, the main risks, and what a yes does NOT allow>

## Problem & why now
<user problem, job-to-be-done, evidence it's real, why now>

## Goals
- <outcome, measurable where possible>

## Non-goals
- <explicitly out of scope>

## Users / roles
<who this is for; requester vs user>

## Scenarios & flows
- Happy path: <narrative>
- Alternate: <important variations>

## Functional requirements
- R1: <specific, testable statement>
  - Source: <brief line / recorded decision / the user's own words>
  - Acceptance: <given/when/then or checklist>

## Edge cases & errors
<empty / invalid / forbidden / partial failure>
(error model → error-taxonomy-designer; UI states → edge-state-ux-designer)

## Dependencies
<cross-team / platform / sequencing / cited ADRs>

## Constraints
<every constraint from the brief, unchanged: size / deadline / budget /
devices / legal>

## Rollout intent
<staged? to whom? gated on what?>  (mechanics → feature-flag-rollout-strategist)

## Repeated-request outcomes

For every state-changing action, state the observable outcome on each
repeated-request case (the spec states outcomes only — the mechanism belongs
to `tech-spec-writer` and `command-gateway-architect`):

| Case | What the spec must state |
| --- | --- |
| Retry (same request after a timeout/error) | the result the user observes: same outcome returned, or a new attempt, per action |
| Double submit (one user, two quick submits) | one effect or two; how the second is recognized |
| Second tab (same session, parallel submit) | the result on the second tab |
| Stale request (an old request arrives after newer state) | rejected / ignored / applied — named per action |
| Duplicate events (webhook/notification repeats) | whether duplicates can reach the user, and what they see |

Template line for the Edge cases & errors section:

```
Repeated-request outcomes: <action> — retry: <outcome> — double-submit:
<outcome> — second-tab: <outcome> — stale-request: <outcome> —
duplicate-events: <possible? outcome>
```

## Success metrics & guardrails
<what proves the problem is solved; what must not regress>

## Open questions
<decisions needed; technical ones → adr-writer; proposals with no source →
the owner's yes>

## Completeness check
<one line per topic 1-7: the product rule, or "Not applicable" and the
reason; then the carry-over line>
```

## Completeness check

Run this before calling a spec anything but a draft (Workflow step 9). It
is a set of questions, not a form. Answer a topic only when its "applies
when" test is true; otherwise write one line: "Not applicable" and the
reason. State the product RULE in the user's words, including what must
NOT happen. Do not write the design: the last column names the skill that
owns it later. This skill invokes none of them.

| Topic | Applies when | The spec must state | Design owner (not written here) |
| --- | --- | --- | --- |
| 1. Who can see and do what | there is more than one kind of user, or any admin, staff, or support role | for each role: what it may see and do, and what it must NOT see or do; for a role with power over others: who gives it, how it is replaced or removed, and when removal takes effect | `authorization-matrix-designer` (permission matrix); `membership-invitation-designer` (invitation flow) |
| 2. One person, several organizations | the product serves more than one organization, team, or customer | whether the same person (for example, the same email) in two organizations is one account or two; what one organization may learn about that person's activity in another (write "nothing" when that is the rule) | `tenant-modeler` (organization and membership model) |
| 3. Statuses and shareable links | a record, link, or invitation changes status (open or closed, active or expired) | each status; what moves it to the next one; which moves are NOT allowed (for example, a closed link cannot be reopened); what each kind of person sees in each status, including someone who arrives after it closed | `state-machine-modeler` (state table); `share-link-access-architect` (link design) |
| 4. Time rules | the product has dates, times, deadlines, bookings, or expiry | what must come first (start before end); which time zone applies; what can no longer change, and from when (for example, after the first sign-up); what expires and what happens then | `saas-timezone-architect`; `state-machine-modeler` |
| 5. Records others depend on | changing one record can change others (an event and its shifts, an order and its lines) | what a change to the parent does to the records under it; which parent fields lock once those records exist | `domain-modeler` |
| 6. What each channel reveals | anything is private, or a page or link can be reached without signing in | for each channel (screen, email or text message, the reply to a lookup or to a wrong or closed link, error messages): what it must NOT reveal to someone who is not allowed to know it | `threat-modeler` (threats and defenses) |
| 7. Devices and accessibility | people use a screen | the devices named in the brief; what a person using only a keyboard or a screen reader must be able to do; that status is never shown by color alone. If the brief is silent, ask the owner | `accessibility-test-harness`; `edge-state-ux-designer` |

**Carry-over (always applies)**

| Check | Passes when |
| --- | --- |
| Constraints | every constraint in the brief (size, deadline, budget, devices, legal) is in the spec, unchanged |
| Sources | every requirement names its source: a brief line, a recorded decision, or the user's own words |
| Confirmed stays confirmed | nothing the brief marks `[confirmed]`, and no recorded decision, is relabeled assumed or asked again |
| No invented scope | anything with no source is listed under Open questions as a proposal for the owner's yes, and is not a requirement |

The spec stays a DRAFT, and is not called final, complete, or ready, until
every topic has a rule or a "Not applicable" line and all four carry-over
checks pass. A rule nobody has decided is an owner question, asked one at
a time; it is never filled in by guessing.

**Two sizes, one check.** A saved-search feature for one kind of signed-in
user answers most topics in one line each:

```
Completeness check:
1 Who can see and do what: Not applicable - one kind of user; no admin,
  staff or support role.
2 One person, several organizations: Not applicable - single workspace.
3 Statuses and links: Not applicable - a saved search has no status.
4 Time rules: Not applicable - no dates or expiry.
5 Records others depend on: Not applicable - nothing depends on it.
6 What each channel reveals: no screen, lookup, wrong link or error
  message reveals a saved search to anyone but the person who saved it
  (brief); no email or text message.
7 Devices and accessibility: phone and desktop (brief). Every action
  can be done with only a keyboard or with a screen reader, and color
  alone never shows a status (recorded decision: the owner was asked).
Carry-over: constraints 2 of 2; requirements with a source 6 of 6;
confirmed stays confirmed 4 of 4; proposals 0.
```

A volunteer sign-up product used by several organizations answers all
seven, and says where each rule came from. For example, topic 6: "The
event name, the organization, and whether an email address is registered
stay hidden from anyone not allowed to know them: on screens, in emails
and text messages, in the reply to a lookup or to a wrong or closed
link, and in error messages (brief)."

The rules in both examples were decided for those two products. If
nobody has decided one for yours, write a question to the owner in its
place and keep the spec a DRAFT.

## Acceptance-criteria patterns

**Given/When/Then**
```
Given a user with 3 saved searches
When they save a 4th with a duplicate name
Then the save is rejected with a "name already used" message
```

**Checklist** (for simpler requirements)
```
- [ ] Empty query is rejected before submit
- [ ] Results are scoped to the current workspace
- [ ] A saved search persists across sessions
```

Rule: someone who wasn't in the room can verify it without asking you.

## Testable-requirement rewrites

| Vague | Testable |
|---|---|
| "Fast" | "Results render within the p95 latency budget (owner: latency-budget-architect)" |
| "Intuitive" | "A first-time user completes the core task without help in usability testing" |
| "Handles errors gracefully" | "On a failed save, the draft is preserved and an actionable error shows" |
| "Scales" | "Supports N concurrent users at the stated load (owner: load-test-planner)" |

Don't invent the number — name it as a requirement and cite the owner.

## Spec vs ADR discriminator

| | Product spec | ADR (adr-writer) |
|---|---|---|
| Question | What are we building for users, and how do we know it's done? | Which technical option did we choose, and why? |
| Audience | Product, design, eng, QA | Engineers, future maintainers |
| Core content | Problem, scope, scenarios, acceptance, metrics | Context, decision, alternatives, consequences, rollback |
| Example | "Saved searches feature" | "Use Postgres full-text vs a search engine" |
| Relationship | May CITE an ADR as a dependency | Records a decision a spec depends on |

If you're naming tables, services, or libraries and weighing their
trade-offs, you've crossed into ADR territory — route it.
