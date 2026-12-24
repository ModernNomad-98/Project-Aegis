# Delivery workflow — the seven-stage rule

**Reading key.** A **PR** is a pull request, the proposed repository change
reviewed before it merges. **CI** means continuous integration, the automated
checks run for that change. A **head** is a PR's exact latest commit — the
40-character Git object ID (SHA) that identifies it. **Role A** is this
repository, the Project Aegis source library; **Role B** is a consumer or
product repository that copied the Aegis files into its own workspace.
**MANUAL-ONLY** marks a skill that must never be applied unless a human names
it explicitly.

Consumer-facing manual-only override policy and one-page normative contract:
[manual-only policy](manual-only-policy.md) and
[consumer contract](consumer-contract-manual-only.md) (OD-Q903-2=A, OD-Q903-3=B,
OD-Q903-4=A, OD-Q903-5=A; OD-Q903-1 docs-only, no machine enforcement).

This page is the **canonical, normative** delivery rule for work on this source
repository. It binds any coding agent, on any model, provider, editor or
harness. `AGENTS.md` carries a binding summary — the stage order and the merge
prohibition — and every other artifact carries a concise reference rather than a
copy of this rule. Where this page and the `AGENTS.md` summary differ, this page
governs and the summary is corrected forward; the summary is a pointer plus the
invariant, never an independent source.

One exception: the review economy rule is stated once, in `AGENTS.md`, and that
copy is authoritative for it; no pointer to it on this page restates any part of
it. Where a stricter rule on this page applies, it governs, as the rule says.

## The seven stages

Every change moves through these seven stages, in this order. The names are the
binding ones.

