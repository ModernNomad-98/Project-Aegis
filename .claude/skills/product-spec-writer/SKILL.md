---
name: product-spec-writer
description: 'Write a product specification for a feature — the problem and the user/job it serves, goals and explicit non-goals, scenarios and key flows, functional requirements with TESTABLE acceptance criteria, edge-case behavior, dependencies, rollout intent and success metrics, and open questions. Captures WHAT to build and WHY from the user''s perspective, at a level engineering and design can act on. Use when requirements are understood and need to become a spec, when writing a PRD/feature spec, or when engineering asks "what exactly are we building?". Do NOT use to record a technical/architecture decision and its alternatives (adr-writer), elicit still-unclear requirements (requirements-gathering-facilitator), review criteria written elsewhere (acceptance-criteria-reviewer), plan flag-gated rollout mechanics (feature-flag-rollout-strategist), write the engineering design doc (tech-spec-writer), or drive a vague app idea end to end (project-orchestrator).'
---

# Product Spec Writer

**Reading key:** A product requirements document (PRD) is a product spec;
quality assurance (QA) checks behavior against it; user interface (UI)
means the screens and controls people use. An architecture decision record
(ADR) records a technical choice and its consequences.

## Purpose

A product spec is the contract between "we agreed on the problem" and
"engineering builds the thing" — and when it's missing, the gap fills
with a dozen private assumptions that only collide at review. This skill
writes that spec: the problem and the user's job, goals and the
explicit non-goals, the scenarios and flows, functional requirements
with acceptance criteria a tester can actually check, edge-case and
error behavior, dependencies, and how success will be measured. It
captures WHAT to build and WHY from the user's perspective, at a level
design and engineering can act on without guessing. It is deliberately
not an ADR: a spec answers "what user-facing thing are we building and
how do we know it's done", whereas an Architecture Decision Record
answers "which technical option did we choose and why" — different
document, different author intent, and the spec routes any such
technical decision to `adr-writer`.

## Use When

- Use when: requirements are understood and need to become a written
  specification (PRD / feature spec) engineering and design can build
  from.
- Use when: engineering asks "what exactly are we building?" or "what
  counts as done?" and there is no crisp answer.
- Use when: a feature needs testable acceptance criteria, explicit
  scope/non-scope, and success metrics before work starts.
- Use when: `requirements-gathering-facilitator` has produced a
  requirements brief and it's time to turn it into a spec.
- Use when: writing a spec for a feature with state-changing actions — the
  spec must name repeated-request outcomes.
- Do NOT use when: the artifact needed is an ARCHITECTURE DECISION — a
  specific technical choice, its alternatives, and consequences — that is
  `adr-writer`; a spec may CITE such a decision but does not make or
  record it.
- Do NOT use when: requirements are still unclear, contradictory, or
  solution-first — go back to `requirements-gathering-facilitator`; a
  spec written on sand is confident fiction.
- Do NOT use when: acceptance criteria already exist and the ask is whether
  they can be verified — that is `acceptance-criteria-reviewer`, which
  reviews and edits nothing.
- Do NOT use when: the task is the flag/rollout MECHANICS (progressive
  delivery, targeting, guardrail auto-rollback) — that is
  `feature-flag-rollout-strategist`; the spec states the rollout INTENT
  and success metrics, not the flag plumbing.
- Do NOT use when: writing the engineering design doc — that is
  `tech-spec-writer`; this skill captures the user-facing what and why.
- Do NOT use when: driving a vague app idea end to end — that is
  `project-orchestrator`, which invokes this skill when its Stage 2 (define the product) begins.

## Inputs to Inspect

1. The requirements brief or equivalent (from
   `requirements-gathering-facilitator` if present): the problem, users/
   jobs, non-goals, constraints, and open questions. Its confirmed lines,
   its constraints and any recorded decisions are the spec's sources: each
   must arrive in the spec unchanged (Workflow step 9).
2. The users and their context: who this is for and the job they're
   doing — the spec is written from their perspective, not the system's.
