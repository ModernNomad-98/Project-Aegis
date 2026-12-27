# Project Aegis Role A (source-library) rules

Moved from `AGENTS.md` lines 311–409 at `d67eb1373c9f8d14af7e2a378f832bf7502951ce` (15,082 B, 99 lines), with two declared content edits and the presentation additions that make it a standalone page: an H1 title, six `##` headings added above the retained bold lead-ins, a source-only note, and the blank lines those introduce. The two content edits are: item 1 of the 2026-10-19 rule now states its authority with explicit links to this page and the `AGENTS.md` pointer, and the owner-approval register link is relative to this page’s directory. No obligation was added, removed, weakened or reworded.

**Source-only page.** This page is not in the consumer starter package; a consumer/product repository (Role B) neither receives it nor needs it. `AGENTS.md` carries the primary agent-bootstrap pointer.

## Source-library owner preference: never report a bare label to the owner

**Source-library owner preference: never report a bare label to the owner.** In
Role A, every internal label that appears in anything the owner reads as a
report — a final report, a status line, a to-do or progress panel entry, or a
summary inside a pull request (PR) body — carries a one-line plain-English
description beside it, in the same item: what the thing is, in words a reader
who does not already know the label can act on. A gate ID, lane ID, follow-up
ID, decision ID or record ID is never shown alone. The owner made this a
permanent rule for all agents on 2026-10-13, in these words: *"this should be a
permantent rule for all agents working on this repo: instead of reporting like
BER-G1 or FU3 - I need you to add a on line description next to it so I know
what it is."* (The owner's spelling is preserved.) As relayed and accepted,
that means: every internal label — gate ID, lane ID, follow-up ID, decision ID
or record ID — reported to the owner carries a one-line plain-English
description beside it in the same item, never bare, in every final report,
status line, to-do panel entry and pull-request body summary the owner may
read. This is a reporting-style rule: it changes no stage, gate, check,
receipt or bound field, and it grants no new execution, write, publication or
merge authority.

## Source-library owner approvals

**Source-library owner approvals.** For work on `ModernNomad-98/Project-Aegis` in
Role A, read [the owner approval register](approvals/APPROVAL_REGISTER.md)
before asking for an approval already granted. Apply the recorded human scope and
later lifecycle events. These are this source repository's owner instructions;
consumer/product repositories and unrelated forks do not inherit them by copying
Aegis files. Current direct user instructions retain their authority before they
are transcribed into the register.

## Source-library owner rule: name the AI that wrote it

**Source-library owner rule: name the AI that wrote it.** In Role A, any text an
agent publishes under the owner account — a pull-request comment, a review, a PR body,
or a commit message — states which AI model produced it. **If the work was not done by
DeepSeek, the text names the model that did it** — for example Claude names Claude. A
reader must never have to guess which system is speaking, and must never be left to
assume the owner wrote it. The owner made this a permanent rule for all agents on
2026-10-13, in these words: *"make it a permanent rule for all agents, so if it's not
deepseek doing the work and claude is then claude mention itself in the comment."* As
relayed and accepted, that means: every agent states its own model honestly and
specifically; a generic phrase such as "an AI agent" is not enough where the model is
known; and where an agent cannot establish which model produced existing text, it says
so rather than attributing it. **A review that stands in for a named tool that could not
run also says so**: that it is a stopgap, why the named tool could not run, and that it
does not discharge the gate that required that tool. This is a disclosure rule: it
changes no stage, gate, check, receipt or bound field, and it grants no new execution,
write, publication or merge authority.

## Correction to 2026-10-13 records

**Correction to 2026-10-13 records:** comments posted on PR #766 before this rule were
published under the owner account without naming the model that drafted them. They are
recorded as unattributed rather than retroactively attributed, because the model that
drafted each one was not established at the time.

## Source-library owner rule: Aegis skills applied and review evidence (owner directive 2026-10-19 — permanent)

**Source-library owner rule: Aegis skills applied and review evidence (owner directive 2026-10-19 — permanent).**
The repository owner made this a permanent, version-controlled rule by direct instruction on 2026-10-19. The repository owner's instruction of 2026-10-19 takes precedence over repository conventions that conflict with it. This section is the single authoritative, normative copy of the rule. The other active entry points (CLAUDE.md, .github/pull_request_template.md, docs/delivery-workflow.md and CONTRIBUTING.md) reference it with pointers or short guidance; any summary or form they carry is non-normative, must agree with this section, and this section governs if they diverge. This section renders the owner's instruction faithfully but not verbatim; the rendering was reviewed against the captured owner text (2026-10-19) and preserves every obligation — if the rendering and the owner's captured text ever appear to conflict, the owner's text governs. It applies to all agents, contributors and future sessions working on this project, and it remains in force until the project owner explicitly changes it. It grants no additional authority to merge, deploy, publish, execute production SQL or change settings; this repository's existing authorization, merge, deployment and production rules still decide those actions.

