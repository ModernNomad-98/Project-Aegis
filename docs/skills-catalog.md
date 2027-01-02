# Project Aegis — Skills & Agents Catalog

This reference helps **developers and artificial intelligence (AI) coding agents** find shipped Aegis
skills and read-only review agents, then distinguish them from planned work.
Use [Implemented](#implemented) for shipped entries and
[Backlog by phase](#backlog-by-phase-reconciled) for work that remains. A row
describes a capability; the matching `.claude/skills/<name>/SKILL.md` contains
the actual instructions and trigger.

- **Coverage map:** [all 300 roadmap candidates](skills/coverage-map.md) — optional backlog status; authoritative JSON in [coverage-map.json](skills/coverage-map.json).

## Find and use an entry

1. Read [Skills vs. Agents](#skills-vs-agents) if you need to choose between a
   procedure and a separate reviewer. Otherwise jump to [Implemented](#implemented)
   and search this page for a task phrase or skill name. Phase and D-pack
   headings group related entries.
2. Open the named skill's `SKILL.md` under `.claude/skills/`; read its trigger,
   limits and workflow before using it. A `MANUAL-ONLY` skill requires explicit
   human invocation. An AI agent must also follow [AGENTS.md](../AGENTS.md)
   and the current task's authority; a catalog listing grants none.
3. For a capability without an implemented entry, check the
   [reconciled backlog](#backlog-by-phase-reconciled) and its linked
   [category roadmap](#capability-map-300-target-backlog). For skill authoring
   rules, use the [skill generation standard](skill-generation-standard.md).

**Jump to:** [implemented entries](#implemented) ·
[backlog by phase](#backlog-by-phase-reconciled) ·
[300+ capability map](#capability-map-300-target-backlog) ·
[evals and validation](#evals--validation-note) ·
[priority tiers](#priority-definitions).

### Labels used here

| Label | Meaning in this catalog |
| --- | --- |
| `D4`, `D12.4`, and similar | Decision or pack IDs in the [reconciliation record](reconciliation/step-0-reconciliation-v4.md); history and grouping labels, not skill names. |
| `v4` | Version 4 of the historical generation plan: the master generation prompts and the Step 0 reconciliation record whose phase structure and reviewer roles this catalog follows. A history label, not current authority. |
| `#262` and similar | Numbered candidates in a linked `docs/skills/` category roadmap. Check the linked source for status; the number alone does not mean it shipped. |
| `cat 08`, `Phase 5` | Category roadmap number and delivery phase. A phase can contain shipped first-pass skills and remaining expansion work. |
| `P0`, `P1`, `P2` | [Priority tiers](#priority-definitions), not permission levels. Exception: in the D12.8 table, `P2`–`P13` are pattern numbers from the linked workflow extraction report. |
| `Model-invocable?`, `MANUAL-ONLY` | Whether the host may select the skill or a human must explicitly invoke it; see the [skill standard](skill-generation-standard.md). Consumer-facing policy/contract: [manual-only policy](manual-only-policy.md) and [consumer contract](consumer-contract-manual-only.md) (OD-Q903-2=A, OD-Q903-3=B, OD-Q903-4=A, OD-Q903-5=A; OD-Q903-1 docs-only, no machine enforcement). |
| `evals`, `trigger-evals` | Structural test-case files; their presence does not prove live behavior passed. See [validation](#evals--validation-note). |
| `LLM01`–`LLM10`, `ASI01`–`ASI10`, `A01`–`A10` (for example `A09:2025`) | Numbered risk categories in the OWASP Top 10 lists for LLM applications, agentic applications and web applications. The edition is stated in the surrounding section or after the colon in the code. |
| `Pinned ≠`, `≠` | **Not the same as.** A disambiguation note marking a thing this entry must not be confused with — another skill (usually one whose trigger-evals discriminate it), or a concept it is distinct from, such as `theater ≠ coverage` or `authenticated ≠ trusted`. It is not a ranking, a replacement, or a "use instead" recommendation; look for `Composes` or `Feeds` when one skill genuinely depends on another. |

Abbreviations used on this page, grouped by area:

- **General and process:** **AI** = artificial intelligence; **ML** = machine
  learning; **SDLC** = software development life cycle; **SaaS** = software as
  a service; **DevOps** = development and operations; **PR** = pull request;
  **CI** = continuous integration; **SHA** = a Git commit hash; **ID** =
  identifier; **QA** = quality assurance; **E2E** = end to end; **UI** / **UX**
  = user interface / user experience; **IA** = information architecture;
  **a11y** = accessibility; **PM** = product management or a product manager;
  **IC** = individual contributor (staff+ = staff level and above) in the staff+ IC pack, but incident
  commander in `incident-response-runbook`; **ADR** = architecture decision
  record; **RFC** = request for comments (a written design proposal);
  **HiPPO** = highest-paid person's opinion; **ETA** = estimated time of
  arrival (an expected completion time); **WP** = work package.
- **Data, API and web:** **API** = application programming interface; **URL**
  = web address (uniform resource locator); **DB** = database; **SQL** =
  Structured Query Language; **DDL** = data definition language (SQL that
  changes a schema); **RLS** = row-level security; **OLTP** = online
  transaction processing; **CDC** = change data capture; **ETL** = extract,
  transform, load; **DLQ** = dead-letter queue; **SCD** = slowly changing
  dimension; **TTL** = time to live; **JWT** = JSON (JavaScript Object Notation) Web Token; **OTP** =
  one-time password; **WS** / **SSE** = WebSocket / server-sent events;
  **SSR** = server-side rendering; **CDN** = content delivery network; **LB** =
  load balancer; **LWW** = last writer wins; **CRDT** = conflict-free
  replicated data type; **DOM** = Document Object Model; **CPU** = central
  processing unit; **SOA** = service-oriented architecture (not **SoA**,
  below); **vh**, **dvh**, **svh**, **lvh** = CSS (Cascading Style Sheets) viewport-height units
  (viewport, dynamic, small, large); **N+1** = a data-access pattern that
  makes one extra query per item in a list.
- **Security and AI:** **LLM** = large language model; **RAG** =
  retrieval-augmented generation; **MCP** = Model Context Protocol; **A2A** =
  agent-to-agent (the Agent2Agent protocol); **NL** = natural language;
  **AI-BOM** = AI bill of materials; **ACL** = access control list; **RBAC** =
  role-based access control; **authn** / **authz** = authentication /
  authorization; **IDOR** = insecure direct object reference; **SSRF** =
  server-side request forgery; **XSS** / **CSRF** = cross-site scripting /
  cross-site request forgery; **SQLi** = SQL injection; **RCE** = remote code
  execution; **DoS** = denial of service; **PII** = personally identifiable
  information; **STRIDE** = spoofing, tampering, repudiation, information
  disclosure, denial of service, elevation of privilege; **SAST** / **DAST** =
  static / dynamic application security testing; **SCA** = software
  composition analysis; **SARIF** = Static Analysis Results Interchange
  Format; **TP** / **FP** = true positive / false positive; **IaC** =
  infrastructure as code; **IAM** = identity and access management; **OIDC** =
  OpenID Connect; **WCAG** = Web Content Accessibility Guidelines. **ASVS**,
  **SSDF** and **SLSA** are spelled out where they first appear.
- **Reliability and measurement:** **SLO** / **SLI** / **SLA** = service level
  objective / indicator / agreement; **RTO** / **RPO** = recovery time
  objective / recovery point objective (how long recovery may take, and how
  much recent data may be lost); **MDE** = minimum detectable effect;
  **CIs** = confidence intervals in the `ab-test-designer` entry, not
  continuous integration; **SRM** = sample ratio mismatch. **RICE** (reach,
  impact, confidence, effort), **WSJF** (weighted shortest job first), Kano and
  **MoSCoW** (must, should, could, won't) are named prioritization methods.
- **Standards and compliance:** **OWASP** = Open Worldwide Application
  Security Project; **ISO** = International Organization for Standardization;
  **SOC 2** = System and Organization Controls 2; **NIST** = US National
  Institute of Standards and Technology; **AI RMF** = the NIST AI Risk
  Management Framework; **EU** = European Union; **AICPA** = American
  Institute of Certified Public Accountants; **CPA** = certified public
  accountant; **ISMS** / **AIMS** = information security management system
  (ISO 27001) / AI management system (ISO 42001); **SoA** = Statement of
  Applicability; **TSC** = Trust Services Criteria; **Amd** = amendment.

**AWS** = Amazon Web Services; **SKU** = stock-keeping unit (a specific product
or pricing tier). Other cloud terms in the Azure and AWS rows (for
example Entra ID, VNets, OU, SCPs, VPC, PrivateLink, S3, CDK, GuardDuty, CSPM,
CASB) are provider product names or standard cloud-security terms; the
linked skills explain them. Short forms such as repo, config, env, prod,
infra, perf, deps, creds, ops, org, async, dedup and w/ mean repository,
configuration, environment, production, infrastructure, performance,
dependencies, credentials, operations, organization, asynchronous,
de-duplication and with. Follow the linked source
sections for the exact framework version or control set used by a catalog
entry.

### Scope and source of this reference

Single source of truth for what skills and subagents exist, what is planned, and how the two
differ. The backlog below is derived from the **reconciled phase lists**
([`docs/reconciliation/step-0-reconciliation-v4.md`](reconciliation/step-0-reconciliation-v4.md) §3)
and the **category backlogs** under [`docs/skills/`](skills/). `scripts/validate-skills.py`
checks that every *implemented* skill is listed here and in `README.md`. The
validator derives the implemented-skill and discipline-family counts and checks
them against the marked pair in the README's
[What's in the library](../README.md#whats-in-the-library) section, which holds the
only machine-checked live counts; this page states no live count of its own, so it
cannot drift.

<details>
<summary>Delivery status and construction history through D64 (expand)</summary>

> **Status:** Phase 0 (foundation), Phase 1 (the 8-skill operating-discipline pack,
> decision D4), Phase 1.5 (the 4-skill AI-SDLC governance completion, roadmap
> #261/#268/#279/#280), Phase 2 (the 10-skill core architecture & engineering pack),
> Phase 3 (the 9-skill SaaS & tenant isolation pack), Phase 4 (the 9-skill
> security, RLS & supply-chain pack), Phase 5 (the 16-skill QA, E2E, manual QA
> & evidence pack — the 13 canonical skills plus 3 pulled forward from the QA
> backlog, roadmap #184/#185/#204; D68 later added three more), and Phase 6 (the 10-skill cloud, DevOps,
> reliability & release pack), Phase 7 (the 14-skill AI security &
> LLM systems pack — v4's 10 plus 4 OWASP LLM Top 10 gap additions, D6),
> Phase 7.5 (the 6-skill agentic AI security pack plus 3 extensions of
> existing skills — OWASP Agentic Top 10, D7), and the Compliance &
> Governance batch (the 9-skill ISO 27001 + ISO 42001 + SOC 2 pack with
> NIST AI RMF as companion — one shared control foundation, framework
> projections, and a crosswalk, D9) are implemented, plus the completed
> D13 library-meta scope (`skill-quality-reviewer`, D18; `library-diff-reviewer`,
> `eval-runner-designer`, `skill-usage-instrumenter`, and
> `skill-deprecation-planner`, D22), the
> D12.8 operational workflow patterns pack (10 evidence-extracted skills —
> the concrete rules of the Zero Trust AI Engineering Discipline —
> Zet-AI Engineering for short — D21), and the
> data/performance/QA-validation batch (D23: the 7-skill D12.1 data
> engineering pack, the 6-skill D12.3 performance engineering pack, and the
> 2 D10 Tier 1 performance/load validation skills — D12.3 designs FOR
> performance, D10 measures it), and the product/PM/growth batch (D24: the
> 5-skill D12.2 product-engineering craft pack, the 6-skill D12.5
> PM/product-engineering interface pack, and the 4-skill D12.6
> growth/analytics engineering pack — `product-spec-writer`≠`adr-writer`,
> `sunset-deprecation-communicator`≠`skill-deprecation-planner`, and the two
> three-way event/analytics seams pinned in trigger-evals), and the
> docs-engineering batch (D25, PART A of a two-PR set: the 8-skill D12.4
> technical writing / docs engineering pack — `adr-sequencer` extends
> `adr-writer`, `docs-retention-index`≠`skill-deprecation-planner` pinned
> both ways, `api-doc-generator-designer`≠`api-event-architect`), and the
> staff-IC / architecture / framework-refresh batch (D26, PART B of the
> same set: the 7-skill D12.7 staff+ IC craft pack, the 1-skill D12.9
> architecture-advisory pack, and the 3-skill D14 framework-refresh /
> source-currency pack — a detect→propose→human-review pipeline, none
> auto-updates; 148→159 skills), and the OWASP web-app gap-closure pair
> (D28: `security-logging-alerting-architect` closes A09:2025 Security
> Logging and Alerting Failures and `error-handling-security-reviewer`
> closes A10:2025 Mishandling of Exceptional Conditions — the D8 audit's
> two zero-coverage categories; all 10 OWASP web-app categories now have
> an owning skill; 159→161 skills). Most recently the D12.11 SaaS
> architecture-depth pack completed in two builds — the 10-skill STRONG
> cluster (D31, 161→171) and the 4-skill LOW-PRIORITY set (D32, 171→175) —
> bringing the library to **175 skills** (the D33 `skill-quality-reviewer`
> sweep applied corrections only, no count change; D34–D36 were
> documentation-only). The **D38** build added
> `project-orchestrator` — the beginner-facing, top-level lifecycle router that
> takes a non-developer from a vague idea to a shipped product by detecting the
> current stage and routing to the library's existing skills (175→176). The
> **D42** build made the doctrine's D41 inward-facing pillars real —
> the CONSTRAIN/CURATE design pack (`agent-harness-architect`,
> `model-context-designer`, `agentic-loop-designer`, plus an extension of
> `structured-output-validator`), the DESIGN skills for the AI's own operating
> environment (harness, context, loop) that PRODUCE what the agentic-security
> clusters REVIEW (176→179). The **D44** build shipped the
> **D12.10 Security scanning & orchestration pack** (`security-scan-orchestrator`,
> `sast-orchestration-designer`, `dast-safety-harness-designer`) — the last
> banked capability, the ORCHESTRATION layer that RUNS and AGGREGATES security
> scans while yielding finding TRIAGE to the judgment skills (179→182); **D45**
> then extended `cloud-architecture-decider` with the full deployment
> abstraction ladder (rung × provider × posture; no count change); PR #393
> later replaced that ladder with compatible deployment patterns, comparing
> managed platforms side by side with hyperscalers and scoring pattern ×
> provider × posture (no count change). The
> **D46** build shipped `authority-invalidation-architect` — the
> symptom-triggered owner of the "change didn't take effect" access-bug class
> (a removed user still sees data, a revoked role still works, logout doesn't
> end the session), composing the per-surface mechanism owners rather than
> restating them (182→183). The **D47** build then shipped
> `superadmin-observability-console-designer` — the cross-tenant superadmin
> MONITORING/observability console DESIGN owner, closing the three-way
> pointer hole (`admin-console-architect` punts telemetry →
> `observability-operator` operates backends → nobody designed the console):
> the layered panel IA with restraint plus the cross-tenant READ-security
> model, composing the ~12 feed owners rather than restating them (183→184).
> PR #124 then shipped `aegis-setup` (2026-09-23, recorded retroactively as **D67**) under owner grant
> **AEGIS-APR-007** (an entry ID in the [owner approval register](approvals/APPROVAL_REGISTER.md))
> for Issue #101 package 2 — the manual-only four-choice setup
> conversation, run only when a person invokes `aegis-setup` by name, that
> saves an Aegis-only selection on tested single-user Windows PowerShell,
> with local and online helper integrations still unavailable (184→185).
> Most recently the owner-requested **D64** build added `feature-flag-architect`
> to the Phase 3 pack — the feature-flag SYSTEM designed once per product
> (store choice taught as an owner decision, one internal interface,
> evaluation placement, tenant-safe targeting, the fail-safe mechanism,
> kill-switch propagation, change audit, flag-debt hooks), pinned against
> `feature-flag-rollout-strategist`, which keeps each change's rollout and
> each flag's safe value (185→186).
> `_template` remains a reference template ignored by the validator.
> The phase register below retains completed phases as labeled history. Only
> entries explicitly described as remaining or conditional are unbuilt work.

**Delivery update — 2026-09-12:** PR #88's calibration engineering, PR #90's
shared-contract repairs, PR #91's permanent offline CI and PR #93's persistent
owner grants are merged. Skill totals are unchanged. See the
[changelog](../CHANGELOG.md) and [documentation index](README.md) for evidence
and remaining measured-calibration work.

</details>

The approval/merge descriptions below are reusable skill defaults. For work on
this source repository, consult its [owner approval register](approvals/APPROVAL_REGISTER.md):
the explicit recurring administrator-merge grant takes precedence here and does
not transfer with copied skills to another repository.

---

## Skills vs. Agents

| | **Skill** (`.claude/skills/`) | **Subagent** (`.claude/agents/`) |
| --- | --- | --- |
| What it is | A reusable *procedure* — an ordered workflow the agent loads and executes. | A read-only *reviewer persona* spawned to judge a delimited task in its own context. |
| Invocation | Triggers on its `description`, or explicitly by name. | Delegated to via the Agent tool. |
| Tools | Inherits session tools; every shipped skill is instructions only, and `allowed-tools` is [forbidden](skill-generation-standard.md) in all of them. | Declares its own `tools`; **read-only by default** (decision D2). |
| Best for | Repeatable transformations/generation with a defined output + evals. | Focused review/audit passes that benefit from isolation and a specialized lens. |
| Rule of thumb | If it *does* something and produces an artifact → skill. | If it *judges* something and returns findings → agent. |

Agents **compose** skills; they must not duplicate skill bodies. Role → subagent mapping is
in the reconciliation doc §5.

---

## Priority definitions

| Tier | Meaning |
| --- | --- |
| **P0** | Foundation + operating discipline + core engineering/SaaS/security/QA that must exist before the library is trustworthy. Phases 0–5 skew P0. |
| **P1** | High-value packs that build on P0: cloud/DevOps/reliability and AI security (Phases 6–7), plus P1 items inside earlier phases. |
| **P2** | Remaining 300-roadmap breadth, generated in Phase 8 batches of ≤20 after P0/P1 prove the pattern. |

---

## Implemented

### Issue #101 package 2 — optional setup conversation

| Skill | Status | Role |
| --- | --- | --- |
| `aegis-setup` | Windows PowerShell Aegis-only selection tested; helpers unavailable | Manual-only four-choice conversation, explicit Aegis-only save/change/repair for one user and checkout. It does not replace `project-orchestrator` or route tasks. |

### Foundation (Phase 0)

| Item | Type | Status |
| --- | --- | --- |
| `docs/skill-generation-standard.md` | standard | ✅ |
| `docs/reconciliation/step-0-reconciliation-v4.md` | reconciliation record | ✅ |
| `docs/skills-catalog.md` | this catalog | ✅ |
| `scripts/validate-skills.py` | validator | ✅ |
| `.claude/skills/_template/` | reference template skill (ignored by validator) | ✅ |

### Subagents (read-only reviewers)

| Subagent | v4 role | Status |
| --- | --- | --- |
| `principal-architecture-reviewer` | Principal Claude Architect | ✅ |
| `secure-saas-reviewer` | SaaS Security & Tenant Isolation | ✅ |
| `qa-automation-lead` | QA Automation & Release Evidence | ✅ |
| `full-codebase-auditor` | Full Codebase Audit | ✅ |
| `senior-troubleshooting-lead` | Senior Troubleshooting | ✅ |
| `ai-security-red-team-reviewer` | AI Security & LLM Systems | ✅ |
| `release-readiness-reviewer` | Release Captain | ✅ |

### Skills (Phase 1 — operating-discipline pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` (structural
convention, decision D3 — present and well-formed, not "passing").

| Skill | Roadmap ref (cat 08) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `agent-startup-context-gate` | #262 | yes | Verify repo identity + load governing context before any work; halt when the location can't be verified. Git identity set/verify + pre-commit identity hook stop owner-identity commits; shared local-resource coordination reference. |
| `source-of-truth-reconciler` | #269 (+#270 assumption-surfacing) | yes | Resolve doc/code/instruction conflicts by evidence-cited precedence; surface all assumptions. |
| `change-classification-gate` | #264 (+#263 scope lock) | yes | Classify a change → validation floor + approval path; lock scope to the approved class. |
| `human-approval-boundary` | #265 (+#270 stop-when-unclear) | yes | Halt for explicit approval at high-risk boundaries with a structured approval request. |
| `reviewable-diff-discipline` | #271 (+#272 exact-file staging) | **no** (manual-only; executes state-changing operations) | Small intentional diffs; exact-path staging; staged set must equal declared intent. |
| `ai-closeout-reporter` | #274 | yes | Terminal closeout with a mandatory "intentionally not done / omitted" section. live read-back for every GitHub/remote-change claim in ALL status reports (missing or negative read-back = UNVERIFIED). |
| `skill-usage-ledger` | D91 | yes | Emits the six-field record of which Aegis skills a task used, each bound to its skills-manifest SHA-256; writes nothing itself (the user pastes). |
| `aegis-feedback-tracker` | D129 (owner directive 2026-11-28; beyond roadmap, joins this family) | yes | Keep the Aegis improvement tracker automatically in any repository that uses Aegis: a cited, append-only feedback log with its anonymized copy, time log and owner-questions record, started once per session by the agent the owner works with directly and written by one agent; asks once per session before the first write and shows each entry first (documentation-write exception); saving and sharing stay with the delivery route and the owner. |
| `agent-failure-recovery` | #275 | **no** (manual-only; mutates git state) | Preserve-first recovery of broken git/tree state; destructive cleanup needs backup + approval. |
| `agent-instruction-consolidator` | #276 | **no** (manual-only; edits behavior-steering files) | Align agent instruction files to one canonical source with rule-preservation proof. |
| `complete-project-checkpoint` | owner instruction 6560045180 (beyond roadmap; joins this family) | **no** (manual-only) | Finish existing authorized finite work and save a complete project checkpoint for a fresh chat: finite agent AND process barrier, late-result reconciliation, complete queue/decisions/authority/memory/schedule/evidence preservation with FULL/BOUNDED/NOT-READ coverage, immutable generation + readback, exact-bound resume card. Never an emergency immediate stop. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the two overlap clusters: context/truth (`agent-startup-context-gate`, `source-of-truth-reconciler`) and change governance (`change-classification-gate`, `human-approval-boundary`, `reviewable-diff-discipline`).
`ai-closeout-reporter` also ships one, pinning terminal reporting against the later-phase skills that route toward it. `aegis-feedback-tracker` also ships one, pinning the improvement tracker against the chat-history sweep
(`chat-backlog-reconciliation`), one-task closeout (`ai-closeout-reporter`), skills-used record (`skill-usage-ledger`),
usage telemetry (`skill-usage-instrumenter`), approval record (`scoped-approval-register`) and agent-memory (`agent-memory-governance`) neighbours.

### Skills (Phase 1.5 — AI-SDLC governance completion)

Completes the category-08 governance layer Phase 1 started (roadmap
#261/#268/#279/#280, plus #266 under D69, plus the two plan-stage skills under the external owner decision OD-6 (beyond-roadmap; no repository D-number is assigned to that external decision)). These COMPOSE the Phase 1 skills — each stage or
control cites its enforcing skill by name, never restating its procedure. All
ship `evals/evals.json` **and** `evals/trigger-evals.json` (the original four overlap
each other and the Phase 1 pack). Two edit behavior-steering artifacts and are
**manual-only** (`disable-model-invocation: true`): `agent-authorization-matrix`
(governance artifacts) and `agent-memory-governance` (memory files).

| Skill | Roadmap ref (cat 08) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `ai-sdlc-operating-model` | #261 | yes | End-to-end human+agent lifecycle contract: named stages with entry/exit gates, per-stage authority (human / agent / agent-with-approval), enforcing skill per stage, failure routing, learning loop; grounded in observed PR practice with a gap list. |
| `agent-authorization-matrix` | #268 | **no** (manual-only; edits governance artifacts) | Deny-by-default action × context matrix of standing agent authority — merge to protected branches requires a named human always, auto-merge arming forbidden to agents (armed state re-checked after every push), approval scope/expiry semantics; proposal-first. |
| `agent-memory-governance` | #279 | **no** (manual-only; edits memory files) | Memory WRITE/TRUST/HYGIENE rules: confirmed durable facts with provenance and absolute dates, never secrets; remembered repo/PR state verified against live git/gh before acting; per-entry disposition-approved cleanups. |
| `agent-governance-audit` | #280 | yes | Per-control PASS/FAIL/UNVERIFIABLE compliance audit of one AI-assisted change from primary evidence (PR timeline incl. who armed auto-merge, commits, CI runs); closeout claims cross-checked, never trusted; missing evidence is never a PASS. |
| `ai-task-decomposer` | #266 (D69) | yes | Splits a broad goal, epic or approved spec into ordered, PR-sized tasks, each with one intent, an observable done criterion and the evidence that proves it, likely files or layers, a provisional change class, risks, dependencies and human-approval flags; oversized tasks split again; unknowns become spike tasks or owner questions. Plans only; hands each task to `change-classification-gate` when work starts. |
| `plan-of-record-author` | beyond-roadmap (external owner decision OD-6) | yes | Turns a request or owner directive into ONE plan-of-record artifact package before implementation: objective/why, blast radius and paths, five-question necessity/reuse, scope + protected-path/authority map, proportionate acceptance criteria, executable fail-before/pass-after closures, surfaced owner decisions, verification/re-base and non-circular evidence bindings; never implements and never approves its own plan. |
| `plan-audit-reviewer` | beyond-roadmap (external owner decision OD-6) | yes | Independently audits a captured plan-of-record revision for completeness, feasibility, authority/boundary, count/protected-path coherence, acceptance observability, closure fail-before validity and owner-decision disclosure; returns ACCEPT or REVISE/REJECT (Stage-B vocabulary) with a minimal fix list bound to the exact captured revision hash; never authors or self-approves; findings are backlog input only. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for all seven. The
original four discriminate internally (umbrella vs matrix vs memory vs audit)
and against the Phase 1 pack (`human-approval-boundary`,
`source-of-truth-reconciler`, `agent-startup-context-gate`,
`agent-instruction-consolidator`, `ai-closeout-reporter`,
`change-classification-gate`), Phase 2's `code-reviewer` and
`full-codebase-auditor`, and Phase 3's `authorization-matrix-designer`
(agent authority vs end-user RBAC). `ai-task-decomposer`, added by owner decision D69
(2026-09-28), ships its own trigger evals against `change-classification-gate`,
`tech-spec-writer`, `lane-authoring-guide` (parallel lanes versus one ordered sequence of
PR-sized tasks), `product-spec-writer`, `acceptance-criteria-reviewer`, `reviewable-diff-discipline`, `phased-work-handoff-designer` and
`roadmap-to-commitments-translator`.

### Skills (D38 — beginner-facing lifecycle orchestrator / library front door)

The library's top-level entry point for a **non-developer**: one skill that takes
a vague idea to a shipped product by DETECTING the current lifecycle stage,
ROUTING to the owning stage skill by name along the library's existing hand-off
seams, TRANSLATING every technical decision into a plain-language business
question, and recording each dated decision in a persistent `docs/project-state.md`
in the user's product repo. It **composes, never restates**: the stage list,
gates, and authority model are cited from `ai-sdlc-operating-model`'s
`references/stage-gate-map.md`, the change-rigor matrix from
`change-classification-gate`, and the human gate from `human-approval-boundary` +
`agent-authorization-matrix` — the anti-duplication condition. Model-invocable (it
must fire on the cold vague prompt), but its output is proposals-and-questions and
every irreversible step routes through the human gate. Ships `evals/evals.json`
**and** `evals/trigger-evals.json`.

| Skill | Build | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `project-orchestrator` | D38 | yes | Beginner-facing front door: runtime stage detection (reads `docs/project-state.md` + inspects the repo) → next-skill routing by name → plain-language business-question translation → dated `docs/project-state.md` decision log; keeps the human as the approval/merge gate on every irreversible step. Composes `ai-sdlc-operating-model`'s stage-gate map (cited, never copied), `change-classification-gate`, `human-approval-boundary`, `agent-authorization-matrix`. Defers elicitation to `requirements-gathering-facilitator` and team-policy authoring to `ai-sdlc-operating-model`. |

Trigger-overlap coverage (`evals/trigger-evals.json`): wins the meta-navigation
framing ("where do I start / what comes next / idea-to-shipped") and discriminates
against `requirements-gathering-facilitator` (the discovery interview it INVOKES
as stage 1), `ai-sdlc-operating-model` (team policy vs one beginner's project),
`product-spec-writer` (spec authoring), and `code-reviewer` (a single-stage
request from a user who already knows the next step).

### Skills (Phase 2 — core architecture & engineering pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the original ten sit in one of three overlap clusters; the five Batch 1 additions are covered below).

| Skill | Source (category doc) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `domain-modeler` | cat 01 #3 (Domain Model Discovery) | yes | Domain model from requirements/code — language, contexts, aggregates + invariants; ends at a hard "do not code yet" gate. |
| `architecture-designer` | cat 01 #42/#55 | yes | Inspects CURRENT architecture first; component/dependency/data-ownership maps, tradeoffs, ADR draft, incremental migration plan. |
| `adr-writer` | cat 01 #1 (ADR Authoring) | yes | ADR with honest alternatives, consequences, operational impact, mandatory rollback/reversal plan + review date. |
| `docs-first-implementer` | cat 08 discipline (ex-`grill-with-docs`) | **no** (manual-only; executes state-changing operations) | Pin the EXACT installed version (lockfile), read matching docs, summarize task syntax, implement, verify; uncertainty declared, never guessed. |
| `tdd-engineer` | cat 06 | **no** (manual-only; executes state-changing operations) | Strict red-green-refactor; confirms each test fails for the INTENDED reason before implementing the minimal change; exact commands reported. |
| `systematic-debugger` | cat 06/08 | **no** (manual-only; executes state-changing operations) | Reproduce → reduce → isolate → fix ONE thing → verify → prevent; prediction-tested hypotheses, no shotgun fixes. |
| `code-reviewer` | cat 08 #277 (AI Code Review Protocol) — merged into code-reviewer (D69, 2026-09-28) | yes | Reviews ACTUAL diffs only; severity-ranked findings with file:line evidence + remediation; tests weakened or skipped to pass, and drift from a recorded architecture decision record (ADR), are MAJOR findings; no diff, no review. |
| `code-simplifier` | cat 01 #11 adjacent | **no** (manual-only; edits working code) | Behavior-preserving simplification, green-before-and-after per move; coverage gate; "not done" list is a deliverable. |
| `principal-code-analyst` | cat 01 | yes | Subsystem strategic read: findings laddered to architecture/security/cost claims; risk register; small-step remediation + validation plan. |
| `full-codebase-auditor` | cat 06/08 #280 | yes | Whole-repo audit, inventory BEFORE findings; results filed as confirmed / likely / hypotheses / missing information; provable coverage. |
| `validation-boundary-designer` | cat 01 **#37/#38** + cat 04 **#141/#157** | yes | Boundary-validation design: where validation lives at each boundary (API, command, form, database, integration), per-boundary schema choices, non-negotiable invariants with named enforcement points, and database constraint backstops. Designs; writes and reviews no code and no diff. |
| `observability-by-design` | cat 01 **#22** | yes | Telemetry-contract design: per-component logs/metrics/traces, correlation-ID scheme, bounded metric sets, and redaction composed by reference to `sensitive-disclosure-guard` — never restated. Designs; instruments nothing. |
| `layered-architecture-enforcer` | cat 01 **#6** (Batch 1) | yes | Enforces an existing layered/hexagonal architecture: real layer map, cross-layer violations, smallest compliant change and verification; read-only. |
| `dependency-direction-guard` | cat 01 **#7** (Batch 1) | yes | Derives the real import graph, finds cycles/inversions/feature coupling/platform leaks, states allowed direction, ranks minimal fixes and records exceptions; read-only. |
| `interface-first-designer` | cat 01 **#8** (Batch 1) | yes | Designs contracts before internals: callers/constraints, interfaces/adapters, compatibility/versioning, test doubles and ordered migration; stops before implementation. |
| `data-flow-diagrammer` | cat 01 **#49** (Batch 1) | yes | Produces a trustworthy data-flow diagram: sources/sinks/stores/transforms/side effects, trust boundaries, assumptions and unverified elements labeled; documentation-only. |
| `concurrency-race-reviewer` | cat 04 **#155** (Batch 1) | yes | Reviews interleaving operations for lost updates, double-create, check-then-act and retry duplicates; proposes serialization/idempotency/locking fixes with tests; review-only. |
| `state-machine-modeler` | cat 01 #14 (Batch 4, D112) | yes | Model state machines: states, events, guards, side effects, terminal states, retry/compensation edges and invalid-transition handling before code hardens the wrong lifecycle. |
| `transaction-scope-designer` | cat 01, 04 #19, #156 (Batch 4, D112) | yes | Design transaction scope across tables and services: atomic vs staged writes, isolation, lock order, retries, idempotency and compensation. |
| `cqrs-read-model-designer` | cat 01 #20 (Batch 4, D112) | yes | Design CQRS read models: split decision, projections, rebuild/backfill and the consistency contract between writes and reads. |
| `configuration-architect` | cat 01, 02 #28, #66 (Batch 4, D112) | yes | Design config layers: build/runtime/tenant/user precedence, validation, ownership, secret references, drift detection and migration. |
| `extensibility-boundary-designer` | cat 01 #29, #30 (Batch 4, D112) | yes | Design extensibility boundaries: extension points, plugin contracts, capability limits, versioning, isolation and failure containment. |
| `application-layer-pattern-advisor` | cat 01 #31, #32, #33, #34, #35 (Batch 4, D112) | yes | Decide application-layer patterns: when adapters, facades, repositories, service objects or use-case layers earn their cost, and where they belong. |
| `technical-debt-classifier` | cat 01 #43 (Batch 4, D112) | yes | Classify technical debt with a ledger: type, evidence, interest, principal, owner, priority and reversal cost, ranked for decisions. |
| `modernization-cutover-planner` | cat 01 #45, #46, #47 (Batch 4, D112) | yes | Plan incremental modernization cutover: migration sequence, dual writes/backfill, cutover gates, rollback points and decommission. |
| `architecture-fitness-function-designer` | cat 01 #50 (Batch 4, D112) | yes | Design architecture fitness functions: measurable rules for dependency direction, coupling, layering and latency with budgets and owners. |
| `architecture-spike-planner` | cat 01 #54 (Batch 4, D112) | yes | Plan timeboxed architecture spikes: question, hypotheses, timebox, evidence, exit criteria and the resulting decision. |
| `graphql-boundary-reviewer` | cat 04 #135 (Batch 4, D112) | yes | Review GraphQL boundaries: schema ownership, resolvers, authorization, pagination/depth limits, batching, caching and tenant scoping. |
| `outbound-integration-adapter-designer` | cat 04 #146 (Batch 4, D112) | yes | Design outbound integration adapters: provider contract, mapping, timeouts/retries, idempotency, circuit breakers, signing and pinning. |
| `edge-function-designer` | cat 04 #158 (Batch 4, D112) | yes | Design edge functions: boundary auth, environment validation, timeouts, cold-start/concurrency, retry/idempotency, logging and platform limits. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the three original Phase 2 clusters:
design (`domain-modeler`, `architecture-designer`, `adr-writer`), implementation
(`docs-first-implementer`, `tdd-engineer`, `systematic-debugger`), and review/audit
(`code-reviewer`, `code-simplifier`, `principal-code-analyst`, `full-codebase-auditor`).

The Batch 4 additions (D112, 2026-10-21) extend this pack to 30 skills: `state-machine-modeler`, `transaction-scope-designer`, `cqrs-read-model-designer`, `configuration-architect`, `extensibility-boundary-designer`, `application-layer-pattern-advisor`, `technical-debt-classifier`, `modernization-cutover-planner`, `architecture-fitness-function-designer`, `architecture-spike-planner`, `graphql-boundary-reviewer`, `outbound-integration-adapter-designer`, `edge-function-designer`.
Most ship the standard 22-case trigger-eval file (8 positive / 14 negative) against real manifest owners; four skills include extra reciprocal/seam-handoff cases (23-25 cases, 8 positive and 15/16/17 negative; each SKILL records its own count).
The Batch 1 Phase 2 additions (`layered-architecture-enforcer`,
`dependency-direction-guard`, `interface-first-designer`, `data-flow-diagrammer`,
`concurrency-race-reviewer`) also ship standalone 22-case trigger-eval files (data-flow-diagrammer is now 23 after its added PII-lifecycle negative case; interface-first-designer also has 23, 8 positive and 15 negative): `layered-architecture-enforcer` and `dependency-direction-guard` discriminate each other (layer-specific rules vs package/feature direction policy) and both against `architecture-designer`; `interface-first-designer` discriminates `api-event-architect`, `tdd-engineer` and `docs-first-implementer`; `data-flow-diagrammer` discriminates `architecture-designer`, `observability-by-design` and `threat-modeler`, and lists the PII lifecycle owner `pii-lifecycle-designer` as a near-miss owner; `concurrency-race-reviewer` discriminates `flaky-test-detective`, `systematic-debugger`, `background-job-orchestration-architect` and `test-plan-designer`.

A fourth cluster was added by D77 (2026-10-10): **boundary & telemetry design**
(`validation-boundary-designer`, `observability-by-design`) — with cross-phase
discrimination against `security-pr-reviewer`, `multi-tenant-security-tester`,
`api-event-architect`, `command-gateway-architect`, `schema-evolution-planner`,
`observability-operator`, `slo-reliability-architect`,
`sensitive-disclosure-guard`, `synthetic-monitoring-architect`, and
`cloud-architecture-decider`.

> Namespace note (intended, see Phase 6 note below): `full-codebase-auditor` exists as
> both a **subagent** (`.claude/agents/`, the review lens) and this **skill**
> (`.claude/skills/`, the procedure). The agent composes the skill.

### Skills (Phase 3 — SaaS & tenant isolation pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the original nine sit in one of three overlap clusters;
`feature-flag-architect`, added by D64, carries its own seams; the seven Batch 2 additions ship their own trigger-eval files: 22 cases each, except `saas-offboarding-architect` with 23). None has
side effects, so all are model-invocable. Per [historical master prompt, section 5](prompts/claude-skills-master-generation-prompts-v4.md): tenant isolation is
treated as cross-cutting (identity, data, API, storage, logs, analytics, support,
exports, imports, jobs, search, AI retrieval, billing, flags, audit), every skill
carries migration + rollback considerations, and the security-related skills require
negative tests.

| Skill | Source (category doc) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `saas-platform-architect` | cat 02 (platform; #79/#84) | yes | Per-component pooled/siloed/bridge decisions with named isolation mechanisms; control-plane/data-plane split; capability inventory; rollout with per-step rollback. |
| `tenant-modeler` | cat 02 #56 | yes | Tenant semantics: definition + hierarchy, membership-as-entity (roles on membership), invitations, ownership, lifecycle state machine with per-state access/data/billing/jobs posture. |
| `tenant-isolation-reviewer` | cat 03 (isolation review) | yes | Reviews REAL systems for cross-tenant leakage across all 15 surfaces; evidence-cited findings, isolation test matrix, negative tests, honest not-inspected list. |
| `multi-tenant-data-architect` | cat 02 #74/#77/#78 + cat 04 | yes | Per-store scoping decisions (incl. caches/search/vector stores), server-derived tenant-context propagation contract, ownership map, expand→contract migration with verification + rollback. |
| `authorization-matrix-designer` | cat 02 **#59 (D78 extension: role-assignment rules, custom roles)** | yes | Deny-by-default roles × permissions × resources matrix, object-level rules (anti-IDOR), enforcement-point map, brokered support access, grant ceilings, role/resource inheritance, tenant-defined custom roles, negative-test plan, additive role migration. |
| `plan-entitlement-architect` | cat 02 #60/#64 | yes | Plan × entitlement matrix with one resolution point, uniform enforcement everywhere, metering hooks, plan-transition table (no silent data loss on downgrade), grandfathering + rollback. |
| `feature-flag-architect` | cat 01 #27 + cat 02 #65 (the system half) | yes | The flag SYSTEM, designed once per product: flag store build-vs-buy taught as an owner choice (terms, costs, one question; the answer authorizes nothing), one internal flag interface, evaluation placement per flag class, targeting context with server-side sources of truth and tenant-qualified caching, the fail-safe MECHANISM (code defaults, last-known-good cache, non-blocking timeout, cold start), kill-switch propagation bound and flip authority, the flag-change audit event, flag-debt hooks. Designs; writes nothing. Pinned ≠ `feature-flag-rollout-strategist` (one change's rollout and each flag's safe VALUE), ≠ `plan-entitlement-architect`, `authorization-matrix-designer`, `ab-test-designer`, `ci-pipeline-architect`, `saas-platform-architect`, `tenant-isolation-reviewer`, `caching-strategy-designer`, `authority-invalidation-architect`, `frontend-perf-engineer`. |
| `audit-log-architect` | cat 02 #70 | yes | Audit event taxonomy + versioned record schema, append-only integrity, explicit write-failure policy per category, retention/redaction, tenant-scoped access, negative tests. |
| `saas-cost-architect` | cat 02 #89 | yes | Bill-grounded cost drivers, attribution-or-admission per driver, distribution-based unit economics vs revenue, exposure math, guardrails with observe-first rollout + rollback. |
| `api-event-architect` | cat 04 (API/event contracts) + **#9 (D79)** | yes | Credential-derived tenant context, idempotency, per-operation request/response schemas, per-tenant/plan rate limits, versioning + deprecation with dual-run, tenant-scoped signed webhooks, contract migration + rollback. |
| `tenant-provisioning-designer` | cat 02 **#57** (D81; tenant-lifecycle batch) | yes | Tenant-creation workflow design: entry paths (signup/sales-led/import), idempotent creation, first-owner assignment, seed data, failure rollback, lifecycle handoff. Composes the gateway's idempotency contract and the matrix's grant rules. Designs; creates nothing. |
| `membership-invitation-designer` | cat 02 **#58** (D81; built after #59) | yes | Membership-invitation workflow design: single-use token semantics, identity binding, seat checks, invite-spam limits, re-invite/bulk paths, audit hooks. Composes the tenant-modeler state machine, the #59 grant ceiling, the plan seat pool and the rate-limit contract. Designs; sends nothing. |
| `subscription-lifecycle-designer` | cat 02 **#61** (Batch 2) | yes | Designs the subscription lifecycle as an explicit state machine: states/transitions, entitlement per state, proration, dunning and grace, cancellation timing, reactivation, grandfathering and idempotent transitions with rollback; design-only. |
| `user-preference-architect` | cat 02 **#67** (Batch 2) | yes | Designs per-user preferences with precedence: preference taxonomy and defaults, single user -> tenant -> global resolution, tenant-policy ceilings and non-overridable controls, typed storage, migration and rollback; never entitlements. |
| `export-pipeline-architect` | cat 02 **#76** (Batch 2) | yes | Designs the tenant-data export pipeline: requester authority and tenant scope, async job/status model, field-level redaction, expiry and secure delivery, audit evidence and partial/failed export handling; designs, does not implement. |
| `demo-tenant-safety-designer` | cat 02 **#80** (Batch 2) | yes | Designs demo-tenant safety: demo-vs-production separation of identity/data/secrets/infrastructure, synthetic seed policy, mutation guardrails, access limits, reset and expiry, misuse monitoring and conversion-to-real rules; designs only. |
| `saas-offboarding-architect` | cat 02 **#83** (Batch 2) | yes | Designs ordered user/tenant offboarding: trigger/actor matrix, revoke non-owner access first (the last owner's authority only after a verified successor/executor), then export/retention/deletion, billing close and ownership transfer, with legal-hold exceptions, reversible vs irreversible steps and per-step audit evidence; designs only. |
| `saas-localization-architect` | cat 02 **#86** (Batch 2) | yes | Defines localization system boundaries: localizable dimensions and their owners, locale negotiation and fallback precedence, translated content vs runtime formatting, currency/date/number rules, tenant- and locale-safe cache keys and a test matrix; no UI implementation. |
| `saas-timezone-architect` | cat 02 **#87** (Batch 2) | yes | Defines the timezone contract: time-bearing data/job inventory, UTC instant vs local-intent storage, tenant/user zone precedence, DST and ambiguous-time handling, reminder uniqueness, reporting cutoffs, migration and audit trail; design-only. |
| `import-pipeline-architect` | cat 02/04 #75, #150 (Batch 5, D113) | yes | Design the tenant-data import pipeline as staged contracts: inspect source and target, map columns with validation, define preview/review/confirm semantics and authorization, handle partial failure with per-row recovery and reversal, dedupe/idempotency, status tracking and audit evidence, tenant isolation of imported rows, and a test plan mirroring the export pipeline. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the three Phase 3 clusters:
tenant (`tenant-modeler`, `tenant-isolation-reviewer`, `multi-tenant-data-architect`),
platform/commercial (`saas-platform-architect`, `plan-entitlement-architect`,
`saas-cost-architect`), and access & events (`authorization-matrix-designer`,
`audit-log-architect`, `api-event-architect`) — plus cross-cluster discrimination for
the authorization-vs-entitlement axis ("can this ROLE do X" vs "does this PLAN include X").

A fourth cluster was added by D81 (2026-10-10): **tenant lifecycle**
(`tenant-provisioning-designer`, `membership-invitation-designer`) — with
cross-phase discrimination against `tenant-modeler`, `saas-platform-architect`,
`authorization-matrix-designer`, `plan-entitlement-architect`,
`command-gateway-architect`, `admin-console-architect`, `audit-log-architect`,
`api-event-architect`, `notification-webhook-ux-designer`,
`secrets-identity-hardener`, `multi-tenant-security-tester`, and
`test-tenant-provisioner`.

A fifth cluster was added by D109 (2026-10-21): **SaaS lifecycle**
(`subscription-lifecycle-designer`, `user-preference-architect`, `export-pipeline-architect`,
`demo-tenant-safety-designer`, `saas-offboarding-architect`, `saas-localization-architect`,
`saas-timezone-architect`) - with representative cross-phase discrimination including
`plan-entitlement-architect`, `tenant-modeler`, `saas-cost-architect`,
`tenant-provisioning-designer`, `membership-invitation-designer`,
`tenant-isolation-reviewer`, `multi-tenant-data-architect`, `audit-log-architect`,
`api-event-architect`, `mobile-viewport-craft`, `accessibility-test-harness` and
`notification-webhook-ux-designer`.

### Skills (Phase 4 — security, RLS & supply-chain pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the original nine sit in one of two overlap clusters; the two Batch 1 additions ship standalone trigger-eval files: 23 cases for `security-regression-harness-designer` and 22 for `security-impact-note-author`). Per
[historical master prompt, section 6](prompts/claude-skills-master-generation-prompts-v4.md): OWASP Application Security Verification Standard (ASVS)-style verification, NIST Secure Software Development Framework (SSDF)-style secure-SDLC, and Supply-chain Levels for Software Artifacts (SLSA)-style
supply-chain thinking; scanner output is treated as input, not truth; high-severity
claims require an exploit path or abuse scenario; tenant isolation and object-level
authorization are mandatory on SaaS paths; every skill produces concrete artifacts and
negative tests; no finding is suppressed without written rationale. Three skills have
side effects and are **manual-only** (`disable-model-invocation: true`):
`appsec-implementer` and `secrets-identity-hardener` edit code/config;
`multi-tenant-security-tester` seeds data and implements/runs isolation suites.

Per reconciliation §3, the execution-plan `rls-policy-author` and
`rls-negative-test-designer` are **merged into `rls-policy-auditor`** (no separate
skills): it audits SELECT/INSERT/UPDATE/DELETE policies, hunts recursion / unsafe
SECURITY DEFINER / broad grants / missing tenant scope / service-role leakage /
frontend-derived scope, authors corrected policies on request, and always ships a
per-command negative-test plan.

| Skill | Source (category doc) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `threat-modeler` | cat 03 #91/#92 | yes | Design-time threat model: assets/actors/trust-boundaries, STRIDE per boundary, abuse cases, severity from potential consequence with exploit-path confidence reported separately (missing path evidence lowers confidence, not automatically consequence), mitigations mapped to negative tests; consumes tenant/authz outputs; AI threats route to ai-threat-modeler. |
| `appsec-implementer` | cat 03 (control implementation) | **no** (manual-only; edits code/config) | Builds one NAMED control test-first — negative test red→green, minimal server-side control, scoped diff, residual risk stated. |
| `multi-tenant-security-tester` | cat 03 #93/#95 + cat 06 | **no** (manual-only; executes state-changing operations) | Executable cross-tenant/authorization negative suite: two-tenant fixtures, forbidden-action-denied assertions, positive controls, IDOR/list/mass-assignment/exports/jobs, honest coverage. |
| `rls-policy-auditor` | cat 03 #94/#95/#96/#97/#98/#99/#100/#102 (merged author + negative-test designer) | yes | Per-command RLS audit/authoring: recursion, unsafe SECURITY DEFINER, broad grants, missing tenant scope, service-role leakage, frontend-derived scope; mandatory negative-test plan; delivers policies as a migration, never runs live DDL. |
| `secrets-identity-hardener` | cat 03 #103/#104/#123/#109 | **no** (manual-only; edits code/config) | Env classification (catches VITE_/NEXT_PUBLIC_ leaks), moves secrets server-side with a client-bundle-absence proof, rotates leaked creds, least-privilege service accounts, session/token flags. |
| `supply-chain-security-reviewer` | cat 03 #121/#122 | yes | SLSA-style: lockfile-based dependency set, reachability triage of scanner output, install/build-script and CI compromise paths, SHA pinning, compromise-path-gated severity; extended to promoted model artifacts (OWASP LLM04:2026): served digest equals approved digest, signature/provenance verified at promotion and load, safe format, adapter-to-base pinning, registry promote access, digest-bound promotion gate, model card/license/AI-BOM (artifact integrity; learned-behavior poisoning stays with `model-poisoning-reviewer`). |
| `security-pr-reviewer` | cat 03 #114/#111/#112/#113 + cat 08 #277 | yes | Security lens on an ACTUAL diff: authz/object-level/tenant-scope, injection, secrets, SSRF, control-weakening detection; exploit-path-gated findings; no diff, no review. |
| `secure-migration-reviewer` | cat 03 #126 | yes | Whole-migration deploy safety: RLS/policy gaps, GRANT widening, unsafe defaults, destructive/irreversible ops, tenant-scoped backfills, lock risk, expand→contract deploy order, rollback; delegates policy text to `rls-policy-auditor`. |
| `static-analysis-reviewer` | cat 03 #121 adjacent + cat 06/08 | yes | Triages SAST/CodeQL/SARIF on first-party code: dedup, confirm-against-code disposition (TP/FP/dup/accepted), five-axis ranking (reachability/exploitability/asset/tenant/business), written suppression policy. |
| `security-regression-harness-designer` | cat 03 **#125** (Batch 1) | yes | Turns a fixed security/access-control bug into a permanent regression harness: safe fixtures, expected-denial cases, CI placement and retest evidence; design-only. |
| `security-impact-note-author` | cat 03 **#127** (Batch 1) | yes | Authors a reviewable security impact note: assets/impact, threats, mitigations, tests, rollback, approvals and residual risk, separating verified from assumed; authoring-only. |
| `browser-boundary-reviewer` | cat 03 #110, #120 (Batch 5, D113) | yes | Review a web application browser/origin boundary and security-header policy as one review: inventory every mutating endpoint, form and auth callback; assess cookie attributes and SameSite posture; build the CSRF defense matrix (token, origin check, custom header, SameSite) with bypass paths; produce a header policy table with enforcement point (application vs CDN/proxy) and required values; rank findings with evidence and list what could not be verified. |
| `authentication-flow-reviewer` | cat 03 #108 (Batch 5, D113) | yes | Review authentication as one flow set rather than isolated endpoints: inventory flows and state map, token/session lifecycle and refresh semantics, logout/revocation and re-authentication paths, MFA enrollment/recovery edge cases, SSO/federation and account-linking boundaries, denial/error/audit expectations, and review-only findings with recovery/failure test plan. |
| `security-drift-detector` | cat 03 #130 (Batch 5, D113) | yes | Detect security drift against a recorded baseline: select and record the baseline, compare control by control, classify weakening (removed, narrowed, default-changed), flag ownership findings (unowned), detect undocumented changes and expiry/staleness, attach evidence and an owner/action per finding, and recommend re-baselining; read-only, no live probing. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the two original Phase 4 clusters:
the **threat & hardening** cluster (`threat-modeler`, `appsec-implementer`,
`secrets-identity-hardener`) and the **security-review** cluster
(`supply-chain-security-reviewer`, `security-pr-reviewer`, `secure-migration-reviewer`,
`static-analysis-reviewer`) — the latter with explicit discrimination against the
shipped `code-reviewer` (general review vs security-specialized); the Batch 1 Phase 4 additions
(`security-regression-harness-designer`, `security-impact-note-author`) also ship
standalone trigger-eval files (23 and 22 cases): `security-regression-harness-designer` discriminates
`security-pr-reviewer`, `multi-tenant-security-tester`, `tdd-engineer` and
`playwright-e2e-engineer`; `security-impact-note-author` discriminates `security-pr-reviewer`,
`threat-modeler`, `human-approval-boundary` and `change-classification-gate`. The **tenant-security**
cluster (`multi-tenant-security-tester`, `rls-policy-auditor`) additionally discriminates
against the shipped `tenant-isolation-reviewer` (inspection-based review vs executable
tests vs database-policy audit).

### Skills (Phase 5 — QA, E2E, manual QA & evidence pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the sixteen pre-D68 skills sit in one of four overlap clusters;
each D68 addition names its own pinned neighbours below). Per
[historical master prompt, section 7](prompts/claude-skills-master-generation-prompts-v4.md): QA starts from risk; every layer choice picks the cheapest reliable
layer; E2E is reserved for critical journeys; manual cases are executable by another
tester; screenshot evidence carries naming/masking/metadata/storage rules; Playwright
uses resilient locators and web-first assertions with no arbitrary sleeps; Vite skills
prove `VITE_` secret non-exposure at the `dist/` level; Vitest skills choose the
environment intentionally; flake work classifies, reproduces, fixes one cause, and
proves stability. Five skills have side effects and are **manual-only**
(`disable-model-invocation: true`): `playwright-e2e-engineer` (writes specs, drives a
browser), `clickthrough-test-engineer` (drives a live app), `vitest-unit-component-engineer`
(writes test files, runs suites), `vite-build-qa-engineer` (runs builds/preview),
and `flaky-test-detective` (applies a test-layer fix and verifies stability).
D68 added a sixth manual-only skill, `test-tenant-provisioner` (writes marked
test accounts to a named non-production environment).

**Pulled forward from the QA backlog** (in addition to the 13 canonical Phase 5 skills):
`integration-test-designer` (roadmap #184), `api-contract-test-designer` (roadmap #185),
and `accessibility-test-harness` (roadmap #204) — each with mandatory trigger-eval
discrimination against its nearest neighbors. Per reconciliation §3,
`e2e-test-architect` — **dropped (D80, 2026-10-10)**: covered by the
`qa-strategy-architect` + `test-plan-designer` + `qa-automation-architect` +
`regression-suite-curator` + `test-data-architect` + `playwright-e2e-engineer`
composition; and `qa-closeout-reporter` — **dropped (D80, 2026-10-10)**:
covered by `ai-closeout-reporter` + `release-readiness-reviewer` (its
evidence bundle consumes `screenshot-evidence-planner`'s conventions).
The backlog's `acceptance-criteria-tester` (#226 + #227) was built by owner decision
D68 (2026-09-28) narrowed to #226 and renamed `acceptance-criteria-reviewer`, because it
reviews criteria and runs no tests; the #227 definition-of-done check stays covered by
`release-readiness-reviewer`, with `ai-closeout-reporter` and `agent-governance-audit`.

**Added by D68** (QA Tier 1 batch, 2026-09-28): `ci-failure-classifier` (roadmap #214 +
#215), auto-invocable because it only reads logs it is given. It ships both eval files and
is pinned against `flaky-test-detective`, `systematic-debugger`,
`local-ci-mirror-preflight`, `sharded-validation-with-resume` and `ci-pipeline-architect`.

**Added by D75** (QA Tier 2 batch, 2026-10-09): `visual-regression-test-designer`
(roadmap #203), `exploratory-charter-designer` (roadmap #228, banked as
`exploratory-testing-charter`), and `mobile-journey-test-designer` (roadmap #230,
banked as `mobile-viewport-qa`). All three are read-only design skills —
auto-invocable, no `disable-model-invocation` — and each ships both eval files.

| Skill | Source (category doc) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `export-qa-strategy-designer` | cat 06 #234 | yes | Export QA strategy: staged contracts, dataset/edge coverage, partial-failure recovery, idempotency, tenant isolation, expected-result evidence; design-only, hands implementation to export-pipeline-architect. |
| `import-qa-strategy-designer` | cat 06 #233 | yes | Import QA strategy: staged contracts, dataset/edge coverage, partial-failure recovery, idempotency, tenant isolation, expected-result evidence; design-only, hands implementation to import-pipeline-architect. |
| `qa-strategy-architect` | cat 06 #181/#182 | yes | Product-level QA strategy: ranked risk inventory → cheapest-reliable-layer decisions, explicit automation/manual split, evidence per change class, CI gates, ownership; delegates security negatives. |
| `test-plan-designer` | cat 06 #181/#192 | yes | Per-change test plan: risk-traced items with layer/data/environment, objective entry/exit criteria, named artifacts + CI placement, engineer-skill handoffs, explicit out-of-scope list. |
| `test-coverage-mapper` | cat 06 #191/#192 + **#195 (D78)** | yes | Surface-inventory-first coverage audit; maps by reading assertions (theater ≠ coverage); risk-ranked gap list with cheapest fill layer; honest covered/theater/uncovered/not-inspected statement; reads mutation reports (survived/killed/equivalent) as gap evidence. |
| `qa-automation-architect` | cat 06 #200/#211/#212 + **#213 (D78)** | yes | Automation blueprint: tools per layer with rationale, structure/fixtures/auth-state, parallel-safe isolation, artifacts, CI tiers with bounded logged retries, per-layer timeout policy, flake policy, small-step migration. |
| `playwright-e2e-engineer` | cat 06 #187/#189 | **no** (manual-only; writes specs, drives browser) | Critical-journey Playwright specs: role/label locators (testid = flagged semantics gap), web-first assertions, zero sleeps/networkidle, storageState per persona, failure traces, honest run reports incl. pass-on-retry. |
| `clickthrough-test-engineer` | cat 06 #222 | **no** (manual-only; drives a live app) | Pre-planned route-by-route interactive walkthrough (forms w/ invalid input, dialogs, permissions, states, console), severity-rated defects with masked evidence, honest executed/skipped coverage. |
| `manual-test-case-creator` | cat 06 #221 | yes | Stranger-executable manual cases: exact data/roles/environment, one observable expected result per step, screenshot checkpoints, pass/fail/blocked verdict rules, cleanup, requirement traces. |
| `screenshot-evidence-planner` | cat 06 #223 | yes | Evidence policy: risk-justified checkpoints, deterministic naming, mandatory pre-storage block-out masking, metadata (build/env/persona/viewport), storage/retention classes, case/PR/closeout linkage. |
| `vitest-unit-component-engineer` | cat 06 #183 + cat 05 #180 | **no** (manual-only; writes test files, runs suites) | Vitest unit/component tests: intentional node-vs-DOM environment per file, owned-seam mocks only, Testing Library user-facing queries, determinism, real run output, regression spot-check. |
| `vite-build-qa-engineer` | cat 05 #178 + cat 06 #217 | **no** (manual-only; runs builds/preview) | Build-artifact QA: `VITE_` env classification, dist-level secret value+pattern proof, build/preview parity (base, deep links, modes), bundle budgets + sourcemap policy; exposures → `secrets-identity-hardener`. |
| `flaky-test-detective` | cat 06 #209/#210 | **no** (manual-only; executes state-changing operations) | Classify → reproduce with counts → fix ONE cause → prove stability with repeated runs; no retries/sleeps/weakened assertions; product races routed as product bugs; quarantine with owner/ticket/expiry. |
| `test-data-architect` | cat 06 #196–#199 | yes | Persona/baseline catalog (read-only), per-layer data sources, determinism, worker-scoped parallel isolation, synthetic-only PII posture, structural cleanup + traceability, schema-coupled seed evolution. |
| `regression-suite-curator` | cat 06 #190/#210 | yes | Evidence-based promote/retain/demote/retire with written rationale (never silent deletion), protected security regressions (human-approval to retire), enforced quarantine registry, tier-budget fit. |
| `integration-test-designer` | cat 06 **#184 (pulled forward)** | yes | The layer BETWEEN unit and E2E: real service/command/DB/auth/permission boundaries, named faked seams with rationale, real-path auth minting, persisted-state assertions, no browser; security matrices deferred to `multi-tenant-security-tester`. |
| `api-contract-test-designer` | cat 06 **#185 (pulled forward)** | yes | Contract VERIFICATION (not design): provider/consumer roles, request/response schema + error-envelope validation, additive-vs-breaking CI gate, version coverage, fake-fidelity re-validation; contract design stays with `api-event-architect`. |
| `accessibility-test-harness` | cat 06 **#204 (pulled forward)** + cat 05 #173 | yes | WCAG-pinned a11y harness: automated scans (component/E2E/CI, baseline+ratchet) AND manual keyboard/focus/contrast/screen-reader checklists; explicit about what automation cannot judge. |
| `acceptance-criteria-reviewer` | cat 06 #226 (D68; #227 stays with `release-readiness-reviewer`) | yes | Reviews EXISTING acceptance criteria in a spec, ticket or story: per-criterion TESTABLE / NEEDS-REWRITE / UNTESTABLE verdict (observable outcome, pass/fail threshold, evidence), vague words flagged with suggested rewrites for the author to accept, missing negative/boundary/permission cases listed as gaps (never invented as requirements), one owner question per unclear or contradictory item. Edits nothing; hands checked criteria to `test-plan-designer`. |
| `test-tenant-provisioner` | cat 06 #198 (D10 Tier 1, built by D68) | **no** (manual-only; writes test accounts to an environment) | Makes the persona catalog's test tenants, users, roles and memberships exist in a named NON-PRODUCTION environment: validate-only drift report by default (missing/drifted/orphaned/blocked), apply creates or repairs only marked rows after plan approval, never touches unmarked rows, credentials by environment-variable name only, backup-gated capability grants with inline rollback, static production-reach lint. Pinned ≠ `test-data-architect` (designs the catalog), `multi-tenant-security-tester`, `tenant-modeler`, `playwright-e2e-engineer`, `secrets-identity-hardener`. |
| `ci-failure-classifier` | cat 06 **#214 + #215 (D68)** | yes (read-only) | Classifies a finished CI run from logs supplied or on disk: exactly one cause class per failed or suspicious job with quoted lines and durations, timeouts never conflated with regressions, green runs scanned for hidden markers; fetches, reruns and edits nothing; refuses to raise timeouts or add retries to mask failures. |
| `visual-regression-test-designer` | cat 06 **#203** | yes | Visual/pixel-regression coverage design: stable-state capture, baseline/diff mechanics, positive snapshot-selection with explicit update review, deterministic state rendering. Designs; captures nothing. |
| `exploratory-charter-designer` | cat 06 **#228** | yes | Timeboxed exploratory-testing charter: mission, ranked risks, personas, data, entry paths, note/evidence conventions. Designs; executes nothing. |
| `mobile-journey-test-designer` | cat 06 **#230** | yes | Critical-journey mobile QA design: breakpoints, touch, dialogs, navigation, orientation, keyboard, safe area, device+data matrix, evidence composition. Layout stays with `mobile-viewport-craft`. |
| `role-coverage-test-designer` | cat 06 **#229** (D10 Tier 2, built by D76) | yes | Role-coverage QA design over the shipped authorization matrix: role × surface allowed-path matrix, interface-consistency deltas across roles, layer-mapped coverage with persona data and execution handoffs. Denials stay with `authorization-matrix-designer` step 7 / `multi-tenant-security-tester`; custom-role coverage composed from the #59 extension (built by D78). |
| `property-based-test-designer` | cat 06 **#194** (D10 Tier 3, built by D77) | yes | Property-based test design: domain invariants per target, bounded generator domains with shrinking, counterexample triage, runner handoff. On-demand, specialized coverage. Designs; writes and runs no tests. |
| `production-safe-smoke-tester` | cat 06 **#188** (Batch 1) | yes | Designs production-safe smoke checks: read-only probes only, pre-seeded isolated/disposable-tenant fixtures only (no real customer data), forbidden operations, stop/escalation and explicitly unexercised areas; execution delegated, and any write is not a smoke check (separate explicit authorization required). |
| `defect-triage-facilitator` | cat 06 #224, #225 (Batch 5, D113) | yes | Facilitate consistent defect reporting and triage: complete the bug report (repro steps, expected vs actual, environment, evidence, suspected area), rank defects by severity, frequency, customer impact, security and release risk with explicit rationale, assign one owner and next action per decision, and route security/release-risk findings; refuses invented facts and fixes. |
| `qa-orchestrator` | cat 06 (new; QA conductor, owner decision 2026-11-16) | yes (writes one report and, when docs/project-state.md exists, one STATE SNAPSHOT row, under Exception 1) | The QA conductor: one plain entry, at most four intake questions, four fixed plays (find bugs now; plan tests; pre-release check; set up automated tests), installed-skill/absent-skill check, manual-only handling through the consumer override policy, one bounded fix round, ONE plain-language report and one `docs/project-state.md` STATE SNAPSHOT entry. Orchestrates QA; runs no app, writes no tests, fixes nothing. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the four Phase 5 clusters:
**strategy/plan/coverage** (`qa-strategy-architect`, `test-plan-designer`,
`test-coverage-mapper`, `qa-automation-architect`), **test-level**
(`vitest-unit-component-engineer`, `integration-test-designer`, `playwright-e2e-engineer`,
`api-contract-test-designer`), **UI/manual** (`clickthrough-test-engineer`,
`manual-test-case-creator`, `screenshot-evidence-planner`, `accessibility-test-harness`),
and **unit/build/flake/data** (`vite-build-qa-engineer`, `flaky-test-detective`,
`test-data-architect`, `regression-suite-curator`) — with cross-phase discrimination
against the shipped `code-reviewer`, `full-codebase-auditor`, `api-event-architect`,
`multi-tenant-security-tester`, `tdd-engineer`, `systematic-debugger`,
`secrets-identity-hardener`, and `ai-closeout-reporter`. The Batch 1 Phase 5 addition
(`production-safe-smoke-tester`) also ships a standalone 22-case trigger-eval file.

A fifth cluster was added by D75 (2026-10-09): **visual/exploratory/mobile QA
design** (`visual-regression-test-designer`, `exploratory-charter-designer`,
`mobile-journey-test-designer`) — with cross-phase discrimination against
`screenshot-evidence-planner`, `qa-automation-architect`,
`regression-suite-curator`, `manual-test-case-creator`,
`clickthrough-test-engineer`, `qa-strategy-architect`, `mobile-viewport-craft`,
`playwright-e2e-engineer`, and `test-plan-designer`.

A sixth cluster was added by D76 (2026-10-10): **role coverage**
(`role-coverage-test-designer`) — discriminated against
`authorization-matrix-designer`, `multi-tenant-security-tester`,
`qa-strategy-architect`, `test-plan-designer`, `playwright-e2e-engineer`, and
`manual-test-case-creator`.

A seventh cluster was added by D77 (2026-10-10): **property-based design**
(`property-based-test-designer`) — discriminated against `test-plan-designer`,
`test-data-architect`, `vitest-unit-component-engineer`, and
`flaky-test-detective`.

### Skills (Phase 6 — cloud, DevOps, reliability & release pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the original ten sit in one of three overlap clusters;
`database-backup-verifier` and `cloud-security-baseline-reviewer`, added by D71, carry their own seams). Per
[historical master prompt, section 8](prompts/claude-skills-master-generation-prompts-v4.md): cloud work starts cloud-neutral (requirements, constraints,
compliance, latency, regions, availability, cost, operability, risk BEFORE
service mapping). The library adds: provider skills stay provider-idiomatic without inventing
product specifics (SKU/quota/price claims become verification items); release
skills demand evidence (CI checks on the release commit, artifacts, rollback
path), not vibes; runbooks meet the stranger-executability bar
(`manual-test-case-creator` discipline); SLOs derive from user journeys with
error budgets, and paging fires on symptoms, not causes. Two skills have side
effects and are **manual-only** (`disable-model-invocation: true`):
`ci-pipeline-architect` (edits pipeline definitions — behavior-steering,
secret-adjacent files that execute on push) and `observability-operator`
(edits live alert/dashboard config, executes operational queries).
D71 added a third manual-only skill, `database-backup-verifier` (calls provider
interfaces and restores backups into a scratch target).

Per reconciliation §3, the execution-plan `rollback-strategy-designer` is
**merged into `rollback-runbook-author`** (strategy + runbook are one
artifact) and `migration-deployment-runbook` (#254) is **merged into
`data-migration-runbook-author`** as an extension (D71, 2026-09-28; no
separate skill); the Phase 6 expansion backlog (see below) is now fully built by D71:
`database-backup-verifier` (roadmap #253), and `resilience-architecture-reviewer`,
`cloud-security-baseline-reviewer` and `environment-parity-reviewer` (roadmap #244
with #246 folded in).

| Skill | Source (category doc) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `cloud-architecture-decider` | [historical master prompt, section 8](prompts/claude-skills-master-generation-prompts-v4.md) (cloud) | yes | Cloud-neutral decision: nine-axis requirements record (verified/assumed per entry), provider-neutral logical architecture, isolation/compliance hard filters BEFORE scoring, managed platforms (frontend hosts, backend as a service, app platforms) compared side by side with hyperscalers, one recommendation + one owner question (never a silent pick), managed-vs-self-hosted per capability with the operational bill, exit costs + reopen triggers; ADR handoff. |
| `azure-saas-architect` | [historical master prompt, section 8](prompts/claude-skills-master-generation-prompts-v4.md) (cloud) | yes | Decided-Azure mapping: Entra ID + managed identities + OIDC federation, VNets/Private Link, per-store tenant-isolation mechanism (elastic pools, Cosmos partition keys, Blob prefixes), compute by team maturity, Azure Policy + Defender for Cloud/Sentinel/CASB/ID Protection posture, Bicep/Terraform, tag-keyed cost controls; SKU/limit/price claims → verification items. |
| `aws-saas-architect` | [historical master prompt, section 8](prompts/claude-skills-master-generation-prompts-v4.md) (cloud) | yes | Decided-AWS mapping: Organizations/OU + SCPs, IAM roles + OIDC federation, VPC/PrivateLink, per-store tenant-isolation mechanism (Aurora silos, DynamoDB leading keys, S3 prefixes), compute by team maturity, Security Hub (CSPM+threat)/GuardDuty/Inspector/Macie/Detective/Access Analyzer posture, Terraform/CDK, activated cost-allocation tags; quota/type/price claims → verification items. |
| `iac-reviewer` | cat 07 #245 (+#257/#258 adjacent) | yes | Review-only IaC audit, blast radius FIRST (replace/delete of stateful resources), public exposure, IAM width deltas, secrets in code AND state, tenant-isolation impact, drift, pinning, cost flags; apply-safety verdict; never applies, never runs plan against live backends. |
| `ci-pipeline-architect` | cat 07 #238 (+#237/#239/#240) | **no** (manual-only; edits pipeline definitions) | Stage graph with blocking semantics + latency budget, CI secret governance (OIDC over stored keys, fork-PR posture, job→secret map), cache/artifact governance with provenance, environment promotion with named-human gates, branch-protection alignment; composes qa-automation-architect tiers, vite-build-qa-engineer, supply-chain pinning rules. |
| `release-readiness-reviewer` | cat 07 #241 (+#242) | **no** (manual-only; Git-writing procedure) | Evidence-based ship/no-ship gate: every dimension cites a verifiable artifact or is MISSING (CI on the release SHA, artifact provenance, test-signal fit, migration review, rollback path + rehearsal, flags, docs, observability, approvals); unknown = No-Go with the evidence that flips it; the same-named SUBAGENT composes this skill. |
| `rollback-runbook-author` | cat 07 #243 (+#242; absorbs rollback-strategy-designer) | yes | Rollback strategy + stranger-executable runbook in one artifact: roll-back-vs-fix-forward criteria with time-box, per-layer primitives in stated order, previous-good artifact by id, bad-window data repair, freeze step, rehearsal log + staleness triggers; authors only, never executes. |
| `observability-operator` | cat 07 #246/#247/#248/#252 | **no** (manual-only; edits live alert/dashboard config, runs operational queries) | Hands-on instrumentation (structured, correlated, redacted-at-emission), truthful health checks with timeouts, alerts with severity/owner/runbook-link/justified-threshold, query-verified claims, silences only with owner+expiry; implements slo-reliability-architect's design. |
| `slo-reliability-architect` | cat 07 #251 (+#247 design side) | yes | Journey-derived SLOs: symptom-based SLIs with measurement points + blind spots, targets with error budgets in user units, burn-rate paging with cause-alert demotions, failure-mode analysis, budget policy with consequences + decider, per-tenant/noisy-neighbor views. |
| `incident-response-runbook` | cat 07 #249 (+#250) | yes | One-minute severity ladder (ambiguity classifies up), IC/comms/ops roles with small-org collapse rule, triage to decision points, containment by REFERENCE to the rollback artifact, tenant-aware comms with legal gate on exposure, during-incident evidence capture, blameless postmortem where every finding lands (regression-suite-curator, observability-operator, runbook fix, architecture, or owned accepted risk). |
| `database-backup-verifier` | cat 07 #253 (Phase 6 expansion backlog, built by D71) | **no** (manual-only; calls provider interfaces and restores data) | Proves per store that a usable backup exists instead of trusting "backups enabled": read-only evidence mode gives VERIFIED / GAP / UNVERIFIED on seven checks (exists, non-empty, current against the RPO, retained, encrypted, off-account copy, restore-tested), each with its evidence origin; drill mode restores only into a new or empty, proven non-production scratch target after approval of the exact plan with its estimated cost stated, measures restore time against the RTO, checks row-count and checksum parity against the backup's source, and deletes the copy; never restores into production or over an existing database; UNVERIFIED evidence blocks a drill; flags dump files in the repository history by path and commit; credentials by environment-variable name only. Pinned ≠ `data-migration-runbook-author`, `compliance-evidence-collector`, `rollback-runbook-author`, `pii-lifecycle-designer`, `slo-reliability-architect`, `gated-deployment-prompt-template`, `incident-response-runbook` and `resilience-architecture-reviewer`. |
| `resilience-architecture-reviewer` | execution-plan Phase 6 extra + product-agnostic roadmap (D71; D30 pull-forward note) | yes | Reviews how a system survives failure, review only: per dependency (slow, down, errors, wrong data) timeouts, retry budgets with backoff, circuit breakers, bulkheads and graceful degradation; single points of failure and zone/region redundancy; failover called TESTED only with a dated drill record; disaster-recovery (DR) fit of the backup and replication design against the recovery time and recovery point objectives (RTO/RPO), never invented (one owner question when missing); a game-day plan for a person to run. Runs no fault injection; backup existence and restore evidence goes to `database-backup-verifier` *(manual-only)*. |
| `cloud-security-baseline-reviewer` | Execution-plan extra (Phase 6 expansion backlog; D71) | yes | Reviews a CONFIGURED cloud account, subscription or managed platform project (AWS, Azure, Google Cloud, Vercel, Supabase) against a named baseline, control by control: identity and owner access, network exposure, secrets and keys, encryption and public storage, audit logging, guardrail policies, posture services, incident readiness. MET / GAP / UNVERIFIED from cited evidence the user exports (missing evidence is never MET); secrets named by variable only; reads only what it is given, calls no cloud interface and changes nothing. Hands fixes to `iac-reviewer`, `secrets-identity-hardener` *(manual-only)* and the provider architects. |
| `environment-parity-reviewer` | cat 07 #244 (+#246 folded in, D71) | yes | Parity matrix across local, CI, preview, staging and production (runtime and dependency versions, variable NAMES and non-secret values, flag defaults, database version and extensions, sandbox vs live modes, auth callbacks, build mode, region, time zone, data shape); each difference INTENDED only with a cited document, else ACCIDENTAL or UNKNOWN with an owner question; drafts the required-configuration manifest and fail-fast startup validation spec for the implementing engineer (runtime health checks stay with observability-operator); never reads secret values, connects to nothing. |
| `branching-strategy-designer` | cat 07 #236 (Batch 5, D113) | yes | Design and record a repository branching and release flow: choose trunk-based or branch/release branching with alternatives and rejected options, define branch naming/protection/review rules, merge method and queue, release and hotfix flow, migrate from the current model with safe defaults and risks; refuses to change repository settings or invent team constraints. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the three Phase 6
clusters: **cloud-architecture** (`cloud-architecture-decider`,
`azure-saas-architect`, `aws-saas-architect`, `iac-reviewer`), **delivery**
(`ci-pipeline-architect`, `release-readiness-reviewer`, `rollback-runbook-author`),
and **reliability** (`observability-operator`, `slo-reliability-architect`,
`incident-response-runbook`) — with cross-phase discrimination against the shipped
`architecture-designer`, `saas-platform-architect`, `secure-migration-reviewer`,
`supply-chain-security-reviewer`, `security-pr-reviewer`, `qa-automation-architect`,
`vite-build-qa-engineer`, `code-reviewer`, `audit-log-architect`,
`systematic-debugger`, `regression-suite-curator`, `qa-strategy-architect`,
`saas-cost-architect`, and the `release-readiness-reviewer` **subagent**
(delegated review lens vs this skill's procedure — the `full-codebase-auditor`
namespace pattern).

### Skills (Phase 7 — AI security & LLM systems pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the original fourteen sit in one of four overlap clusters;
`ai-human-in-the-loop-designer`, added by D70, carries its own seams).
Anchored to the **OWASP Top 10 for LLM Applications (2026)** — re-anchored on
2026-09-26 (decision D65) from the 2025 edition that reconciliation §3 (D6) cited; all IDs in
this section are 2026 IDs, and `ai-threat-modeler`'s threat catalog carries the
2025→2026 crosswalk. Per D6: v4's 10 skills plus 4 gap additions
(`sensitive-disclosure-guard` LLM02, `model-poisoning-reviewer` LLM05, `hidden-context-exposure-reviewer`
LLM08, `ai-misinformation-guard` LLM07). `hidden-context-exposure-reviewer` was
built as `system-prompt-leakage-reviewer` and renamed on 2026-09-26 when it was
extended from the system-prompt slice to the full LLM08 scope; any copied
reference to the old name should point to the new one. Per [historical master prompt, section 9](prompts/claude-skills-master-generation-prompts-v4.md): user input,
retrieved documents, webpages, tickets, emails, logs, tool outputs, and model
outputs are untrusted unless proven otherwise; untrusted content never modifies
system instructions, tool permissions, identity, access policy, or the
execution plan; RAG authz is enforced at retrieval time; tool access is
least-privilege with side effects approval-gated; AI outputs are
schema-validated before use; red-team/eval cases, telemetry/cost controls,
kill switch/fallback, and incident hooks are present where relevant. These skills
**compose** the shipped tenant/security/cost/governance/reliability packs rather
than re-deriving them. Three skills have side effects and are **manual-only**
(`disable-model-invocation: true`): `prompt-injection-defender` (edits
prompts/guardrail code), `ai-evaluation-harness` (runs evals that spend
tokens/money), and `ai-router-architect` (wires live providers/credentials).
The other eleven — including `structured-output-validator`, a design/spec skill
that produces a contract and hands wiring off — stay model-invocable.
`ai-human-in-the-loop-designer`, built from the expansion backlog by owner
decision D70 (2026-09-28), designs only and is also model-invocable.

Per reconciliation §3, **LLM04 (Supply Chain) is extend-existing**: the shipped
Phase 4 `supply-chain-security-reviewer` was extended (scoped diff) to cover the
AI/ML supply chain — third-party models, datasets, and fine-tuning adapters
(provenance, revision pinning, unsafe pickle/`torch.load` serialization vs
safetensors), with an explicit acquire-vs-ingest boundary handing curated-data
and pipeline integrity to `model-poisoning-reviewer`. Per the owner decision of
2026-09-27 closing the D65 LLM04 gap, it also covers the promoted-artifact
trust the 2026 edition names: registry promotion (staging to production) of
any model artifact, acquired or built in-house, bound to an immutable, signed
digest; whether a pipeline you run taught that artifact malicious behavior
stays with `model-poisoning-reviewer`. **LLM06 (Unbounded
Consumption)** DoS/denial-of-wallet coverage is baked INTO
`ai-cost-guardrail-designer`, not a separate skill. `ai-evaluation-harness`
absorbs the AI security test harness (no separate `ai-security-test-harness`).

| Skill | OWASP LLM Top 10 (2026) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `ai-threat-modeler` | cross-cutting | yes | AI-specific threat model: AI assets + trust boundaries (all untrusted content), per-boundary threats anchored to LLM Top 10, abuse cases, exploit-path-gated severity, each mitigation mapped to an owning skill + red-team case; composes threat-modeler for the classic surface. |
| `prompt-injection-defender` | LLM01 | **no** (manual-only; edits prompts/guardrail code) | Layered injection defense: trust zones, the untrusted-content invariant, content/instruction separation, and — the primary layer — deterministic action authorization OUTSIDE the model; direct, indirect, and multimodal payloads (image, audio, document-layer, video-frame, and metadata text labeled untrusted; no tool authority from media); red-team suite with SAFE-outcome assertions. |
| `rag-security-architect` | LLM09 | yes | RAG/vector-store security: authorization AT RETRIEVAL TIME (never post-filter), per-tenant index scoping, document-ACL propagation, embedding risks (inversion/membership/poisoning/stale-permission); composes tenant-isolation-reviewer + multi-tenant-data-architect. |
| `agent-tool-safety-guard` | LLM03 | yes | Least-privilege tool access: per-tool blast-radius matrix, calling-user authority (no service-account confused deputy), argument validation before execution, approval gates on irreversible actions, tool-chain composition abuse; composes human-approval-boundary + agent-authorization-matrix. |
| `llm-output-safety-reviewer` | LLM10 | yes | Output-handling review: model output as untrusted data to render/execute/URL/tool/store sinks (XSS/RCE/SSRF/injection/second-order), context-correct encoding, generated-code sandboxing, and the AI-generated-code commit path (no auto-run, static checks + human review gate, provenance; dependencies routed to supply-chain-security-reviewer); exploit-flow-gated findings. |
| `ai-evaluation-harness` | cross-cutting | **no** (manual-only; runs evals that spend tokens/money) | Versioned eval dataset (representative + adversarial/red-team + regression), per-dimension graders + thresholds (quality/schema/safety/grounding/injection/latency/cost), CI regression gate; absorbs the AI security test harness; honest real-run reporting (D3). |
| `ai-cost-guardrail-designer` | LLM06 (DoS/denial-of-wallet) | yes | Consumption guardrails: per-request token caps, tenant-scoped budgets/rate limits, agent loop/recursion bounds, fail-safe degraded mode + kill switch, burn-rate alerts before exhaustion; composes saas-cost-architect + observability-operator. |
| `ai-governance-risk-reviewer` | cross-cutting | yes | AI governance/risk posture: impact-based risk tiering, oversight-to-tier matching, accountable ownership, AI disclosure/consent, model/feature card, obligation→control mapping (EU AI Act tiers, NIST AI RMF) without asserting legal conclusions; composes ai-sdlc-operating-model + agent-governance-audit. |
| `ai-router-architect` | cross-cutting | **no** (manual-only; wires live providers/credentials) | Centralized model-routing layer: one interface, server-side-only credentials, task/cost routing, choke-point cost enforcement, per-call telemetry, resilient fallback + circuit breaker + no-deploy kill switch, idempotent retries; composes secrets-identity-hardener + observability-operator. |
| `structured-output-validator` | LLM10 companion | yes | Output-shape contract (extended in D42): schema (fields/types/enums/ranges) encoded in TYPES where possible (non-compliant output unrepresentable), the validate-before-use ladder (parse → strict schema → policy/banned-content scan; failures logged as safety evidence + rejected, never silently repaired), semantic checks beyond shape (tenant-scoped ids), bounded shape-only repair-retry; shape-is-not-safety handoffs to llm-output-safety-reviewer + agent-tool-safety-guard. |
| `sensitive-disclosure-guard` | LLM02 *(NEW)* | yes | Disclosure defense: data-minimization + pre-model redaction of secrets/PII/other-tenant data, output-path echo/bleed checks, log redaction at emission, provider retention/training posture; composes tenant-isolation-reviewer + secrets-identity-hardener. |
| `model-poisoning-reviewer` | LLM05 *(NEW)* | yes | Training/feedback/ingestion integrity: contributor-trust assessment, poisoning paths, feedback-loop Sybil defense, ingestion-as-truth integrity, provenance/holdout controls; acquire-vs-ingest boundary with supply-chain-security-reviewer. |
| `hidden-context-exposure-reviewer` | LLM08 *(NEW; Hidden Context Exposure, full scope)* | yes | Every hidden source — system prompt, developer instructions, retrieved policy text, tool/function schemas, other directives — on two axes: no secrets or attacker-useful logic in hidden context (extract + rotate via secrets-identity-hardener) AND no security dependence on its secrecy — **hidden context is NOT a security control**; enforcement is deterministic and lives OUTSIDE the LLM; LLM08 severity scale; disclosure-is-harmless framing. |
| `ai-misinformation-guard` | LLM07 *(NEW)* | yes | Anti-misinformation: grounding in retrieved sources (not memory), citation-to-claim verification, calibrated uncertainty/refusal, fact validation before action, package/API hallucination (slopsquatting) checks, overreliance-aware UX; composes rag-security-architect + ai-governance-risk-reviewer. |
| `ai-human-in-the-loop-designer` | cross-cutting (D70; cat 09 #285 + #286, with #287 folded in) | yes | How an AI feature's output becomes product state: each AI-originated write or action sorted AUTONOMOUS / CONFIRM / FORBIDDEN by risk tier, advisory-only by default (AI proposes, a person commits); for CONFIRM, a pending proposal that is not yet state, a reviewer queue showing the exact change and its sources, approve/edit/reject/expiry with stale-proposal checks, who may review (no self-approval), commit through the normal write path re-authorized as the reviewer, an audit record per decision, consent-fatigue budgets and human-on-the-loop controls for AUTONOMOUS actions. Designs only; tier from ai-governance-risk-reviewer, tool scope from agent-tool-safety-guard, attack review by human-agent-trust-reviewer. |
| `retrieval-engineering-designer` | cat 09 GOV-02 seam (Batch 5, D113) | yes | Design semantic/hybrid retrieval quality: characterize corpus and query intents, choose a chunking and embedding plan, design dense/lexical fusion and reranking, build the relevance evaluation plan (golden sets, recall/precision, regression gate), analyze failure modes (staleness, ambiguity, poisoning surface) and hand authorization/leakage to the security owner; refuses live tuning or eval execution. |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`. Anchored to the [OWASP Top 10 for LLM Applications 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) (v1.0, 2026-08-03), re-anchored from the 2025 edition by owner decision 2026-09-26.

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for the four Phase 7
clusters: **threat & injection** (`ai-threat-modeler`, `prompt-injection-defender`,
`hidden-context-exposure-reviewer`, `sensitive-disclosure-guard`), **data &
retrieval** (`rag-security-architect`, `model-poisoning-reviewer`), **output &
agency** (`agent-tool-safety-guard`, `llm-output-safety-reviewer`,
`structured-output-validator`, `ai-misinformation-guard`), and **AI platform
ops** (`ai-evaluation-harness`, `ai-cost-guardrail-designer`,
`ai-governance-risk-reviewer`, `ai-router-architect`) — with cross-phase
discrimination against the shipped `threat-modeler`, `security-pr-reviewer`,
`supply-chain-security-reviewer`, `multi-tenant-security-tester`,
`multi-tenant-data-architect`, `tenant-isolation-reviewer`, `secrets-identity-hardener`,
`saas-cost-architect`, `plan-entitlement-architect`, `observability-operator`,
`agent-authorization-matrix`, `human-approval-boundary`, `agent-governance-audit`,
`ai-sdlc-operating-model`, `regression-suite-curator`, `qa-automation-architect`,
`api-contract-test-designer`, and the `ai-security-red-team-reviewer` **subagent**
(which composes these skills — design/predict here vs hands-on adversarial probing there).

### Skills (Phase 7.5 — agentic AI security pack)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json` (the agentic cluster overlaps internally and with
Phase 7). Anchored to the **OWASP Top 10 for Agentic Applications (2026)**,
ASI01–ASI10, per reconciliation §3 (D7): **6 new skills + 3 extensions of
existing skills**. The Agentic Top 10 **extends, not replaces, the LLM Top 10
(D6)** — agent systems inherit every Phase 7 LLM-side risk; this pack adds
the autonomy, tool, identity, memory, and multi-agent risks on top. Per D7,
**ASI08 and ASI10 merge into ONE `agent-containment-reviewer`** (fault
propagation and the containment-gap-once-drift-begins are two halves of the
same review — same inputs: agent topology, autonomy boundaries, kill/rollback
paths; it also covers the agentic slice of the backlog candidate
`ai-feature-kill-switch-designer`). Nothing else collapses: ASI01 vs ASI06 vs
ASI10 stay distinct (direct goal alteration vs stored-memory corruption vs
autonomous drift). One skill has side effects and is **manual-only**
(`disable-model-invocation: true`): `agent-goal-hijack-defender` (edits agent
loop/planner code and prompts). The other five are pure review/design skills
and stay model-invocable.

**Extensions (scoped additive diffs, not new skills):** ASI02 + the tool-side
slice of ASI05 extend Phase 7 `agent-tool-safety-guard` (tool misuse through
legitimate grants, side-effect limits, NL-driven execution paths,
code-execution tools as a maximal-blast-radius class); ASI05 extends Phase 7
`llm-output-safety-reviewer` (autonomous generate-and-run loops, per-run
ephemeral sandboxes, sandbox escape/persistence, NL-to-execution path maps);
ASI04 extends Phase 4 `supply-chain-security-reviewer` AGAIN (after D6/LLM04)
to the agentic supply chain (MCP servers and manifests, tool/skill
registries, plugin packages, A2A dependencies — install-vs-runtime seam with
`inter-agent-comms-reviewer`).

| Skill | OWASP Agentic Top 10 | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `agent-goal-hijack-defender` | ASI01 | **no** (manual-only; edits agent loop/planner code + prompts) | Goal/plan integrity across multi-step runs: pinned goal record outside the model context, principal-only mutation channel, per-step tracing with deviation signals, drift response, per-channel hijack red-team suite; builds on `prompt-injection-defender` (LLM01 owns the vector). |
| `agent-identity-privilege-reviewer` | ASI03 | yes | Agent identity architecture: distinct least-privilege identity per agent, task/time-scoped credentials, delegation chains that attenuate (never amplify), confused-deputy closure, dual attribution (principal + agent); complements `secrets-identity-hardener` (custody fixer). |
| `memory-context-poisoning-reviewer` | ASI06 | yes | Persistent memory/stored-context poisoning: write-path trust classes, validation-before-write, per-entry provenance, tenant/user/session scoping at write AND recall, TTL + purge with derived-state rollback, recalled memory as data never instructions; distinct from `model-poisoning-reviewer` (LLM05) and `rag-security-architect` (LLM09). |
| `inter-agent-comms-reviewer` | ASI07 | yes | A2A/MCP message security: per-edge mutual authn, end-to-end integrity, replay bounds, confidentiality, topology allowlists, spoofed-result handling; enforces authenticated ≠ trusted — peer messages never re-task, change permissions, or assert approvals. |
| `agent-containment-reviewer` | ASI08 + ASI10 (merged) | yes | One containment review: cascade half (blast-radius isolation, bounded upstream trust, circuit breakers, checkpoints/rollback, retry-storm/fan-out limits) + rogue half (drift baselines, agent inventory/lifecycle, kill switches that SEVER AUTHORITY — credentials revoked, not processes killed); composes `ai-cost-guardrail-designer` + `incident-response-runbook`. |
| `human-agent-trust-reviewer` | ASI09 | yes | Adversarial review of the approval layer: consent fatigue (rate/latency signals), self-reported summaries vs system-verified facts, bundling/salami-slicing, urgency manipulation, automation-bias controls; counterpart to `human-approval-boundary` (that skill places the gates; this attacks their resilience). |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`.

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for all six as one
**agentic cluster**: internal discrimination (goal hijack vs memory poisoning
vs drift/containment vs identity vs comms vs approval-trust) plus cross-phase
discrimination against the shipped `prompt-injection-defender` (LLM01 vs
ASI01), `model-poisoning-reviewer` (LLM05 vs ASI06), `rag-security-architect`
(LLM09 vs ASI06), `agent-tool-safety-guard`, `llm-output-safety-reviewer`,
`agent-authorization-matrix`, `human-approval-boundary`,
`secrets-identity-hardener`, `agent-memory-governance`,
`authorization-matrix-designer`, `api-event-architect`,
`ai-cost-guardrail-designer`, `incident-response-runbook`,
`observability-operator`, `agent-governance-audit`, `ai-misinformation-guard`,
`ai-governance-risk-reviewer`, and the `ai-security-red-team-reviewer`
**subagent**.

### Skills (D42 — CONSTRAIN/CURATE design pack: harness, context, loop)

The design-side complement to Phases 7/7.5: three skills that make the
doctrine's D41 inward-facing pillars (**CONSTRAIN**, **CURATE**) real by
DESIGNING the AI's own operating environment — the harness it runs in, the
context it is fed, the loop it executes — plus a scoped extension of
`structured-output-validator` (CURATE's output side: type-level policy
encoding + a named policy/banned-content scan ladder step). Generalized,
product-agnostic patterns from a read-only audit of two real production
implementations (the D40 discovery). The load-bearing seam is
**design-not-review**: these skills PRODUCE the artifacts the agentic-security
clusters REVIEW — each yields the attack review explicitly
(harness → `prompt-injection-defender` / `agent-tool-safety-guard` /
`agent-containment-reviewer`; context → `memory-context-poisoning-reviewer`;
loop → `agent-goal-hijack-defender` / `ai-threat-modeler`) and keeps only the
design job. The in-batch harness ↔ loop seam is pinned both ways (the loop
runs INSIDE the harness; every iteration's calls still pass its ladder). All
three thread the VERIFY principle: *a verifier that cannot fail is theater
with an exit code — every check must be proven able to fail before it counts.*
All are pure design skills (specs only, no side effects) and stay
model-invocable; every one ships `evals/evals.json` **and**
`evals/trigger-evals.json`.

| Skill | Pillar | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `agent-harness-architect` | CONSTRAIN | yes | The governed operating environment: ONE server-side mediation point every model/tool call crosses; identity from credentials (never model-supplied), propagated; deny-by-default pre-flight ladder (authenticate → authorize → entitlement → budget → input policy) BEFORE the model runs, each rung fail-closed; CLOSED tool/provider registry (unknown capability fails); server-side versioned instruction custody; fail-closed audit (cannot-record ⇒ does-not-execute). Builds on `command-gateway-architect`; enforces `agent-authorization-matrix`; yields attack review to the agentic-security cluster. |
| `model-context-designer` | CURATE | yes | Per-call context curation: server-side assembly under hard token/size caps with designed degradation; closed input schemas; secret/PII/raw-payload minimization with an explicit persisted-vs-transient split (transient = never persisted); honest reconstructibility (content / reference+version / class+hash); designed, documented exclusions. ≠ `agent-startup-context-gate` (session-start), `ai-cost-guardrail-designer` (cap price vs content), `rag-security-architect` (retrieval authz); yields poisoning review to `memory-context-poisoning-reviewer`. |
| `agentic-loop-designer` | CONSTRAIN | yes | Loop shape and bounds: single-shot-vs-agentic as an explicit up-front decision; clamped iteration ceilings; TYPED retryability (policy rejection TERMINAL and never retried; transient retried once on IDENTICAL input under a reproducibility key to classify flake vs deterministic); honest terminal states incl. the honest empty set (never padded into fabricated output); plan-act-observe-reflect with stop proofs. Consumes `ai-cost-guardrail-designer` caps; runs INSIDE `agent-harness-architect`'s harness; yields manipulation review to `agent-goal-hijack-defender` / `ai-threat-modeler`. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for all three as
one design-pack cluster: the in-batch harness ↔ loop and harness ↔ context
seams pinned both ways, plus the mandatory DESIGN-vs-REVIEW discrimination
against `prompt-injection-defender`, `agent-tool-safety-guard`,
`agent-containment-reviewer`, `memory-context-poisoning-reviewer`,
`agent-goal-hijack-defender`, and `ai-threat-modeler`, and neighbor
discrimination against `command-gateway-architect`, `ai-router-architect`,
`agent-authorization-matrix`, `agent-startup-context-gate`,
`ai-cost-guardrail-designer`, `rag-security-architect`,
`sensitive-disclosure-guard`, and `agent-failure-recovery`.

### Skills (Compliance & Governance batch — D9)

All under `.claude/skills/<name>/`; every one ships `evals/evals.json`
**and** `evals/trigger-evals.json` (all nine form one compliance cluster).
Anchored to reconciliation §3's "Compliance & Governance batch" subsection
and D9, **including every per-source verification flag**: SOC 2 is an AICPA
**attestation** (a CPA's examination), never a certification — 27001/42001
are the certifiable management-system standards; 27001 Annex A counts
(93 = 37/8/14/34) are secondary-sourced and 42001 Annex A counts conflict
across sources (deliberately unstated); the SOC 2 Type 1/Type 2 definitions
and Security-as-required-baseline are CPA-firm-sourced; the ~60–80%
cross-framework overlap is an industry estimate; the vendor-market
rationale is positioning, not a standards claim — every skill carries these
in a **Compliance Precision Rules** section as
verify-against-the-standard-before-citing items. Architecture per D9:
**ONE shared control foundation + framework projections + a crosswalk**,
NOT three parallel skill sets. The batch **MAPS controls that largely
already exist** (Phase 3/4 technical controls, the Phase 5 evidence pack,
Phase 1.5 + Phase 7 AI governance) and produces auditor-grade evidence on
top — net-new is mostly ISO management-system artifacts (SoA, internal
audit, management review) and evidence plumbing. Invocability was evaluated
explicitly: all nine are mapping/documentation/design skills producing
proposal artifacts — none edits live governance artifacts or evidence
stores (store mutation and controlled-document rewrites are excluded via
Stop Conditions), so **all nine are model-invocable**.

| Skill | Layer (D9) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `compliance-control-foundation` | Shared foundation | yes | One framework-agnostic catalog (7 domains + AI governance): each control ONCE with objective/owner/mechanism/evidence hook, mapped by name to shipped Phase 3/4 artifacts; framework-neutral text; honest implemented/partial/missing status incl. the D8 residues. (starting-point mapping candidate, not complete coverage; operating evidence decides) |
| `compliance-evidence-collector` | Shared foundation | yes | Evidence OVER TIME (SOC 2 Type 2's core demand, reused for ISO surveillance): per-control type, ONE cadence matched to operating frequency (continuous controls: periodic extracts at least quarterly + refresh trigger + named owner), population for sampling, collector, retention, integrity; window-coverage matrix with recover-or-except holes; reuses the Phase 5 evidence pack; never mutates a live evidence store. (starting-point mapping candidate, not complete coverage; operating evidence decides) |
| `statement-of-applicability-author` | Shared foundation | yes | The ISO-mandatory SoA serving BOTH 27001 and 42001: per-control include/exclude with 6.1.3 risk-treatment traces, verifiable exclusions, status mapped to foundation mechanisms, controlled-document diffs; requires the licensed Annex A table — never reconstructs entries or counts from memory. (starting-point mapping candidate, not complete coverage; operating evidence decides) |
| `iso-27001-isms-architect` | Framework projection | yes | ISMS clauses 4–10 (incl. the Amd 1:2024 climate-relevance check), four-theme Annex A selection via the foundation; headline net-new = risk register, internal audit program, management review; theme counts flagged secondary-verify-before-citing; readiness plan, never a certification claim. (starting-point mapping candidate, not complete coverage; operating evidence decides) |
| `iso-42001-aims-architect` | Framework projection | yes | AIMS clauses 4–10 + the three assessments (AI risk 6.1.2/8.2, AI risk treatment 6.1.3/8.3, AI system impact 6.1.4/8.4 on individuals/societies); maps the Phase 1.5 pack + `ai-governance-risk-reviewer` as operational mechanisms; Annex A counts never stated (sources conflict); ISMS-delta design when 27001 exists. (starting-point mapping candidate, not complete coverage; operating evidence decides) |
| `soc2-trust-criteria-mapper` | Framework projection | yes | ATTESTATION-not-certification scoping: system boundary, commitment-driven category selection (Security baseline + optional four), Type 1 vs Type 2 with window feasibility, subservice-organization carve-outs; privacy row names pii-lifecycle-designer + sensitive-disclosure-guard with a scope boundary; Type definitions flagged CPA-firm-sourced — verify against the AICPA guide. |
| `multi-framework-crosswalk` | Cross-cutting | yes | One row per control → 27001 Annex A + SOC 2 TSC + 42001 Annex A (+ AI RMF function); edition-pinned, text-in-hand cells only, FULL/PARTIAL(residue) honesty, explicit joint sets; the 60–80% overlap cited only as flagged industry estimate. (starting-point mapping candidate, not complete coverage; operating evidence decides) |
| `compliance-gap-auditor` | Cross-cutting | yes | ONE parameterized audit vs chosen framework(s): MET/PARTIAL/GAP/UNVERIFIABLE per requirement from cited evidence (missing evidence is never MET), blockers-first remediation order, shared-gap dividend; readiness assessment, never an audit opinion. |
| `ai-lifecycle-risk-manager` | Cross-cutting | yes | NIST AI RMF GOVERN/MAP/MEASURE/MANAGE operationalized per lifecycle stage with owners, triggers, and a register; voluntary + under-revision flags encoded (NIST page checked 2026-09-26; reference sheet [`ai-rmf-function-map.md`](../.claude/skills/ai-lifecycle-risk-manager/references/ai-rmf-function-map.md) dated 2026-09-24); composes feature reviews, threat models, evals, incident machinery; companion to the AIMS — never presented as certifiable. |

Trigger-overlap coverage (`evals/trigger-evals.json`) ships for all nine as
one **compliance cluster**: internal discrimination (foundation vs evidence
program vs SoA vs the three projections vs crosswalk vs gap audit vs
lifecycle program) plus cross-phase discrimination against the shipped
`agent-governance-audit` (process compliance of ONE agent change vs
framework compliance of the org), `ai-governance-risk-reviewer` (one AI
feature's governance posture vs org-level certification readiness),
`ai-sdlc-operating-model`, `audit-log-architect`,
`screenshot-evidence-planner`, `manual-test-case-creator`,
`authorization-matrix-designer`, `threat-modeler`, `ai-threat-modeler`,
`ai-evaluation-harness`, `slo-reliability-architect`,
`incident-response-runbook`, and `full-codebase-auditor`.

### Skills (D13 — library meta / self-application)

The complete D13 scope (reconciliation §3 D13 subsection; decisions D18 +
D22): the library applies its own discipline to itself.
`skill-quality-reviewer` shipped first (D18); the remaining four shipped
together (D22), completing the scope. All five ship `evals/evals.json`
**and** `evals/trigger-evals.json`, and all are pure review/design skills —
verdicts, specs, and plans; none edits anything — so all are
**model-invocable**. The composition web: `skill-quality-reviewer` COMPOSES
`scripts/validate-skills.py` as its entry gate; `library-diff-reviewer`
composes `skill-quality-reviewer` as its single-skill inner loop (the seam
pinned at D18, now owned from both sides); `eval-runner-designer` designs
execution for the eval corpus whose case INTEGRITY `skill-quality-reviewer`
judges; `skill-usage-instrumenter` produces the evidence package
`skill-deprecation-planner` consumes; and `skill-deprecation-planner`'s
doc-lifecycle twin (`docs-retention-index`, D12.4) shipped in D25, with the
SKILL-vs-DOC seam pinned in trigger-evals.

| Skill | Source (D13) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `skill-quality-reviewer` | reconciliation §3 D13 — highest-leverage candidate, pulled first per the D13 standing rule (D18) | yes | The judgment layer above the mechanical validator: validator-first gate, then the seven checks it cannot script — trigger quality (trigger-oriented vs merely descriptive), trigger collision against the FULL shipped corpus (colliders NAMED), duplication/extension (LLM04/ASI04 precedent), eval integrity (boundary cases vs hollow filler), section substance (Stop Conditions that actually refuse), scope discipline, invocation posture. Per-check PASS/CONCERN/FAIL with quoted evidence → ship / revise / reject / make-it-an-extension. |
| `library-diff-reviewer` | reconciliation §3 D13 (D22) — the PR-level counterpart whose seam was pinned at D18 | yes | Reviews a whole skill-library PR end-to-end: fresh validator evidence pinned to the PR head, registration consistency (placement, post-merge voice, banked-candidate graduation, count arithmetic at EVERY site), collision sweep against the shipped corpus AND in-batch siblings, diff coherence (nothing smuggled in), per-skill quality via `skill-quality-reviewer` as the inner loop. One approve/request-changes verdict; performs no platform action. |
| `eval-runner-designer` | reconciliation §3 D13 (D22) — closes the design gap D3 left open ("there is no eval runner yet") | yes | Designs how the eval corpus would actually EXECUTE: per-case-type semantics (fresh isolated session; refusal cases fire AND refuse), pairwise discrimination scoring, deterministic-vs-LLM-judge assertion routing with `JUDGE_ERROR` honesty, UNRUN-default reporting, cost/sampling tiers, flake policy (repeats + quorum + visible quarantine), advisory-first CI. Design/spec only — never claims a runner exists or that evals pass. |
| `skill-usage-instrumenter` | reconciliation §3 D13 (D22) — usage telemetry design: invoked vs unused, wrong-fire evidence | yes | Designs the library's usage-evidence layer: invocation signals (auto vs explicit, coarse enums only — never prompt content or user identifiers), wrong-fire/correction events, computed never-fired lists over a stated window, evidence tiers (host-recorded vs self-reported), thresholds that name an action AND consumer, and the rare-but-critical exemption so low usage alone never condemns a safety-net skill. Adds no hooks; edits nothing. |
| `skill-deprecation-planner` | reconciliation §3 D13 (D22) — safe skill sunset: mark, redirect, remove | yes | Plans a skill's staged retirement: qualifying trigger (superseded + coverage diff / absorbed / evidenced disuse / defect), reverse-link sweep with a disposition per inbound reference, mark → redirect-window → remove with rollback per stage (squash removal reverts as one ordinary commit), registration rows moved to a retired record — never silently deleted. Plan only; every stage is human-approved. |

### Family 11 addition — goal→skill-set selection (owner instruction 2026-10-20; not part of D13 scope)

| Skill | Source | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `skill-selection-advisor` | owner instruction 2026-10-20 — new family 11 meta-skill; D13 scope above remains five | yes | Ranks ≤5 existing shipped skills with roles/order/rationale/gaps/source revision; read-only, never invents/auto-invokes MANUAL-ONLY. |

### Skills (D12.8 — operational workflow patterns pack)

Evidence-extracted pack (reconciliation §3 D12.8, banked by D15, built by D21):
the 10 operational workflow patterns extracted from a read-only audit of two
production multi-agent repositories
([`docs/research/aegis-workflow-extraction-report.md`](research/aegis-workflow-extraction-report.md)),
all HIGH confidence with concrete artifacts, product content stripped at
extraction (live identifiers templated as placeholders per report §6.3).
These are the concrete, invocable rules of the **Zero Trust AI Engineering
Discipline** (D16) — its TRACK / VERIFY / GOVERN / HAND OFF groups. All 10
ship `evals/evals.json` **and** `evals/trigger-evals.json`; every skill names
the neighbor it composes with and discriminates against it in trigger-evals.
8 of 10 are advisory/design skills producing guidance → model-invocable;
`local-ci-mirror-preflight` is manual-only because it creates/removes Git worktrees;
`standing-approval-and-auto-advance` is **manual-only** because it authors
standing autonomy — the same reasoning that makes `agent-authorization-matrix`
manual-only.

| Skill | Source (D12.8 / report P-id) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `scoped-approval-register` | P2 | yes | Durable immutable grants and appended lifecycle events; derives effective authority from human evidence, expiry, use and invalidation history. Honors existing authorization before transcription, verifies persistence, and composes `human-approval-boundary` for WHERE approval is needed. |
| `standing-approval-and-auto-advance` | P3 | **no — manual only** | The governed anti-approval-fatigue layer: named-scope standing approval for the mechanical loop, phase-advance into already-approved phases only, per-session restated approval, explicit opt-out, reviewer-block path. Merge-after-green only as explicit opt-in profile, never default; never covers protected-branch merge or arming auto-merge; rationale cites the ungoverned-auto-merge incident in `agent-authorization-matrix`'s evals.  Canonical standing terms (R8-CONV-5): effective_deadline, INACTIVE, consumed.|
| `chat-backlog-reconciliation` | P13 | yes | Cadenced extraction of chat-only decisions/bugs/backlog into dated repo docs, then per-item audit against PR/source evidence (completed/partial/active/not-active/unknown); chat claims cap at unknown without repo proof; standing rule: tracked repo docs, not stale chat. |
| `context-co-update-ci-gate` | P8 | yes | CI gate failing PRs that touch important paths without a context-map/notes update (declared no-op escape hatch, never silent) + the update protocol (date+SHA stamps, evidence-only status moves, risk notes never deleted without proof). Write-back half of `agent-startup-context-gate`'s read loop. |
| `lane-authoring-guide` | P10 | yes | Pre-work, evidence-cited guide per parallel agent lane: lifecycle slice, contracts, per-unit recipe + checklist, and the explicit "must NOT do" boundary; mutually exclusive lanes, cited claims or `unverified` labels. Work's BEGINNING — distinct from the closeout at work's end. |
| `local-ci-mirror-preflight` | P4 | **no** (manual-only; executes state-changing operations) | Per-commit CI mirror: derive local equivalents of every PR-triggered check from the workflow files, baseline on clean mainline FIRST (separate git worktree), classify every failure PR-caused / pre-existing / CI-infra / cannot-determine; declared docs-only path; preflight record feeds the closeout. |
| `risk-tiered-validation-selector` | P5 | yes | Fail-closed classifier from changed files to validation depth (docs-only / fast / full): never-docs-only and forced-full lists, max-over-files aggregation, diffable rules, unmatched ⇒ full. Routes validation COST where `change-classification-gate` routes APPROVAL. |
| `sharded-validation-with-resume` | P6 | yes | Full tier as named functional shards: persisted status file (failed ≠ interrupted), resume reruns only unfinished shards (never resumes past real failures), empty-or-fail uncategorized catch-shard, parallel shards into ONE aggregate gate as the sole required check. |
| `merge-is-deploy-governance` | P7 | yes | Standing governance when merge==deploy: documented reality (incl. what does NOT auto-deploy), PR validation promoted to the authoritative gate, post-merge demoted to verification, branch-protection config recorded in-repo (human-only changes), stated exposure window, revert-PR rollback with strategy-correct mechanics (squash ⇒ ordinary `git revert <sha>`). |
| `gated-deployment-prompt-template` | P11 | yes | Reusable operator prompt for recurring risky ops: placeholders only (no live identifiers; env-var names for credentials), hard rules with required inputs, stop conditions with safe halt states, backup-then-verify gating, per-phase smoke expectations, required per-run report, ETA ranges anchored to a deployment-history index; uncited claims labeled "unverified". |

### Skills (D12.1 — data engineering pack)

The 7-skill data engineering pack (reconciliation §3 D12 table, built by D23,
2026-07-07): multi-tenant operational + analytical data as a first-class
discipline. All 7 ship `evals/evals.json` **and** `evals/trigger-evals.json`;
all are design/plan/verdict skills that edit nothing → **model-invocable**.
The pack's decision chain: `operational-vs-analytical-splitter` decides WHAT
leaves the operational store; `streaming-event-architect` designs the CDC/
event transport it prescribes (internal pipeline only — the external contract
stays with `api-event-architect`, the batch's highest-risk seam, pinned both
ways); `warehouse-lake-architect` designs the analytical destination;
`data-quality-monitor-designer` watches the data content;
`pii-lifecycle-designer` overlays personal-data lifecycle rules estate-wide;
`schema-evolution-planner` sequences live schema change; and
`data-migration-runbook-author` turns approved plans into operator-executable
runbooks (consuming `secure-migration-reviewer` verdicts and
`rollback-runbook-author` conventions, executing nothing).

| Skill | Source (D12.1 / D23) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `schema-evolution-planner` | reconciliation §3 D12.1 | yes | Staged expand → migrate → contract plans for live-store schema change: per-stage old×new compatibility guarantees, consumer enumeration incl. events + analytics extracts, verification gates per stage, deprecation register, rollback per stage. Plans only; runbook and safety review are named handoffs. |
| `streaming-event-architect` | reconciliation §3 D12.1 | yes | INTERNAL event/stream backbone: per-flow stream-vs-queue, keys with honest ordering scope ("per key, unordered across keys"), at-least-once + idempotent consumers ("exactly-once" interrogated), DLQ with owner + replay, retention vs compaction, event-schema compatibility, CDC. External webhooks/feeds stay with `api-event-architect`. |
| `data-quality-monitor-designer` | reconciliation §3 D12.1 | yes | Data-content checks across six dimensions (freshness, volume, uniqueness, validity, consistency, drift) placed at ingest/transform/serving, each with severity, owner, and block/quarantine/alert-and-pass action — never silent auto-fix; per-dataset quality SLAs; alert wiring handed to `observability-operator`. |
| `operational-vs-analytical-splitter` | reconciliation §3 D12.1 | yes | Decides which workloads leave the transactional store and how (replica / CDC→analytical / materialized views / cache) against owner-stated freshness tolerance, with evidence-attributed pain, the one-bad-query escape to `query-plan-reader`, a stop-doing list with enforcement, and staged cutover. |
| `warehouse-lake-architect` | reconciliation §3 D12.1 | yes | The analytical estate: warehouse/lake/lakehouse by workload + team maturity, raw→conformed→curated zones with contracts, dimensional-vs-wide modeling + SCD policy, tenant key mandatory in every zone with per-tenant access for customer-facing analytics, PII per lifecycle rules, partitioning/formats, catalog governance, cost posture. |
| `pii-lifecycle-designer` | reconciliation §3 D12.1 | yes | Personal-data lifecycle estate-wide: classification, per-store data map (incl. logs, caches, vector stores, backups, vendors), minimization, retention with enforcement mechanics, erasure that PROPAGATES with an honest backup stance, anonymization-vs-pseudonymization with re-identification checks, residency. |
| `data-migration-runbook-author` | reconciliation §3 D12.1 | yes | Operator-executable data-move runbooks: prerequisites (approved plan + safety review + VERIFIED backup), signal-tuned batching with idempotent resume, per-batch verification with expected outputs, numeric abort criteria naming safe halt states, rollback per stage, no-return points flagged for human approval. Authors documents; executes nothing. |

### Skills (D12.3 — performance engineering pack)

The 6-skill performance engineering pack (reconciliation §3 D12 table, built
by D23, 2026-07-07): performance as an engineering discipline — these skills
**design FOR performance**; the D10 pair below **measures** it (the seam is
pinned in trigger-evals on both sides). All 6 ship both eval files. Four are
model-invocable design/analysis skills; `query-plan-reader` (executing query analysis)
and `n-plus-one-detector` (installing regression guards) are **manual-only**.
`profiling-methodology-designer` attributes unexplained time and hands
findings to the narrow tools: `query-plan-reader` (one heavy query) vs
`n-plus-one-detector` (many fast queries — the sibling seam), and
`frontend-perf-engineer` (the browser's share). `latency-budget-architect`
allocates targets it CONSUMES from `slo-reliability-architect` (never sets
them); `caching-strategy-designer` never caches authorization results by
default and defers a new cache store's isolation to
`multi-tenant-data-architect`.

| Skill | Source (D12.3 / D23) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `profiling-methodology-designer` | reconciliation §3 D12.3 | yes | Where-does-time-go methodology: attribution level first (trace / on-CPU / off-CPU / allocation — low utilization means WAITING), measurement conditions (warm/cold, representative load + volume, overhead budget), narrowing loop with stop rule and ruled-out register, handoff map. Production attach = approval-gated; fixes nothing. |
| `query-plan-reader` | reconciliation §3 D12.3 | **no** (manual-only; executes state-changing operations) | ONE query's plan → ranked verdict: dominant cost node, estimate-vs-actual divergence first (statistics refresh is the cheapest fix), sargability rewrites, composite indexes priced in write amplification, tenant/row-security predicate cost read, re-verification at representative volume. |
| `n-plus-one-detector` | reconciliation §3 D12.3 | **no** (manual-only; executes state-changing operations) | Chatty data-access patterns (N+1, repeated identical, serial awaits, over-fetch) evidenced by per-request counts, fixed by pattern (eager/preload, batched loaders memoized per REQUEST scope — a tenant-leak boundary), guarded by query-count budgets in tests. Refuses the cache-the-storm reflex. |
| `caching-strategy-designer` | reconciliation §3 D12.3 | yes | What/where/how-it-stays-correct caching: written consistency envelope per item, invalidation before shipping (backstop TTL always), tenant-qualified keys as a correctness boundary, stampede + cold-start protection, failure semantics, hit-ratio targets with a removal trigger. Authorization results never cached by default. |
| `latency-budget-architect` | reconciliation §3 D12.3 | yes | End-to-end target → per-hop budgets with closing arithmetic: overhead rows (serialization, queue wait, connections, retries), honest tail math on fan-out, timeouts DERIVED from budgets with cascade checks, explicit headroom, budget-claim review rule. Consumes SLO targets; never sets them. |
| `frontend-perf-engineer` | reconciliation §3 D12.3 | yes | The browser's share: metrics pinned to a device/network class, deletion-first weight audit, splitting with a floor, asset/font strategy, SSR/hydration honesty (the double bill), evidence-based runtime fixes, bundle-size + metric budgets as CI gates with a claim rule. |

### Skills (D10 Tier 1 — performance/load validation)

The 2-skill QA Tier 1 headline pair (reconciliation §3 Phase 5 QA-expansion
Tier 1, built by D23, 2026-07-07 — built as TWO skills; the banked may-merge
option was declined: instrument and traffic plan are different deliverables).
These **MEASURE** performance — the pre-release validation counterpart to the
D12.3 design pack and to Phase 6 `slo-reliability-architect`'s production
targets. Both ship both eval files; both are design skills that edit nothing
→ **model-invocable** — and both carry Stop Conditions forbidding execution
against production or live third parties without explicit human approval.

| Skill | Source (D10 / D23) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `performance-test-harness` | reconciliation §3 Phase 5 Tier 1 (#205) | yes | The measurement instrument: per-surface measured set, environment contract stamped on every result (volume, tenant shape, pinned hardware, declared cache state), baselines + variance-derived noise bands (single-run diffs banned), thresholds CONSUMED from budget/SLO owners, CI tiers with advisory→blocking promotion, UNRUN as a first-class status. |
| `load-test-planner` | reconciliation §3 Phase 5 Tier 1 (#206) | yes | The traffic plan: workload model from production evidence (write share explicit, open-vs-closed arrival model chosen), whale + long-tail tenant mix with the NOISY-NEIGHBOR scenario judged per-tenant, volumes with skew, load/stress/soak/spike by question, ramps with abort criteria, pass/fail citing owner-set numbers. |

### Skills (D12.2 — product engineering craft pack)

This section holds **13 advisory design/review skills in two groups**. The **original five**
(D24, 2026-07-07) are the API/UX craft INSIDE the contract that
`api-event-architect` owns - the craft details (pagination cursors, error
taxonomies, empty/loading/error states, notification/webhook UX, mobile
viewport), never the contract itself. The `api-event-architect` seam is
pinned in every original-five trigger-evals; `error-taxonomy-designer` (the error
MODEL) and `edge-state-ux-designer` (rendering the error STATE) are pinned
against each other both ways. The **eight Batch-3 additions** (D110, 2026-10-21)
are frontend architecture and client-state craft: architecture maps, component
boundaries, route protection, design-token governance, server state, client-state
review, URL state and PWA boundaries; they are NOT sub-details of the API contract
and their trigger-evals pin the pre-existing owners plus the batch-internal sibling
seams that are actually trigger-eval-exercised: frontend-architecture-mapper <->
component-boundary-designer; design-system-token-governor <->
component-boundary-designer (trigger case one-way: design-system-token-governor-negative-14,
with reciprocal Stop Conditions); route-protection-designer <->
url-state-architect; and client-state-boundary-reviewer <-> url-state-architect
(trigger case one-way: client-state-boundary-reviewer-positive-7, with reciprocal
Stop Conditions). **Terminology:** a Stop-Condition seam is reciprocal routing in
the two SKILL.md files; a trigger-eval-pinned seam is a discrimination case in the
eval files - the two are not the same and are recorded separately here and in each
eval file's seam_note. server-state-architect <-> client-state-boundary-reviewer
is a real reciprocal Stop-Condition seam with no trigger-eval case (accepted
residual); no server-state-architect <-> url-state-architect seam is claimed.

All 13 ship `evals/evals.json` **and** `evals/trigger-evals.json`. All are advisory:
the original five are design-only, two of the Batch-3 additions are review-only, and
none edits files (**model-invocable**).

| Skill | Source (D12.2 / D24) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `pagination-cursor-designer` | reconciliation §3 D12.2 | yes | The pagination MECHANISM inside a contract: cursor (keyset) vs offset with drift/deep-page costs stated, opaque versioned cursor (sort key + tiebreaker), strict total ordering, page-size bounds, honest end signaling, the tenant/permission predicate bound server-side (a cross-tenant paging boundary), surface pattern chosen. Contract/routes/rate-limits stay with `api-event-architect`. |
| `error-taxonomy-designer` | reconciliation §3 D12.2 | yes | The error MODEL: a finite taxonomy with stable machine codes, one envelope (code/message/details/correlation-id/retryable), an honest client-vs-server-vs-retryable split, actionable messages, ONE exception→taxonomy boundary, and a disclosure rule keeping stack traces/internals/PII out. Rendering the error state is `edge-state-ux-designer`. |
| `edge-state-ux-designer` | reconciliation §3 D12.2 | yes | The per-view non-happy-path state matrix: the three distinct empties (first-run/filtered/error), honest loading (skeleton vs spinner, delay threshold, optimistic rollback), error placement by blast radius, partial failure, refetch/offline, forbidden-not-empty. Renders `error-taxonomy-designer`'s codes; a11y verification is `accessibility-test-harness`. |
| `notification-webhook-ux-designer` | reconciliation §3 D12.2 | yes | The human-facing UX of notifications (channels, per-category preferences, digest/dedup noise control, read-state, opt-out that works) and developer webhooks (delivery log, test-send, replay, secret rotation with an overlap window). The delivery CONTRACT (envelope/signing/retry/versioning/subscriptions) stays with `api-event-architect`. |
| `mobile-viewport-craft` | reconciliation §3 D12.2 | yes | Mobile/responsive viewport correctness: content-driven breakpoints, touch-target sizing, safe-area/notch, the 100vh→dvh/svh/lvh fix, input/keyboard behavior, hover-absence and gestures, wide-table reflow. Page WEIGHT/network cost stays with `frontend-perf-engineer`; a11y verification with `accessibility-test-harness`. |
| `frontend-architecture-mapper` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Maps an existing frontend before change: route/layout/provider tree, state owners, data hooks, permission gates and shared-UI boundaries, with risks, assumptions and a verification plan; design-only. |
| `component-boundary-designer` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Designs component boundaries and ownership: page/container/feature/shared/primitive layers, props/events/context contracts, dependency direction, abstraction-vs-duplication rule, violations and migration; design-only. |
| `route-protection-designer` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Designs consistent route protection: per-route auth/role/onboarding/admin gates, server enforcement as source of truth, explicit redirect/denied/deep-link behavior and negative tests; design-only. |
| `design-system-token-governor` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Governs design tokens: semantic taxonomy (color, spacing, typography, state, theme), naming rules, one source of truth and export pipeline, theming/dark-mode contract, drift-resistant migration and change governance; design-only. |
| `server-state-architect` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Designs the client contract for server data: query-key taxonomy, cache/invalidation and stale-time policy, optimistic updates with rollback, retries, loading boundaries and SSR/hydration; design-only. |
| `client-state-boundary-reviewer` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Reviews where UI state lives: classifies state as local/shared/URL/server-cache/persistent and flags over-globalization, duplication, derived-state drift, hydration and persistence risks with file evidence; review-only. |
| `url-state-architect` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Designs URL state: which filters/tabs/search/sort/pagination/dialogs belong in the URL, a versioned schema, serialization, defaults/canonicalization, untrusted-input validation, history and privacy rules; design-only. |
| `pwa-boundary-reviewer` | reconciliation §3 D12.2 (D110, Batch 3) | yes | Reviews PWA boundaries: service-worker registration/scope, per-class cache strategy, update/activation flow, offline fallback, install prompt, push boundary, cached-data security and production-only behavior; review-only. |

The eight Batch-3 additions (D110) form a **frontend architecture & client state** seam:
they discriminate against the pre-existing owners across the library (architecture-designer,
data-flow-diagrammer, observability-by-design, authorization-matrix-designer, security-pr-reviewer,
caching-strategy-designer, feature-flag-architect, offline-first-sync-architect,
notification-webhook-ux-designer, error-taxonomy-designer, edge-state-ux-designer,
mobile-viewport-craft, accessibility-test-harness, frontend-perf-engineer,
visual-regression-test-designer, vite-build-qa-engineer) and exercise the real batch-internal
sibling seams named in the D12.2 intro (Stop-Condition seams and
trigger-eval-pinned seams are recorded separately, see the terminology note). The
server-state <-> client-state seam is a reciprocal Stop-Conditions pair with no
trigger-eval case (accepted residual); no server-state <-> url-state seam is
claimed. Each ships 6 behaviour cases and a
22-case trigger-eval file (8 positive / 14 negative).

### Skills (D12.5 — PM / product-engineering interface pack)

The 6-skill PM/product-engineering interface pack (reconciliation §3 D12.5
table, built by D24, 2026-07-07): the engineering/PM boundary. Two hard
seams are pinned both ways in trigger-evals — `product-spec-writer` ≠
`adr-writer` (a product spec is a user-facing feature spec, not an
architecture decision record) and `sunset-deprecation-communicator` ≠
`skill-deprecation-planner` (sunsetting a product FEATURE for external
users vs retiring a library SKILL). `feature-flag-rollout-strategist` is
pinned ≠ `plan-entitlement-architect`/`authorization-matrix-designer`
(rollout vs entitlement/permission). All 6 ship both eval files; all are
facilitation/design skills that edit nothing → **model-invocable**.

| Skill | Source (D12.5 / D24) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `requirements-gathering-facilitator` | reconciliation §3 D12.5 | yes | Elicits requirements BEFORE a spec: separates the problem from stakeholders' solutions, draws out users/jobs and the current workaround, surfaces the implicit (assumptions, non-goals, constraints), reconciles conflict to a decider; produces a confidence-marked brief that feeds `product-spec-writer`. Facilitates; does not decide. |
| `product-spec-writer` | reconciliation §3 D12.5 + **#17 spec half (D79)** | yes | The PRODUCT spec: problem/job, goals and explicit non-goals, scenarios, functional requirements with TESTABLE acceptance criteria, edge/error behavior + repeated-request outcomes per state-changing action, rollout intent + success metrics, open questions, and a completeness check before the spec is called ready (who can see what, one person in several organizations, statuses and links, time rules, linked records, what each channel reveals, devices; brief constraints and sources carried over). Pinned ≠ `adr-writer` (a product spec is not an architecture decision record); routes technical decisions there. |
| `roadmap-under-uncertainty-planner` | reconciliation §3 D12.5 | yes | Plans nonbinding Now/Next/Later horizons using confidence, dependencies and learning goals. Readiness and horizon movement neither create nor cancel human commitments; composes `roadmap-to-commitments-translator` for evidenced commitment decisions. |
| `prioritization-frame-picker` | reconciliation §3 D12.5 | yes | Picks the RIGHT prioritization frame (RICE/WSJF/value-effort/Kano/MoSCoW) instead of defaulting, marks input reliability, refuses false rigor (buckets + a sensitivity check), and pulls must-dos out of the value formula. Ranks; sequencing over time is `roadmap-under-uncertainty-planner`'s. |
| `feature-flag-rollout-strategist` | reconciliation §3 D12.5 | yes | The ROLLOUT strategy: flag classified by purpose, progressive stages with advance/rollback criteria, sticky targeting, guardrails + a tested kill switch, a fail-safe default, flag-debt removal. Pinned ≠ `feature-flag-architect` (the flag system itself), ≠ `plan-entitlement-architect`/`authorization-matrix-designer` (entitlement/permission) and ≠ `ab-test-designer` (experiment). |
| `sunset-deprecation-communicator` | reconciliation §3 D12.5 | yes | Sunsetting a PRODUCT feature/API to users: rationale, impact, migration path, a firm timeline, an escalating multi-channel comms plan, grandfathering, and a tombstone (not a silent 404). Pinned ≠ `skill-deprecation-planner` (retiring a library SKILL) and ≠ `api-event-architect` (standing deprecation policy). |

### Skills (D12.6 — growth / analytics engineering pack)

The 4-skill growth/analytics engineering pack (reconciliation §3 D12.6
table, built by D24, 2026-07-07): user-facing product analytics, distinct
from system-facing telemetry. Two THREE-way seams are pinned in
trigger-evals — `event-schema-architect` ≠ `api-event-architect`
(external contract) ≠ `streaming-event-architect` (internal pipeline);
and `product-analytics-instrumenter` ≠ `observability-operator` (system
telemetry) ≠ `skill-usage-instrumenter` (library usage signal).
`ab-test-designer` covers BOTH experiment design and result reading. All 4
ship both eval files; all edit nothing → **model-invocable**.

| Skill | Source (D12.6 / D24) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `event-schema-architect` | reconciliation §3 D12.6 | yes | The ANALYTICS event schema/tracking plan: naming taxonomy, typed properties, global properties, identity stitching (anonymous→identified), a registry as source of truth, additive versioning, PII minimization. THREE-way seam pinned ≠ `api-event-architect` (external contract) ≠ `streaming-event-architect` (internal pipeline). |
| `funnel-definition-designer` | reconciliation §3 D12.6 | yes | Rigorous funnel/conversion/retention definition: steps from real events, a counting model with a pinned denominator, a stated window, order semantics, attribution, and WHERE-not-WHY discipline (causes need an experiment). Consumes `event-schema-architect`; ≠ `ab-test-designer` (causal test). |
| `ab-test-designer` | reconciliation §3 D12.6 | yes | Designs AND reads experiments: falsifiable hypothesis, one primary metric + guardrails, power/sample-size from a practical MDE, a fixed horizon (no peeking), sticky assignment; readout with CIs, multiple-comparison/SRM/Simpson's/novelty checks, ship/kill/iterate with residual uncertainty. Pinned ≠ `feature-flag-rollout-strategist` (safety rollout). |
| `product-analytics-instrumenter` | reconciliation §3 D12.6 | yes | The product-analytics INSTRUMENTATION: client-vs-server capture, identity at capture, consent-gating + PII minimization at the source, capture reliability, de-dup, tracking QA. THREE-way seam pinned ≠ `observability-operator` (system telemetry) ≠ `skill-usage-instrumenter` (library usage). |

### Skills (D24 + iteration — optional UX design iteration addition)

The optional pre-implementation design-iteration method (source: owner instruction 2026-10-20; no new family; one skill added to family 14's D24 roster, roster 207):

| Skill | Source | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `ux-design-iteration` | owner instruction 2026-10-20 | yes | Optional bounded design iteration before implementation: one up-front A/B choice (standard vs explore-and-refine), evidence-backed brief, end-to-end story, at least two non-cosmetic flows, smallest interactive prototype with scope/fixtures, independent reviewer plus rendered-UI check matrix, per-evaluation records, disposition plus independent retest, readiness/false-completion declaration, budget ledger and reviewed handoff. Composes the nearest owners; advisory and auto-invocable: it returns the iteration records to the host/user or project state owner for persistence, and does not write project artefacts, run commands, launch browsers or use the network; any persistence is performed by the host/user or state owner. |

### Skills (D123 — UX/UI design conductor addition)

The user-facing UX/UI design conductor (scope decisions recorded under the standing decision protocol, D-15/D-16/D-17, 2026-11-16; no new family; one skill added to family 14's roster). It starts only after the design path guide's steps 1-3, chooses one of four fixed plays, names every routed design skill in order before starting, hands requirements/specification/classification/design-authority recording and manual-only execution to their owners, and returns ONE plain-language design report plus at most one STATE SNAPSHOT row under Exception 1. Model-invocable and model-agnostic; no model name; advisory: it routes and records, never implements or drives a browser.

| Skill | Source | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `design-orchestrator` | scope decisions recorded under the standing decision protocol, D-15/D-16/D-17 (2026-11-16) | yes (writes one report and at most one STATE SNAPSHOT row under Exception 1) | One plain-language door for UX/UI design work: at most four intake questions, exactly one fixed play (design from scratch; improve existing screens; audit UI consistency; hand off a design-system change), every routed design skill named in order before starting, guide steps 1-3 handed to their owners when not met, conditional-step and absent-skill handling, manual-only execution handed to the human, ONE design report plus at most one STATE SNAPSHOT row; never implements, drives a browser or captures evidence. |

### Skills (D124 — UX/UI screen composition addition)

The read-only screen-composition advisor (scope decisions recorded under the standing decision protocol, D-15/D-16/D-17, 2026-11-19; no new family; one skill added to family 14's roster). It starts only from a supplied brief plus the applicable recorded design authority, states which arrangement decision is missing, and returns ONE buildable arrangement in the conversation with the primary task, entry prominence and why, phone/desktop order, deferral and one complete interaction with return/recovery; an approved composition is reused and only the missing decision proposed. Model-invocable, model-agnostic and advisory: it never implements, approves, drives a browser, captures evidence or writes product files, and it preserves ux-design-iteration, design-system and mobile-viewport-craft ownership.

| Skill | Source | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `screen-composition-designer` | scope decisions recorded under the standing decision protocol, D-15/D-16/D-17 (2026-11-19) | yes (read-only advice in the conversation) | One buildable screen arrangement from a supplied brief + design authority: primary task, entry prominence and why, phone/desktop content and action order, deferral, one complete interaction with return/recovery, rationale against the brief; approved compositions reused; routes whole passes, iteration concepts, narrow layout defects, state matrices, token work, requirements work and all execution to their owners. |

### Skills (D12.4 — technical writing / docs engineering pack)

The 8-skill docs engineering pack (reconciliation §3 D12.4 table, built by
D25, 2026-07-07 — PART A of the D12.4+D12.7+D12.9+D14 two-PR batch):
durable documentation as its own discipline. Three seams are pinned in
trigger-evals: `adr-sequencer` EXTENDS `adr-writer` (longitudinal ADR
corpus management — composes it, does not duplicate single-record
authoring); `docs-retention-index` ↔ `skill-deprecation-planner` (DOC
lifecycle/retirement vs library-SKILL retirement — pinned both ways, the
seam `skill-deprecation-planner` already referenced as "banked, not
built"); `api-doc-generator-designer` ↔ `api-event-architect` (generated
reference vs the API contract). All 8 ship `evals/evals.json` **and**
`evals/trigger-evals.json`; all are authoring/design skills that produce
docs/plans and edit nothing → **model-invocable** (`docs-retention-index`
gates actual doc DELETION behind human approval).

| Skill | Source (D12.4 / D25) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `readme-craftsman` | reconciliation §3 D12.4 | yes | The README as entry point, not manual: first-screen what/why/who, a verified quickstart, common-case usage, and routes OUT to deeper docs; resists the kitchen sink and stays maintainable. |
| `adr-sequencer` | reconciliation §3 D12.4 | yes | Longitudinal ADR CORPUS management atop `adr-writer`: the index, status lifecycle, bidirectional superseding links, contradiction detection, new-ADR-vs-amend, append-only history (supersede, never overwrite). Composes `adr-writer` for single records. |
| `diataxis-doc-organizer` | reconciliation §3 D12.4 | yes | Organizes the whole docs SET by the four Diátaxis modes (tutorial/how-to/reference/explanation), diagnosing actual-vs-claimed mode, splitting two-job docs, cross-linking not embedding, and setting the anti-mode-bleed discipline. |
| `docs-as-code-architect` | reconciliation §3 D12.4 | yes | The docs TOOLCHAIN/pipeline: in-repo PR-reviewed docs, generator choice, per-PR previews, CI link/prose/build checks, executable-sample testing (the drift-killer), versioned publishing, URL stability. Not the content or its organization. |
| `api-doc-generator-designer` | reconciliation §3 D12.4 | yes | GENERATED API reference from the source of truth (OpenAPI/GraphQL/docstrings) with source-to-implementation validation and generated-reference alignment: the generated-vs-authored split, upstream enrichment, validated examples, versioning. Documents the contract `api-event-architect` owns. |
| `contribution-guide-author` | reconciliation §3 D12.4 | yes | The zero-to-merged CONTRIBUTING guide: verified setup, the real workflow, automated standards, honest review expectations, governance + PRIVATE security disclosure, and first-contribution on-ramps. Product-agnostic. |
| `onboarding-doc-designer` | reconciliation §3 D12.4 | yes | New-hire onboarding: the day1/week1/month1 ramp, verified setup, a mental-model orientation (not the manual), how-we-work incl. unwritten norms, a glossary + who-to-ask, an early-win first task, and a self-heal currency plan. |
| `docs-retention-index` | reconciliation §3 D12.4 | yes | The numbered DOC-lifecycle index: retention category + reason-to-keep + superseded-by + cleanup rule per doc (mirrored in frontmatter), reverse-reference sweep, staged mark→redirect→remove with human-approved deletion. DOC counterpart to `skill-deprecation-planner` (pinned both ways). |

### Skills (D12.7 — staff+ IC craft pack)

The 7-skill staff+ IC craft pack (reconciliation §3 D12.7 table, built by
D26, 2026-07-07 — PART B of the D12.4+D12.7+D12.9+D14 two-PR batch):
technical leadership without management authority. Seams pinned in
trigger-evals: `tech-spec-writer` ≠ `adr-writer` (whole design vs one
decision) ≠ `product-spec-writer`; `phased-work-handoff-designer` ≠
`ai-closeout-reporter` (one turn) ≠ `ai-sdlc-operating-model` (lifecycle);
`staff-scope-selector` ≠ `promotion-packet-writer` (future scope vs past
impact, both ways). All 7 ship both eval files; all produce specs/plans/
verdicts and edit nothing → **model-invocable**.

| Skill | Source (D12.7 / D26) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `tech-spec-writer` | reconciliation §3 D12.7 | yes | The whole-design tech spec / RFC: problem/goals/non-goals, proposed design (data model, APIs, components), alternatives, cross-cutting concerns (security/perf/observability/migration/testing), risks, sign-off. Composes `adr-writer` + `architecture-designer`. ≠ one ADR, ≠ product spec. |
| `design-review-facilitator` | reconciliation §3 D12.7 | yes | Facilitates the design review: pre-read + right reviewers, importance-first discussion, actively elicited dissent, an EXPLICIT outcome, captured decisions — countering rubber-stamp/bikeshed/HiPPO/no-decision. Reviews a design; doesn't write it. |
| `cross-team-dependency-negotiator` | reconciliation §3 D12.7 | yes | Cross-team dependencies: two-way map, early surfacing, CONCRETE commitments (deliverable+date+owner both sides), de-risking (stub/flag/parallel), honest accounting for the other team's priorities, and a pre-agreed escalation trigger. The interface contract is `api-event-architect`'s. |
| `roadmap-to-commitments-translator` | reconciliation §3 D12.7 | yes | Separates evidenced human commitments from readiness-based candidates. Capacity, dependencies and honest date ranges inform proposals; only an evidenced human decision creates a commitment. Names the not-committed gap and preserves commitments independently of planning horizons. |
| `staff-scope-selector` | reconciliation §3 D12.7 | yes | Chooses a staff+ IC's highest-leverage FUTURE scope: level-relative leverage, under-owned problems, matched to strengths, screened against the traps (only-fun/firefighting/too-narrow/invisible-glue/over-reach), with a rationale + explicit NOT-doing list. ≠ `promotion-packet-writer`. |
| `promotion-packet-writer` | reconciliation §3 D12.7 | yes | Assembles the promotion case: impact-not-activity, mapped to every rubric dimension, a sustained pattern, honest gap analysis, corroboration, committee language — no inflation. ≠ `staff-scope-selector` (future scope), ≠ `ai-closeout-reporter` (one task). |
| `phased-work-handoff-designer` | reconciliation §3 D12.7 | yes | The cross-stage handoff protocol: a decision-ID register carried across stages, per-stage changed/NOT-touched lists, proven-invocation evidence (tell-tale output), deviation flags, and a cold-start continuation contract. ≠ `ai-closeout-reporter` (one turn), ≠ `ai-sdlc-operating-model` (lifecycle). |

### Skills (D12.9 — architecture advisory pack)

The 1-skill architecture advisory pack (reconciliation §3 D12.9, added by
D20, built by D26, 2026-07-07): the architecture STYLE/paradigm advisor
that filled the gap between `architecture-designer` (concrete architecture)
and `cloud-architecture-decider` (cloud posture). Ships both eval files;
edits nothing → **model-invocable**.

| Skill | Source (D12.9 / D26) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `architecture-advisor` | reconciliation §3 D12.9 | yes | Advises the architecture STYLE (monolith/modular-monolith/microservices/event-driven/serverless/SOA/hybrid): interviews the need FIRST, relevant candidates only, case-specific tradeoffs, a clear recommendation + sensitivity; resists trend-chasing both ways (willing to say "boring modular monolith"). ≠ `architecture-designer` (concrete), `cloud-architecture-decider`, `saas-platform-architect`, `domain-modeler`. |

### Skills (D14 — framework refresh / source-currency pack)

The 3-skill framework refresh / source-currency pack (reconciliation §3 D14,
built by D26, 2026-07-07): keeping the library current with EXTERNAL truth,
distinct from D12 (breadth) and D13 (self-quality). A pipeline —
`framework-edition-tracker` (detect edition drift + delta) →
`framework-mapping-refresher` (propose the edits, human review) — plus
`source-currency-auditor` (the broad staleness sweep). NONE auto-updates:
all detect/propose/flag and hand changes to human review. All 3 ship both
eval files; all edit nothing → **model-invocable**.

| Skill | Source (D14 / D26) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `framework-edition-tracker` | reconciliation §3 D14 | yes | Tracks cited standard EDITIONS (OWASP/ISO/SOC 2/NIST): an edition register, drift detection, and a DELTA report — verify-don't-assert edition facts; reports drift, updates nothing. Feeds `framework-mapping-refresher`. ≠ broad staleness (`source-currency-auditor`). |
| `framework-mapping-refresher` | reconciliation §3 D14 | yes | Turns a verified edition delta into SPECIFIC proposed edits across affected skills/references/coverage maps, judging meaning-not-labels, surfacing new coverage GAPS, flagged for HUMAN review — never auto-applied. Downstream of `framework-edition-tracker`, upstream of `library-diff-reviewer`. |
| `source-currency-auditor` | reconciliation §3 D14 | yes | Broad citation-currency sweep: inventory external-source citations, volatility-tuned staleness thresholds, flag stale/broken/superseded with reason and load-bearing priority — flags for re-verification, verifies/changes nothing. ≠ edition tracking (`framework-edition-tracker`). |

### Skills (D28 — OWASP web-app A09/A10 gap closure)

The 2-skill OWASP Web-App Top 10:2025 gap-closure pair (the D8 audit's two
zero-coverage categories, tracked as reconciliation §3 Phase 8 backlog
items; built by D28, 2026-07-08): with these, all 10 web-app categories
have at least one owning skill — A02/A04 remain "partial" by the D8 rubric.
Both ship both eval files; both edit nothing → **model-invocable**.

| Skill | Source (D8 backlog / D28) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `security-logging-alerting-architect` | reconciliation §3 Phase 8 backlog (D8) | yes | Designs the security-event DETECTION and ALERTING layer (closes OWASP A09:2025): the detection coverage map (which security events must be logged, with detectable fields), alert-vs-ticket rules with baseline-justified thresholds + bounded noise control, and response wiring (owner, severity, escalation, runbook link) with coverage tests and an honest blind-spot register. ≠ `audit-log-architect` (records, never detects/alerts), `observability-operator` (implements the alert config), `slo-reliability-architect` (reliability paging), `incident-response-runbook` (the playbook AFTER the alert). |
| `error-handling-security-reviewer` | reconciliation §3 Phase 8 backlog (D8) | yes | Reviews error/exception handling through the security lens (closes OWASP A10:2025): fail-closed defaults, error-path authorization, exception-driven logic bypass, leak-free error responses — file:line findings with concrete failure scenarios and a fail-closed matrix; recommends fixes, never applies them. ≠ `security-pr-reviewer` (broad diff gate), `appsec-implementer` (builds the fix), `static-analysis-reviewer` (judges scanner output), `error-taxonomy-designer` (the error MODEL vs the security of its handling). |

Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`.

### Skills (D31 — SaaS architecture depth, D12.11 strong cluster)

The 10-skill D12.11 STRONG cluster (reconciliation §3 D12.11; built by D31,
2026-07-08), scheduled ahead of the D12.10 SAST/DAST pack. Net-new
architecture-depth surfaces for a multi-tenant SaaS from a read-only audit of
production SaaS patterns. All are design/review skills editing nothing →
**model-invocable**; the three that can touch live systems
(`command-gateway-architect`, `synthetic-monitoring-architect`,
`offline-first-sync-architect`) carry Stop Conditions forbidding execution
against production without human approval. `usage-metering-and-cost-attribution-pipeline-designer`
resolved **STANDALONE** (not an extension of `saas-cost-architect`). The 4
low-priority D12.11 candidates were the deferred Build B, since built by D32
(below). All ship both eval files.

| Skill | Source (D12.11 / D31) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `command-gateway-architect` | reconciliation §3 D12.11 + **#17/#144 (D79; idempotency extension)** | yes | The single server-mediated write path (command bus): command registry + fixed per-command pipeline (validate → authenticate actor from token → authorize → server-derive tenant scope from trusted rows → idempotency → execute → emit audit+events → safe error envelope) + the no-direct-client-writes invariant (datastore backstop). Idempotency states the different-payload and in-flight outcomes, not just the happy replay. ≠ `api-event-architect` (external contract), `authorization-matrix-designer` (the policy it ENFORCES), `audit-log-architect` (record schema it emits into), `streaming-event-architect` (event transport). |
| `realtime-subscription-architect` | reconciliation §3 D12.11 | yes | Live client delivery (WS/SSE/DB-change/presence): server-derived channel keys, authorize-at-subscribe-time re-checked as authority changes (per-tenant AND per-user leak boundary), cross-node fan-out, stateful-connection scaling + drain, backpressure, reconnect/replay, presence. ≠ `streaming-event-architect` (internal backbone), `api-event-architect` (webhooks), `offline-first-sync-architect` (offline sync — in-batch seam), `notification-webhook-ux-designer` (UX). |
| `background-job-orchestration-architect` | reconciliation §3 D12.11 | yes | The async job/worker EXECUTION model: worker pools, cron with overlap/missed-run policy, job idempotency + resumability/checkpointing, retry/backoff + poison classifier, DLQ with owner, visibility timeouts, per-tenant fairness. ≠ `streaming-event-architect` (transport vs execution — hard pin), `performance-test-harness`/`load-test-planner` (measure it), `command-gateway-architect` (synchronous protected write). |
| `horizontal-scalability-reviewer` | reconciliation §3 D12.11 | yes | Can-it-scale-out review: statelessness/session externalization, connection-ceiling math, sticky-session / in-process-singleton / local-cache / run-N-times / local-filesystem smells, autoscaling + LB + graceful drain — ranked readiness verdict. ≠ `slo-reliability-architect` (sets targets), `latency-budget-architect` (latency allocation), `caching-strategy-designer` (cache design). |
| `search-architecture-designer` | reconciliation §3 D12.11 | yes | Keyword/faceted search: in-DB full-text (tsvector/pg_trgm) vs engine, indexing pipeline + honest freshness lag, ranking, the query-side AND index-side per-tenant isolation boundary (fail-closed, negative-tested), faceting/pagination seam. ≠ `retrieval-engineering-designer` (semantic/vector retrieval quality), `rag-security-architect` (semantic/vector security), `multi-tenant-data-architect` (base tenancy), `pagination-cursor-designer` (cursor mechanics). |
| `file-upload-storage-architect` | reconciliation §3 D12.11 | yes | File/object storage + upload: direct-vs-proxied, one-verb/one-key short-expiry signed URLs, tenant-prefixed server-derived keys, magic-byte content validation, malware scan before serve, off-request derivatives, retention/lifecycle, CDN, safe serving (no stored XSS). ≠ `pii-lifecycle-designer` (personal-data lifecycle of contents), `rls-policy-auditor` (audits supplied DATABASE RLS policies governing object metadata/access; bucket permissions, public serving, and signed-URL enforcement unverified unless separately scoped). |
| `usage-metering-and-cost-attribution-pipeline-designer` | reconciliation §3 D12.11 — **resolved STANDALONE (D31)** | yes | The metering→pricing→rollup→reconciliation DATA PIPELINE: billing-safe metadata-only event table, time-bounded rate cards, idempotent cost entries (safe under replay), additive reconstructable rollups, budgets/alerts/forecast, invoice reconciliation, correction handling. ≠ `saas-cost-architect` (unit-economics cost MODEL — closest neighbor, hard pin), `ai-cost-guardrail-designer` (AI spend enforcement), `operational-vs-analytical-splitter` (rollup placement). |
| `synthetic-monitoring-architect` | reconciliation §3 D12.11 | yes | Black-box PRODUCTION monitoring: incident-value probe catalog (journey/dependency/heartbeat), a HARD prod-safety contract (no mutation, ring-fenced synthetic accounts, no fixture leak, cleanup), synthetic SLIs feeding SLOs, sustained-failure alerting. DESIGNS probes; does not run them against prod. ≠ `performance-test-harness`/`load-test-planner` (pre-release), `playwright-e2e-engineer` (CI E2E), `slo-reliability-architect` (targets), `observability-operator` (white-box). |
| `offline-first-sync-architect` | reconciliation §3 D12.11 | yes | The client OFFLINE data layer: durable ordered write queue with client-id idempotency, optimistic apply + rollback on reject, version-based conflict detection + eyes-open resolution (LWW/merge/CRDT/manual — refuses silent data loss), background sync (dedup), reconciliation integrity. ≠ `edge-state-ux-designer` (UX states), `caching-strategy-designer` (server cache), `realtime-subscription-architect` (live online push — in-batch seam). |
| `admin-console-architect` | reconciliation §3 D12.11 (HIGH/pull-forward) | yes | The internal ops/support/superadmin CONSOLE: least-privilege tiers, audited-by-construction cross-tenant access (reads too), bounded/marked/consented/time-boxed impersonation, break-glass elevation (approved, auto-expiring), gated + reversible control-plane actions. ≠ `authorization-matrix-designer` (the policy it ENFORCES), `observability-operator` (telemetry vs action surface), `agent-authorization-matrix` (AI-agent vs human), `incident-response-runbook` (the playbook it serves). |

### Skills (D32 — SaaS architecture depth, D12.11 low-priority set)

The 4-skill D12.11 LOW-PRIORITY set (reconciliation §3 D12.11; built by D32,
2026-07-08) — the deferred Build B, completing the D12.11 pack (all 14
candidates resolved: 10 strong D31 + 4 low-priority D32). These are
scale-stage or possibly-extension surfaces. Two carried a
standalone-vs-extension flag resolved at build time: `intra-tenant-scope-architect`
and `share-link-access-architect` both shipped **STANDALONE** (each ~60%
distinct from its candidate parent). All are design/review skills editing
nothing → **model-invocable**; the three that DESIGN a production-reshaping
change (`cell-based-architecture-designer` cell migration/rebalancing,
`data-partitioning-sharding-strategist` reshard, `intra-tenant-scope-architect`
add-a-scope-axis migration) carry Stop Conditions forbidding execution against
production without human approval. All ship both eval files.

| Skill | Source (D12.11 / D32) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `cell-based-architecture-designer` | reconciliation §3 D12.11 (LOW) | yes | Cell (blast-radius) partitioning: a self-contained full-stack cell per tenant-subset, tenant→cell mapping + placement, a THIN cell-router, cell-by-cell deploy/canary, global-concern enumeration, migration/rebalancing (designed, not run). SCALE-STAGE — tests the premise first and recommends NOT adopting cells when a cheaper lever suffices. ≠ `saas-platform-architect` (per-component pooled/siloed isolation, not whole-stack cells), `architecture-advisor` (the style choice, whose menu omits cells), `agent-containment-reviewer` (agent blast radius, not infra cells). |
| `data-partitioning-sharding-strategist` | reconciliation §3 D12.11 (LOW) | yes | OLTP partitioning/sharding for WRITE/size scale: shard-key selection (tenant_id + its hot-tenant limit), range/hash/list partitioning, cross-shard cost, reshard/rebalance runbook (designed, not run) — gated behind DON'T-SHARD-PREMATURELY (single well-indexed primary + replicas first; shard only on evidenced ceiling). ≠ `multi-tenant-data-architect` (isolation scoping, not throughput), `warehouse-lake-architect` (analytical partitioning), `operational-vs-analytical-splitter` (what leaves the OLTP store). |
| `intra-tenant-scope-architect` | reconciliation §3 D12.11 (LOW/flag) — **resolved STANDALONE (D32)** | yes | A second mandatory scoping axis BELOW the tenant (site/region/org-unit): per-user scope-grant model, the composite tenant+scope row-filter predicate on every scoped table, scope-restricted vs tenant-wide roles, server-derived propagation through app+edge, live add-axis migration (designed, not run). ≠ `tenant-modeler` (tenant semantics/hierarchy — a child tenant is a separate boundary), `multi-tenant-data-architect` (the tenant_id storage axis this presupposes), `authorization-matrix-designer` (roles×permissions vs a row-filter dimension), `command-gateway-architect` (execute-time write scope vs the standing read-side axis). |
| `share-link-access-architect` | reconciliation §3 D12.11 (LOW/flag) — **resolved STANDALONE (D32)** | yes | Guest/public share-link (bearer-capability) access: opaque high-entropy expiring revocable tokens, per-link scope (one resource, one permission), ephemeral guest sessions (not memberships), optional password/OTP gate, enumeration/abuse defense (no existence oracle), audit — the link exposes exactly its resource, never a hole into the tenant. ≠ `authorization-matrix-designer` (member RBAC + impersonation, not anyone-with-the-link), `api-event-architect` (machine API credentials / webhook signing). |

### Skills (D44 — Security scanning & orchestration pack, D12.10)

The 3-skill D12.10 pack (reconciliation §3 D12.10 / D27; built by D44,
2026-07-16) — the LAST banked capability (banked D27, deferred until after the
D33 library-wide `skill-quality-reviewer` sweep). The library's existing
security skills are JUDGMENT skills — `static-analysis-reviewer` triages the
findings it is handed, `supply-chain-security-reviewer` covers deps/provenance —
but nothing ORCHESTRATED the scanning itself: running a SAST suite, dynamic
testing a running app, or aggregating a whole-repo scan into one report. This
pack fills that gap with one hard seam: **orchestrate-and-report,
human-approves-action** — these skills RUN and AGGREGATE scans and NEVER fix,
act on, or triage findings; the finding TRIAGE is yielded to
`static-analysis-reviewer` (mandatory in the two static skills) and the DAST
authorization to `human-approval-boundary`. Fail-closed throughout: a
scanner/probe that errors, times out, or can't reach its target is a REPORTED
GAP, never a silent pass — *a scan that cannot run is not a clean scan.*
Product-agnostic (scanner CATEGORIES — SAST/DAST/SCA/secret/IaC — not named
vendors). The in-batch `security-scan-orchestrator` ↔ `sast-orchestration-designer`
seam is pinned both ways. All three DESIGN/orchestrate (no autonomous action) →
**model-invocable**; all ship both eval files.

| Skill | Source (D12.10 / D44) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `security-scan-orchestrator` | reconciliation §3 D12.10 (D27) | yes | Orchestrate a WHOLE-REPO scan and aggregate it into ONE prioritized report: scan-scope definition, tool-agnostic coordination of the static suite (SAST + dependency/SCA + secret + IaC/config), normalization + cross-tool dedup into one finding schema, severity aggregation onto one scale, and an explicit coverage/GAP account. RUNS and AGGREGATES; never fixes/PRs/configures — every action is the human's. Yields finding TRIAGE to `static-analysis-reviewer` and dependency/provenance JUDGMENT to `supply-chain-security-reviewer` (orchestrates the dep-scan RUN, not the judgment). Fail-closed: a scanner that can't run is a GAP, not a clean pass. ≠ `sast-orchestration-designer` (in-batch: the SAST run it aggregates), `dast-safety-harness-designer` (dynamic vs static), `ci-pipeline-architect` (pipeline vs scan contract). |
| `sast-orchestration-designer` | reconciliation §3 D12.10 (D27) | yes | Design HOW a SAST suite is RUN: category-level analyzer selection (not a vendor), ruleset/config versioned in-repo, baseline + diff-scanning (gate NEW-since-baseline on PRs vs full scans on a cadence), incremental-vs-full strategy on the CI latency budget, a GOVERNED false-positive suppression list (rationale/owner/date/review — never silent inline muting), and fail-closed CI integration. Designs the RUN that PRODUCES findings; the INTERPRETATION (TP/FP, ranking, the suppression VERDICT) is `static-analysis-reviewer`'s (yield). Feeds `security-scan-orchestrator` (in-batch, both ways). ≠ `supply-chain-security-reviewer` (SCA vs SAST). |
| `dast-safety-harness-designer` | reconciliation §3 D12.10 (D27) | yes | Design a SAFE dynamic (running-app) DAST harness — the safety harness IS the deliverable: EXPLICIT WRITTEN AUTHORIZATION before any run (scope/target/window/blast-radius recorded — composes `human-approval-boundary`, classified via `change-classification-gate`), staging-only unless prod is explicitly authorized, rate/impact limits with an abort condition (no self-DoS), no destructive/state-mutating probes without separate sign-off, data-handling for surfaced secrets/PII, and the run/result contract. Fail-closed: no authorization → no run. NOT a pen-test playbook and enumerates no exploits (out of scope); WHAT to test → `threat-modeler`. ≠ `multi-tenant-security-tester` (tenant-isolation testing). |

### Skills (D46 — Authority invalidation & propagation)

The 1-skill D46 build (reconciliation §5 D46; built 2026-07-18 from a
twice-independently-verified read-only discovery) — the symptom-layer owner
of the "change didn't take effect" access-bug class. The discovery's finding:
the MECHANISM existed as islands across ≥8 skills, but no skill triggered on
the symptom as the victim experiences it ("I removed her but she can still
see everything" — zero trigger-surface hits corpus-wide), and three content
blocks existed nowhere: JWT/token-claims staleness (short-TTL+refresh vs
session-version/epoch vs denylist, with the stateless-token latency truth),
client-side state/data-cache purge (on authority-change AND logout, incl.
the next-user-on-shared-device leak), and the cross-surface verify battery
for the CHANGED principal (the app-layer testers only probe cross-tenant,
never the formerly-authorized actor). The hard seam: **compose, never
restate** (the D38 `project-orchestrator` pattern) — cache mechanics stay
with `caching-strategy-designer` (its authorization-caching Safety Rule is
cited, never re-approved), mid-connection teardown with
`realtime-subscription-architect`, plan resolution with
`plan-entitlement-architect`, link revocation with
`share-link-access-architect`, policy SQL with `rls-policy-auditor`, custody
implementation with `secrets-identity-hardener` (manual-only), the generic
method with `systematic-debugger`; never-worked access routes to the
correctness owners via the discriminator *"did it behave correctly before
the change?"*. Design/diagnosis only, edits nothing and executes no purges
→ **model-invocable**; ships both eval files.

| Skill | Source (D46) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `authority-invalidation-architect` | reconciliation §5 D46 (stale-authority discovery, independently verified twice) | yes | The "change didn't take effect" access-bug class: a removed user still sees data, a revoked role still works, logout doesn't end the session, a plan change shows the old tier, a deleted item stays visible. CHANGE → PROPAGATE → VERIFY: classify the change (deny direction first), inventory the eleven surfaces where old authority survives (server sessions, JWT/token claims, client stores/data caches, server/CDN caches, in-process/distributed server caches, DB session context, realtime subscriptions, share links, entitlements, search indexes, signed URLs), locate the holder by its diagnostic tell ("works in incognito" → client copy; "fixes at a fixed interval" → token TTL), state an owner-confirmed revocation-latency bound, design invalidation per surface (owned: token policy, server-session invalidation, client purge; composed: the mechanism owners), and verify with the deny-direction-first battery for the CHANGED principal. ≠ `caching-strategy-designer` (designing a cache), `authorization-matrix-designer` (the matrix; never-worked access), `rls-policy-auditor` (policy SQL), `realtime-subscription-architect` (cross-tenant channel leaks), `systematic-debugger` (no authority-change shape). |

### Skills (D47 — Superadmin observability console design)

The 1-skill D47 build (reconciliation §5 D47; built 2026-07-18 from a
read-only discovery mining three production multi-tenant implementations
that independently converged on the same read-security core) — the
cross-tenant superadmin OBSERVABILITY/monitoring console DESIGN owner,
joining roster family 18 (SaaS architecture depth — strong cluster, beside
its acting-surface sibling `admin-console-architect`). The discovery's
finding: the library draws the seeing/acting seam and leaves the seeing
side unowned — `admin-console-architect` explicitly punts "dashboards,
metrics, traces, logs to SEE system state" to `observability-operator`, but
that is a stack OPERATOR (wires Grafana-class backends,
manual-invocation-only, designs no in-product console), and
`slo-reliability-architect` only decides what pages — a three-way pointer
with no owner. The skill owns: the layered panel IA with restraint (one
health answer first, grouped drill-downs, escalation badges on collapsed
groups), the cross-tenant READ-security model (dedicated deny-all-RLS
platform-admin registry with grant provenance and no self-service grant,
three-layer server-side re-check off one SECURITY-DEFINER membership
function, read-only-by-default with privileged-write-only telemetry,
denied-access-as-metric, break-glass CONTENT reveal with five checkable
properties, two caller lanes with narrowing-only destructive filters), the
server-shaped read model with its split-when-oversized tradeoff, honest-gap
typing (`wired: false` + a known-gaps page), the DB/query-performance panel
spec (the most commonly missing panel, its two honest limits stated), and
posture-as-verification-results with the DB self-monitoring caveat named.
The hard seam: **compose, never restate** — every panel names its feed
owner (`slo-reliability-architect`, `audit-log-architect`,
`security-logging-alerting-architect`, `synthetic-monitoring-architect`,
`usage-metering-and-cost-attribution-pipeline-designer`,
`ai-cost-guardrail-designer`, `product-analytics-instrumenter`,
`incident-response-runbook`, `authorization-matrix-designer`, plus the
RLS/tenancy verification cluster for isolation-scan panels); the two
break-glass clauses (this skill's CONTENT reveal in the read path vs
`admin-console-architect`'s ELEVATION to act) are stated as complementary,
not duplicative. Design-only, edits no live config and grants no access →
**model-invocable**; ships both eval files.

| Skill | Source (D47) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `superadmin-observability-console-designer` | reconciliation §5 D47 (superadmin-console discovery) | yes | Design the cross-tenant superadmin observability/monitoring console — the surface operators use to SEE platform health (signups, DB health, security, audits, cost, incidents) across every tenant. Read-security model FIRST (deny-all-RLS platform-admin registry with grant provenance, no self-service grant, three-layer server-side re-check, read-only-by-default with privileged-write-only telemetry, denied-access-as-metric, break-glass CONTENT reveal), then the layered IA with restraint (one health answer first), the server-shaped read model, per-panel `{feed-owner, read-scope, wired?}` typing with a known-gaps page, the DB/query-perf panel spec, and posture-as-verification-results with the DB self-monitoring caveat. ≠ `admin-console-architect` (cross-tenant ACTIONS/impersonation/break-glass ELEVATION — seeing is not acting), `observability-operator` (wires/operates the telemetry backend), `slo-reliability-architect` (what pages), `audit-log-architect` (the audit substrate), `security-logging-alerting-architect` (detection coverage), `synthetic-monitoring-architect` (the probes), `usage-metering-and-cost-attribution-pipeline-designer` (the metering ETL), `authorization-matrix-designer` (the authz policy). |

---
## Backlog by phase (reconciled)

The v4 phase structure is canonical. Each phase's first-pass skills are listed; see the
reconciliation doc §3 for merge/move notes and the per-phase "expansion backlog."

### Phase 1 — AI operating-discipline pack (P0)
✅ **Implemented** — all 8 skills moved to [Implemented → Skills](#skills-phase-1--operating-discipline-pack) above.
Source: [`docs/skills/08-ai-era-sdlc-agent-ops.md`](skills/08-ai-era-sdlc-agent-ops.md).

### Phase 1.5 — AI-SDLC governance completion (P0/P1)
✅ **Implemented** — 4 skills (roadmap #261/#268/#279/#280) moved to
[Implemented → Skills (Phase 1.5)](#skills-phase-15--ai-sdlc-governance-completion)
above, completing the category-08 governance layer Phase 1 started.
Source: [`docs/skills/08-ai-era-sdlc-agent-ops.md`](skills/08-ai-era-sdlc-agent-ops.md).
Owner decision D69 (2026-09-28) resolved the remaining cat-08 items: #266 AI Task
Decomposition is built as `ai-task-decomposer` (listed in the Phase 1.5 table above);
#267 Prompt-to-Diff Traceability and #273 AI Work Evidence Pack merged into
`ai-closeout-reporter` as its per-deliverable trace (PR #511); #277 AI Code Review
Protocol merged into `code-reviewer` (PR #515); and #278 AI Pair Engineering Protocol is
dropped as covered by `ai-sdlc-operating-model` and the skills its stage map names. See
the [AI-SDLC batch proposal](roadmaps/ai-sdlc-skill-batch-proposal.md).

### Phase 2 — Core architecture & engineering (P0)
✅ **Implemented** — all 10 first-pass skills moved to
[Implemented → Skills (Phase 2)](#skills-phase-2--core-architecture--engineering-pack) above.
Source: [`docs/skills/01-software-architecture-engineering.md`](skills/01-software-architecture-engineering.md),
[`04-backend-api-data-engineering.md`](skills/04-backend-api-data-engineering.md).
The Phase 2 **expansion backlog** (reconciliation §3: `api-contract-designer` —
**✅ built (D79, 2026-10-10) as the #9 extension of `api-event-architect`**,
`idempotency-first-designer` — **✅ built (D79, 2026-10-10) as the #17/#144
extension of `command-gateway-architect` + `product-spec-writer`**,
`operational-runbook-author` — **dropped (D80, 2026-10-10)**: covered by
`incident-response-runbook`, `rollback-runbook-author`,
`data-migration-runbook-author`, `gated-deployment-prompt-template`,
`onboarding-doc-designer`,
`system-context-mapper` — **dropped (D80, 2026-10-10)**: covered by
`architecture-designer` + `threat-modeler`,
`bounded-context-identifier` — **dropped (D80, 2026-10-10)**: covered by
`domain-modeler` step 4,
`dependency-direction-guard`,
`refactor-safety-planner`) remains backlog, built in Phase 8 batches — **except
`validation-boundary-designer` and `observability-by-design`, ✅ built by D77
(2026-10-10) and moved to
[Implemented → Skills (Phase 2)](#skills-phase-2--core-architecture--engineering-pack)
above.**

### Phase 3 — SaaS & tenant isolation (P0/P1)
✅ **Implemented** — all 9 first-pass skills (plus `feature-flag-architect`, D64) moved to
[Implemented → Skills (Phase 3)](#skills-phase-3--saas--tenant-isolation-pack) above.
Source: [`docs/skills/02-saas-platform-architecture.md`](skills/02-saas-platform-architecture.md).
Reconciliation §3 merges: `rls-policy-author` / `rls-negative-test-designer` were
**delivered in Phase 4** through `rls-policy-auditor`; the Phase 3 **expansion
backlog** (`tenant-provisioning-designer` — **✅ built (D81, 2026-10-10)**,
`membership-invitation-designer` — **✅ built (D81, 2026-10-10)**,
`role-permission-architect` — **✅ built (D78, 2026-10-10) as the #59
extension of `authorization-matrix-designer`**, `security-impact-note-author`)
remains backlog, built in Phase 8 batches.

### Phase 4 — Security, RLS & supply chain (P0/P1)
✅ **Implemented** — all 9 first-pass skills moved to
[Implemented → Skills (Phase 4)](#skills-phase-4--security-rls--supply-chain-pack) above.
Source: [`docs/skills/03-saas-security-rls.md`](skills/03-saas-security-rls.md).
Reconciliation §3 merge: the execution-plan `rls-policy-author` and
`rls-negative-test-designer` are merged into `rls-policy-auditor` (no separate skills).
The Phase 4 **expansion backlog** (the remaining cat-03 rows: authentication/session
review, CSRF/XSS/SQLi deep-dives, storage-policy review, webhook security, rate-limit
design, logging redaction, compliance-evidence mapping, privacy-by-design, security-drift
detection, security-impact-note authoring) remains backlog, built in Phase 8 batches.

### Phase 5 — QA, E2E, manual QA & evidence (P0/P1)
✅ **Implemented** — all 13 canonical first-pass skills PLUS 3 pulled forward from the
QA backlog (`integration-test-designer` #184, `api-contract-test-designer` #185,
`accessibility-test-harness` #204) moved to
[Implemented → Skills (Phase 5)](#skills-phase-5--qa-e2e-manual-qa--evidence-pack) above.
Source: [`docs/skills/06-qa-test-engineering.md`](skills/06-qa-test-engineering.md),
[`05-frontend-ux-engineering.md`](skills/05-frontend-ux-engineering.md).
Per reconciliation §3, the Phase 5 **expansion backlog** (`e2e-test-architect` —
**dropped (D80, 2026-10-10)**: covered by the `qa-strategy-architect` +
`test-plan-designer` + `qa-automation-architect` + `regression-suite-curator` +
`test-data-architect` + `playwright-e2e-engineer` composition,
`qa-closeout-reporter` — **dropped (D80, 2026-10-10)**: covered by
`ai-closeout-reporter` + `release-readiness-reviewer` (the dropped candidate itself
overlaps the shipped `ai-closeout-reporter` + `screenshot-evidence-planner`) — plus the remaining cat-06 rows)
remains backlog, built in Phase 8 batches (`acceptance-criteria-tester` left it when D68
built it as `acceptance-criteria-reviewer`, narrowed to #226, and #198 left it as
`test-tenant-provisioner`) — **except the Tier 1 headline pair
`performance-test-harness` + `load-test-planner` (#205/#206), ✅ built by D23
(2026-07-07) as two skills and moved to
[Implemented → Skills (D10 Tier 1)](#skills-d10-tier-1--performanceload-validation)
above.**
The Tier 2 second-wave trio also left it when D75 (2026-10-09) built them:
`visual-regression-test-designer` (#203, same name), `exploratory-testing-charter`
(#228, built as `exploratory-charter-designer`), and `mobile-viewport-qa` (#230,
built as `mobile-journey-test-designer`). `role-based-qa-matrix` (#229) left it
when D76 (2026-10-10) built it, narrowed as `role-coverage-test-designer`.

### Phase 6 — Cloud, DevOps, reliability & release (P1)
✅ **Implemented** — all 10 first-pass skills moved to
[Implemented → Skills (Phase 6)](#skills-phase-6--cloud-devops-reliability--release-pack) above.
Source: [`docs/skills/07-devops-release-reliability.md`](skills/07-devops-release-reliability.md)
plus [historical master prompt, section 8](prompts/claude-skills-master-generation-prompts-v4.md) for the three cloud skills.
Reconciliation §3 merge: `rollback-strategy-designer` is merged into
`rollback-runbook-author` (no separate skill), and `migration-deployment-runbook`
(#254) is merged into `data-migration-runbook-author` as an extension (D71,
2026-09-28; no separate skill). The Phase 6 **expansion backlog**
(`cloud-security-baseline-reviewer`, `resilience-architecture-reviewer`,
`environment-parity-reviewer`, `database-backup-verifier`) is now fully built:
D71 built all four -- `database-backup-verifier` (#253), and
`resilience-architecture-reviewer`, `cloud-security-baseline-reviewer` and
`environment-parity-reviewer` (#244, with #246 folded in) -- and moved them to
[Implemented → Skills (Phase 6)](#skills-phase-6--cloud-devops-reliability--release-pack) above.

> Note: `release-readiness-reviewer` and `full-codebase-auditor` exist as **subagents**
> (review lens) and also as **skills** (procedure) — `full-codebase-auditor` skill shipped
> in Phase 2; `release-readiness-reviewer` skill shipped here in Phase 6. Different
> namespaces (`.claude/agents/` vs `.claude/skills/`); the agent composes the skill.

### Phase 7 — AI security & LLM systems (P1)
✅ **Implemented** — all 14 skills (v4's 10 + 4 OWASP LLM Top 10 gap additions,
D6) moved to
[Implemented → Skills (Phase 7)](#skills-phase-7--ai-security--llm-systems-pack)
above. Source: [`docs/skills/09-ai-software-engineering.md`](skills/09-ai-software-engineering.md)
and the reconciliation doc §3 Phase 7 coverage map (D6).
Per D6: **LLM04** (2026 ID; D6 cited LLM03:2025) is extend-existing — the shipped Phase 4
`supply-chain-security-reviewer` was extended (scoped diff) to the AI/ML supply
chain (models, datasets, fine-tuning adapters); **LLM06** (2026 ID; D6 cited LLM10:2025) DoS/denial-of-wallet
is baked into `ai-cost-guardrail-designer`; and `ai-evaluation-harness` absorbs
the AI security test harness (no separate `ai-security-test-harness`). The
Phase 7 **expansion backlog** is settled by owner decision D70 (2026-09-28):
`ai-provider-adapter-designer` (#282) merged into `ai-router-architect` and
`prompt-contract-designer` (#283) into `model-context-designer` as
extensions; D70 built `ai-human-in-the-loop-designer`
(#285 with #286) and folded `ai-autonomy-boundary-designer` (#287) into it
as its first workflow step; it dropped `ai-feature-kill-switch-designer`
(#299) as already covered by `ai-router-architect`, with
`ai-cost-guardrail-designer`, `agent-containment-reviewer` (its agentic
slice) and the feature-flag pair. Phase 7.5 (agentic AI security, D7) is
implemented below; the Compliance & Governance batch (D9) follows it.

### Phase 7.5 — Agentic AI security (P1)
✅ **Implemented** — all 6 new skills + 3 extensions (OWASP Agentic Top 10,
D7) moved to
[Implemented → Skills (Phase 7.5)](#skills-phase-75--agentic-ai-security-pack)
above. Source: the reconciliation doc §3 Phase 7.5 coverage map (D7),
anchored to the OWASP Top 10 for Agentic Applications (2026), ASI01–ASI10.
Edition anchors last checked 2026-09-26; re-check with `framework-edition-tracker`.
Per D7: **ASI08 + ASI10 merged** into `agent-containment-reviewer`;
**ASI02/ASI05** extend Phase 7 `agent-tool-safety-guard` and
`llm-output-safety-reviewer` (scoped diffs); **ASI04** extends Phase 4
`supply-chain-security-reviewer` again after the D6/LLM04 extension. The
Compliance & Governance batch (D9) is implemented below.

### Compliance & Governance batch (D9)
✅ **Implemented** — all 9 skills moved to
[Implemented → Skills (Compliance & Governance batch)](#skills-compliance--governance-batch--d9)
above. Source: the reconciliation doc §3 "Compliance & Governance batch"
subsection + D9 in §5, including every per-source verification flag.
Architecture per D9: one shared control foundation
(`compliance-control-foundation`, `compliance-evidence-collector`,
`statement-of-applicability-author`) + framework projections
(`iso-27001-isms-architect`, `iso-42001-aims-architect`,
`soc2-trust-criteria-mapper`) + cross-cutting (`multi-framework-crosswalk`,
`compliance-gap-auditor`, `ai-lifecycle-risk-manager`) — the 9 reconciled
candidates, already merged, NOT split into per-framework variants. The
batch maps controls that largely already exist (Phases 3/4, the Phase 5
evidence pack, Phase 1.5 + Phase 7 AI governance) and produces
auditor-grade evidence on top.

### D13 — Library meta / self-application (fully implemented)
All 5 skills ✅ **implemented** — `skill-quality-reviewer` (D18), then
`library-diff-reviewer`, `eval-runner-designer`, `skill-usage-instrumenter`,
and `skill-deprecation-planner` (D22, 2026-07-07, completing the scope) —
moved to
[Implemented → Skills (D13)](#skills-d13--library-meta--self-application)
above. Source: the reconciliation doc §3 D13 subsection + D13/D18/D22 in §5.

### D12.8 — Operational workflow patterns (evidence-extracted; implemented)
All 10 skills ✅ **implemented** (D21, 2026-07-07) — moved to
[Implemented → Skills (D12.8)](#skills-d128--operational-workflow-patterns-pack)
above: the concrete rules of the Zero Trust AI Engineering Discipline (D16).
Source: the reconciliation doc §3 D12.8 subsection (banked by D15) and
[`docs/research/aegis-workflow-extraction-report.md`](research/aegis-workflow-extraction-report.md).
`docs-retention-index` shipped separately under D12.4 / D25; the D15 enrichment
deltas for shipped skills remain recorded in reconciliation §3 — neither belongs
to the D12.8 pack.

### D12.1 + D12.3 — Data engineering & performance engineering (implemented)
All 13 skills ✅ **implemented** (D23, 2026-07-07) — moved to
[Implemented → Skills (D12.1)](#skills-d121--data-engineering-pack) and
[Implemented → Skills (D12.3)](#skills-d123--performance-engineering-pack)
above. Source: the reconciliation doc §3 D12 candidate-pack table (banked by
D12) + D23 in §5.

### D12.2 / D12.4 / D12.5 / D12.6 / D12.7 — implemented follow-on packs

These five packs are shipped, not remaining candidates (status reconciled
2026-09-12 against their implemented sections and skill directories):

| Pack | Delivered | Completion record |
| --- | ---: | --- |
| [D12.2 product craft](#skills-d122--product-engineering-craft-pack) | 5 skills | D24 |
| [D12.4 documentation engineering](#skills-d124--technical-writing--docs-engineering-pack) | 8 skills, including `docs-retention-index` | D25 |
| [D12.5 PM interface](#skills-d125--pm--product-engineering-interface-pack) | 6 skills | D24 |
| [D12.6 growth/analytics](#skills-d126--growth--analytics-engineering-pack) | 4 skills | D24 |
| [D12.7 staff+ craft](#skills-d127--staff-ic-craft-pack) | 7 skills | D26 |

The original capability roadmap still needs mapping for renamed, combined and
partially covered capabilities; its remaining count is not `300 - shipped skills`.

### Phase 8 — Backlog expansion (P2)
Remaining roadmap skills, generated in validated batches of ≤20 (see reconciliation §4.1).
The two D8-audit backlog items (`security-logging-alerting-architect`,
`error-handling-security-reviewer`) are ✅ **built** (D28, 2026-07-08) and moved to
[Implemented → Skills (D28)](#skills-d28--owasp-web-app-a09a10-gap-closure) above.

---

## Capability map (300+ target backlog)

The strategic backlog the library was audited against lives in
[`docs/300-repeatable-software-saas-skills-roadmap.md`](300-repeatable-software-saas-skills-roadmap.md)
— the original 300. Per the D12 standing rule the library is NOT capped at 300 skills: this
is a 300+ target backlog, and skills ship on demand and framework coverage, not count:

| Category | Count | Document |
| --- | ---: | --- |
| Software Architecture & Engineering | 55 | [`01`](skills/01-software-architecture-engineering.md) |
| SaaS Platform Architecture | 35 | [`02`](skills/02-saas-platform-architecture.md) |
| SaaS Security, Multi-Tenancy & RLS | 40 | [`03`](skills/03-saas-security-rls.md) |
| Backend, API & Data Engineering | 30 | [`04`](skills/04-backend-api-data-engineering.md) |
| Frontend & UX Engineering | 20 | [`05`](skills/05-frontend-ux-engineering.md) |
| QA, Test Architecture & Validation | 55 | [`06`](skills/06-qa-test-engineering.md) |
| DevOps, Release & Reliability | 25 | [`07`](skills/07-devops-release-reliability.md) |
| AI-Era SDLC & Agent Operating Discipline | 20 | [`08`](skills/08-ai-era-sdlc-agent-ops.md) |
| AI Software Engineering & LLM Systems | 20 | [`09`](skills/09-ai-software-engineering.md) |
| **Total** | **300** | |

---

## Evals & validation note

Every implemented skill must ship `evals/evals.json` (and `evals/trigger-evals.json` when its
trigger overlaps another skill). The [offline runner core and non-live Scenario A
grading stack](roadmaps/behavioral-eval-runner-backlog.md) — Scenario A being the clean
"simple minimum viable product" acceptance flow through the beginner front door, defined
in the [Scenario A runbook](acceptance/scenario-a-runbook.md) — are implemented
(Behavioral Eval Runner work packages WP-2B-1 and WP-2B-2); D3's original "no runner yet" statement is historical.
Measured calibration and live corpus execution remain unfinished. Authored eval
definitions and structural validation are not evidence that those evals passed
live. Run `python scripts/validate-skills.py` before every commit that touches
`.claude/skills/`.

Permanent [Linux and Windows offline CI](offline-ci.md) runs the runner's
regression suite and acceptance checks. PR #88's calibration controls and PR #90's
approval-grader corrections are implemented; these offline checks do not close
measured calibration, live execution or WP-2B-7's behavioral advisory lane.


## Layer 2 addition (2026-11-13)

| Skill | Source | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `model-routing-policy` | Layer 2 (2026-11-13) | yes | Capability-based, model-agnostic routing policy: four capability roles, runtime host model inventory with no hardcoded model or provider names, least-cost sufficient role, and independent verification that records or stops when a distinct model is unavailable. |

### Skills (Operational continuity — family 25, EVG-1, EVG-10, EVG-11)

The 3-skill Operational continuity family (build items EVG-09, EVG-10 and EVG-11)
— the business side of resilience, which the library previously left to nobody.
The discovery's finding: `resilience-architecture-reviewer` is cloud-zone-centric
and authors no plan, `incident-response-runbook` writes the incident procedure, and
`slo-reliability-architect` sets reliability targets — no skill asked which
business functions must survive, what losing one costs over time, who decides, or
how a cloud product's tiers survive a zone or region loss. The family exists with
three skills; the continuity conductor (D3) is not built at this base. `business-continuity-planner` owns: the
business impact analysis (critical processes, impact over time, maximum tolerable
downtime, dependency traces, and a recovery-target table in which every RTO/RPO
states its source record, date and owner or is marked UNDECIDED), continuity
strategies for people, workplace, suppliers/SaaS vendors and manual workarounds
(weakened control and reconciliation named), crisis communications (audiences,
named speaker and deputy, approval authority, status page, regulator obligations
from a licensed source), and per-process ownership, review cadence and exercises.
`disaster-recovery-plan-author` owns the executable technical plan: tiers whose
RTO/RPO trace to a record, declaration criteria and authority, strategy from the
design, six scenario runbooks, recovery order and gates, failback, and the dated
test loop; it also owns the plan's failover playbooks. Reviewer seam recorded:
`resilience-architecture-reviewer` currently routes that authoring to
`incident-response-runbook`/`rollback-runbook-author`, not yet to this skill.
`site-resilience-architect` owns the site design: one topology per tier from
the single-zone, multi-zone, pilot-light, warm-standby and active-active ladder,
the replication mode and the RPO its measured lag actually delivers, the DNS
failover path and its trigger, and the RTO as detection + decision + promotion +
validation + DNS TTL. It audits every dependency of the failover path itself
(identity and login, token signing, session store, secrets, CI and deploy,
observability, certificates, third parties, quota) so a multi-region claim is not
data replication behind a single-region front door; gates every replica on a named
residency obligation and its source; and admits multi-cloud only against a named
requirement. Cloud zones and regions only: on-premises, colocation and hybrid
hosting are explicitly not covered (owner scope decision D2, undecided), and it
writes no DR plan, runbook or restore proof.
The hard seam:
**compose, never restate** — the written incident procedure stays with
`incident-response-runbook`, reliability targets and paging with
`slo-reliability-architect`, the per-dependency cloud failure review with
`resilience-architecture-reviewer`, the technical recovery plan with
`disaster-recovery-plan-author`, and standard conformance with the
compliance family, read from a licensed copy and never from memory. Stop
conditions: no named business owner; asked to declare the plan compliant,
resilient or ISO 22301 certified; asked for an RTO/RPO/MTD no record supports.
Design/author only, edits nothing → **model-invocable**; ships both eval files, no
revised version.

| Skill | Source (EVG-09, EVG-10, EVG-11) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `business-continuity-planner` | EVG-09 (Operational continuity family 25; GAP-21 brief) | yes | Design the business continuity plan and its business impact analysis: critical processes ranked by impact over time (1h/4h/1d/3d/1w) and owner-stated maximum tolerable downtime; dependency traces across people, systems, workplace and suppliers; a recovery-target table whose RTO/RPO each carry a source record, date and owner or are UNDECIDED; strategies for people, workplace, suppliers and SaaS vendors, and manual workarounds with the weakened control and reconciliation; crisis communications with a named speaker and deputy per audience, approval authority, status-page cadence and licensed-source regulator obligations; and ownership, review cadence and an exercise programme. Refuses to invent RTO/RPO, to declare compliance or certification, and to design without a named business owner. ≠ `incident-response-runbook` (written incident procedure), `slo-reliability-architect` (targets/paging), `resilience-architecture-reviewer` (per-dependency DR review), `disaster-recovery-plan-author` (technical recovery plan), the compliance family (licensed-standard conformance). |
| `disaster-recovery-plan-author` | EVG-10 (Operational continuity family 25; GAP-20 brief) | yes | Author the technical disaster-recovery plan a team executes: service tiers whose RTO/RPO each carry a source record, date and owner or are UNDECIDED; observable declaration criteria with a named declarer, deputy, out-of-hours path, stand-down and record; the recovery strategy per tier from the site-resilience design (backup-and-restore, pilot light, warm standby, active-active, site switch) with the design gap recorded where none exists; recovery order with identity and DNS before applications and data before services; six scenario runbooks with one action per step, exact path, expected result, verification, approval gate and abort; failback with reconciliation and split-brain handling; and a test schedule whose dated evidence updates the plan. It also owns the plan's failover playbooks; reviewer seam recorded: `resilience-architecture-reviewer` currently routes that authoring to `incident-response-runbook`/`rollback-runbook-author`, not yet to this skill. Refuses to invent RTO/RPO, to claim a tier tested without dated evidence, and to execute any recovery. ≠ `business-continuity-planner` (BIA and business tolerance), `resilience-architecture-reviewer` (design review), `database-backup-verifier` (manual-only restore drill), `incident-response-runbook` (written incident procedure), `rollback-runbook-author` (release backout), site-resilience-architect (site design), and the compliance family. |
| `site-resilience-architect` | EVG-11 (Operational continuity family 25) | yes | Design how a cloud-hosted product survives zone or region loss per tier: topology from the single-zone, multi-zone, pilot-light, warm-standby and active-active ladder with the failure each survives and does not; the replication mode and the RPO its measured lag implies; the DNS failover path and trigger; the RTO as detection + decision + promotion + validation + DNS TTL; the failover-path dependency audit (identity and login, token signing, session store, secrets, CI and deploy, observability, certificates, third parties, quota); the residency gate on every replica against a named obligation and its source; and multi-cloud only against a named requirement. Cloud zones and regions only: on-premises, colocation and hybrid hosting are explicitly not covered (owner scope decision D2, undecided), and it writes no DR plan, runbook or restore proof. ≠ `disaster-recovery-plan-author` (technical plan), `resilience-architecture-reviewer` (design review and drills), `cloud-architecture-decider` (provider choice), `business-continuity-planner` (BIA and business targets), `horizontal-scalability-reviewer` (capacity), `iac-reviewer` (infrastructure-as-code), `slo-reliability-architect` (SLOs and paging). |

### Skills (Data protection — family 26, EVG-12)

The 1-skill Data protection family (build item EVG-12) — encryption design, which
the library previously left to nobody. The discovery's finding:
`compliance-control-foundation` names "encryption design review beyond key
custody" as an absence, `secrets-identity-hardener` owns stored credentials and
key custody (manual-only) and `cloud-security-baseline-reviewer` checks a
configured setting — no skill asked what is encrypted in transit and at rest
across every store and trust boundary, who holds the keys, how they rotate and
who can destroy them. `data-encryption-architect` owns: data classes with their
source, a store and flow inventory, a transit design (TLS versus mTLS per hop,
termination points, certificate ownership and lifecycle, stated plaintext hops),
a per-store at-rest decision (provider default versus customer-managed key,
envelope encryption, rejected alternative), the KMS key hierarchy with per-tenant
scoping and separation of use/administer/delete duties, rotation triggers,
revocation and compromise response, crypto-shredding versus record deletion and
what remains readable in backups, caches and logs, and inherited protection for
backups, replicas and DR copies or a named exception.
The hard seam:
**compose, never restate** — stored-credential hashing, secret envelopes and
rotation versions stay with `secrets-identity-hardener` (manual-only); configured
account review with `cloud-security-baseline-reviewer`, infrastructure-as-code
review with `iac-reviewer`, PII lifecycle with `pii-lifecycle-designer` and
backup-encryption verification with `database-backup-verifier` (manual-only);
implementation stays with `appsec-implementer` (manual-only) and certification
with the compliance family. Stop conditions: a request to create, rotate, revoke,
export or delete a key or certificate; a provider fact that cannot be verified;
missing data classes, store inventory, threat model or residency constraints;
any compliance or certification claim.
Design only, edits nothing → **model-invocable**; ships both eval files, no
revised version.

| Skill | Source (EVG-12) | Model-invocable? | Trigger summary |
| --- | --- | --- | --- |
| `data-encryption-architect` | EVG-12 (Data protection family 26) | yes | Design encryption in transit and at rest across every store and trust boundary: a transit table (TLS or mTLS per hop, termination points, certificate ownership and lifecycle, stated plaintext hops); a per-store at-rest table (provider-default versus customer-managed key, envelope encryption, custody, rejected alternative) covering databases, object stores, caches, search indexes, queues, logs, backups, analytics and third-party processors; the KMS key hierarchy with per-store and per-tenant scoping, separation of use/administer/delete duties, rotation triggers, revocation and compromise response; crypto-shredding versus record deletion and what remains readable; inherited protection for backups, replicas and DR copies or a named exception; and the evidence each claim needs with uncollected items marked UNVERIFIED. Never claims a control is configured, rotated or compliant. ≠ `secrets-identity-hardener` (stored-credential hashing, secret envelopes and rotation versions; manual-only), `database-backup-verifier` (backup-encryption and restore verification; manual-only), `cloud-security-baseline-reviewer` (configured accounts), `iac-reviewer` (infrastructure-as-code), `pii-lifecycle-designer` (PII lifecycle), `appsec-implementer` (implementation; manual-only) and the compliance family. |