3. Existing product surfaces this touches: current flows, related
   features, and conventions the spec must fit or deliberately break.
4. Constraints and dependencies: platform, compliance/legal, other teams'
   work, and any technical decisions already recorded (ADRs) that bound
   the design.
5. How success will be judged: the metric(s) or observable outcomes the
   stakeholders named, and any guardrails (what must NOT get worse).

## Workflow

1. **Verify the ground is solid.** Confirm requirements are actually
   understood. If the problem is vague or stakeholders still disagree,
   stop and route to `requirements-gathering-facilitator` — do not paper
   over ambiguity with confident prose.
2. **State the problem and the why.** Open with the user's problem and
   job-to-be-done, the evidence it's real, and why now. A reader should
   understand the point before any solution appears.
3. **Set goals and non-goals.** Goals stated as outcomes (measurable
   where possible). Non-goals stated as explicitly as goals — the scope
   boundary is half the spec's value and where scope creep is prevented.
4. **Describe users, scenarios, and flows.** The roles/personas
   involved, the key scenarios (happy path plus the important
   alternates), and the primary flows. Use user stories or scenario
   narratives — concrete, not abstract capability lists.
5. **Write functional requirements with acceptance criteria.** Each
   requirement is specific and TESTABLE; pair it with acceptance criteria
   (given/when/then or a checklist) a QA engineer could verify without
   asking you. Vague requirements ("intuitive", "fast") are rewritten as
   observable behavior.
6. **Cover edge cases, errors, and states.** What happens on empty,
   invalid input, permission denied, partial failure. Name the behavior;
   hand the error MODEL to `error-taxonomy-designer` and the UI STATE
   design to `edge-state-ux-designer` rather than re-specifying them. For
   every state-changing action, also name the repeated-request outcomes:
   the observable result on a retry, a double submit, a second tab, and a
   stale request, and whether duplicate events are possible. The spec
   states the OUTCOME only; the mechanism belongs to `tech-spec-writer`
   (design) and `command-gateway-architect` (write-path idempotency).
7. **List dependencies and open questions.** Cross-team, platform, and
   sequencing dependencies; and the open decisions still needed —
   including any technical decision that belongs in an ADR, routed to
   `adr-writer` by name. If a product scope or behavior choice remains for
   the owner, do not turn it into an unexplained question or silently pick
   a requirement. Define unfamiliar terms; explain why each viable option
   fits the user's job, its user benefits and drawbacks, and its money,
   setup, and upkeep costs (or what is unknown). Recommend the option that
   best fits the evidenced goals and constraints, with a reason and the
   missing fact that could change it. Ask one decision question at a time;
   keep that requirement open until the owner answers. An architecture
   choice stays with `adr-writer`, not the spec.
8. **Define rollout intent and success.** How it should reach users
   (staged, to whom, gated on what) at the INTENT level, the success
   metrics, and the guardrails. Flag/rollout mechanics are
   `feature-flag-rollout-strategist`'s; the spec says what "success"
   means, not how the flag is wired.
9. **Run the completeness check.** A spec can read well and still leave
   out the thing that hurts real people: who may see what, or what an
   email gives away. Before delivery, work through the completeness check
   in the reference sheet. It is a set of questions, not a form:
   - **Seven topics, each with a plain "applies when" line:** who can see
     and do what; one person in several organizations; statuses and
     shareable links; time rules; records others depend on; what each
     channel reveals; devices and accessibility.
   - **A topic that applies** gets the product rule in the user's words,
     including what must NOT happen. **A topic that does not apply** gets
     one line: "Not applicable" and the reason. No topic is left silent,
     and none is padded.
   - **Carry-over, always:** every constraint in the brief (size,
     deadline, budget, devices, legal) is in the spec unchanged. Every
     requirement names its source: a brief line, a recorded decision, or
     the user's own words. A confirmed decision stays known; never relabel
     it assumed or ask for it again. Anything with no source is a
     proposal: list it under Open questions for the owner's yes, never
     under Requirements.
   - **A rule nobody has decided** is an owner choice: ask it as step 7
     says, one question at a time. Never invent the rule.

   The spec states the RULE only. The design is later work by other
   skills and is not written here: the permission matrix belongs to
   `authorization-matrix-designer`, the organization and membership model
   to `tenant-modeler`, the invitation flow to
   `membership-invitation-designer`, the state table to
   `state-machine-modeler`, and threats and defenses to `threat-modeler`.
   This skill names those owners. It invokes none of them and does not
   wait for them.