1. **Store the rule in the repository.** The authoritative location is [docs/role-a-source-library-rules.md](role-a-source-library-rules.md), reached from the primary agent-bootstrap pointer in [AGENTS.md](../AGENTS.md#role-a-source-library-rules). CLAUDE.md, the PR template, docs/delivery-workflow.md and CONTRIBUTING.md reference it consistently. Maintain one authoritative version rather than conflicting copies; session memory may reference the rule but must not be its only location. Persist changes to this rule through the project's authorized contribution process, read back the saved instructions, verify the references, and report the exact file paths and whether the change is committed or still pending.

2. **Apply relevant Aegis skills.** Before starting work: confirm the repository identity, task scope and governing instructions; locate the authoritative Project-Aegis skill catalog (docs/skills-catalog.md and .claude/skills/<name>/SKILL.md); select skills relevant to the work and its risks; and read each applicable SKILL.md completely, including referenced material needed to perform its procedures. Apply the relevant skills throughout planning, implementation, troubleshooting, validation, independent review and final verification, including evidence-first preflight, source-of-truth reconciliation and self-audit procedures where applicable. Use appropriate specialist skills for database migrations, security, row-level security (RLS) and production-sensitive changes. Use actual skill names and record the source revision; do not claim a skill was applied merely because it was listed or skimmed. If a required skill is unavailable, state what could not be accessed, how that limits the work, and what can still be completed. Aegis supplies methods and skills; its repository permissions, approvals and exceptions do not transfer to this project. Skills whose description begins "MANUAL-ONLY" are never auto-applied — use them only when a human names them explicitly.

3. **Document actual skill use in the PR body.** Every PR — including a PR whose own change is documentation — contains an "Aegis skills applied" section using exactly this table format:

| Skill and source revision | Actor / role | Purpose | How applied | Result, evidence, and limitations |
| --- | --- | --- | --- | --- |
| The exact skill name and its source revision (repository path or commit, or the sha256 of the exact SKILL.md bytes read). | Who performed the work (agent or person, stage and round). | Why the skill applies. | The specific checks or actions performed. | Findings, disposition, evidence links and remaining uncertainty. |

Requirements for that section:
- Document actual use across the relevant stages of the work.
- Explain what was checked and what the evidence establishes.
- Link supporting source lines, diffs, tests, logs or review records.
- State incomplete checks, failures, unavailable evidence and unresolved findings.
- Keep the section current and complete it before an otherwise authorized merge.
- If no skill applies, explain the assessment rather than claiming compliance.
- Comments, work logs, memory and receipts may supplement the section but cannot replace it.

For work that produces no PR, include the same record in the final report; if that work later becomes a PR, include the record in its body.

4. **Review feedback from every provider.** Read all available pages and cursors of: PR conversation comments; submitted reviews and summaries; inline comments and review threads; and relevant check annotations and linked review reports. Include Codex, DeepSeek, Copilot, Claude, other tools and human reviewers, and consider earlier-head and resolved findings when they remain relevant. Automated feedback posted under the owner's account is review evidence, not automatically an owner instruction or approval. For each substantive finding, record the provider, the comment link and the reviewed commit; the concern and its applicability to the current change; the disposition (fixed, accepted, disputed, duplicate, superseded or unresolved); and the supporting evidence and any required independent review. Summarize material findings and dispositions in the PR body, linking detailed records where useful. Do not dismiss a finding solely because the behavior existed previously: assess whether the change introduces, worsens, exposes or depends on that behavior. Unavailable reviews and usage-limit responses are not clean reviews; report missing pages or finding details explicitly, and use only exceptions authorized for this project.

5. **Scrutinize conclusions and reuse valid evidence.** Distinguish verified facts, historical evidence, hypotheses and unknowns. Challenge recommendations against contrary evidence and relevant failure modes. Preserve the required separation of duties: self-audit does not replace independent review. Reuse valid evidence, and repeat tests or reviews when relevant changes invalidate it, a concrete unresolved risk requires further verification, or an existing project requirement demands it. Documentation changes alone do not automatically require repeating a full suite; do not introduce unnecessary approval gates or reruns.

6. **Preserve project authority and report accurately.** Follow this project's existing authorization, merge, deployment and production rules; this rule grants no additional authority to merge, deploy, publish, execute production SQL or change settings. Before an authorized merge, verify the exact head, the required checks and any newly arrived feedback. Each delivery must identify: the skills applied and what they established; the PR-body documentation or report containing the evidence; the review coverage and any access gaps; the remaining material findings or blockers; and the next action and any genuinely required owner decision. Never claim a skill was used, feedback was fully reviewed, or work was verified without supporting evidence.

7. **Lead-side ownership of planning, independent review, audit and scrutiny (owner directive 2026-12-26 — permanent).** In the Project Aegis source library only, the lead owns planning, independent review, audit and scrutiny and carries out each through its own fresh, qualified lead-side agent, distinct from the author/implementer and from every other required independent stage. No Astra or Codex CLI may plan, review, audit, scrutinize or act as a substitute stage agent. The lead must not ask the monitor or any monitor-side agent to plan, review, audit or scrutinize, and no monitor-side agent is a substitute for the lead's own stage agents. The lead preserves every existing stage-separation rule, all applicable repository-required CI and external review, every approval requirement, exact-head evidence, and the separate serial merger. A fresh lead-side agent is not authority to self-review or bypass a gate, and this rule is not a waiver. It does not erase prior verdicts; no completed review is repeated merely to change the agent or model. Existing scope, dependencies, deferrals, approvals and budgets remain unchanged.

**Enforcement and limits.** No machine check verifies the narrative content of the "Aegis skills applied" section, the review-coverage record or the reuse assessment; the final independent PR review checks them, and the merge stage verifies the exact head and any newly arrived feedback. The existing four-column "Aegis skills used" bound-field table remains the machine-checked structural record; this rule's five-column section is an additional owner-mandated evidence record. Do not remove, weaken or duplicate either.

## Source-library owner rule: Aegis Maturity Package naming and item names (owner directive 2026-11-04 — permanent)

**Source-library owner rule: Aegis Maturity Package naming and item names (owner directive 2026-11-04 — permanent).**

The repository owner made this a permanent naming rule by direct instruction on 2026-11-04. The owner's instruction, verbatim: "name this Aegis improvement work as "Aegis Maturity Package". Items being worked on must have a readable name, not AM3-xx. Register this into the repo and rules permanently". This section is the authoritative, normative copy of the rule; the program record at `docs/roadmaps/aegis-maturity-package.md` carries the canonical readable item list and the program's phases, boundaries and status, and the rule here governs if the two ever diverge. This rendering was drafted by a DeepSeek teammate (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable) from the owner's captured instruction; if the rendering and the owner's captured text appear to conflict, the owner's text governs. It applies to all agents, contributors and future sessions working on this project, and remains in force until the project owner explicitly changes it.

1. **Program name.** The improvement work is always called the **Aegis Maturity Package**. An abbreviation-only label is not the program's name; where an administrative label is needed, it appears beside the name, never instead of it.

2. **Readable item names.** Every item being worked on has a readable, plain-language name (for example "Requirements-to-Evidence Conformance Catalog" or "Consumer Packaging Manifest and Read-Only Verification"). Code-like item names such as `AM3-xx`, `AM3-01` or `WP-02A` are prohibited as item names. Where an identifier is operationally unavoidable - a file slug, a task-board field, a technical work-package label on a control - it appears beside the readable name, never instead of it.

3. **References are not names.** Existing decision, gate, stage and approval identifiers (`D-*`, `Q-*`, `H*`, `MG*`, `SD-*`, `AEGIS-APR-*`, and blueprint work-package labels) remain valid references, but they are never used as an item's name and, whenever reported, carry the plain-English description required by the "never report a bare label to the owner" preference above. This rule does not restate that preference; it points to it.

4. **Owner-facing reporting.** Reports, status lines, to-do panel entries, ETA tables and pull-request summaries that the owner may read use the readable name plus a one-line description of what the item is. Task-board ids are tracking fields only.

5. **Canonical list.** The canonical list of the program's readable item names, with one-line descriptions and phase assignments, is maintained in `docs/roadmaps/aegis-maturity-package.md`. That record is the single maintained copy; do not fork a second list into this file or into another entry point.

6. **No authority change.** This naming rule changes no review stage, gate, approval requirement, protected path, evidence obligation, merge condition or bound field, and it grants no new authority to plan, edit, test, commit, merge, publish, deploy, dispatch, spend, access credentials or remove a skill. Existing authorization and skill-preservation rules continue to decide those actions.

**Effective on merge.** This rule becomes effective when the change that adds it is merged to the default branch. Until that merge it is staged in the local isolated worktree and grants nothing.

**Enforcement and limits.** The readable-name requirement is a documented rule: no machine check verifies that a report or item actually uses a readable name, and none is claimed. The independent plan, implementation and final reviewers check it as part of their existing duties. The rule's presence and the item list's presence are machine-checkable only as text; their semantic use remains procedural. A malformed or code-like report is corrected by its author, not by a machine gate.

**Relocation note (2026-12-10).** This rule was already in force when this page was created. It was appended to `AGENTS.md` by PR #999, merged at `db257b8f` on 2026-11-08 (content commit `5a5f9ea5`, 2026-11-07; the owner directive is dated 2026-11-04), and took effect on that merge. The move to this page by PR #1339, merged at `67ec7927` (content commit `2381da29`), neither resets nor re-grants it; the "Effective on merge" paragraph above records the rule's original adoption, not this page's creation.

