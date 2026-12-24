---
name: change-classification-gate
description: Classify a requested change before starting work — docs-only, UI/style, frontend logic, backend/API, schema/migration, RLS/security, cloud/IaC, AI/agentic behavior, QA/test-only, refactor, bug fix, or release — and map the class to its required validation level and approval path. Locks scope to the approved class and file set; mid-task scope growth forces reclassification. Use when starting any non-trivial change, when a task mixes change types, or when work is drifting beyond what was asked. Do NOT use to pick fast vs full validation depth from touched files (risk-tiered-validation-selector), or to split a broad goal into reviewable tasks (ai-task-decomposer).
---

# Change Classification Gate

**Reading key:** UI means user interface; API means application programming
interface; RLS means row-level security; IaC means infrastructure as code; AI
means artificial intelligence; QA means quality assurance; CI means continuous
integration.

## Purpose

Decide HOW MUCH rigor a change needs before any of it is written. This skill
assigns every requested change one or more classes, maps each class to a
minimum validation level and approval path, and locks the task to that scope —
so "fix a typo" cannot silently become "alter the schema". It is the routing
layer between a request and the discipline the request deserves.

## Use When

- Use when: starting any non-trivial change (more than a trivial single-file
  text edit).
- Use when: a task appears to mix classes (docs + security, bug fix + refactor).
- Use when: mid-task, the work is about to touch a file or layer outside the
  declared scope.
- Do NOT use when: the human is asking conceptually what kind of change
  something is.
- Do NOT use when: the question is whether a specific risky action may proceed —
  that is `human-approval-boundary` (this gate decides the route; that one is
  the stop sign).
- Do NOT use when: shaping an in-progress diff — that is
  `reviewable-diff-discipline`.
- Do NOT use when: picking fast vs full validation depth from the touched
  files — that is `risk-tiered-validation-selector`; this gate sets the
  approval path and scope lock.
- Do NOT use when: the request is too big for one reviewable change and
  needs splitting into ordered, pull-request-sized tasks first — that is
  `ai-task-decomposer`, which plans the tasks; this gate then classifies each
  one as it starts.

## Inputs to Inspect

1. The request itself — every deliverable it names or implies.
2. The files and directories the change will plausibly touch (search before
   classifying; wording alone under-classifies).
3. Repo signals that raise a class: migration dirs, RLS/policy files, IaC dirs
   (`terraform/`, `.github/workflows/`), agent-instruction files,
   billing/payment code paths.
4. Repo policy that defines validation gates (CI config, contribution standards).
5. Any approval already granted in the current conversation, and its exact scope.

## Workflow

1. Decompose the request into concrete deliverables.
2. Assign each deliverable a class from the table below (a task may hold several).
3. The **highest-risk class governs the task's approval path**; per-deliverable
   validation floors still apply per class.
4. Declare the scope contract — classes + expected file set + validation plan —
   and state it to the human before implementing whenever an approval-class is
   present.
5. Route approval-required classes through `human-approval-boundary` BEFORE
   touching them. Check whether an existing, still-active human approval
   already covers the exact action and scope before requesting another.
6. **Scope lock:** during implementation, any file or layer outside the contract
   triggers reclassification (return to step 2) — do not keep coding into the
   new class.
7. At completion, the validation actually run must meet or exceed each class
   floor; any shortfall is disclosed in the closeout, not absorbed.

Class → validation floor (full matrix with examples:
[references/classification-matrix.md](references/classification-matrix.md)):

| Class | Validation floor | Human approval? |
| --- | --- | --- |
| docs-only | links/rendering sanity + review | no |
| ui-style | build + visual check | no |
| frontend-logic | unit tests + build | no |
| backend-api | unit/integration tests | no |
| schema-migration | migration plan + rollback + data-loss note | **yes** |
| rls-security | negative tests + security review | **yes** |
| cloud-iac | plan/diff reviewed before apply | **yes** |
| ai-agentic | eval cases + guardrail review | **yes** when behavior or tool grants change |
| qa-test-only | test run proving intent | no |
| refactor | behavior-preservation proof (tests before/after) | broad/multi-module: **yes** |
| bug-fix | failing case reproduced → passing | no |
| release-deploy | full gate: CI green + evidence + rollback plan; when approved requirements establish local-only, the local-only variant below applies instead of CI | **yes** |

## Hosting Applicability for Release-Deploy

Classify hosting applicability from the **approved requirements and artifacts**,
not from the agent's "local-only" label, a folder name or a stack label.
Hosting-dependent artifacts in the gated change or release — for example
server/API handlers, database or tenant/account code, IaC, or hosted deploy
targets — are affirmative hosted evidence.

