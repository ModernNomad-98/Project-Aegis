# Aegis Maturity Package — program record (owner directive 2026-11-04)

This page records the owner's 2026-11-04 direction to permanently register the program name **Aegis Maturity Package** and the readable-item naming rule in this repository, together with the program's 11 readable item names, phases and dependencies, authority and preservation boundaries, current status and next action. It is a decision/status record in the pattern of the [P0-B FAST SAVE directive record](p0b-fast-save-directive-2026-10-11.md) and [Owner decisions of 2026-10-15](OWNER-DECISIONS-2026-10-15.md): it records what the owner directed, and **it closes nothing and grants nothing**.

**How to read this page.** S1 source/authority; S2 naming rule; S3 the 11 readable item names (table); S4 phases and dependencies; S5 authority/preservation boundaries; S6 status and next action (current 2026-11-09, delivered 2026-11-08, historical 2026-11-04); S7 owner-held items; S8 enforcement and limits; S9 closure-naming note. Read-only history: the delivered and historical status blocks are preserved, not current.

- **Item:** the **Aegis Maturity Package Registration and Naming Rule** (blueprint labels: WP-01 registration and program record, reference only).
- **Program id:** `AEGIS-MATURITY-PACKAGE-2026-11-04` — an administrative label only, not an item naming scheme.
- **Authoritative naming rule:** the permanent rule appended to `AGENTS.md` at `5a5f9ea5` (merged in PR #999 at `db257b8f` on 2026-11-08) and moved to [docs/role-a-source-library-rules.md](../../docs/role-a-source-library-rules.md) at `2381da29`; that rule governs if this page and the rule ever diverge.
- **Class:** DOCUMENTED POLICY. **No mechanical enforcement exists or is claimed**; the rule is checked procedurally by the independent plan, implementation and final reviewers under the [delivery workflow](../delivery-workflow.md).

**Model attribution (the 2026-10-13 rule).** This page was drafted by a dedicated **DeepSeek** teammate (`packaging-host`, DeepSeek Harness; configured route `deepseek-flash`; serving model not observable), the Stage C implementing agent for the registration slice, from the owner's captured instruction and the session name register. Nothing in this page claims the owner typed into this repository.

**Identifier key (references only).** `AM3-xx`/`WP-xx` are blueprint work-package labels, never item names; `FND-01` is the requirements-to-evidence catalog; `ROD-*` are owner-decision requests and `P-17`/`P-18`/`P-28`/`P-29` are program rows; `D-P1`..`D-P7` are program decisions; `OD-AMP-1` is the other-entry-point question; `Q-CNC-02`/`Q-994-M` are held pull-request families; `SD-*`/`MG*` are stage/decision labels; `H*` are owner-held items.

**Full-identity key.** `db257b8f` = `db257b8f05ec7bcbd8f9d607ffcc96e33d7dff8c`; `3a420ed7` = `3a420ed7378f6c726bfc6633315143fd6f832298`; `98b59963` = `98b5996391f7792309b6fdaeb36b0aeb31e98003`; `c1001136` = `c100113651558bf504f8665f76cca944c133f032`; `e99fa451` = `e99fa451cbd214a3155e07330436b3c87907e78a`; `788e37b9` = `788e37b97288b274ecd5cf8f36938b2be7accb2e`; `eb3630db…` = `eb3630dbbb19fba657e537d797312f9d63a4804066af50212c438ca622652f79`; `cba0fc4a…` = `cba0fc4ad5c6bc1a7dc28a424b0f71e136eb860e6b096288a88de9546a58b695`.

## S1. Source, authority and provenance

- **Source.** The owner's current direct instruction of **2026-11-04**, received in the program session, captured in the session name register `_A/strengthening-program-2026-11-04/AEGIS-MATURITY-PACKAGE.md`, which is a workspace record **not retrievable from this repository**. The owner's words, verbatim:

  > "name this Aegis improvement work as "Aegis Maturity Package". Items being worked on must have a readable name, not AM3-xx. Register this into the repo and rules permanently"

- **Capture note.** The session register and the Lead's capture are the verbatim source used here. A task-tracking copy uses single quotation marks around the program name; that is a tracking-field capture style difference only and does not change the instruction's content.
- **Transcription authority.** Per the [approval register preamble](../approvals/APPROVAL_REGISTER.md) (lines 12-13), **"Current direct user instructions are valid source evidence before transcription and do not need repeated consent."** The registration therefore rests on the current owner instruction itself, not on a pre-existing grant.
- **What this page is not.** It is a record, not an authorization. **It grants nothing by itself.** The [approval register](../approvals/APPROVAL_REGISTER.md) remains the documentary grant register; registration is not authorization for any push, review, merge, publication, deployment, spend or credential action.

## S2. Naming rule (summary; authoritative copy in docs/role-a-source-library-rules.md)

The authoritative, normative copy of the rule is the permanent rule appended to `AGENTS.md` at `5a5f9ea5` (merged in PR #999 at `db257b8f` on 2026-11-08) and moved to [docs/role-a-source-library-rules.md](../../docs/role-a-source-library-rules.md) at `2381da29`, titled **"Source-library owner rule: Aegis Maturity Package naming and item names (owner directive 2026-11-04 — permanent)"**. In summary:

1. The improvement work is always called the **Aegis Maturity Package**; an abbreviation-only label is not the program's name.
2. Every item being worked on has a readable, plain-language name. Code-like item names such as `AM3-xx`, `AM3-01` or `WP-02A` are prohibited as item names.
3. Where an identifier is operationally unavoidable (a file slug, a task-board field, a technical work-package label on a control), it appears **beside** the readable name, never instead of it.
4. Existing decision, gate, stage and approval identifiers (`D-*`, `Q-*`, `H*`, `MG*`, `SD-*`, `AEGIS-APR-*`, and blueprint work-package labels) remain valid references, but they are never used as an item's name and carry the plain-English description the existing owner preference requires when reported (AGENTS.md line 153 preference).
5. Owner-facing reports, status lines, to-do panel entries, ETA tables and pull-request summaries use the readable name plus a one-line description. Task-board ids are tracking fields only.
6. The canonical list of readable item names is maintained **only** in this page (section S3); do not fork a second maintained list into AGENTS.md or another entry point.
7. The rule changes no review stage, gate, approval requirement, protected path, evidence obligation, merge condition or bound field, and grants no new authority to plan, edit, test, commit, merge, publish, deploy, dispatch, spend, access credentials or remove a skill. It takes effect when its change is merged to the default branch; until then it is staged in the local isolated worktree and grants nothing.

## S3. The 11 readable item names

This table is the single maintained copy of the program's readable item names. It is copied from the session name register with its characters preserved (including em dashes).

| # | Readable item name | What it is (one line) | Blueprint label (reference only) | Phase |
|---|---|---|---|---|
| 1 | **Program Baseline and Registration** | Verified starting point, exact-tree baseline, preservation baseline, queue/ownership map and this registration | WP-01 + program record | Phase 0 — registration content merged via PR #999 (`db257b8f`) on 2026-11-08; consumer-qualified for destination B (internal consumer only); not published. Status refreshed 2026-11-09; see S6 |
| 2 | **Requirements-to-Evidence Conformance Catalog** | Versioned catalog that ties each requirement to its authoritative source, enforcing mechanism and observed evidence, with deterministic checks | FND-01 | Phase 1 |
| 3 | **Consumer Packaging Manifest and Read-Only Verification** | Complete distributed-payload manifest, dependency closure and a verify path that never repairs or mutates a target | WP-02 | Phase 1 |
| 4 | **Host Compatibility Qualification** | Named host/product/OS configurations with explicit supported vs unsupported capability evidence | WP-03 | Phase 1/2 |
| 5 | **Verification and Skill-Preservation CI Check** | Suite inventory plus a check that reports/blocks any lost, hidden or undiscoverable skill; never prunes | WP-04 | Phase 1 |
| 6 | **Behavioral and Consumer-Outcome Evaluation** | Reproducible fixtures, graders and scoped effectiveness evidence for selected workflows | WP-05 | Phase 2/3 |
| 7 | **Live-Evaluation Admission and Budget Recovery** | Reconciliation of prior live-eval work, admission/binding rules and uncertain-exposure recovery — no live run | WP-06 | Phase 2 |
| 8 | **Maintainability Measurement and Refactoring** | Measured change/review-cost baseline and one evidence-backed extraction with equivalence tests | WP-07 | Phase 1/2 |
| 9 | **AI-Product Engineering Profile** | One bounded AI-dependent reference workflow composed from existing skills | WP-08 | Phase 2/3 |
| 10 | **Release Evidence and Documentation** | Provenance-bound, privacy-reviewed release claims, current docs and full-catalog guided entry | WP-10 | Phase 3 |
| 11 | **Bounded Real-Execution Integration** | Separately authorized read-only then one reversible action in a disposable target — NOT authorized now | WP-09 | Owner-gated |

## S4. Phases and dependencies

| Phase | Content |
| --- | --- |
| Phase 0 | Program baseline and registration: verified exact-tree baseline, preservation baseline, queue/ownership map and this registration — registration content merged via PR #999 (`db257b8f`) on 2026-11-08; consumer-qualified for destination B (internal consumer only); not published (status refreshed 2026-11-09; see S6) |
| Phase 1 | Planning and first implementation slices for the Phase 1 items in the table above |
| Phase 2 | Independent plan audits and the Phase 2/3 items' planning slices |
| Phase 3 | Implementation slices for the Phase 3 items |
| Phase 4 | Implementation audit and validation |
| Phase 5 | Final review and local freeze |
| Phase 6 | Owner-gated remote delivery — the 2026-11-08 status refresh was **delivered** under the owner's recorded delivery authorization (program row P-17, the delivery row, under owner decision ROD-01, the delivery-authority gate): PR #1001 merged 2026-11-09 as merge commit `3a420ed7` (head `98b59963`), merged through an owner-authorized administrator bypass recorded as a bypass — not an approval, not a green check. Further remote delivery, publication and release remain owner-held |

Milestone dependencies (from the program goal record): M0 baseline; M1 requirements-to-evidence conformance catalog; M2 consumer packaging manifest and read-only verification; M3 verification and skill-preservation CI check; M4 host qualification and evaluation fixtures; M5 maintainability, AI-product profile and release evidence; M6 live admission / real-execution integration, under separate owner scope.

**ETA pointer.** Item-level and phase-level estimates live in the session workspace record `_A/strengthening-program-2026-11-04/ETA-TRACKER.md`, a workspace record **not retrievable from this repository**. No ETA is restated here as a commitment, and no ETA is invented on this page.

## S5. Authority and preservation boundaries

Authorized by the 2026-11-04 owner directive recorded in the program goal record (recorded here as that directive's boundary; the later bounded delivery authorization and its one execution are in S6): read and reconcile local and read-only remote facts; maintain local goal, planning, evidence and checkpoint records; prepare bounded Stage A packets; obtain independent review from genuinely available holders; implement reversible local changes inside an accepted slice in isolated local worktrees; execute inspected bounded offline tests with existing tooling; make local commits with truthful non-owner attribution; correct verified failures and repeat review/validation.

Not authorized by that directive: pushing; creating or updating remote pull requests, issues, comments or reviews; dispatching hosted workflows; creating scheduled tasks; merging, publishing, releasing or deploying; paid model calls or spend; new credential access, rotation or wider permissions; repository settings or branch protection; overriding specific owner holds or protected-path requirements; overwriting another agent's work; deleting, disabling, hiding, renaming or consolidating any skill.

**Protected surfaces** (unchanged by this record): `.claude/skills/**` and their references/evals; `docs/skills-catalog.md`; the root `README.md` roster; `tools/skills-manifest.json`; `AGENTS.md` (this change is the owner-directed exception, bounded by independent plan audit, accepted plan and Lead authorization); `CLAUDE.md`; `docs/delivery-workflow.md`; `docs/approvals/APPROVAL_REGISTER.md`; `.github/**`; `artifacts/audits/**`; plan-preservation CI wiring (owner constraint); `local-base/**`; other holders' scopes and owner files under `_A/`.

**Skill-preservation invariant.** Frozen baseline: 255 skill directories / 255 `SKILL.md` (254 named skills + `_template`); 996 skill files; 215 with references; 255 with `evals.json`; 254 with `trigger-evals.json`; entrypoint manifest 254 entries; catalog and README coverage 254/254; validator `OK: 254 skill(s) valid, 0 warning(s)`. This slice edits no skill, catalog, manifest or discovery surface and adds no remove/uninstall/prune/cleanup path. Any reduction, omission or availability change is a **STOP** condition.

## S6. Status and next action (status refreshed 2026-11-09; the 2026-11-08 status is superseded, and the 2026-11-04 historical status is kept below)

### S6.1 Current status — 2026-11-09

**Status update — 2026-11-09 (supersedes the 2026-11-08 status and the drafting status in this section).** The registration slice this page belongs to **is merged**: PR #999 merged it at `db257b8f` (commit timestamp 2026-11-08T03:37:53Z). The program refresh this page carries was then **delivered**: PR #1001 merged it on 2026-11-09 as merge commit `3a420ed7` (head `98b59963`, tree `c1001136`), after the final independent PR review (SD-F) posted its ACCEPT at that head as comment 6730183386; the merge was performed through an owner-authorized administrator bypass of the approving-review requirement, recorded as a bypass — **not an approval, not a green review, not a waived gate, not PASS**. Main has since advanced past `e99fa451` (PR #1000) to `3a420ed7` and later commits; this correction is prepared at `788e37b9`. The drafting statements that this item was not merged and that its commit remained local described the 2026-11-04 state; they no longer describe this repository and appear below only as history.

### S6.2 Delivered status — 2026-11-08 (superseded for current reading)

- **Destination and qualification.** The owner's recorded destination is **B — internal consumer only**. Destination-B consumer qualification was re-performed at the delivered identity `3a420ed7` / tree `c1001136` on 2026-11-09, per the fresh post-merge record `CONSUMER-QUALIFICATION-RECORD-B-AT-3A420ED7-2026-11-09.md` (43,269 B / `eb3630db…`) — a workspace record, not retrievable from this repository. At that identity, outcomes **1 (Program Baseline and Registration)**, **2 (Requirements-to-Evidence Conformance Catalog)**, **3 (Consumer Packaging Manifest and Read-Only Verification)**, **5 (Verification and Skill-Preservation CI Check)** and **8 (Maintainability Measurement and Refactoring)** are **consumer-qualified for destination B (internal consumer only)**. The prior destination-B record bound to `e99fa451` / tree `f83e3153` (record of 2026-11-08, 20,413 B / `cba0fc4a…`) is **historical**: its own tree-change clause voids it for the current tree, it was not edited or rewritten, and it is superseded for destination B by the record above.
- **Not consumer-qualified.** Outcomes **4 (Host Compatibility Qualification)**, **6 (Behavioral and Consumer-Outcome Evaluation)**, **7 (Live-Evaluation Admission and Budget Recovery)**, **9 (AI-Product Engineering Profile)**, **10 (Release Evidence and Documentation)** and **11 (Bounded Real-Execution Integration)** are **not consumer-qualified**, were not bundled into that qualification, and remain owner-gated. Their recorded state: 4 — the offline capability slice **was delivered** in PR #1001: 13 added host-record paths under `docs/host-record/` and `tools/host_record/`, merged 2026-11-09 at merge commit `3a420ed7` (head `98b59963`); the re-performed destination-B record `CONSUMER-QUALIFICATION-RECORD-B-AT-3A420ED7-2026-11-09.md` (43,269 B / `eb3630db…`) cites that content as newly delivered; real-host qualification evidence remains **not run** and no host/profile is selected; 6 — runner modules only, no qualification set and no consumer-outcome evidence; 7 — admission/expiry code merged and a design page exists (`docs/design/live-evaluation-admission-v1.md`) but is unapproved, unimplemented and UNRUN, and no live or paid run is authorized; 9 — not implemented (options analysis only); 10 — not implemented (documentation-accuracy inventory only); 11 — not started and not authorized.
- **Merged is not published.** This page makes no publication, external release, distribution, deployment or registry claim, and destination-B qualification is not any of those. For every destination other than B, the merged content remains not consumer-qualified and not published.
- **This page still authorizes nothing.** No push, pull request, review posting, merge or publication is authorized by this page; the authority and preservation boundaries in S5 are unchanged.

### S6.3 Historical status — 2026-11-04 (preserved; no longer current)

**Historical status (2026-11-04, preserved; no longer current).** At drafting, M0 (program baseline and registration) was registered but not yet merged: the baseline record existed, the Stage D implementation audit, Stage E validation, Stage F final review and merge were pending, and the item was therefore not complete. Four Stage A packets had been delivered for the first item slices (requirements-to-evidence conformance; consumer packaging manifest and read-only verification; verification/evaluation; maintainability/AI-product profile/release evidence), and the registration packet had been independently audited at Stage B and **ACCEPTed**, leaving the registration slice locally implemented and awaiting the remaining stages.

### S6.4 Next action

- **(1) Delivered refresh:** the 2026-11-08 status refresh was audited, validated, reviewed and **delivered** in PR #1001 (merged 2026-11-09 at `3a420ed7`, head `98b59963`; final independent review comment 6730183386 at that head; merge through an owner-authorized administrator bypass recorded as a bypass, never as an approval or a green review).
- **(2) This correction:** the 2026-11-09 correction is a new candidate at its own head; its independent implementation audit, validation and final independent review are still pending, and it is not yet merged.
- **(3) Further delivery:** owner-gated. A recorded owner delivery authorization naming the scope and exact head is required before a separate eligible agent pushes, opens a pull request, reviews and merges (program row P-17, the delivery row, under owner decision ROD-01, the delivery-authority gate); the ROD-01 record covers the five frozen lane candidates delivered in PR #1001 only.
- **(4) Owner gates:** the S7 gates, including external publication and release, remain open. Remote and owner-gated actions beyond that one recorded delivery remain untouched.

## S7. Owner-held items

Publication is held (program decision D-P5); live or paid evaluation remains unauthorized (D-P4); real-execution integration remains out of scope (D-P6); the first supported host/profile choice remains owner-held (D-P1); repository settings/branch-protection changes are proposal-only (D-P3); **no skill removal is recommended and none is authorized (D-P7)**. The consolidated program decision queue is the session workspace record `_A/strengthening-program-2026-11-04/DECISION-QUEUE.md`, **not retrievable from this repository**. Pre-existing held pull-request families (tracking references Q-CNC-02 and Q-994-M) are not re-asked or answered by this record. The `OD-AMP-1` other-entry-point question is a Lead/plan scope choice at this stage; the owner may optionally confirm it later.

**Delivery and external release remain owner-held.** Destination-B qualification is neither delivery nor publication. Merging this page's status refresh — or any program change — needs a recorded owner delivery authorization naming the scope and exact head (program row P-17, the delivery row, under owner decision ROD-01, the delivery-authority gate). External publication or release needs a separate recorded owner decision: a publication destination decision (program row P-18, the registration-publication row) and an external-release authorization with its privacy scope (program rows P-28 and P-29), all under owner decision ROD-09 (the publication and external-release gate). None of these is granted, requested or implied here.

## S8. Enforcement and limits

The naming rule is a documented rule: no machine check verifies that a report or item actually uses a readable name, and none is claimed. The independent plan, implementation and final reviewers check it as part of their existing duties under the delivery workflow. This page is a record, not a gate: it changes no stage, gate, receipt, bound field or required check. The validator and Markdown link checker treat it as documentation only; its presence and this page's presence are checkable only as text, and their semantic use remains procedural. A malformed or code-like report is corrected by its author, not by a machine gate.

## S9. Closure-naming alignment note (2026-11-09)

The program carries two decision-record namespaces, and they are not interchangeable: per §11 of `OWNER-DECISIONS/README.md` (a workspace record, not retrievable from this repository), the `ROD-*.md` files are immutable **requests**, and their names are not the names any plan closure looks for; the closure-expected records are the `OWNER-*.md` files named per row (for example `OWNER-A3-EXPIRY-HANDLING.md`), written **only after** the owner states a line. Deliberately, **no placeholder** `OWNER-*.md` was created: a placeholder would make a presence-only closure pass with no owner decision behind it. This note creates none, so every held decision's closure stays **FAIL** (or UNRUN) until a real owner line is recorded; it changes no closure, gate, receipt or bound field and grants nothing.

**Timestamp:** 2026-11-04 14:32 PST (2026-11-04T22:32Z) — PST + UTC (America/Los_Angeles).

**Status-refresh provenance (2026-11-08; delivery corrected 2026-11-09).** This status refresh was drafted in a local isolated clone at `e99fa451` by a DeepSeek Harness teammate (configured route `deepseek-flash`; serving model not observable) — a different agent from the 2026-11-04 drafter named above. It was subsequently pushed as part of PR #1001 and merged on 2026-11-09 as merge commit `3a420ed7` (head `98b59963`) through an owner-authorized administrator bypass recorded as a bypass — not an approval, not a green review. It remains unpublished, and it grants nothing by itself. Its file-level evidence is carried in the lane receipt and the merge receipt, not on this page.

**Correction provenance (2026-11-09).** This correction was made by a Stage C implementing agent (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable) in a fresh clone at base `788e37b9` (the branch base; main later advanced), from the post-delivery work plan's Program-Record Corrections item and the recorded delivery facts. It corrects this page's stale program-record statements only; it adds no authority, closes no gate and changes no other file in this repository.