10. **Deliver** the spec in the Output Format, with known/assumed/open
    clearly separated. Open with the plain summary, so a person who is not
    technical can see what they are being asked to accept. Label the spec
    DRAFT while any completeness topic or carry-over check is unanswered,
    and do not call it final, complete, or ready. When every line is
    answered, show the check and say the spec is ready for the owner's
    review. Accepting it is the owner's decision, and acceptance is not
    permission to build.

The spec template, the acceptance-criteria patterns, the completeness
check, and the spec-vs-ADR discriminator:
[references/product-spec-sheet.md](references/product-spec-sheet.md).

## Output Format

```
PRODUCT SPEC — <feature>
Spec state:      DRAFT (a completeness line is unanswered) |
                 READY FOR OWNER REVIEW (every line answered; check shown)
Plain summary:   <for the person accepting it, in everyday words: what is
                  in, what is left out, the main risks, and what a yes
                  does NOT allow (for example, starting to build)>
Problem & why:   <user problem, job-to-be-done, evidence, why now>
Goals:           <outcomes, measurable where possible>
Non-goals:       <explicit out-of-scope>
Users/roles:     <who>
Scenarios/flows: <key scenarios: happy + important alternates>
Requirements:    <specific, testable statements, each with its source>
Acceptance:      <given/when/then or checklist per requirement — QA-verifiable>
Edge/error:      <empty, invalid, forbidden, partial-failure behavior>
Repeated-request outcomes: <per state-changing action: retry / double-submit /
                  second-tab / stale-request / duplicate-events outcome>
                 (error model → error-taxonomy-designer; UI states → edge-state-ux-designer)
Dependencies:    <cross-team / platform / sequencing>
Constraints:     <every constraint from the brief, unchanged: size /
                  deadline / budget / devices / legal>
Rollout intent:  <staged? to whom? gated on what?>  (mechanics → feature-flag-rollout-strategist)
Success metrics: <what defines success + guardrails>
Open questions:  <for each owner product choice: terms, viable options and
                  reasons, user pros/cons, money/setup/upkeep or unknowns,
                  recommendation and why, one decision question;
                  technical choices → adr-writer;
                  proposals with no source → the owner's yes>
Completeness check: <topics 1-7: the product rule, or "Not applicable" and
                  the reason; carry-over: constraints n of n, requirements
                  with a source n of n, confirmed items still confirmed
                  n of n, proposals listed>
                 (designs → authorization-matrix-designer, tenant-modeler,
                  membership-invitation-designer, state-machine-modeler,
                  threat-modeler; none is written here)
Known / assumed / open separated
```

## Validation Checklist

- [ ] The problem and user job are stated before any solution; a reader
      grasps the "why" first.
- [ ] Goals AND explicit non-goals are present; scope boundary is
      unambiguous.
- [ ] Requirements are specific and testable; each has acceptance
      criteria a QA engineer could verify unaided.
- [ ] Vague qualities ("fast", "intuitive") are rewritten as observable
      behavior.
- [ ] Edge/error/permission behavior is specified, with the error model
      and UI states handed to their owning skills.
- [ ] Every state-changing requirement names its repeated-request outcomes;
      no idempotency mechanism is spec'd here.
- [ ] Success metrics and guardrails are defined; rollout INTENT is
      stated without specifying flag mechanics.
- [ ] Any technical/architecture decision is routed to `adr-writer`, not
      decided inside the spec.
- [ ] Known, assumed, and open items are clearly separated; the spec
      isn't written over unresolved requirements.
- [ ] An owner-facing product choice teaches terms, option reasons,
      benefits/drawbacks, costs or unknowns, and a reasoned recommendation
      before one question; unanswered choices stay open.