- **Local-only variant:** allowed only when the approved requirements
  explicitly establish that no hosted service, account or tenant backend, or
  infrastructure applies (single operator, local artifact only). Record the
  requirement IDs and the approval reference (human approver, approval date,
  IDs, approved scope). The requirement text and its approval record must exist
  at the gated change's merge-base commit (or an earlier commit) and must be
  human-approved through `human-approval-boundary`; the approval must be
  anchored in an external immutable record with a server-side or otherwise
  independently verifiable timestamp (issue or PR comment id or external
  approval-register entry) or in a gate-time human-approval-boundary
  confirmation, not an in-repo file alone. When no merge-base exists (an unborn
  repository, an orphan branch or unrelated history), the local-only variant is
  unavailable unless the approval record is an external immutable record with an
  independently verifiable timestamp predating the change's first work; a
  worktree file, filesystem mtime or note written by the gate agent is not
  evidence, and the absence of a merge-base and its reason are recorded. A
  requirement written or edited in the gated change, or authored by the agent
  running the gate, is not evidence. Verify both at the merge-base where one
  exists and record that commit. The release gate's local-only evidence criteria then apply
  instead of the hosted CI floor, and CI is recorded as `not applicable:
  local-only (<requirement IDs>)`.
- **Hosted floor:** when the requirements name a hosted service, accounts, a
  tenant backend or infrastructure, or hosting-dependent artifacts appear, the
  change stays release-deploy with the full CI-green evidence floor. A missing
  CI run on the exact gated tree remains blocking, so the release gate returns
  NO-GO.
- **Unknown, silent or conflicting evidence:** do not choose the local-only
  variant. A local-only claim that conflicts with hosted-dependent artifacts is
  a conflict; surface it and ask the human to resolve host applicability rather
  than guessing; until then apply the hosted floor.

**Precedence.** This section is the single source of the hosting-applicability
rule; `release-readiness-reviewer` consumes it by pointer, and its restatement
and the summary in `references/classification-matrix.md` are derived from this
section. Whatever this section decides about the floor, the release gate records
that floor's verdict. A conflicting or unknown applicability never suspends the
release gate's verdict and never authorises the local-only variant.

## Output Format

```
CHANGE CLASSIFICATION
Deliverables:    <list>
Classes:         <class per deliverable>
Governing class: <highest-risk class present>
Approval path:   <none | human-approval-boundary for X>
Validation plan: <per class: the floor + anything extra>
Scope contract:  <expected files/dirs>
```

## Validation Checklist

- [ ] Every deliverable classified; none classified from the request's wording
      alone (target files actually inspected).
- [ ] Mixed tasks use the highest-risk class for the approval path.
- [ ] Approval-required classes routed to `human-approval-boundary` before work.
- [ ] Scope contract stated with an explicit file set.
- [ ] Validation plan meets every class floor, or the gap is escalated.
- [ ] For release-deploy, hosting applicability is read from the approved
      requirements and artifacts; the local-only variant is used only when
      they explicitly establish it, the requirement IDs and approval record
      (human approver, date, IDs, scope) are human-approved through
      `human-approval-boundary` and exist at the merge-base; the approval is
      anchored in an external immutable record or a gate-time
      human-approval-boundary confirmation, not an in-repo file alone; when no
      merge-base exists (unborn, orphan or unrelated history), the approval is
      an external immutable record with an independently verifiable pre-change
      timestamp; a requirement written or edited in the gated change is not
      evidence, and a conflicting claim (including hosting-dependent artifacts)
      is surfaced to the human with the hosted floor kept.

## Gotchas

- "Quick fix" prompts routinely hide schema or security surface — inspect the
  files before classifying, not after.
- A "local-only" label is not a requirement: only approved requirement IDs
  that establish no hosted surface can take the release-deploy local-only
  variant.
- Hosting-dependent artifacts are evidence too: server/API, database or
  tenant/account code, IaC, or a hosted deploy target conflicts with a
  "local-only" claim even when the requirements are silent.
- A docs task that edits agent-instruction files (CLAUDE.md and kin) is NOT
  docs-only: instruction files steer future automated behavior. Treat as
  ai-agentic.
- Test-only changes can still change effective behavior (snapshot regeneration,
  fixture edits that mask regressions).
- Refactors advertised as behavior-preserving need proof, not assertion.
- The gate is cheap; re-running it on scope growth is the point. Skipping
  reclassification because "we're almost done" is the exact failure mode this
  skill exists to stop.

## Stop Conditions

- Mid-task scope growth into a new class → stop and reclassify. Proceed only
  under a still-active approval covering the expanded scope, or obtain one.
- The change cannot be confidently classified (unclear which layers it touches)
  → stop and ask.
- A class's validation floor cannot be met (e.g., no test runner available for
  a backend change) → stop and surface the gap instead of shipping below floor.
- A release is claimed "local-only" while the approved requirements name a
  hosted service, account or tenant backend, hosting-dependent artifacts
  appear, or the requirement/approval record is absent at the merge-base, lacks
  the human approver, date, IDs, scope or an external immutable approval anchor
  or gate-time human-approval-boundary confirmation, or (when no merge-base
  exists because the repository is unborn, orphan or has unrelated history) is
  not an external immutable record with an independently verifiable pre-change
  timestamp → reject the local-only variant, keep the hosted evidence floor (the
  missing CI remains blocking), and surface the conflict or missing approval
  evidence for the human to resolve.

## Supporting Files

- [references/classification-matrix.md](references/classification-matrix.md) —
  full matrix: per-class definitions, examples, validation detail, common
  misclassifications.
- `evals/evals.json` — trigger + behavior cases.
- `evals/trigger-evals.json` — discrimination within the change-governance
  cluster (`human-approval-boundary`, `reviewable-diff-discipline`).