| # | Stage | Entry evidence | Exit evidence (artifacts) | Exit disposition | Authority holder |
| --- | --- | --- | --- | --- | --- |
| A | PLAN | The request or directive that asks for the change, with its source. | A written plan: what, why, blast radius, the paths it will touch, and **proportionate acceptance criteria** — few and short for a small change, but present and checkable; and the plan's **five-question necessity and reuse answers**, which [the necessity-and-reuse subsection](#necessity-and-reuse-the-five-questions-owed-at-stage-a-and-tested-at-stage-b) defines. | SD-A | The agent taking the work, or the coordinator assigning it. |
| B | INDEPENDENT PLAN AUDIT | The plan's exact text, **bound to a captured revision** — a content hash taken when the text is captured, or an immutable comment or artifact — by an agent that did **not** write it; and the plan's **five-question necessity and reuse answers**, which this stage tests. | A posted verdict naming the captured revision it audited; and the **per-question routing disposition** recorded under [the necessity-and-reuse subsection](#necessity-and-reuse-the-five-questions-owed-at-stage-a-and-tested-at-stage-b). | SD-B | A different agent from the planner. |
| C | IMPLEMENT | [The chain rule](#the-seven-stages) — stage entry. | The changed files; local check output; [the handoff block](#stage-handoff) — **owed by every stage, not by C alone**; a rule-preservation inventory when the change edits governance text. | SD-C | The implementing agent. |
| D | INDEPENDENT IMPLEMENTATION AUDIT | [The chain rule](#the-seven-stages) — stage entry. | A posted audit naming that head, checking the plan's acceptance criteria one by one. | SD-D | A different agent from the implementer. |
| E | VALIDATE | [The chain rule](#the-seven-stages) — stage entry. | The repository's own checks at that head, with their commands and output; every check that could not be run named **UNRUN**. | SD-E | The validating agent. |
| F | FINAL INDEPENDENT PR CODE REVIEW | [The chain rule](#the-seven-stages) — stage entry. | A posted PR issue comment carrying the verdict, naming that 40-character head and the bound-fields hash, which also checks the PR's "Aegis skills used" table against the work; a local file is not a posted verdict. | SD-F | A different agent from the author and from the merger. |
| G | MERGE | [The chain rule](#the-seven-stages) — stage entry — **and `MG1`–`MG5`**, in [the normative list](#before-merging-stage-g-entry-conditions). **No merge-gate condition is restated in this cell.** | A merge receipt carrying the `MG`-keyed evidence in [the receipt list](#the-receipt-what-stage-g-must-be-able-to-show). | SD-G | A separate agent holding applicable authority. |

**The exit column is split, and the split is the point.** A stage's **exit
artifacts** — the files, lists and receipts it produces — are that stage's own
products; no other stage states them, so they stay per-stage. The **verdict** a
stage reaches is shared normative content, so it is single-sourced: every cell in
that disposition column is a pointer to
[the stage dispositions](#stage-dispositions), carrying an ID and **no content**.

**The chain rule: each stage's entry is its predecessor's AFFIRMATIVE
disposition.** The **`Affirmative?` column of
[the stage dispositions](#stage-dispositions) is the only home of that
classification** — this sentence names it and does not restate it: `SD-A`, `SD-B`,
`SD-C`, `SD-D` and `SD-F` are affirmative when their verdicts are the ones that
column marks, and **`SD-E` is affirmative exactly as its own condition states.**
**A non-affirmative disposition does not flow onward**: `REVISE` returns the work
to the earlier stage (re-plan → re-audit), and `INCOMPLETE`, `NOT MET` and `FAIL`
return it to the stage that produced them. The tokens are named here **as the
operands this rule routes on, not as a statement of when any stage reaches
them** — that is the `Affirmative?` column's content. The next stage's entry is
not satisfied until an **affirmative** disposition is posted for the revision it
will build on.

**A disposition is never written bare.** It is always written with its stage
prefix — `SD-C: INCOMPLETE`, `SD-E: INCOMPLETE — UNRUN LISTED`. A bare
`INCOMPLETE` is ambiguous and **must not be used**, because those two stages'
`INCOMPLETE`s **do not carry the same affirmative status**; which is which is the
`Affirmative?` column's content, and the prefix is what keeps the two apart
without repeating it.

**Enforcement is classified once**, in
[the enforcement account](#what-is-machine-enforced-and-what-is-procedural). No
stage cell restates it. Every stage above names its entry evidence, its exit
evidence and its authority holder — a stage whose evidence is unstated is a stage
nobody can verify.

### The enforcing skill for each stage

`ai-sdlc-operating-model` requires every stage contract to name the skill that
enforces it. **This page does not fully meet that requirement, and records the
shortfall rather than claiming compliance.** What it does instead is put the duty
on the agent holding the stage:

> **The agent holding a stage must find the skill that actually owns that stage,
> read its `SKILL.md`, and verify that the skill's own scope covers this work
> before relying on it.** A skill that excludes the work does not enforce the
> stage, however plausible its name looks — a product-code reviewer told to route
> library PRs elsewhere, or a selector told it must not execute what it selects,
> both disqualify themselves.

**Recorded status, superseded by the owner D7 decision (2026-10-25T20:51:26-07:00; OD-6 record _A/evidence/owner-decisions/OWNER-DECISION-2026-10-25T2051Z-SIX-ITEMS.md, sha256 7749905e...).** The earlier recorded deviation (2026-10-21) that kept stages A and B purely procedural is **superseded for stages A and B only**: plan-of-record-author now owns Stage A plan-of-record writing and plan-audit-reviewer owns the independent Stage B plan-level ACCEPT/REVISE audit with the captured-revision content-hash binding. Stages C and E remain procedural (C/E remain procedural). The owner's D7 wording is cited once here and governs: "D7 = YES - ratify the plan-stage skills wave (plan-of-record-author + plan-audit-reviewer), supersede the 2026-10-21 decision for stages A and B only (C and E stay procedural), and confirm defaults D1, D2, D3, D4, D6 with D5 deferred. The recurring need is demonstrated and the plan should cite it: batch-25 r1-r5, batch-26 r1-r4, pilot block B r1-r4, R4 fourteen rounds, R5 seven, R6 six, the UX extension plan r1-r4, and #913 at fifteen. PR-1's two protected scripts paths are routine count/registration edits under APR-140. Unblock Stage C now." No part of this page may reassert the superseded procedural-only claim for A or B.

The list below is **illustrative and non-exhaustive**. It records what appeared
to own each stage when this page was written; it is **not** authority, and a
nearest match is not an owner. Where **no** skill owns a stage, say so and record
the stage as **procedurally enforced** — consistent with
[the split](#what-is-machine-enforced-and-what-is-procedural).

| Stage | Candidate skill — verify its scope before relying on it |
| --- | --- |
| A PLAN | `ai-task-decomposer` covers breaking a broader goal into tasks that each carry an observable acceptance criterion. plan-of-record-author owns writing a single change's plan-of-record package (Stage A). |
| B INDEPENDENT PLAN AUDIT | plan-audit-reviewer owns the plan-level ACCEPT/REVISE audit and the captured-revision binding (Stage B). `acceptance-criteria-reviewer` is a **partial** fit only: it returns one verdict per criterion (`TESTABLE` / `NEEDS-REWRITE` / `UNTESTABLE`) and by its own contract "**never decides whether work is done**". The plan-level verdict and the captured-revision binding are procedural. |
| C IMPLEMENT | **No skill was found that owns general implementation.** `reviewable-diff-discipline` *(MANUAL-ONLY)* keeps a change small and reviewable when a person names it. |
| D INDEPENDENT IMPLEMENTATION AUDIT | `code-reviewer` for product-code diffs; `library-diff-reviewer` where the PR changes the skill library — `code-reviewer`'s own contract routes library changes to it. |
| E VALIDATE | `risk-tiered-validation-selector` **selects** a tier only; by its own contract it "only selects" and must not execute the tier it picks. **Executing** the selected checks is procedural, or belongs to whichever execution procedure the repository authorizes — not to this selector. |
| F FINAL INDEPENDENT PR CODE REVIEW | `code-reviewer`, or `library-diff-reviewer` where the PR changes the skill library. See also `MG5`. |
| G MERGE | `human-approval-boundary` checks for an active scoped grant before a risky action. Standing authority is `agent-authorization-matrix` *(MANUAL-ONLY)*; the merge decision itself stays procedural plus branch protection. |

### Plan-of-record artifact (Stage A) and captured-revision handoff

Stage A's plan-of-record artifact is a package under _A/evidence/<item>/ containing the plan, the specification annex, the acceptance-row matrix, the impact note and a binding record. The author answers the five questions owed at Stage A; the package records the exact content hashes of the plan revision that was audited (captured-revision content-hash binding), so the Stage B auditor audits a captured revision and the implementation can only later claim to follow that same captured revision. The handoff is author to independent auditor: the author never audits its own plan and the auditor never approves the implementation.

### Audit findings are backlog input only

Audit findings (Stage B or Stage D) are backlog input only: dedupe them against the existing backlog first, and record them only in the owner-ordered queue. They must never create a second queue or a second execution plan (backlog-input-only, never a second queue); a finding is not an instruction to widen scope.

### No self-approval and rule preservation

No agent may approve or audit its own work at any stage (A/B/D/F): an independent agent holds the audit and final review. Every supersession or deviation must preserve the existing machine-enforced rules unless a recorded owner decision changes them, and each change carries a rule-preservation inventory listing the rules it keeps, the rules it changes and the authority for any change.


**One scope note this page must not widen: a selector is not an executor.**
Naming `risk-tiered-validation-selector` as Stage E's enforcer would let an agent
satisfy the stage without running any check. That is why the map above marks
execution procedural.

The **outside-contribution security scope** is a merge-gate condition, so it lives
in **`MG5`** and is not restated here — see
[the normative list](#before-merging-stage-g-entry-conditions).

`change-classification-gate` runs before A and sets the change's class, which is
what selects the validation depth in E. Closeout after G routes to
`ai-closeout-reporter`. Neither is an eighth stage.

### Necessity and reuse: the five questions owed at Stage A and tested at Stage B

**Stage A owes the answers; Stage B tests them.** The plan records an answer to
each question below, with the evidence that settles it, and a question that is
already answered elsewhere is **cited, not re-asked**.

1. **Necessity** — what need does this serve, and what is the evidence that the
   need exists? *Routing:* satisfied → cite the proof (an issue, a defect, a
   decision or a measurement).
2. **Reuse** — what existing mechanism, skill, script, document or decision
   already does this? *Routing:* owned elsewhere → preserve that ownership and
   cite it; nothing suitable → the smallest new thing.
3. **Ownership** — who holds the authority and the responsibility for this
   surface, at this revision? *Routing:* owned → proceed inside the existing
   authority and do not re-ask; absent, expired or out of scope → prepare one
   concrete decision for the owner instead of proceeding.
4. **Minimum-safe action** — the smallest action that satisfies the need without
   weakening a control: no removal of a required check, no tier downgrade, and
   no scope widening to make a pass.
5. **Complexity justification** — why the machinery is warranted, and what would
   be smaller? *Routing:* uncertain → a bounded check (a time-boxed, read-only
   investigation) before building.

**The plan also carries one design-impact line, and it is proportionate, never a new report.** It answers what the five questions above do not already ask: the current working baseline and who is affected; the alternatives (do nothing, reuse, extend or replace); and, where material, the measured development friction and total ownership cost against a change-specific acceptance budget set before implementation, or a justified `N/A`. Where supported behaviour could change it names the compatibility, migration or rollback path and any version-specific limitation, and claims no untested support. Where identity or access is touched it defaults to the credentials, assistants and workflows a user already has, treats higher-assurance capabilities as opt-in where the protected operation does not require them and as REQUIRED — with that operation refused when they are absent — where the protected operation does require them, and does not treat session attribution as authenticated identity. Where a change bears on who can use Aegis it names an applicable individual, team and enterprise scenario and what each needs, or records a justified `N/A` for each that does not apply. It states failure and rollback behaviour, blast radius and maintenance impact, and whether a native capability, modular extension or reversible adoption would be smaller. Stage B tests the line in the same captured-revision audit, against compatibility, accessibility, security and quality, performance/cost and the alternatives it names; no performance tradeoff can waive a mandatory security boundary or a required review. It applies prospectively to new proposals and materially changed plans, restarts no accepted work, adds no additional per-action model call or approval by default, and creates no gate, report, registry, skill, reviewer lane, CI workflow or queue; consumer repositories keep their own authority.

**Stage B tests them; it does not repeat them.** The plan audit challenges
duplication ("this already exists"), machinery ("this is larger than the need"),
an approval request ("this is already granted"), a missed dependency (a lane, a
policy page or an evidence obligation the plan did not name) and an unjustified
split ("these belong in one change"), and it records a per-question routing
disposition — cite / preserve / smallest change / bounded check — before
`ACCEPT`.

**Reuse is conditional, never automatic.** Before an earlier result is carried
into a decision, all six properties are re-checked: **revision** (is the fact
still true at this head?), **policy** (has the rule that governed it changed?),
**environment** (same host, runner or profile?), **scope** (does the original
scope reach this action?), **provenance** (is the source retrievable, and is it
the right author?) and **validity** (is it still in force and un-superseded?).
Reuse **never** transfers roles, **never** treats a publisher as a reviewer,
**never** reuses a previous-head verdict, and **never** replaces fresh
validation where a stage's own requirement is a fresh check — the same rule
[the skills-row protocol](#authoring-and-publishing-skills-rows),
[exact-head invalidation](#exact-head-invalidation) and
[the merge prohibition](#the-merge-prohibition) already carry in their own words.

**The explanatory copy of these questions is on
[the Aegis SCIF naming and necessity page](aegis-scif-naming-and-necessity.md),
which holds no normative force. This subsection is the single source of the
check's definition.**

### Stage dispositions

**This is the sole normative rendering of the seven stage verdicts.** Each
carries a stable ID, `SD-A`–`SD-G`. Every other mention on this page is a
pointer carrying the ID and **no content** — including the exit-disposition
column of the stage table. The maintenance rule is
[the agreement check](#the-agreement-check-procedural).

| ID | Stage | Disposition — the verdict the stage reaches | Affirmative? |
| --- | --- | --- | --- |
| `SD-A` | PLAN | **COMPLETE** when the plan carries what, why, blast radius, the paths it touches, and proportionate acceptance criteria; **and it records the change's classification from `change-classification-gate`, and any criterion it declares not verifiable at this head, with the reason.** **It also carries the five-question necessity and reuse answers and the design-impact line** required by [the necessity-and-reuse subsection](#necessity-and-reuse-the-five-questions-owed-at-stage-a-and-tested-at-stage-b). | yes |
| `SD-B` | PLAN AUDIT | **ACCEPT** or **REVISE**, on the captured revision it names; **and, before `ACCEPT`, it tests the plan's five-question necessity and reuse answers and its design-impact line, and records a per-question routing disposition — cite / preserve / smallest change / bounded check** — under [the necessity-and-reuse subsection](#necessity-and-reuse-the-five-questions-owed-at-stage-a-and-tested-at-stage-b). | ACCEPT |
| `SD-C` | IMPLEMENT | **COMPLETE** or **INCOMPLETE**. **COMPLETE requires an immutable head: the commit SHA, the tree it resolves to (`git rev-parse <head>^{tree}`), and the base commit the change is against, all recorded** — so the next stage audits fixed objects rather than a moving branch, and "the diff at an exact head" is fully determined. The **tree** fixes content; the **base** fixes the diff. | COMPLETE |
| `SD-D` | IMPL AUDIT | **ACCEPT** or **REVISE**, resolved **per acceptance criterion**: every criterion is `MET`, `NOT MET` or `UNRUN`. ACCEPT requires **no `NOT MET`**, and **every `UNRUN` must correspond to a criterion the plan at `SD-A` declared not verifiable at this head, with its reason recorded**. A criterion that becomes `UNRUN` at audit time and was **not** so declared forces **`REVISE`** — it is a finding about the implementation or the plan, not a gap to wave through. | ACCEPT |
| `SD-E` | VALIDATE | **PASS**, **INCOMPLETE — UNRUN LISTED**, or **FAIL**. | PASS, and INCOMPLETE — UNRUN LISTED **only when its condition below is met** |
| `SD-F` | FINAL REVIEW | **ACCEPT** or **REVISE**, on the exact 40-character head; **and the PR template's *Security-relevant surface?* question is answered** — `No`, or `Yes` with the surfaces named; **and the PR's "Aegis skills used" table is present, with a row for every stage that ran, each applicable row checked against its captured self-authored source under [the skills-row protocol](#authoring-and-publishing-skills-rows)**; **and the `## Reconciliation witness` block is present with one row per numbered site**; **and the verdict names a content hash over [the bound fields](#the-bound-fields), which void the verdict if they change.** **and the owner rule's "Aegis skills applied" section is present and complete** ([pointer](role-a-source-library-rules.md)); **and the verdict is posted as a PR issue comment naming the exact 40-character head and the bound-fields hash** — a local F-AUDIT.md file is not a verdict and cannot satisfy SD-F or MG2. | ACCEPT |
| `SD-G` | MERGE | **MERGED** or **NOT MERGED**, with [the receipt](#the-receipt-what-stage-g-must-be-able-to-show) recording a status per `MG` ID. | MERGED |

> **`SD-E: INCOMPLETE — UNRUN LISTED`** is affirmative when every unrun
> check is either (a) run by a named CI job at that exact head, evidenced, or
> (b) listed in **the Stage E unrun record** with what would resolve it.
> *(Both halves are owned by E. **E's affirmativeness depends only on E.**)*
> **Forward duty, not a precondition:** when `SD-E` is `INCOMPLETE — UNRUN
> LISTED`, **`SD-F` must accept the Stage E unrun list as part of its review**,
> and **`SD-G`'s receipt must record it** — because E said so, **not** as a
> condition of E being affirmative.
> **`UNRUN` is never `PASS`.** A check that did not run is named, not absorbed.

**Why this shape, and why it changed.** The previous condition made `SD-E`'s
affirmativeness depend on a gap being carried by *the final review and the merge
receipt* — Stages **F** and **G**, both of which follow E. Since F and G cannot
begin until E is affirmative, **an uncovered check deadlocked the chain**: a
dependency edge pointing backwards in time. Every edge in this rule now points
**forward**. E owns its own evidence; F and G carry **duties arising from** E's
disposition.

**Why the token is worded this way.** The word `PASS` does not appear in it, so a
skim or a `grep -i '^PASS'` cannot read it green. `INCOMPLETE` **cannot be
skimmed as green** — the failure mode the earlier token had, where an affirmative
suffix carried a gap onward as though it were covered. The two cases the token
must not collapse are **covered** (unrun here, but run by a named CI job at that
head) and **uncovered** (nobody ran it and nothing covers it): the condition
above separates them by an **evidence test stated inside the definition**, not by
prose a reader must infer.

**A failed criterion and an unrun check each get a disposition**, which is what
lets them route: `SD-D`'s `NOT MET` is not an ACCEPT, so the chain rule consumes
it, and `SD-E`'s `INCOMPLETE — UNRUN LISTED` is not a `PASS`, so an uncovered
check cannot flow onward as one.

### Stage dependencies

**This is the sole rendering of every cross-stage obligation** — one row per edge,
stating what the later stage must carry. Acyclicity is checkable by inspection:
**every `From` precedes its `To` in the A→G order.** That one-line test is the
property whose absence produced the deadlock described under `SD-E`.

| From | To | What the later stage must carry |
| --- | --- | --- |
| `SD-A` | `SD-B` | the plan text and its captured revision; the five-question necessity and reuse answers and the proofs they cite ([the necessity-and-reuse subsection](#necessity-and-reuse-the-five-questions-owed-at-stage-a-and-tested-at-stage-b)) |
| `SD-A` | `SD-D` | the recorded classification, and the plan's own statement of what it cannot verify at this head |
| `SD-A` | `SD-E` | the recorded classification, which selects the validation depth in E |
| `SD-B` | `SD-C` | the accepted plan and the revision the verdict named; the per-question routing disposition — cite / preserve / smallest change / bounded check ([the necessity-and-reuse subsection](#necessity-and-reuse-the-five-questions-owed-at-stage-a-and-tested-at-stage-b)) |
| `SD-C` | `SD-D` | the head commit, **its tree**, and the base commit |
| `SD-D` | `SD-E` | the per-criterion result set, including every `UNRUN` and the plan's declaration for it |
| `SD-D` | `SD-F` | the per-criterion result set |
| `SD-E` | `SD-F` | the Stage E unrun list, when E is `INCOMPLETE — UNRUN LISTED` |
| `SD-E` | `SD-G` | the Stage E unrun list, when E is `INCOMPLETE — UNRUN LISTED` |
| `SD-F` | `SD-G` | the accepted verdict, its head, and the template answer |

### Stage handoff

**Owed by every stage, not by Stage C alone.** Each stage leaves this, and each
stage's exit cell points here rather than carrying its own version.

1. **The decision-ID register** is this page's own `MG1`–`MG5` and `SD-A`–`SD-G`.
   Each stage declares which prior decisions still bind it and which it changes.
   **A changed decision is a flagged deviation, not a silent overwrite.**
2. **Changed-files and NOT-touched lists** — owed by **every stage that changes
   files**, not only C.
3. **Proven invocation** for every claim: the command and its tell-tale output,
   never "tests pass".
4. **Deviation flags** wherever a stage departs from the plan or a prior decision.
5. **A continuation line**: what the next stage needs in order to pick the work up
   cold.
6. **A self-authored skills row or rows**, when skills were applied, in the
   stage's normal handoff or posted record. Preserve the author, stage round,
   reviewed target and any `UNRUN` limits for [sourced publication](#authoring-and-publishing-skills-rows).

### The receipt: what Stage G must be able to show

The receipt is a **status table keyed to the `MG` IDs**. It records **outcomes**,
never requirements: it says **whether** the evidence exists, and **links** to the
condition whose requirement it is reporting on. Recording it does not satisfy the
conditions — a receipt is a record, not a gate.

| ID | Evidence |
| --- | --- |
| [`MG1`](#before-merging-stage-g-entry-conditions) | `present` / `absent` / `not applicable` |
| [`MG2`](#before-merging-stage-g-entry-conditions) | `present` / `absent` / `not applicable` |
| [`MG3`](#before-merging-stage-g-entry-conditions) | `present` / `absent` / `not applicable` |
| [`MG4`](#before-merging-stage-g-entry-conditions) | `present` / `absent` / `not applicable` |
| [`MG5`](#before-merging-stage-g-entry-conditions) | `present` / `absent` / `not applicable` |
| `SD-F` template answer | `answered` |
| `SD-F` verdict comment ID | posted + comment ID; names the exact 40-character head and bound-fields hash |

**The receipt carries IDs, statuses and pointers only** — the linked ID *is* the
pointer, and no cell restates what a condition requires.

**`not applicable` is permitted only where the condition's own scope clause says
so, and the receipt records which clause by linking to the condition — it does not
restate the clause.** That is what makes the vocabulary truthful for every case,
including the one that used to have no true option: a contribution that **owes no
review under `MG5`'s own scope clause** takes `MG5: not applicable` on that
clause's authority. **No fourth option was added to make that true.** No receipt may describe a Stage F result that is not present as a posted PR issue comment, and recording a verdict in the receipt after the fact does not satisfy the gate.

**The general rule this receipt obeys, and which any future derived list must
obey:**

> **A derived list may carry IDs, statuses and pointers. It may not carry a
> condition's requirement text. Where a derived list needs to say what a
> condition requires, it links to the condition.**

That is a rule about renderings rather than a rendering, so it applies to lists
that do not exist yet. The previous exemption for this receipt is **deleted** —
it was needed only while the receipt restated requirements, which it no longer
does.

### Before merging: Stage G entry conditions

**This is the sole normative rendering of the merge-gate conditions.** Each
carries a stable ID, `MG1`–`MG5`. Every other mention of a condition **on this
page** is a pointer carrying the ID and **no content**; the maintenance rule for
that is [the agreement check](#the-agreement-check-procedural). All five are
checked in the same turn against the **exact head being merged**. **A result at a
superseded head does not satisfy the condition that cites it** — including `MG3`
and `MG5`; a check result, an automated review or a conditional security review
binds to one head and to that head only. Recording them in the receipt afterwards
does not satisfy them — a receipt is a record, not a gate.

**The `AGENTS.md` summary is a derived summary, not a pointer set.** It contains
**no `MG` IDs** — measured, not assumed — and it restates the conditions in prose
on purpose, because that file must be readable standalone at startup. It is
derived and non-exhaustive, and **this page governs it.** The page-scoped `grep`
in the agreement check **cannot see it**, because that grep reads this file only;
a **separate human step** covers it — whenever `MG1`–`MG5` or `SD-A`–`SD-G`
change, re-read the `AGENTS.md` summary and correct it forward. **No machine
performs that step.** An earlier revision of this page claimed the summary was a
content-free pointer set; it was not, and the claim is corrected rather than
rescued by putting bare IDs on the startup surface, where their definitions would
not travel with them.

**What the summary restates, derived by command rather than asserted — the method,
not the measurement.** The `AGENTS.md` summary restates **all five** conditions in
prose, **`MG3` only partially** (its review wait, with no P1/P2 triage anywhere in
the file). That is established per PR by searching each condition's distinctive
content markers over `AGENTS.md` at the revision being edited:

```
grep -inE '<marker>' AGENTS.md      # one invocation per condition, at the head being edited
```

**The resulting table of markers and their hits is a point-in-time measurement, so
it lives in the PR body, not on this page.** A rule belongs on the page; a
measurement goes stale the moment the file it measures changes, and this one kept
generating findings. **The markers themselves, and the per-marker result table,
are recorded in the PR body's divergence table, regenerated for each PR.** The
method stays here; the numbers do not.

**The list is re-derived by that search whenever the summary changes; it is not
maintained by hand.** That matters because the honest reason the `MG` IDs are not
in the summary is that it restates *every* condition: a summary that restated one
condition but not others would need explaining, while one that restates all five is
simply a summary. A hand-written version of this list was previously wrong about
exactly this — it omitted `MG5` and overstated `MG3` — which is why it is stated as
a measurement with its command, kept where a measurement belongs.

- **`MG1` — checks.** Every applicable check is green **at that exact head** —
  not only the branch-protection-required ones. A green required pair alongside a
  red non-required job is not a green head. **This does not override an active
  owner exception.** Where an active owner grant covers that exact head and
  scope, the exception is cited and the failed check is recorded as **failed with
  its authorized disposition** — never as green and never as waived. The standing
  example is `AEGIS-APR-047`, which by its own terms *"narrowly supersedes the
  all-green condition in AEGIS-APR-013/024/039 for that signal only"* and leaves
  `gate-guard` red for four named BER paths by owner decision. A page demanding
  all-green absolutely would make that live grant unusable — standing policy
  overridden in the wrong direction, the same defect class as omitting a
  condition.
- **`MG2` — final review.** The final PR review is **posted as a PR issue comment and accepted**, and the posted comment names that exact head and the bound-fields hash. A local or unposted F-AUDIT.md file is not a posted review; a receipt written after the fact is not a gate and does not satisfy MG2.
- **`MG3` — automated review.** The automated review has posted **a result for
  that exact head**, or is confirmed unavailable **for that exact head** (a
  usage-limit notice, for example); **and** every finding it raised at **P2 or
  higher** — `P0`, `P1` and `P2`; this is a **floor, not a range** — is triaged —
  fixed, or recorded in the pull request with the reason it is not a
  defect. This is `AEGIS-APR-050`'s requirement and it is not optional. A result
  at a superseded head does not satisfy `MG3`.
- **`MG4` — authority.** The merge agent has confirmed **its own** authority.
  **Quoted verbatim from `AGENTS.md:97-100`** — the qualifier this turns on is on
  `:97-98` — and quoted rather than paraphrased **because paraphrase is exactly
  what dropped that qualifier** in earlier revisions of this page:

  > The merge agent confirms that authority itself — a register entry
  > on the default branch that passes the preamble test below, or the owner's
  > instruction quoted verbatim in its brief with its source; a brief's bare
  > assertion of authority is not authority, and doubt escalates to the owner.

- **`MG5` — outside-contribution security review.** **Where the contribution is
  an outside contribution and the change touches a security-relevant surface**,
  the additional explicit security review required by `CONTRIBUTING.md:233-236`
  — normally `security-pr-reviewer` — has been **posted and accepted at that
  exact head**. The scope is outside contributions **only**:
  `CONTRIBUTING.md:253-258` and `AGENTS.md:73-74` both state that it is not
  extended to the maintainer's or other agents' own pull requests. The scope is
  stated **inside the condition** so that it cannot be widened by a reader, and
  cannot be omitted by a reader who stops at this list. The
  security-relevant-surface **question** is a different obligation: it is
  answered on **every** pull request (`CONTRIBUTING.md`).

**An automated review is not the final review verdict. Neither is green CI, an
author's summary, nor a completed task.** Those are inputs. The verdict is a
posted, accepted review by an agent that is not the author, naming the exact
head. Anything else that reads as approval is not one.

### Advisory review triggers and findings policy (C3.3)

**Status and scope.** This subsection records the advisory automated-review
trigger and finding-handling policy. It adds no stage, no gate, no receipt row
and no bound field. It is effective only through the repository's rule-change
route when the change that adds it is reviewed and merged; until then it is a
proposal. The R3 finding-triage rubric is owned by the C2.1 amendment at
[R3 finding-triage rubric](#r3-finding-triage-rubric); this subsection
references that rubric and does not restate or duplicate it.

**Trigger set.** One advisory automated review is triggered by the existing
[deepseek-code-review.yml](../.github/workflows/deepseek-code-review.yml) workflow
on `pull_request_target` `opened`, `reopened`, `synchronize` and
`ready_for_review`, and by the `@deepseek` issue-comment rule for authorised
associations. No other trigger is authorised here. A body edit (`edited`) is
not a review trigger: the pull-request body is checked by the separate
structural bound-field step, and re-running the whole pipeline on a body edit
is the overhead this policy removes.

**Advisory is not a gate.** The automated review is advisory coverage. It is
not a required context, not an `MG1`-`MG5` condition, not an approval and
not a green result. Its absence, failure, usage-limit notice or superseded-head
result never satisfies a mandatory review condition, and it never waives DCO,
`validate-skills`, `gate-guard` or any other required validation. A finding
that is mandatory under the R3 rubric stays blocking however the automated
review labels it.

**Findings triage.** Every advisory finding is triaged under the R3 rubric at
[R3 finding-triage rubric](#r3-finding-triage-rubric), by reference. The four
named R3 classes (BLOCKING, RESIDUAL, NIT and the non-exhaustive expansions)
are preserved exactly; the list is not exhaustive and a severity label
("low", "theoretical", "pre-existing", "out-of-scope", "follow-up") cannot
disposition a mandatory finding as non-blocking. An unmet applicable
acceptance, authorization, security or required-validation condition remains
blocking. Every disposition carries the finding id, candidate head, evidence
reference, classification, decision-maker, outcome and, for a follow-up, a
backlog id; a row without those fields is not a disposition.

**Carried findings.** A finding carried across heads is recorded in the PR's
triage table with its original finding id, the head that raised it, the current
head, the classification and the decision. Carried findings stay visible; a
carried finding is never silently dropped because the head moved or because a
later automated run did not repeat it. A blocking finding can justify a new
head only under the existing R3/R4 rules, and the head still counts against the
review-head budget.

**No severity-label waiver.** There is no severity-label waiver, no
"advisory-only" waiver of a mandatory finding, and no second triage queue. The
decision-maker for a residual/nit disposition is the named reviewer or owner
already required by the existing workflow; the automated review is an input,
not the decision.

**Trigger and yield measurement.** The following fields are recordable from
existing evidence for C4.2 and add no telemetry: review run id, candidate head,
trigger (`opened`/`reopened`/`synchronize`/`ready_for_review`/comment),
result or unavailable notice, finding counts by R3 class, triaged count, fixed
count, accepted-residual/nit count, and carried-finding count. The fields are
descriptive; no rate is a programme-completion or efficiency claim.

**Boundary.** This subsection registers no new required context and makes no
settings, branch-protection, permissions or CI change. It does not create a
second policy file, a second rubric or an enforcement claim. The R3 rubric's
normative home remains the C2.1 amendment at
[R3 finding-triage rubric](#r3-finding-triage-rubric).

## Gate-passing paths, finding triage and authenticated verdicts (C2.1)

**Status and scope.** This is one bounded normative amendment, adopted on merge
of the change that adds it. It adds no stage, no gate, no receipt row and no
bound field, and it changes no `SD` or `MG` condition: every condition keeps its
single normative home and this section restates none of their content. It
records, for each existing gate surface, the legitimate passing path and the
rule for recording a failure or an owner-authorised bypass; reconciles the R3
finding-triage rubric into this page; and names the authenticated verdict
source that a future gate would consume, without wiring one. **"Gate" here
means the required contexts (`validate-skills`, `gate-guard`), the
manual/process gates `MG1`-`MG5`, and DCO.** The other visible jobs (`changes`,
`windows-offline-checks`, `tools-tests-linux`, `tools-tests-windows` and the
advisory DeepSeek review) are advisory coverage, labelled as such here; they
are not missing mandatory gates.

### Gate-passing paths and bypass recording

**Passing is not the same as green display.** A surface passes only by its own
legitimate path at the exact head being merged. A failure, an unavailable
check or an owner-authorised departure is recorded as what it is — failed,
unavailable or a bypass, with the authority that covers it — and is never
displayed as green, passed or waived. The receipt carries the status token and
the pointer, never the condition's requirement text.

| Surface | Status | Legitimate passing path | Failure / bypass record |
| --- | --- | --- | --- |
| `validate-skills` | required context | the job's own suite runs green at the exact head ([enforcement account](#what-ci-and-branch-protection-actually-enforce-today)) | a red or absent job is failed/absent; only the owner-exception route at [`MG1`](#before-merging-stage-g-entry-conditions) can cover it, and it is recorded as a bypass with its disposition |
| `gate-guard` | required context, pull requests only | no changed path matches the protected-path pattern; the already-recorded APR-140 scripts-only route remains available only for the routine count/registration edits it names ([enforcement account](#what-ci-and-branch-protection-actually-enforce-today)) | a protected-path hit is never green; it needs the named owner decision or exception, recorded as a bypass, and the path is not treated as unprotected |
| `MG1` | manual/process gate | the condition at [`MG1`](#before-merging-stage-g-entry-conditions) | any non-passing result is recorded by its own status under [`MG1`](#before-merging-stage-g-entry-conditions) and is never shown green |
| `MG2` | manual/process gate | the condition at [`MG2`](#before-merging-stage-g-entry-conditions) | any non-passing result is recorded by its own status under [`MG2`](#before-merging-stage-g-entry-conditions) and is never shown green |
| `MG3` | manual/process gate | the condition at [`MG3`](#before-merging-stage-g-entry-conditions) | any non-passing result is recorded by its own status under [`MG3`](#before-merging-stage-g-entry-conditions) and is never shown green |
| `MG4` | manual/process gate | the condition at [`MG4`](#before-merging-stage-g-entry-conditions) | any non-passing result is recorded by its own status under [`MG4`](#before-merging-stage-g-entry-conditions) and is never shown green |
| `MG5` | manual/process gate | the condition at [`MG5`](#before-merging-stage-g-entry-conditions) | any non-passing result is recorded by its own status under [`MG5`](#before-merging-stage-g-entry-conditions) and is never shown green |
| DCO | required commit check (inside `validate-skills`) | every commit carries a `Signed-off-by` line, produced with `git commit -s`, and the DCO step of `validate-skills` checks it | an unsigned commit is not a pass; no local tool, label or severity claim waives it |
| `aegis-verdict-gate` | **NOT WIRED** (C1.1b) | none today: C1.1b under owner decision T23 owns any wiring, and registering a required context needs T4 | a checker readiness record is evidence only; it is not a gate and it creates no bypass or green result |

**The `aegis-verdict-gate` job is neutral/skip by default.** The workflow job is
skipped unless repository variable `AEGIS_VERDICT_GATE` is exactly `on`; it
registers no required context and must never be registered as one. A skipped
job is neutral in the UI and publishes no commit status: the run itself is
recorded with conclusion `skipped`, a record that no evaluation occurred and
not evidence of a verdict. GitHub may treat a skipped required check as
satisfied. `AEGIS_VERDICT_GATE` is an operator switch, not automatic record
detection: it defaults off, and enabling it is the operator's claim that the
B/D/E stage records actually exist and the T6/T24 authority is present. Enable
it only on that claim.

**Why the `MG` cells are links.** For an `MG` row the legitimate passing path is
the linked condition itself. Stating that condition here would make this table
a second rendering of the gate block and would fail [the agreement
check](#the-agreement-check-procedural). The table therefore carries the ID, a
short label, a status and the record rule; the condition stays where it is.

**No new required context is registered by this section**, and no job listed
above becomes mandatory by being described here.

### R3 finding-triage rubric

**One triage rule, reconciled here.** This rubric is the policy-of-record home
for triaging audit and review findings. It carries the R3 classes and the
non-waivable expansions; it does not create a second queue or a second
execution plan, and every finding remains backlog input only
([pointer](#audit-findings-are-backlog-input-only)).

| Class | What belongs there | Effect |
| --- | --- | --- |
| **BLOCKING** | credential/secret exposure or a data-integrity defect; evidence dishonesty; a behavioural defect or a weakened/deleted assertion; an approved-scope violation; an unmet applicable acceptance, authorization, security or required-validation condition | must be fixed; a blocking finding is the only class that can justify a new head, and it still counts against the recorded review-head budget |
| **RESIDUAL** | a real, non-blocking defect whose impact is understood and bounded | may be accepted only with a recorded disposition and a follow-up backlog id |
| **NIT** | a stylistic, readability or similarly non-behavioural remark | may be accepted, with the remark and its disposition recorded in the final review |

**The four named R3 classes are examples, not an exhaustive safe list.** An
unmet applicable acceptance, authorization, security or required-validation
condition is always blocking, however it is labelled. Labels such as
"theoretical", "conservative", "stylistic", "pre-existing", "low-risk",
"out-of-scope" or "follow-up" cannot waive a mandatory finding; severity
vocabulary is not authority.

**Every disposition carries**: the finding id, the candidate head, the evidence
reference, the classification, the decision-maker, the outcome, and (for a
follow-up) the backlog id. A row without those fields is not a disposition.

**A CI result, an automated review or a green head is an input, not a triage
decision.** The triage decision belongs to the named decision-maker and is
recorded as such.

### Authenticated independent verdict consumption

**The canonical set is consumed by version, never restated.** A verdict and any
future gate consume the merged checker's bound-verdict schema (version 2.1) — the C03-M1 canonical fields
delta as corrected by the v2.1 errata — by version label. This page defines no
second field list and no competing policy; the merged checker's
`catalogue.py` remains the single in-code projection and
[the evidence-binding catalog](conformance/evidence-binding-v1.json) remains the
companion catalog convention.

**The merged checker of record.** `scripts/aegis_verdict_gate/` is the merged
C1.1a checker: a standard-library-only, read-only checker whose CLI is
`python -P scripts/aegis_verdict_gate/run.py check|validate --repo-root . --verdict
PATH --freeze PATH --settlement PATH --head-history PATH --stage-records-dir
PATH [--candidate-head HEX40] [--base-ref origin/main] [--json]`. Its exit codes
are **0** readiness true (reachable only in fixture mode), **1** not ready or
blocked, **2** invalid input and **3** internal error; it emits deterministic
JSON with `assurance.claim = AUDITABLE` and `assurance.mounted_coverage =
UNKNOWN`. See its [README](../scripts/aegis_verdict_gate/README.md).

**The status that must be stated with every consumption:**

- **T6 accepted UNVERIFIED+BLOCKED.** No supported authentication method is
  selected, so a production run has no path to readiness true; a claimed
  verified authentication is `VERDICT_STALE_OR_UNVERIFIED`.
- **T4 declined** for the prior slice: no settings, branch protection,
  required context, identity or label change is made, and the checker is not a
  required status context.
- **T24 unresolved:** the revision-state store is UNVERIFIED; a real run is
  blocked with `REQUIRED_INPUT_UNAVAILABLE` and no verified count is claimed.

**A consumed result is reported as reported.** The exit code, the reason codes
and the assurance claim travel with the result. A blocked, UNRUN or UNVERIFIED
result is never converted to green; an owner exception is recorded as a bypass
with its authority and is never recorded as readiness. A `PASS` from the C2.2
preflight means its mechanical checks passed; it is not the checker's readiness
and it is not approval.

**Evidence reuse is a separate record, not a copied pass.**
`aegis.evidence-reuse/1` records are validated under the companion
[schema](conformance/evidence-reuse-v1.schema.json) by the read-only
[validator](../tools/aegis_evidence_reuse/README.md). A reuse record preserves
the original evidence identity and binds a target head; it does not replace or
edit the original evidence, does not copy a `PASS`, does not waive required CI
and does not create approval. A `VALID` reuse decision is a decision record;
the review and approval route still applies.

#### Planned stage-attestation input

The planned machine-readable input for this advisory job — its format,
transport, size budget and fail-closed rules — is described in
[the CI page](offline-ci.md#the-planned-stage-attestation-input). Nothing there
is implemented: no verifier, producer, signing key, workflow argument or
required check exists. This pointer restates no stage definition and changes no
stage, gate or check.

### Self-approval and one active worker (pointer)

**This section creates no exception.** No agent may approve or audit its own
work at any stage (A/B/D/F); one active authorised worker per stage/candidate
remains the rule; the implementation audit, validation and final review remain
independent; and the merge remains a separate act under its own authority. The
no-self-approval rule and the rule-preservation duty remain exactly as stated
in [No self-approval and rule preservation](#no-self-approval-and-rule-preservation),
and the distinct-holder rule remains as stated in [When the separation cannot
be achieved](#when-the-separation-cannot-be-achieved). This paragraph is a
pointer and adds no approval path or waiver.

### Rule-preservation inventory for this amendment

**Clause-by-clause.** The inventory lists every clause this amendment touches
or could be read to affect; the Stage D audit checks the diff against it.

| Clause | Location | Disposition | Evidence |
| --- | --- | --- | --- |
| No self-approval and rule preservation | [here](#no-self-approval-and-rule-preservation) | **kept**, pointer added; no rule removed or weakened | text unchanged; new pointer paragraph |
| Stage dispositions `SD-A`-`SD-G` | [here](#stage-dispositions) | **kept**, untouched | diff has no hunk |
| Stage dependencies | [here](#stage-dependencies) | **kept**, untouched | diff has no hunk |
| Merge-gate conditions `MG1`-`MG5` | [here](#before-merging-stage-g-entry-conditions) | **kept**; the new table links to them and carries no condition text | agreement-check greps; table cells are IDs/links/labels/statuses |
| Receipt and bound fields | [here](#the-receipt-what-stage-g-must-be-able-to-show) | **kept**, untouched | diff has no hunk |
| CI/enforcement account | [here](#what-is-machine-enforced-and-what-is-procedural) | **kept**; new table adds passing-path/status text only, and the advisory jobs are labelled advisory | diff adds the new section only |
| Agreement check | [here](#the-agreement-check-procedural) | **kept**; the new block owns no `MG`/`SD` condition content | grep judgement |
| Numbered collapse sites | [here](#the-numbered-collapse-sites) | **amended**: one numbered site (9) added for the new block; sites 1-8 unchanged | diff; PR witness row count |
| Exact-head invalidation | [here](#exact-head-invalidation) | **kept**, untouched | diff has no hunk |
| DCO and required checks | [here](#what-ci-and-branch-protection-actually-enforce-today) | **kept**; the new table records the DCO passing path, not a new check | diff adds the new section only |
| Adoption and review | [here](#adoption-and-review) | **kept**; this amendment is a proposal until reviewed and merged, then effective | status paragraph above |
| Related instruments | [here](#related-instruments) | **kept**, untouched | diff has no hunk |

**No existing clause is deleted, relaxed, renamed or duplicated.** The
amendment's new text is additive; where it mentions an existing condition it
uses the condition's ID and a link, not its content.

### Effect

This section is a **proposal until the change that adds it is reviewed and
merged under the owner's rule-change route**; on merge it becomes part of this
page. It claims no enforcement and registers no required context. Its tooling
references are auditable, read-only and non-gating; production readiness
remains unreachable under T6 and the store remains UNVERIFIED under T24.

## The lighter review path: pure-docs pull requests only

**This section states one class-scoped condition. It adds no stage, no gate, no
receipt row and no bound field, and it removes nothing.** Its subject is a
**pure-docs pull request**: a pull request whose diff is documentation only —
**zero code diff** — classified **`docs-only`** by `change-classification-gate`
before Stage A. The classification is recorded in the plan, as `SD-A` already
requires.

**Who may use it.** Only a pure-docs pull request. One code, script, workflow,
test, configuration, data or lock file in the diff makes the pull request
code-bearing, and a code-bearing pull request **never** uses this path.

**What is lighter, and what is not.** On this path the change still runs
**every one of the seven stages, in order, with a different holder per stage**
— the separation rule is untouched — and it still meets **every `MG1`–`MG5`**
condition in [Before merging: Stage G entry conditions](#before-merging-stage-g-entry-conditions).
Lighter means only this: the review work each stage performs is proportionate to
a documentation diff. The independent plan audit, the independent implementation
audit, validation and the final independent review are all still posted against
the exact head; a criterion or check that is **`UNRUN`** or **`NOT MET`** routes
exactly as [the stage dispositions](#stage-dispositions) and [the chain
rule](#the-seven-stages) already route it. **No round of repair-and-re-audit is
skipped**: a defect found anywhere in these stages returns the work to the stage
that produced it and is fixed and re-checked there, exactly as for any other
change.

**One permission the packet offered is deliberately not used (audit F3).** The
coordinator's 2026-10-12 check-in packet recorded that approving Option C permits
a documented lighter path "still Stage D/E/F present, but without mandated
repair-re-audit cycles for findings that a follow-up docs PR can carry", and the
owner adopted the packet's recommendation on 2026-10-12. This section declines
that permission: here the cycles stay mandatory. A rule may be stricter than its
authorization without exceeding it, and this record keeps one reading of what
"lighter" removes instead of two.

**What each stage checks here.** The claim set of a pure-docs pull request can be
reduced to what a machine or a reader can re-derive, and each stage checks **at
least** that reduced set below — the list is a floor, never a ceiling:

- **Stage A/B — the plan and its audit.** What the change asserts, and the exact
  evidence that settles each assertion: the commands and their output, the
  commit and ref they were run at, and the line anchors. A plan or audit that
  carries a claim with no artifact is **not** lighter, it is incomplete.
- **Stage C — the handoff.** The changed files, the local check output and the
  handoff block the stage table already requires are still produced and
  recorded; only their volume is proportionate to a documentation diff.
- **Stage D — the implementation audit.** Every acceptance criterion the plan
  states is checked one by one against the changed files at the recorded head,
  and each criterion gets `MET`, `NOT MET` or `UNRUN`.
- **Stage E — validation.** The applicable checks are run at that head and their
  commands and output are recorded. The mechanical ones are the link and
  Markdown checks this repository already runs; the `docs-only` tier's own
  expectation — links and rendering sanity plus review — is the depth baseline,
  and validating deeper never counts as a defect here.
- **Stage F — the final independent review.** The verdict names the exact
  40-character head and the bound-fields hash, as `SD-F` requires, and it checks
  the PR's "Aegis skills used" table against the work.
- **Stage G — the receipt.** The `MG`-keyed receipt the page already defines — a
  status table for the exact head, with its bound fields — is still shown; the
  receipt is not shortened by this path.

**Nothing a stage, a gate or the receipt checks today is removed by this path**:
the reduction is in the volume of evidence a documentation diff needs, never in
the set of obligations.

**Follow-up documentation is allowed to carry.** When a change's code half has
already merged and a later pull request carries only the documentation it
promised — a ledger row, a decision row, a dated note, a pointer — that later
pull request is a pure-docs pull request and may use this path. Carrying the
documentation is not a reason to reopen the merged half, and it does not make
the later pull request code-bearing.

**What this path never does.** It **never applies to a code-bearing pull
request**; it **never waives `AEGIS-APR-100`** or any other register entry on its
own terms, including the green-check condition and the auto-merge rules; it never
waives a red check, a failed required check, or the rule that merges wait for the
automated review; it never waives the DCO sign-off; it never turns a protected
path into an unprotected one — `gate-guard` and its owner-exception route are
unchanged, and a pure-docs pull request that touches a protected path still fails
`gate-guard` and still needs its own owner decision; it never permits merging on
an author's summary, green CI alone, or an unposted review; and it never
authorises a bot or pre-authored diff to skip its own intake condition, which
[the section below](#pre-authored-diffs-an-intake-condition-not-a-new-stage)
already states and which this one does not touch.

**Documented, and revisitable.** The owner adopted this path on 2026-10-12 and
set a **revisit on 2026-11-11** (30 days). It is recorded as a dated decision
row in the [owner decisions page](roadmaps/aegis-open-decisions-2026-09-23.md)
and as `D103` in the [recorded decisions
log](reconciliation/step-0-reconciliation-v4.md#5-recorded-decisions). **This
section is the authority for the path itself.**

**Extension, adopted 2026-10-15 (owner decision D-5, recorded as AEGIS-APR-137):
the AEGIS-APR-115 index-rebuild pull request.** One subject class is added to
this path, as an exception to the "Who may use it" rule above: a pull request
whose diff is **exactly** the two generated JSON files AEGIS-APR-115 names —
`tools/readability_acceptance/acceptance-index.json` and
`tools/readability_acceptance/acceptance-verdicts-stage-1.json` — and no other
path may use this path even though those two files are data files. Any other
path in the diff — a script, a configuration file, documentation, or a third
data file — makes the pull request code-bearing, and a code-bearing pull
request takes the full path, as above. Everything this section states still
applies: all seven stages run in order with a different holder per stage,
every merge-gate condition in [Before merging: Stage G entry
conditions](#before-merging-stage-g-entry-conditions) is met, and no
repair-and-re-audit round is skipped. **Stage E validation for this class is
the independent reproduction instead of a prose review:** an independent
agent rebuilds the index with `build_index.py` at the same ref the pull
request used, and the two files must prove **byte-identical** to the
committed ones — `build_index.py` pins LF newlines so a Windows rebuild
reproduces them, per D84's amendment. A rebuild that does not reproduce
byte-identically fails Stage E and returns to its author under [the chain
rule](#the-seven-stages). This extension's text was drafted by the Phase 1
Stage C implementing agent, DeepSeek V4, transcribing the owner's 2026-10-15
reply.

## Pre-authored diffs: an intake condition, not a new stage

Some changes arrive with the diff already written: the weekly Dependabot pull
requests (`.github/dependabot.yml` configures `github-actions`, `pip` and `npm`
updates), other bots, and unsolicited external contributions. They still owe a
plan and an independent plan audit. They do **not** get to skip the order, and
the repository does not close and recreate every bot diff to satisfy a
formality. The intake condition below is an entry condition of Stage A.

1. **A planning agent writes the plan-of-record** for the diff as it stands —
   what it changes, why, the blast radius, the paths it touches, and
   proportionate acceptance criteria. Adopting a diff with no plan is exactly
   what the stage order forbids. **This actor holds Stage A only** — it is the
   *planning* agent, not the adopting one, and it must not also take Stage C.
2. **A different agent audits that plan** — Stage B — **before any agent adopts,
   re-applies, modifies or merges the diff.** The audited plan is bound to a
   captured revision like any other.
3. **If the audit returns REVISE, the diff is not adopted.** The owner decides
   whether to close it and supersede it with an authored change, or to have the
   plan corrected and re-audited. No bot pull request is merged on the argument
   that its diff already exists.
4. **A further, different agent adopts the diff at Stage C**, and the remaining
   stages run unchanged. Stage C's work for such a pull request is *adopting* the
   diff — a distinct holder from the planning agent at Stage A and from the
   auditor at Stage B — and it owes the same changed-files and NOT-touched lists
   as any other implementation, plus the implementation audit, validation, the
   final review, and a merge that meets every Stage G entry condition.

**The three roles here are three agents.** Naming the plan writer "the adopting
agent" would give one agent both PLAN and IMPLEMENT and breach the separation
rule outright; the intake path is not an exception to it.

The point of the intake condition is that the **audited plan precedes adoption**,
so a pre-authored diff is never retroactively blessed by a plan written to
describe what someone already did.

## Stage separation

**No agent holds two stages of the same change.** The planner does not audit the
plan. The implementer does not audit the implementation. The author of a PR does
not perform its final review and does not merge it. No reviewer merges the
change it reviewed.

This is the invariant the whole rule exists to protect. Everything else on this
page is machinery for keeping it true.

## Exact-head invalidation

**A moved head voids every head-bound verdict.** A verdict names one
40-character head; if the head moves, that verdict is void and a fresh one is
required. The voided verdict is recorded as voided — never silently reused, and
never stretched to cover the new head.

**A review dispatched but not posted is incomplete.** Work sent to a reviewer
who has not yet published a verdict has not been reviewed. A stage that was
started is not a stage that was finished. Treat an unposted review as absent,
not as pending approval.

**The rule reaches every head-bound input.** A verdict, a check result, an
automated review, or a conditional security review binds to one head and to that
head only. **What a superseded head does to the merge-gate conditions is stated
once, in [the merge-gate conditions](#before-merging-stage-g-entry-conditions),
and is not restated here** — and "close enough" is not a state this page
recognises.

This rule is procedural, and it is procedural on purpose: GitHub is configured
with `dismiss_stale_reviews: false` and `require_last_push_approval: false`, so
the platform will not invalidate a verdict when a head moves. Nothing
mechanical enforces this. The [enforcement split](#what-is-machine-enforced-and-what-is-procedural)
below is explicit about which parts of this page a machine actually holds.

## The merge prohibition

**Do not merge before the final PR review is posted as a PR issue comment, accepted, and verified against the exact candidate head; the posted verdict names the exact 40-character head and the bound-fields hash, and a local F-AUDIT.md file is not a verdict.**

The conditions are **`MG1`–`MG5`**, stated in full once, in
[Before merging: Stage G entry conditions](#before-merging-stage-g-entry-conditions).
**This section adds no condition and restates none** — listing them again here is
what previously let two statements of the same gate drift apart.

A merge that happens before a posted final review — or after the head moved past
the reviewed one — is a process failure even when every automated check is green.
Green checks are a validation signal inside a stage; they are not a substitute
for the review and merge gates.

## Proportionality

**A plan is always required, but its size is proportional to the change.** A
one-line fix's plan may be three sentences in the PR body — what changed, why,
and the blast radius. A small change must **not** require a design document, a
separate planning artifact, or a **multi-round** review cycle.

**It still receives one short independent plan audit.** Stage B is mandatory at
every size; for a small change a one-paragraph ACCEPT or REVISE verdict is
enough. Proportionality bounds the audit's **length**, never its **existence**.

**Two things never shrink to nothing, however small the change:**

- **Acceptance criteria.** *Proportionate* means few and short, not absent. Even
  a three-sentence plan states what observable result would show the change
  worked, so Stage D has assertions it can check rather than inventing
  requirements after the implementation exists.
- **A captured revision, if the plan was audited.** When Stage B audits a plan,
  its exact text is bound to a content hash taken as that text is captured (or
  to an immutable comment or artifact holding it), and the verdict names that
  revision. **Editing the plan afterwards voids the ACCEPT**, exactly as moving
  a head voids a head-bound verdict. A plan that lives only in a PR body is not
  exempt from exact-revision binding merely because it is not a file.

Audit depth scales with blast radius. A change that edits enforcement surfaces,
governance text, or anything a required check mechanically asserts on earns a
deeper audit; a typo fix does not.

This is not a loophole; it is the difference between a rule that is followed and
a rule that is routed around. Over-gating is a failure mode: a process that
demands approval for everything gets bypassed, and then protects nothing.
Fail-closed does not mean never-fast. It means **earned-fast**.

**The review economy rule is the documented rule meant to bound this process's cost.** The rule
is stated once, in [`AGENTS.md`](../AGENTS.md) under "Review economy rule",
because that file is the one a consumer copy receives; this paragraph is a
pointer and restates none of it. On this page the rule changes no stage, no
gate, no receipt row and no bound field, and where
[exact-head invalidation](#exact-head-invalidation),
[the R3 finding-triage rubric](#r3-finding-triage-rubric), the recorded
review-head budget or [the bound fields](#the-bound-fields) are stricter,
they govern.

**The review economy rule also carries three practices: a pre-publication
independent review of the commit and the pull request body, a one-pass body,
and a body-only correction path at an unchanged head.** They are stated once in
`AGENTS.md` under "Review economy rule"; this paragraph points to them and
states none of their conditions. That rule governs.

Risk tiering and validation depth are decided here. Approval routing is not: it
stays with `change-classification-gate` and `human-approval-boundary`.

## Skills: mandatory use and per-PR reporting

The standing mandate already lives in `AGENTS.md` under **"Source-library owner
preference, 2026-09-24: dogfood Aegis skills."** Read it there; this page cites
it and does not replace it. In short: before any source-library task, find and
read the matching skill in `.claude/skills/<skill-name>/SKILL.md`, then use its
workflow and checks. A skill that is **MANUAL-ONLY** is never applied
automatically — only when a human names it.

Every PR reports its skill usage in a table with exactly these four columns:

| Skill | Stage / agent | How applied | Result / evidence |
| --- | --- | --- | --- |
| The exact skill name, linked to its repository `SKILL.md`. | The stage and the agent identity. | The specific procedure or checks that were performed. | The finding, the validation result, or a link to the evidence. |

The rules for that table:

- List **only** skills actually read and applied to that PR.
- **Each agent authors its own usage.** An already authorized PR editor may
  publish another agent's exact self-authored row under the protocol below.
- "Followed the skill" is **insufficient** — name the procedure and the check.
- **Label incomplete checks and unavailable evidence** rather than omitting them.
- **State when no matching skill exists.** That is a valid and expected answer.
- The **final reviewer checks the section against the work and the evidence**.
- **Merge-stage usage is recorded in the merge receipt**, and reflected in the PR
  description where permitted.
- **Update PR metadata rather than changing candidate files** solely to maintain
  the table. The table must never be a reason to move a head. **This holds for
  cosmetic edits. It does not license an edit to a bound field:** changing the
  skills table is itself a change to a bound field, and
  [that voids the Stage F verdict](#the-bound-fields) even though the head has
  not moved. The two rules do not conflict — one says *do not move the head to
  fix a table*, the other says *if you change the table, the verdict you hold is
  void*.
- **Do not create a separate document** merely to list skills.

**Owner rule pointer (2026-10-19).** The owner's rule of 2026-10-19 adds a five-column "Aegis skills applied" evidence section to every PR, checked at SD-F. The rule is stated once in [docs/role-a-source-library-rules.md](role-a-source-library-rules.md) (section "Source-library owner rule: Aegis skills applied and review evidence"); this page's sentence is a non-normative pointer and that page governs. The four-column table above and its bound-field contract are unchanged.

### Authoring and publishing skills rows

The stage agent authors the complete four-column Markdown row or rows for its
own work in its normal handoff or posted stage record. Each row identifies the
agent, stage and round, the actual procedure, result and evidence, including
every applicable `UNRUN` limit. The author records the target plan revision or
digest for A/B, the exact candidate head for head-bound stages, and any narrower
evidence revision that matters. An already authorized PR editor may copy that
existing text into the PR description. The editor does not author, summarize,
combine, paraphrase, translate, repair or invent another agent's account, change
its skill list or fill a missing result. A malformed or incomplete row goes back
to its author for a new self-authored source revision. Exact copying transfers
no stage credit, PR-holder role, edit or merge authority, or tool permission;
the current task authority and PR holder still control metadata edits.

Use a retrievable fixed source: an immutable artifact or commit revision with a
locator, or a retained exact capture with a content digest and locator. The
source binds the authored row to its agent, stage, round and reviewed target.
A mutable URL or comment ID alone, a digest of unrelated content, or an
unretained string does not establish that binding. A digest checks captured
content, not human identity. If the fixed source is lost, inaccessible or
changed so its capture cannot be recovered, treat the row as unavailable
evidence; do not reconstruct it from a rendered table or memory. A correction
is a new author record with a new binding, never a silent overwrite of a cited
source under its old identifier.

Compare each complete published row with the decoded raw Markdown row in its
source, excluding only the transport line terminator. Preserve every UTF-8
character inside the row, including cell text, whitespace, escaping, links,
backticks, author, target and `UNRUN` wording. Decode JSON transport escaping
once; literal escape characters in the authored row remain literal. Rendered
appearance, Unicode or whitespace normalization, and the separate normalized
bound-field hash cannot substitute for this raw comparison. An editor cannot
invent missing author, round or target facts to make a copied row fit.

Immediately after the four-column table, put a compact source record **inside
the existing skills bound-field payload** for each current row. Identify agent,
stage, round, source row ordinal or locator, reviewed target, retrievable source
locator, and immutable revision or digest of the retained exact author record;
retain its limitations. A group record is acceptable only when it explicitly
identifies every row and ordinal sharing that source. For example:

```text
Row source: agent=<author>; stage=<stage>; round=<round>; row=<source locator/ordinal>;
target=<plan digest or candidate head>; source=<retrievable locator>;
binding=<immutable source revision OR digest of retained exact author record>.
```

The digest of an author record excludes this later publisher-added source
record, avoiding self-reference. This is provenance within the existing skills
field, not a fifth table column, fourth bound field, new sentinel or separate
document. Match author, stage, round and target to the **operative** stage
record. A D/E/F row for an older head or round cannot stand for a later one;
an A/B row can remain applicable while its captured plan/audit revision still
binds. If older rows remain in the table, mark **their source records**
historical or superseded; keep each copied row string unchanged. Those rows
cannot substitute for the current round. Keep their original stage history in
the author records.

The PR holder coordinates **one metadata writer at a time**, including any
finite publication action delegated to another authorized editor. Before an
edit, the publisher reads the latest raw body and checks its expected revision;
the edit changes only the intended skills payload and source records. Send a
structured body argument or UTF-8 body file with real newlines, not shell text
containing JSON-escaped newline strings. Immediately read back the server's
decoded raw body. Compare every inserted row with its captured source, confirm
other sections remain intact, and confirm the existing sentinel pairs still
delimit the intended fields. Record before/after body revision, time and digest
in the normal stage handoff. If an intervening edit is found or readback loses
a row, source record, marker or unrelated content, stop and reconcile from the
latest body and fixed sources; do not overwrite it from an old full-body copy.
This serialization and readback are procedural, not an atomic API guarantee.

For the completed table, F finishes the work and source comparisons it will
report, then authors and captures its own usage row in its stage record. The
authorized publisher inserts that row and the current source records; F reads
back and compares the completed skills payload, including its own row, before
computing the existing three-field hash and posting its verdict outside the
bound fields. F's row reports work done and limits without preclaiming a future
verdict or embedding its own source digest or the eventual body hash. This
does not make F the author of another stage's row or relax stage independence;
F still reviews the implementation independently.

The [bound-field invalidation rule](#the-bound-fields) also reaches source
records: a known edit to the skills payload voids F's prior verdict even when
a whitespace-only change happens to leave the normalized hash equal. G records
its normal skill usage in the merge receipt. A required pre-merge skills-field
edit returns through fresh F; later corrections belong in receipts and do not
retroactively change the body that F accepted.

### The pre-final-review body record

**One manual check of the pull request body, recorded before the final review's
brief is written.** Its subject is the class of defect that keeps arriving at the
final review and being found there: a `Row source` record separated from its table, a
`source=` value that is free text, a stage that ran with no row, and head or body
notes that describe an earlier body. The repository's structural checker cannot
find them, and **nothing else reaches the body at all** (see [what is
machine-enforced and what is
procedural](#what-is-machine-enforced-and-what-is-procedural)); so this check is
**manual and textual**, and it reads the body's raw Markdown rather than its
rendered page.

**It is a check of FORM, never of truth.** Whether a named source exists, is
retrievable, or supports the row it is attached to is the **final review's**
judgement. A recognised source form is not a claim that the source is real, and
the record says so in its own words: a false claim of verification is worse than
the defect it would cover.

**Who, and when.** The **recorder** — by default the coordinator, in Role A the
agent that writes each stage's brief and holds no stage of the change itself —
performs it after `SD-E`'s affirmative disposition and **before the final
review's brief is written**, and that brief points at the record. **The brief is
not written until the record exists**, and a record naming an earlier body is
re-made rather than carried forward. The recorder edits no body: a defect it
finds goes to the pull request's holder, who routes a row or record repair to
that row's author under [the skills-row
protocol](#authoring-and-publishing-skills-rows).

**What is checked.** Four items, against the head and body named in the record:

1. **Attachment.** Every `Row source` record sits with the table whose rows it
   describes, inside the skills bound field: no data row, prose or other comment
   between that table's last data row and its records, and **no data row after a
   record** — except the rows of a later table that begins, after the record,
   with a valid skills-table header (the four-column header immediately followed
   by its delimiter row). That is the placement [the skills-row
   protocol](#authoring-and-publishing-skills-rows) requires, read for placement
   and not for content.
2. **Source form.** Every `source=` value **carries a retrievable locator** in
   the sense of [the skills-row protocol](#authoring-and-publishing-skills-rows)
   (L961–968): an immutable artifact or commit revision **with a locator**, or a
   retained exact capture **with a digest and locator**. `binding=` carries that
   protocol's alternative (L991): **an immutable source revision, or the digest
   of the retained exact author record** — a digest being the `sha256` of the
   exact four-column author row (UTF-8, no trailing newline), **never of the
   publisher-added `Row source` record** (L994). A bare `at <7-40 hex>` or
   `SD-A` is a target or stage reference, not a locator; a path without a
   commit reference, a comment id alone, or a value with no locator is **a defect
   even when it names a real artifact**. This is not a verification claim: whether
   a source exists or supports its row is the final review's judgement.
3. **Stage coverage.** The stages that have run are covered twice: by a row in
   the four-column table and by a row in the owner rule's "Aegis skills applied"
   section. `SD-F` owns the first requirement and the owner rule owns the second;
   this item confirms both early and adds neither, and the final review's own
   rows are **not** counted here — [the skills-row
   protocol](#authoring-and-publishing-skills-rows) makes them that review's
   later insertion. **A stage that ran without a skill carries an explicit
   no-skill entry in both sections** — a four-column row stating that no matching
   skill exists and a five-column row explaining the assessment — which
   `docs/role-a-source-library-rules.md` requires and a comment cannot replace ("Aegis skills applied and review evidence", item 3), **and named in
   the record**; the record confirms that explanation rather than substituting
   for it, and a named no-skill stage is a valid answer, not a defect.
4. **Head and body notes.** The record names the 40-character head it read, and
   identifies the body it read: its byte count and the `sha256` of the body text
   exactly as the API returns it, **with the command that produced the digest
   quoted beside it** — a published figure names its method. **A body edit or a
   head move voids the record**, exactly as either voids a final-review verdict:
   this is the invalidation principle of [the bound fields](#the-bound-fields),
   and of [exact-head invalidation](#exact-head-invalidation), applied to this
   record, and the record is re-read and re-recorded before the brief. **The
   insertions it does not cover are the ones the protocol itself requires** — the
   final review's own four-column row, its `Row source` record, and its row in
   the owner rule's "Aegis skills applied" section, added after this record and
   before the verdict — and the record names those insertions as its sole
   exception; the final review checks them itself.

**The record, and what it is not.** It is a short pull request **issue comment** —
deliberately not a body section, so it moves no head, sits outside all three
bound fields, and voids no verdict — in this shape, every line filled or saying
why not:

```text
PRE-FINAL-REVIEW BODY RECORD
Head: <40-character head>
Body: <bytes> bytes; sha256 <64 hex>; command: <the command that produced it>
Rows: <n> data rows, <n> Row source records, all attached inside the skills bound field
Sources: <n> source= values, each carrying a retrievable locator (an artifact or commit revision with its locator, or a retained capture with its digest and locator); each binding carries an immutable revision or the sha256 of its exact four-column author row
Stages: <the stages that ran before this record>, each with both rows, or with an explicit no-skill entry in both sections named here; the final review's own rows are owed later by the protocol
Void: any later edit or head move voids this record, except those insertions; re-read and re-record before the brief.
Not checked: whether any source exists, is retrievable or supports its row; that is the final review's judgement.
Written by: <the model that produced the record, and its route>.
```

**A record, not a gate and not a verdict.** It satisfies no stage, accepts
nothing, and confers no review, publication or merge authority; `SD-F`'s own
conditions are unchanged by it, and a final review that reads one still checks
the body itself. Its effect is that a body defect is found by the recorder
before the brief instead of by the final review after it, and that a missing
record is **named**: where there is no record to point at, the final review says
so in its `Not inspected` line rather than passing over the gap.

## Honesty: unavailable tests and insufficient authority

Two rules, both inherited from `AGENTS.md`'s **"Report the gap, never fill it."**
They are restated here because the stages above depend on them.

**An unavailable test is reported as UNRUN, never as a pass.** A check that could
not be executed is unrun coverage. Unrun coverage is not a pass, not a partial
pass, and not evidence of anything except that the check did not run. Name it,
say why, and say what would resolve it.

**A missing authority is named as the exact missing grant, never assumed.** If
the work needs an approval that is not recorded, say which approval, for which
action, and stop. Do not infer consent from silence, from a prior grant that does
not reach this action, or from the fact that nobody objected.

`unsure`, `unknown` and `not derivable` are acceptable and required answers. An
unverified guess presented as fact is worse than an admitted gap.

## What is machine-enforced and what is procedural

This section is the honest answer to "do not claim the rule is mechanically
enforced when it is only documented." It is a documented control, and this page
says so.

### What CI and branch protection actually enforce today

- **`validate-skills`** (required) — the hash-locked dependency check, the
  software development kit (SDK) and environment precheck, `test_offline_ci.py`,
  `test_validator.py` including its `AGENTS.md`, `CLAUDE.md` and `README.md`
  text contract, `validate-skills.py`, the contract-audit self-tests, the
  Markdown link-checker self-tests, the Behavioral Eval Runner (BER) self-check
  and full suite, Scenario A acceptance in **PowerShell Core only** — the
  Windows PowerShell 5.1 acceptance of the same runbook runs in
  `windows-offline-checks`, not here — and the DCO sign-off check on every
  commit.
- **`gate-guard`** (required, pull requests only) — fails when a PR modifies a
  path matching the protected-path pattern. It protects the merge gate and the
  surfaces that enforce it. **Protection comes from protected directory prefixes
  and root-level path or extension atoms together — not from extension alone.**
  Measured against the live pattern: `scripts/tests/fixtures/markdown-links/bad/README.md`,
  `tools/behavioral_eval_runner/README.md` and `.claude/agents/example-agent.md`
  all match through their directory prefix. Of the 375 tracked files under
  `docs/`, **2 match** — both `.gitattributes` files, matched by the pattern's
  depth-agnostic `(.*/)?\.gitattributes$` atom rather than by their location.
  **Root-level `validate-skills.py`, `setup.py`, `anything.exe` and `foo.dll`
  all match by extension atom, while `docs/x.py` does not** — the `^` anchors the
  group, so the extension alternation applies only at the repository root.
  **0 of the 214 `.md` files** under `docs/` match, and neither `AGENTS.md` nor
  `CONTRIBUTING.md` matches: `.md` has no extension atom of its own, and a `.md`
  file is protected only when a protected directory carries it.
- **`windows-offline-checks`, `tools-tests-linux`, `tools-tests-windows`** —
  visible coverage. They are **not** registered required checks.
- Everything above is **bypassable**: `enforce_admins` is `false`, and merges are
  performed by the administrator account.

### What remains procedural — no machine enforcement exists

| Requirement | Enforced by |
| --- | --- |
| The seven-stage order and stage separation | **Nothing.** No runner can see which agent held which stage. |
| [**the chain rule**](#the-seven-stages) — stage entry | **Nothing.** No runner inspects the predecessor's verdict. |
| [**the skill-selection duty**](#the-enforcing-skill-for-each-stage) — skill scope | **Nothing.** No check reads which skill an agent consulted, and nothing detects that a stage ran with no owning skill. |
| That a plan was audited by a *different* agent before implementation | **Nothing.** Agent identity is not separable on GitHub — every agent posts as the same account. |
| [**`MG1`**](#before-merging-stage-g-entry-conditions) — checks | **Nothing.** No check aggregates a head's results, and none validates a cited exception. |
| [**`MG2`**](#before-merging-stage-g-entry-conditions) — final review | **Nothing.** Review records are posted PR issue comments, not review objects or local files; a local F-AUDIT.md is not a posted verdict. |
| [**`MG3`**](#before-merging-stage-g-entry-conditions) — automated review | **Nothing.** No check reads the review or its findings. |
| [**`MG4`**](#before-merging-stage-g-entry-conditions) — authority | **Nothing.** No check reads the register or the merge agent's brief. |
| [**`MG5`**](#before-merging-stage-g-entry-conditions) — security review | **Nothing.** No check reads a conditional review, or knows that one was owed. |
| [**exact-head invalidation**](#exact-head-invalidation) — head binding | **Nothing.** `dismiss_stale_reviews: false` and `require_last_push_approval: false`, so the platform will not invalidate a verdict when a head moves. |
| The audited plan being bound to a captured revision | **Nothing.** No test compares a plan to the revision a verdict named. |
| [**the agreement check**](#the-agreement-check-procedural) — derivation | **Nothing** — and none can be added in this change's scope, because `scripts/` is out of it. |
| The honesty of the "Aegis skills used" table | **Nothing.** |
| Proportionality | **Nothing.** |
| The review economy rule — stated once, in [`AGENTS.md`](../AGENTS.md) under "Review economy rule"; this row points to it and restates none of it | **Nothing** — meaning no automated check verifies that the rule was followed; compliance remains a human-review concern. It is a documented rule, as `AGENTS.md` itself says. |
| The `AGENTS.md` binding summary drifting from this page | **Nothing** — no test compares them, and no check can be added inside a change of this kind. This is the acknowledged cost of keeping a summary in the startup file at all, and the reason this page must state that it supersedes the summary. |
| The rule-preservation inventory being honest | **Nothing** — it is carried in the PR body and checked by a human reviewer. |
| [The pre-final-review body record](#the-pre-final-review-body-record) — its four items, and the record itself | **Nothing.** The structural body checker grades structure only — it counts table rows, does not grade content, and performs no cross-file verification — and the record is a posted comment that no runner reads. |

The rule is still worth having: a documented control that agents actually follow
is worth more than an undocumented one that nobody can check. But nobody should
read this page and believe a machine is holding it up.

### The numbered collapse sites

**Every site an edit may touch is enumerated here, and numbered.** This list is
what makes *"does this edit reconcile everything it touched?"* a countable check
instead of a remembered one: the PR body carries a **`## Reconciliation witness`**
block with **exactly one row per numbered site below**.

1. **The `MG` block** — `### Before merging: Stage G entry conditions`, `MG1`–`MG5`.
2. **The `SD` block** — `### Stage dispositions`, `SD-A`–`SD-G`.
3. **The dependency block** — `### Stage dependencies`.
4. **The handoff block** — the single-sourced per-stage handoff, owed by every stage.
5. **The pointer-shaped sites** — **one numbered entry, not one per hit.** This
   entry stands for *every* other mention of a condition or disposition on the
   page, taken together, and it is verified by running the two greps in
   [the agreement check](#the-agreement-check-procedural). It is one entry
   deliberately: enumerating the hits individually would make the witness a
   second rendering of the grep, and the grep already owns that answer.
6. **The `AGENTS.md` summary** — the derived startup surface, reached by the
   separate human step, not by the grep.
7. **The PR body** — the only rule-bearing content permitted there is the witness
   block, the skills table and the divergence table.
8. **The stage table's exit-disposition column** — seven cells, each a bare ID.
9. **The gate-path, triage and verdict-consumption block** — the bounded
   subsection `Gate-passing paths and bypass recording`, `R3 finding-triage
   rubric`, `Authenticated independent verdict consumption` and their supporting
   subsections; it owns no `MG`/`SD` condition content.

**Sites 1–4, 8 and 9 are on this page; 5 is on this page but counted once; 6 is
another file; 7 is outside the repository.** The witness records `changed` or
`unchanged-and-verified` for each, with the command output that establishes it.
**The witness is content-free** — IDs and statuses only — so it is not itself a
rendering.

**What this control is not.** It is **still procedural**: nothing verifies the
witness is *true*, only that it is present, complete and shaped right. It makes
the failure mode *"the author forgot a conditional step"* — which happened — into
*"the final reviewer passed a complete but false witness"*, which is narrower and
involves a second party. **That is an improvement, not a solution**, and this page
says so rather than implying the per-edit gap is closed. The only categorical fix
is a CI check that the block exists with the expected row count; `scripts/` is
outside this change's scope, so it is **recorded as open, not present**.

### The bound fields

**Three PR-body fields are bound, and no others.** They are the ones the process
**relies on** and that live **outside the tracked tree** — no grep on this page
reaches them, and no head movement covers them, because editing the body moves no
head:

1. **The `## Reconciliation witness`** — the per-edit control's artefact.
2. **The Aegis skills table** — the record of which skill each stage read and
   applied.
3. **The security-relevant-surface answer** — the `No` / `Yes` answer `SD-F`
   gates.

They are bound **because the process acts on them**. The witness decides whether
the edit reconciled its sites; the skills table is the evidence the skills mandate
was followed; the security answer is what `SD-F` gates and what `MG5`'s
applicability turns on. **A fourth is not added here.** If one is ever needed, it
is named by an owner decision on the same terms as this one, not silently.

**The binding, and its method.** A Stage F verdict **names a content hash over
the three bound fields' text**, alongside the exact 40-character head it already
names. **This is in addition to the head binding, not a replacement** — the head
binds the candidate tree, the hash binds the body fields the tree does not
contain.

> **Method (PROC-04 — a published figure names its method).** Each bound field is
> **delimited in the body by an explicit sentinel pair**, so its boundaries are
> fixed by the document rather than by a reader's judgement:
>
> | Bound field | Opens with the line | Closes before the line |
> | --- | --- | --- |
> | the witness | `<!-- bound-field: witness -->` | `<!-- bound-field: end -->` |
> | the skills table | `<!-- bound-field: skills -->` | `<!-- bound-field: end -->` |
> | the security answer | `<!-- bound-field: security -->` | `<!-- bound-field: end -->` |
>
> **A sentinel is a line whose entire stripped content is the sentinel string.**
> The sentinel strings also appear **as quoted text** in this page's own method
> table and in the body's record of this method — **those occurrences are not
> sentinels**, and an implementation that matches the first textual occurrence
> resolves the fields wrongly. **Resolve sentinels by whole-line equality, not by
> substring search.** This was found by trying it: an index-based matcher read the
> quoted `skills` sentinel inside the method table and produced a different figure
> from a line-state matcher over the same body.
>
> **Payload:** for each field take the lines **strictly between** its opening
> sentinel and the next `end` sentinel — sentinels themselves excluded —
> **collapse every run of whitespace to a single space and trim** each field, join
> the three in the order above with a single newline, take the **`sha256`** of that
> UTF-8 string, and record its **first 16 hex characters**.
>
> **A sentinel that is missing, or an opening sentinel with no matching `end`, is
> an ERROR.** The hash is then **undefined and the verdict cannot be posted** — it
> is **not** treated as an empty field and it is **not** skipped. This rule is
> deliberate and load-bearing: an absent field that hashed as the empty string
> would let a change to a bound field leave the hash unchanged, which would defeat
> the binding entirely. **The fields are defined by their sentinels, not by their
> headings**, so a heading that is missing, reworded or reformatted cannot
> silently zero a field.

**Normalization, named (2026-10-12) — one method, and the variant it is not.** A
field's payload is **single-line**: every whitespace run, **including line
breaks**, collapses; each field is trimmed; the three join with single newlines
in order witness → skills → security; `sha256` over the UTF-8 string, **no
trailing newline**, first 16 hex published. The **per-line-strip** variant
(lines stripped, breaks kept) is **not** this method, and its figures are not
comparable; every republished digest must name its normalization (PROC-04). The
A2 Stage G errata records the mix; nothing merged is in doubt — that lane
settled invalidation by reconstruction, not by its method choice.

**Any change to a bound field voids the verdict** — **exactly as a moved head
does**, and by the same rule: this is the invalidation principle of
[the exact-head section](#exact-head-invalidation) extended to the inputs that
live outside the head. **One character changed in any of the three, and the
verdict that named the old hash no longer covers the pull request**, even though
the head has not moved and every check on it is still green. **Do not re-use a
verdict across a bound-field change; take a fresh one at the current head and the
current hash.**

**How that is detected, stated plainly — and it is procedural.** The page has no
mechanism that reaches the body, and `scripts/` is outside this change's scope, so
**no CI check can enforce this**:

- **Who:** the **Stage F reviewer**, and again the **merge agent** in Stage G.
- **When:** before posting or accepting a Stage F verdict, and again before
  merging — because the body can be edited between them.
- **What happens on a mismatch:** the verdict is **void**, and the work returns
  to Stage F under [the chain rule](#the-seven-stages) — a fresh verdict naming
  the current head and the current hash. A mismatch is **not** a defect to
  triage; it is an absence of authority to merge.

**Recorded as a residual, not as enforcement.** Nothing recomputes the hash
automatically, and nothing detects a bound field that was changed and then
changed back. **This is a stated limit, not a control** — the same honesty the
rest of this page applies to its procedural rules.

**Where the failure mode now sits.** Before the witness existed, the risk was
*"the author forgot a conditional step"* — demonstrated. The witness moved it to
*"the final reviewer passed a complete but false witness."* **This binding moves
it again, to: the reviewer passed a verdict against a hash that no longer
describes the body, and the merge agent did not recompute it.** That is narrower —
it requires **two** agents to miss the same thing, and the second has an explicit
step available — but it is **still procedural**, and it is claimed as an
improvement rather than a solution.

**The owner chose this among three options, and it is recorded as an owner
decision, not a planner's judgement.** The reviewer named three ways to close the
body gap: **bind a hash**, **invalidate on change**, or **re-check at Stage G**.
**The owner's words: *"Bind the body's bound fields by content hash; any change
voids the verdict."*** The first was chosen; the second is what this section's
invalidation sentence implements as a consequence, and the third is what the
who/when above assigns to the merge agent. **The choice is the owner's.**

## Adoption and review

**Adoption is incremental by stage, not by document.** Stages A–G take effect on
merge of this change. Where a stage's required distinct holder does not exist, the
change **halts** per [When the separation cannot be achieved](#when-the-separation-cannot-be-achieved) —
it is not exempted from the stages that do have holders.

**Review date: 2026-11-03** (30 days). On that date this rule is re-read against
`agent-governance-audit`'s method and either reaffirmed, amended, or withdrawn.
**The date is the trigger**; a rule with no review date fossilizes.

### The agreement check (procedural)

**Agreement is by derivation, not by checking.** A condition has one normative
text; every other mention carries its ID and nothing else. A pointer cannot go
stale, because it holds nothing that can go stale.

**The backstop is a stated check, and it is procedural.** Every reference to a
merge-gate condition outside the normative list is its ID and nothing more, and
the same holds for a stage disposition. To verify, run **both** greps:

```
grep -n 'MG[1-5]' docs/delivery-workflow.md
grep -n 'SD-[A-G]' docs/delivery-workflow.md
```

**The criterion is a decision procedure, stated so that a third party can run the
backstop without judgement.** Every hit is judged by these two rules and nothing
else:

- **IS content — a defect when it sits outside the block that owns it:** a
  **statement of the condition under which a verdict is reached, of the condition
  under which an obligation is owed, of the condition under which a merge-gate
  condition or a stage disposition is satisfied, or is not satisfied, or of the
  condition under which a stage entry is satisfied.** Such a statement belongs in
  the one normative block that owns it — the `MG` block, the `SD` block,
  [the dependency block](#stage-dependencies),
  [the handoff block](#stage-handoff), [the skills-row block](#authoring-and-publishing-skills-rows)
  (only for row content and provenance), or, for the chain rule's entry condition,
  [the seven stages](#the-seven-stages), which states it once. **These clauses
  reach every ID-bearing condition on the page** — every statement of when an
  `MG` condition or an `SD` disposition is reached or satisfied, and the chain
  rule's entry condition — and a future block added to the owning set must be
  single-sourced the way these are, or the set stops holding. **They do not claim
  reach over notation conventions** (for example *"a disposition is never written
  bare"*): those state how a token is written, not when anything is reached or
  owed, and their token mentions are permitted operands.
- **Is NOT content — permitted anywhere:** an **ID**; a **link**; a **short
  label**; a **status token** (`present`, `absent`, `not applicable`,
  `answered`); and **a verdict token named as an operand of a routing rule or of
  the prefix rule** — because such a rule must be able to name the tokens it
  routes on, and **naming a token is not stating its condition.**

**So every hit is a definition, a statement inside the block that owns it, a
pointer, or one of the permitted operand forms above.** The exit-disposition
column of the stage table is the only place a stage's verdict may appear outside
the disposition block, and there it is an ID alone. Editing a condition or a
disposition means editing its definition and re-reading the hits — that is the
whole maintenance burden, and it is bounded by the number of pointers, not by the
number of renderings.

**There are no longer any exempt sites, and the two that existed are gone because
the sites themselves were collapsed rather than excused.**

- The **receipt list** restated each condition's evidence requirement. It is now
  a status table carrying IDs, statuses and pointers only — see
  [the receipt](#the-receipt-what-stage-g-must-be-able-to-show) and the general
  rule stated there.
- The **chain rule's affirmative list** restated the classification the
  `Affirmative?` column owns. `SD-E`'s condition no longer depends on prose
  carried elsewhere, and every dependency edge is now stated once in
  [the dependency block](#stage-dependencies).

**So the test above now has no exceptions, and this sentence stays true and
unedited: a third content-bearing site is a defect.** The rule that keeps it true
is the receipt's general rule — *a derived list may carry IDs, statuses and
pointers, never a condition's requirement text*.

**The `AGENTS.md` summary needs a separate human step, because no grep reaches
it.** The two greps above are scoped to **this page**. The `AGENTS.md` summary is
derived, carries no IDs, and is restated in prose, so nothing above can see it and
**no machine detects its drift**. The compensating step is stated rather than
implied: **whenever `MG1`–`MG5` or `SD-A`–`SD-G` change, re-read the `AGENTS.md`
summary and correct it forward.** That is a residual, not a control.

**Coverage is the sharper half of this, and nothing detects a gap in it.** The
IDs make every *existing* dependent mention findable, but a condition that never
receives an ID is invisible to every pointer and to the grep — and **no check
detects its absence**. Agreement is therefore the weaker guarantee: two renderings
can agree with each other while both omit a condition the repository requires.
Read the rule above with that limit, and treat "does a new condition have an ID?"
as a human step, not a greppable one.

**No machine executes this.** `scripts/` is outside this change's scope, so no CI
check can compare renderings. Claiming one would be a false enforcement claim —
the defect class this page exists to prevent. The gate that `docs-as-code-architect`
prescribes is recorded as an open gap, not as present.

**A fragility in this mechanism, recorded rather than hidden.** `MG4`'s lock is a
plain substring search for the load-bearing phrase inside its quotation, and that
search is **sensitive to line wrapping**: an editor who rewraps the quotation so
those words straddle a line break makes the search return zero and **silently
breaks the lock** — the clause is still there, and the check that guards it stops
seeing it. This is not hypothetical. The first draft of `MG4` on this page wrapped
that phrase, and the search returned 0 until it was rewrapped; the independent plan
auditor hit the same trap in its own substring search. So the mitigation is part of
the rule: **keep each load-bearing phrase of a quoted condition on one line**, and
treat a zero result from the substring search as *"check the wrapping"* before
concluding a clause is missing. A verbatim quotation is only as durable as the line
breaks someone else may later choose. The phrase itself is not repeated here — this
section is a pointer like any other.

## Scope: Role A binds, Role B does not inherit

**This rule binds Role A — the `ModernNomad-98/Project-Aegis` source
repository.** Copying the Aegis skills or startup files into a consumer/product
repository (Role B) does **not** import this owner's process, this delivery
workflow, or any grant recorded in this repository's approval register. Role B
keeps its own process, and the carve-out that permits one agent there to perform
the stages itself is recorded in [`AGENTS.md`](../AGENTS.md) — **cited here, not
restated**.

## Failure cases this rule answers

| Failure | The rule's answer |
| --- | --- |
| A stage was dispatched but never posted a verdict | **No disposition was posted**, so nothing flows onward — see [the chain rule](#the-seven-stages) and [the stage dispositions](#stage-dispositions). |
| The head moved while a review was in flight | **The verdict is void** — record the old verdict as voided and re-review at the new head. See [exact-head invalidation](#exact-head-invalidation) for everything that voiding reaches. |
| An audit returns **REVISE** | Route it by [the chain rule](#the-seven-stages) — the work returns to the stage that produced it. At the same head or a new one, the superseded verdict is recorded as superseded, not deleted. |
| A verdict was posted but is wrong | Correct it forward with a **re-audit** — the non-affirmative case of [the chain rule](#the-seven-stages). Never rely on it silently, and never edit a posted verdict in place to look right. |
| **Fewer distinct agents are available than the stages this change will run** (including the single-agent case) | **Halt and escalate.** See below. |
| A test could not be run | Report it `UNRUN` — see `SD-E` in [the stage dispositions](#stage-dispositions). |
| A body reaches the final review with a detached `Row source` record, a free-form `source=`, an uncovered stage, or head and body notes naming an earlier body | **The recorder checks the body before the brief** — [the pre-final-review body record](#the-pre-final-review-body-record). The repository's structural checker does not find this class, and no other check reaches the body. |
| Authority for an action is missing | Route it to [the honesty rules](#honesty-unavailable-tests-and-insufficient-authority) — which is where the naming requirement is stated. |
| Two instruction sources conflict | Route to `source-of-truth-reconciler`. |
| The security impact is unclear | Route to `human-approval-boundary`. |
| Work is left in a broken mid-task state | `agent-failure-recovery` — **MANUAL-ONLY**; hand it to the user by name. |

### When the separation cannot be achieved

Every stage above presumes a **different** agent to hold it, so the requirement
is concrete: **a change needs at least as many distinct agents as the stages it
will actually run, and in Role A no two stages may share a holder.** A full
seven-stage change needs seven distinct holders.

When those agents do not exist, the change **halts**. It does not proceed, it
does not self-review, it does not self-merge, and it does **not** resume on a
promise that a second agent will appear later — a run that resumes while the
separation is still unsatisfied is still non-compliant. The agent escalates to
the owner and stops there.

The Role B carve-out that lets one agent perform the stages itself applies to
consumer repositories. It is **not** imported into Role A, and it is not a
licence to run a Role A change under-strength.

## Related instruments

- [The offline CI guide](offline-ci.md) — local reproduction of the checks, and
  the current job list.
- [The owner approval register](approvals/APPROVAL_REGISTER.md) — the recorded
  grants, limits and lifecycle events. Read it before requesting consent that is
  already granted.
- [The reconciliation and decision log](reconciliation/step-0-reconciliation-v4.md)
  — dated `D`-entries. **`D72`** records this workflow as standing policy.
- [Contributing](../CONTRIBUTING.md) — the operating rules, including the merge
  and evidence requirements this page composes.
- [`AGENTS.md`](../AGENTS.md) — the startup surface, carrying the binding summary.
- [The PR template](../.github/pull_request_template.md) — where the
  "Aegis skills used" table is required.

This page composes, by name, the skills whose procedures it depends on:
`ai-sdlc-operating-model` (the lifecycle this page is one instance of),
`phased-work-handoff-designer` (the changed/NOT-touched and proven-invocation
evidence contract), `scoped-approval-register` (the register's entry discipline),
`risk-tiered-validation-selector` (proportionality),
`change-classification-gate` and `human-approval-boundary` (approval routing),
and `agent-governance-audit` (compliance spot-checks). It restates none of their
procedures.

Closeout remains governed by `CONTRIBUTING.md` rule 6 and `ai-closeout-reporter`.
It is related to this workflow; it is not an eighth stage.