- [ ] The completeness check is shown: each of the seven topics has a
      product rule or "Not applicable" with a reason; none is silent, and
      a role's rule says what that role must NOT see or do.
- [ ] Every brief constraint is in the spec unchanged; every requirement
      names its source; an item with no source is a proposal under Open
      questions; no confirmed decision is relabeled assumed.
- [ ] The spec opens with a plain summary and is labeled DRAFT until the
      check is met; it is never called final, complete, or ready before.
- [ ] The spec writes no permission matrix, tenant model, invitation flow,
      state table, or threat model; each is named as a later owner's work.

## Gotchas

- A spec that opens with the solution and never states the problem lets
  every reader supply their own "why" — and they won't match. Lead with
  the problem.
- "Acceptance criteria" that restate the requirement ("the export works")
  test nothing. Criteria must name observable conditions and outcomes a
  tester can check without you in the room.
- Non-goals feel optional and are the first thing cut; they're what stops
  the feature from doubling in scope by week three. Write them with the
  same care as goals.
- A product spec that starts prescribing database tables, service
  boundaries, or which library to use has drifted into architecture —
  that's an ADR's job. Keep the spec at what-and-why; cite the ADR.
- Success metrics bolted on at the end are usually vanity numbers. Decide
  what would prove the problem is solved, and what must not regress
  (guardrail), while the goals are fresh.
- Writing a confident spec over unresolved requirements doesn't resolve
  them — it hides them until build time. If the brief has blocking open
  questions, they're the spec's open questions too.
- Specifying error copy and empty-state layouts inline duplicates (and
  will drift from) `error-taxonomy-designer` and `edge-state-ux-designer`.
  Name the behavior; delegate the design.
- A spec that says "admin" without saying what the admin must NOT see, or
  "the link expires" without saying what a closed link shows, is not done,
  however tidy it reads. Roles, links, times, and emails are where real
  products leak.
- The completeness check is a set of questions, not a form. A small
  feature for one kind of user answers most topics "Not applicable" in one
  line each. Filling them with invented rules adds scope nobody approved.
- A spec that omits repeated-request behavior ships the AEGIS-013 class of
  defect — the outcome is a spec fact, the mechanism is not; never restate
  the gateway's idempotency design.

## Stop Conditions

- The needed artifact is an ARCHITECTURE DECISION RECORD — a technical
  choice with alternatives and consequences → route to `adr-writer`; the
  spec cites the decision but does not make it.
- Requirements are still unclear or contested → route back to
  `requirements-gathering-facilitator`; do not write a spec that invents
  agreement.
- The request is the flag/rollout mechanics (progressive percentage steps, targeting,
  guardrail auto-rollback, kill switch) → route to
  `feature-flag-rollout-strategist`; the spec states rollout intent and
  success only.
- A requirement cannot be made testable because the desired outcome
  itself is undefined → surface it as a blocking open question for a human
  rather than shipping an unverifiable requirement.
- A completeness topic applies and nobody has decided its rule → keep the
  spec a DRAFT and ask the owner, one question at a time; do not guess the
  rule and do not call the spec ready.
- The answer would be a design (a permission matrix, a tenant model, an
  invitation flow, a state table, a threat model) → state the product rule,
  name the later owner, and stop there; do not write the design.

## Supporting Files

- [references/product-spec-sheet.md](references/product-spec-sheet.md) —
  the full spec template, acceptance-criteria patterns (given/when/then),
  a testable-requirement rewrite guide, the repeated-request-outcomes
  pattern, the completeness check (seven topics and carry-over), and the
  spec-vs-ADR discriminator table.
- `evals/evals.json` — behavior cases including testable acceptance
  criteria, the non-goal discipline, the route-technical-decision-to-
  ADR case, and the completeness-check cases.
- `evals/trigger-evals.json` — discrimination against `adr-writer` (THE
  seam: product spec vs architecture decision), `requirements-gathering-facilitator`,
  and `feature-flag-rollout-strategist`.
