# Zero Trust Agent Architecture (ZTAA) — practice crosswalk and routing guide

**What this page is.** A routing page. For each of the nine Zero Trust practice areas the
owner named, it names the Aegis skill or artifact that already owns the area, the
pillar or pillars of the [engineering discipline](ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md)
that reach it, and how far the control actually gets at this revision. A reader with a Zero Trust
question should be able to find the owner from here without inventing a mapping.

**What this page is not.** It is not a certification and not an assessment. It makes no
compliance claim and no enforcement claim (§9), it carries no evidence-contract schema
(§9), and it introduces no new concept of authority: every owner cell below names an
artifact that already exists. It adds no stage, gate, approval, register, schema,
service, account, vault or pillar. It is a source-library page: a consumer repository
that copied the skills has no Aegis host to map, and nothing here travels in the
[consumer starter package](consumer-starter-package.md).

**Written by** DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `zt-wp4`,
configured route `deepseek-flash`; the serving model is not independently observable from
inside this session. Written 2026-12-12 (America/Los_Angeles).

**Pinned inputs.** A crosswalk is only as good as the revision it maps, so the inputs are
identified, not described.

| Input | Revision and identity |
| --- | --- |
| Base revision | `origin/main` `37df3d7e3cb44f63a1f4028ea87b06232d511a05` (2026-12-12) |
| Stage A design record for this page | `SA-ZTAA-2026-12-12-R3.md`, 104,610 B, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473` — held outside the repository working tree at `C:\src\Project Aegis\_A\status\`; cited below as "the Stage A record" |
| The doctrine the pillars come from | [Zero Trust AI Engineering Discipline](ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md), blob `a6d5c2236f27128cd979ff0238f6610bd2b975b5`, 10,865 B, 191 lines |
| The nine practice areas | The owner's list of "the five Zero Trust domains (identity, devices/workloads, networks, apps/tools, data), cross-cutting governance, visibility/analytics, automation/orchestration, response and recovery", as quoted in the Stage A record §1.2 |
| Framework editions | NIST SP 800-207 and the CISA Zero Trust Maturity Model v2.0 are named by the owner as foundations. **Neither text is restated, quoted or mapped here.** The two naming facts the Stage A record checked are recorded in its §1.4 and are not re-derived on this page. |

**No cell in this page is verified against framework text in hand.** That is the honest
status of a crosswalk built from a doctrine page and an owner list rather than from
licensed framework tables: the rows map Aegis's own owners, and the framework columns
are deliberately absent rather than guessed (§10).

## 1. How to read this page: the routing index

Start from the question, not from the framework. Every route below lands on an artifact
that exists at the base revision.

| If the question is | Area | Route to |
| --- | --- | --- |
| Who may act, and as whom? | ZT-1 | [`agent-identity-privilege-reviewer`](../.claude/skills/agent-identity-privilege-reviewer/SKILL.md), [`agent-authorization-matrix`](../.claude/skills/agent-authorization-matrix/SKILL.md) |
| Is this host contained, and what is its evidence? | ZT-2 | [Aegis enforcement host matrix](aegis-enforcement/README.md) |
| Can this action reach the network? | ZT-3 | [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md) and the L3 egress profiles |
| May the agent run this tool, with these arguments? | ZT-4 | [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md) |
| What may enter the model's context, and what was excluded? | ZT-5 | [`model-context-designer`](../.claude/skills/model-context-designer/SKILL.md), [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md) |
| Is this action granted, by whom, until when? | ZT-6 | [`human-approval-boundary`](../.claude/skills/human-approval-boundary/SKILL.md), [approval register](approvals/APPROVAL_REGISTER.md), [approval lifecycle grading](approval-lifecycle-grading.md) |
| What happened, and can I show it later? | ZT-7 | [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md) for durable evidence; [`observability-operator`](../.claude/skills/observability-operator/SKILL.md) for diagnostics only (**MANUAL-ONLY**) |
| Is this automated step allowed to dispatch? | ZT-8 | [`tools/aegis_delivery_control`](../tools/aegis_delivery_control/README.md) |
| How is authority withdrawn, or the damage stopped? | ZT-9 | [`authority-invalidation-architect`](../.claude/skills/authority-invalidation-architect/SKILL.md), [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md), [`tools/resource_audit`](../tools/resource_audit/README.md) |

Two corrections a reader should carry into every row. First, the six pillars are
**engineering-process** pillars with an execution-environment tail, not a security-domain
taxonomy; treating them as "Aegis's answer to the five domains" overstates them (§3).
Second, a row's state records how far the control gets, never that the area is covered;
the last column of §4 is non-empty in every row.

## 2. The four states, and the status tokens behind them

One state per row, from a closed set of four. The definitions are the Stage A record's
§4.1 row labels; the finer vocabulary underneath them is its §1.3 token set, quoted in
the *Basis* column so a reviewer can test the assignment without re-deriving it.

| State | What it means here |
| --- | --- |
| `design` | A skill or page defines the control and its failure modes. Nothing performs it. |
| `implemented` | Code or an operative procedure performs the control; no test or recorded run exercises it in the scope it claims. |
| `tested-in-scope` | A named test or recorded live run exercises the control, within a scope stated in the same row. |
| `unsupported-or-unrun` | Nothing performs the control and nothing exercises it; what exists is vocabulary, not a mechanism. |

**The assignment rule, stated so it can be overturned.** A row takes the furthest of the
four that this revision can show, with three qualifiers that are part of the rule rather
than footnotes. (a) A test of synthetic inputs only does not advance a row past
`implemented`, because the control was never exercised on the thing it claims to govern.
(b) An operative procedure that humans and agents follow advances a row to
`implemented`, and to `tested-in-scope` only when a recorded run exercises it. (c) Where
nothing performs the control, the row falls to `unsupported-or-unrun` even when design
vocabulary exists, because the state describes the control's standing here rather than
the literature's.

The §1.3 tokens reused in the *Basis* column mean what the Stage A record says they
mean: `present`, `yes`, `partial`, `synthetic-only`, `implemented-not-active`, `no`,
`not-enforced`, `not-built`, and `design-only in machine terms`. They are finer than the
four states, they are quoted rather than redefined, and a cell may carry more than one.

**What a state is not.** `tested-in-scope` never means "in force". A hook that is
implemented, tested and never registered is tested in its own scope and constrains
nothing; rows ZT-4 and ZT-8 say so in their own cells.

## 3. The six pillars, in the doctrine's own words

Quoted from the [doctrine page](ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md) at the pinned
blob. **Six is the whole set; this page adds no seventh pillar**, and it renames none.

| Pillar | The doctrine's own words (line) | Areas it reaches (§4) |
| --- | --- | --- |
| **Track** | "record the decision, scope and current state where another contributor can find them." (L15–16) | Governance; Data; Visibility/analytics |
| **Verify** | "run or inspect the check on the exact version being changed; record failures and skips as they occurred." (L17–18) | Applications/tools; Automation; Visibility/analytics |
| **Govern** | "confirm the action fits a current human grant and the delivery gate before executing or merging." (L19–20) | Governance; Identity; Response/recovery |
| **Hand off** | "leave enough file, command and evidence detail for the next contributor to continue without guessing." (L21–22) | Visibility/analytics; Governance |
| **Constrain** | "Enforce permissions in the system that accepts the action. Instructions to the agent alone do not create an access control." (L139–140) | Identity; Devices/workloads; Networks; Applications/tools |
| **Curate** | "Choose and bound the information sent to a model. Keep a record of what was included and what was excluded when that affects the result." (L158–159) | Data; Visibility/analytics |

The doctrine groups them itself (L64–66): "Track, Verify, Govern and Hand off govern
project work. Constrain and Curate govern the AI agent's execution environment, including
its allowed tools, loop bounds, inputs and outputs." And it states its own ceiling
(L173–177): "This page describes the discipline; deploying a particular control plane
requires its own design and proof."

**The mapping consequence, stated before the table so it is not read into it.** Four
pillars (Track, Verify, Govern, Hand off) reach the governance and visibility areas
directly and by policy. Two (Constrain, Curate) reach all nine areas by design method
only, because their subject is an agent runtime Aegis does not itself operate for a
consumer.

## 4. The nine practice areas, mapped to the six pillars

Nine rows. The owner cell of every row names at least one artifact that exists at the
base revision, and the last cell of every row is non-empty: no row can be read as
covered. Row IDs are this page's; the Stage A record's §1.2 uses the same nine.

| # | Practice area | Pillar(s) | Owner — existing skill or artifact | State | Basis (Stage A record §1.3 token) | What the state does not reach |
| --- | --- | --- | --- | --- | --- | --- |
| ZT-1 | Identity | Govern, Constrain | [`agent-identity-privilege-reviewer`](../.claude/skills/agent-identity-privilege-reviewer/SKILL.md), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md), [`agent-authorization-matrix`](../.claude/skills/agent-authorization-matrix/SKILL.md) (**MANUAL-ONLY**) | `design` | `present` for the design and its failure modes; the record's `partial` counts a grant lifecycle, which is ZT-6's row | `not-built`: no credential-based caller identity at tool-call time, no session or token revocation, no workload identity |
| ZT-2 | Devices / workloads | Constrain | [enforcement host matrix](aegis-enforcement/README.md) (L272–L281), the two L3 container profiles, [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md) | `tested-in-scope` | `partial` — two container launch paths qualified; live container run 2026-11-22 | `not-built`: device inventory, posture, compliance state; other hosts are unqualified or L2 UNKNOWN; "Aegis Guard does not detect host versions" |
| ZT-3 | Networks | Constrain | [`tools/aegis_guard`](../tools/aegis_guard) built-in network tokens, the L3 egress allow-list proxy, [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md) | `tested-in-scope` | `partial` — lexically denied inside the guard; egress bounded only inside the container profile; unit suite and live container run 2026-11-22 | `not-enforced` natively: "The command scanner is defense-in-depth, not a sandbox" (L166–167); no segmentation, no mTLS or service identity, no native egress proof |
| ZT-4 | Applications / tools | Constrain, Verify | [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md) (per-tool permission matrix, argument validation, approval on high-impact actions), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md), [`agentic-loop-designer`](../.claude/skills/agentic-loop-designer/SKILL.md) | `tested-in-scope` | `yes` — the guard exists and its rules are unit-tested; `implemented-not-active` | `implemented-not-active`: no hook is registered in this repository, and a host that never invokes the check is not constrained; nested-argument path bypass is documented |
| ZT-5 | Data | Curate, Track | [`model-context-designer`](../.claude/skills/model-context-designer/SKILL.md), [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md), [`structured-output-validator`](../.claude/skills/structured-output-validator/SKILL.md) | `tested-in-scope` | `partial` — secret-path deny rules and a context-design method; unit suite | `not-built`: classification, labelling, data-loss prevention, residency; no runtime record of what a model saw was **found by search**, not proven absent |
| ZT-6 | Governance (cross-cutting) | Govern, Track, Hand off | [approval register](approvals/APPROVAL_REGISTER.md), [`human-approval-boundary`](../.claude/skills/human-approval-boundary/SKILL.md), [approval lifecycle grading](approval-lifecycle-grading.md), [`agent-governance-audit`](../.claude/skills/agent-governance-audit/SKILL.md), [delivery workflow](delivery-workflow.md) | `implemented` | `yes, procedurally`; `design-only in machine terms` | `design-only in machine terms`: "No machine check verifies the narrative content of the 'Aegis skills applied' section, the review-coverage record or the reuse assessment" ([`role-a-source-library-rules.md`](role-a-source-library-rules.md) L96) |
| ZT-7 | Visibility / analytics | Verify, Track | [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md) (event taxonomy, record schema, append-only), [`observability-operator`](../.claude/skills/observability-operator/SKILL.md) (**MANUAL-ONLY**) | `unsupported-or-unrun` | `no` code performs the control; `not-built` / unrun — **found by search**, no telemetry path in the tracked tree | No correlation store, no retained event stream, no dashboards; host logs belong to the host, not to Aegis |
| ZT-8 | Automation / orchestration | Constrain, Govern | [`tools/aegis_delivery_control`](../tools/aegis_delivery_control/README.md) — authority → intent → dispatch → receipt → validator | `implemented` | `synthetic-only`; offline suites exercise synthetic inputs only | `synthetic-only`: "`require_real_dispatch` still always denies a real dispatch" (L845–849); no policy-driven auto-remediation; no real adapter |
| ZT-9 | Response / recovery | Govern, Hand off | [`authority-invalidation-architect`](../.claude/skills/authority-invalidation-architect/SKILL.md), [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md), [`tools/resource_audit`](../tools/resource_audit/README.md) cleanup permits | `tested-in-scope` | `partial` — revocation mechanics for coordinator keys and grants; permits expire and carry a one-use nonce; unit suites | `not-built`: no live session or token revocation for this host; no incident-response automation; no restore or rollback proof for a coding-agent host |

**Reading the table as a whole.** One row is `design`, two are `implemented`, five are
`tested-in-scope` and one is `unsupported-or-unrun`. All nine carry a non-empty
limitation cell, and three of them — ZT-4, ZT-7 and ZT-8 — record a mechanism that either
does not exist or is not switched on. The distribution is not a score: it counts where
each control stands, and the limitation cell beside it carries the meaning.

## 5. Applicability: two systems, reported separately

These are **two different systems** and every row above keeps them apart. Merging them is
the error that would turn a product-design method into a false claim about Aegis's own
runtime.

### 5.1 Designing agent-enabled products

Aegis designing for a product team, or a consumer repository — Role B. The skills are
**design methods** that produce a specification for someone else's runtime;
`agent-harness-architect` says it itself: "Auto-invocable: a pure design skill — it
produces a spec and changes no live system, wires no credentials, and grants no
authority."

| State | Designing agent-enabled products |
| --- | --- |
| Design | Present and mature: six skills carry the design method for identity, tools, context, audit, authority invalidation and the harness (ZT-1, ZT-4, ZT-5, ZT-6, ZT-9). |
| Implemented | Not Aegis's to claim — a product's implementation belongs to the product repository. |
| Tested in scope | Skill evaluations only (`evals.json` and `trigger-evals.json` per skill). No product runtime is tested by Aegis. |
| Unsupported or unrun | No maturity claim for any product; device posture, network segmentation, data-loss prevention and the optional federation integrations are unbuilt in the methods themselves. |

### 5.2 Aegis's own coding-agent host

The agents working in this repository. The controls are the repository's own rules and
gates, plus the components that are **not installed here**.

| State | Aegis's own coding-agent host |
| --- | --- |
| Design | Present: the doctrine, the register, the stage rules and the host matrix exist and are maintained. |
| Implemented | Partial: CI checks are implemented and run; the guard and the cleanup hook are implemented and **not registered**; the delivery control is **synthetic-only**. |
| Tested in scope | Unit suites for the guard, the cleanup control and the delivery control; two live container runs dated 2026-11-22; one live Claude CLI run (L2 tool gate, L1 UNRUN); no live host session for Cursor, Gemini, native Codex, or either VS Code surface. |
| Unsupported or unrun | No registered hook; no runtime telemetry; no session revocation; no evidence contract on this page; the host-qualification record states `Status: UNRUN` and "No host session has run." |

## 6. The local single-account example: one operator, one account, one workstation

**This is a design example, not a run.** It records no host session, executes no command,
uses no credential and spends nothing. The operator is an illustrative persona; every
value below is an example value. It is written for a **Role B consumer** — a developer's
own product repository — and the source library's Role A rules (the approval register,
the delivery workflow's stage separation, [the Role A rules](role-a-source-library-rules.md))
do **not** apply to it.

### 6.1 The case

- **Operator:** `ada-dev`, a solo developer. One GitHub account, one local workstation,
  one local clone of her own small product repository. No team and no organization.
- **None of these is present, and each is optional:** identity provider, federation, JIT/PAM, vault, external telemetry.
- **Runtime:** a coding agent runs on the workstation under `ada-dev`'s own operating
  system account. It has the same file and network reach as the human. There is no
  separate agent identity and no credential the agent holds that the human does not.
- **Aegis artifacts present:** the skills copied into the product repository. No Aegis
  hook is installed, no Aegis service runs, and the source repository's registers and
  gates are absent by design — they are Role A state and do not travel.
- **Baseline:** the optional integrations — workload identity, an identity provider, federation, JIT/PAM, a vault, external telemetry — are risk-driven, not prerequisites. Nothing in this case requires a purchase.

### 6.2 Which areas apply, which are N/A, and why

Nine rows, one per area, each with an explicit N/A reason. "N/A" means **not applicable
to this case**, not "covered": an N/A row is not a pass, and the pillar pairs and row IDs
are §4's so this table can be checked against the crosswalk.

| Row | Case verdict | What actually applies here | Explicitly N/A, with the reason |
| --- | --- | --- | --- |
| ZT-1 Identity | Applies — attribution only | The record names the human principal (`github:ada-dev`) and the acting agent together; the local operating-system account is the only executor identity. | N/A: a separate agent identity, federation, an identity provider, workload identity and JIT/PAM are optional upgrades this case does not take — one person, one account, one machine, so no directory and no second principal exist. Limitation: the record attributes, it does not authenticate. |
| ZT-2 Devices / workloads | Applies minimally; fleet controls N/A | One workstation is the whole estate: patched OS, full-disk encryption, a standard (non-admin) user, the agent confined to the repository directory. | N/A: device inventory, posture, compliance state, a management plane, fleet quarantine — there is no fleet and no management plane, and a one-row inventory would be the machine itself. |
| ZT-3 Networks | Mostly N/A; outbound only | The install makes outbound calls to the package registry and the agent to the model API: pin the exact version, review install scripts, run no listening service. | N/A: segmentation, mTLS, service identity, east-west policy, an egress proxy — there is no service-to-service traffic, no tenants and no server. Limitation: the host firewall is the only boundary. |
| ZT-4 Applications / tools | Applies — the highest-risk row | The dependency install is a code-execution action: exact argv (no shell string), one package only, a one-time approval, review of `postinstall`, validation of the resulting lockfile. | N/A: an enterprise app catalog, an SSO tool registry, per-tenant tool policy — one user, one toolchain. Limitation: no Aegis hook is registered, so the host's own permission mechanism is the gate, and the crosswalk records this control as implemented but not active. |
| ZT-5 Data | Applies | Minimize context: no secrets, no registry token in a file, no raw prompt bodies; record hashes of the manifest and the lockfile; exclude `.env` by default. | N/A: tenant scoping, data residency, data-loss prevention, classification labels — one tenant (the developer), one machine and one jurisdiction. Limitation: local logs are not a durable audit store. |
| ZT-6 Governance | Applies | The human is owner, approver and operator: a one-time grant for this action, recorded as a self-grant. `human-approval-boundary` says proceed only within a current grant. | N/A: four-eyes separation, an approval committee, delegated administration — one human, so no second approver exists. Compensating limit: the record marks the self-grant and the self-review, and **an operation whose applicable assurance requires an independent approver is refused or deferred, never self-approved.** |
| ZT-7 Visibility / analytics | N/A for telemetry; minimal local record | Keep the host transcript, command output and git history locally; they are diagnostic. | N/A: dashboards, a correlation store, a SIEM, a retention policy and external telemetry are optional and none is operated here — no team and no operated pipeline, and Aegis operates none (state `no`, **found by search**). Limitation: local logs are not tamper-evident durable evidence. |
| ZT-8 Automation / orchestration | N/A for orchestration; CI only if present | If the repository runs GitHub Actions, CI is the automated check; otherwise tests run locally. | N/A: multi-agent orchestration, policy-driven auto-remediation, real dispatch, fleet automation — one agent and one developer, and `tools/aegis_delivery_control` is synthetic-only and is not used. |
| ZT-9 Response / recovery | Applies minimally | Stop the agent; remove the package and restore the lockfile; `git revert`; rotate the GitHub token if an install script could have read it; inspect `postinstall`. | N/A: live session or token revocation, incident-response automation, fleet containment, host rollback proof — there is no session store and no control plane, so revocation here means stop-and-rotate. |

**What this case buys: nothing.** No row requires a new account, subscription, service,
vault or hardware. The optional upgrades are choices, not prerequisites: a second GitHub
account or reviewer upgrades ZT-6's four-eyes gap; a hosted CI with retained logs
upgrades the ZT-7 and ZT-8 evidence; a secrets manager upgrades ZT-5 custody; a
device-management plane upgrades ZT-2 posture. Each purchase is optional and each buys
only the row named.

**The refusal that does not bend.** In this case one human holds every role, so the
temptation is to let the operator approve the operator. A protected action — a merge, a
release, a credential change, a destructive cleanup — is **refused or deferred, never
self-approved**. Where the case has no independent approver, the action waits; the
absence of a second person is a reason to defer, never a reason to sign twice.

### 6.3 What this case cannot show, and must say so

| Cannot show | Why (crosswalk evidence) | What the record says instead |
| --- | --- | --- |
| Authenticated agent identity | No credential-based caller identity at tool-call time; one operating-system account | `authenticated_identity: not available`; attribution only |
| Enforcement by Aegis | No hook registered; the guard and the cleanup hook are implemented-not-active | The host prompt is the gate; Aegis records, it does not enforce |
| Independent human review | One human; four-eyes is N/A | `self_grant: true`, with the self-review limit stated |
| Durable, tamper-evident audit | No telemetry or retention pipeline (ZT-7, found by search) | The local transcript is diagnostic; durable evidence goes to the repository's own record |
| Live revocation | No session or token store | Stop-and-rotate; no revocation claim |
| Device posture, network segmentation, data-loss prevention, the optional federation integrations | No fleet, no services, no tenants, no directory | Each row is marked N/A with its reason, not "covered" |

**What it does not prove either:** that `ada-dev` is who the account says, that the
package is safe, or that the action was wise. It records authority and result, not
judgment.

## 7. Reuse: what already covers this, and the #1345 pilot

**The #1345 reuse statement.** This page reuses the **#1345 controlled pilot** and does
not duplicate it. It runs no pilot, no host session, no test matrix and no ledger change;
it adds no test design to that pilot's scope and does not reopen its verdict. Where this
page needs a measurement, it cites the pilot's own definitions as the Stage A record
§7.3 records them (§8), and it states which of them have no pilot instrument rather than
borrowing an identifier for them.

| Existing work | State at the base revision | Why this page does not duplicate it | Citation |
| --- | --- | --- | --- |
| #1345 controlled pilot | Recorded in the Stage A record §6 and not re-checked here: open, with plan r2 an ACCEPT for design only | No pilot run, no host session, no test matrix, no ledger change; the pilot's verdict is untouched | Issue #1345; its ACCEPT comment and the #910 review-lane record are named in the Stage A record §6 and land with WP1's errata |
| Host, credential and enforcement work | [`docs/aegis-enforcement/README.md`](aegis-enforcement/README.md) (28,037 B), the two L3 profiles, `tools/aegis_guard` | No host row changes, no host test runs, no hook is installed; these artifacts are mapped as owners and their limits are quoted | Paths above; every one resolves at the base revision |
| Cleanup control | [`tools/resource_audit`](../tools/resource_audit/README.md) under AEGIS-DESTRUCTIVE-CLEANUP-001; the hook is implemented and not registered | The cleanup permit is cited as the ZT-9 owner; no permit, ledger, anchor or hook changes | Path above |
| Behavioral Eval Runner | [`tools/behavioral_eval_runner`](../tools/behavioral_eval_runner) — a protected path | No eval case, runner file or gate is touched; this page adds no evaluation | Path above |
| Consumer readiness | [`docs/evidence/consumer-readiness`](evidence/consumer-readiness) (19 tracked files, including the UNRUN host qualification) | The page is source-only and is not in the pinned starter set, so no re-pin follows | Path above |
| The framework-wide standard lane (#1352) | A separate lane with its own Stage A record and owner directive, as recorded in the Stage A record §6 | That lane amends plan and audit owners; this page amends no stage, gate, checklist or bound field | Issue #1352; its state is recorded in the Stage A record §6 |

**Standing holds retained.** No implementation, no protected edit, no merge, no tracker
write, no host access and no spend follows from anything on this page.

## 8. Measurement: the six measures and their pilot slot

The owner requires that a later change be measured on accepted work, latency, token and
rework cost, false denials, user interventions and compatibility, against a
risk-appropriate baseline rather than an arbitrary overhead threshold. **No baseline
exists today**, and this page does not invent one.

| Measure (owner's name) | Pilot slot | Current state |
| --- | --- | --- |
| Accepted work | **M1** Accepted requirements | The pilot records "0 of 5 acceptance receipts located in the searched sources" |
| Latency | no pilot slot | Not run: the pilot defines no denominator for latency |
| token and rework cost | **M5** Token and rework cost | The pilot records it as MISSING |
| False denials | no pilot slot | Not run: M2 is *false-green* outcomes, a different measure |
| User interventions | **M6** Human interventions | The pilot records it as MISSING, with no intervention log |
| Compatibility | no pilot slot | Not run: no instrument exists |

**Three of the six have a pilot slot and three have none.** The pilot also measures
three things the owner did not name — false-green outcomes, unique security findings and
review coverage — and this page does not reassign those identifiers to the owner's
measures. Where a measure has no instrument, the honest value is `UNRUN`, not a borrowed
number. The pilot's status comment that records these values is named in the Stage A
record §7.3 and is not re-cited here (see §7's citation note).

## 9. What this page does not carry, and what is not claimed

- **No evidence contract, and no schema.** The consequential-action evidence contract the
  Stage A record designs in its §3.2 is a separate package's question. This page does not
  restate it, summarise it, enumerate its fields or define a record format. Do not cite
  this page as a contract.
- **No ZTAA compliance is claimed.** No Aegis artifact conforms to ZTAA, no row above
  uses a compliance token, and the four states describe design, code, tests and absence —
  never conformance. Nor is any framework conformance claimed: NIST SP 800-207 and the
  CISA Zero Trust Maturity Model v2.0 are named as foundations, no maturity stage is
  mapped, and no framework text was read to fill a cell.
- **No runtime enforcement.** Rows ZT-4, ZT-7 and ZT-8 name what is not in force. A
  documentation page cannot move an enforcement row, and this one does not.
- **No new authority.** No stage, gate, approval, protected path, receipt, bound field or
  merge condition changes. The approval register is cited, not amended. **The page adds no approval step** to routine, already-authorized work: `human-approval-boundary` says it directly — the skill "Does not gate low-risk docs-only work."
- **No new pillar, service, account or gate.** Six pillars, nine areas, and owners that
  already exist. Nothing here requires a purchase, a subscription, a directory, a vault
  or a hosted service.
- **No claim about a consumer repository.** A consumer keeps its own authority; source
  pages do not travel in the starter package.
- **No host run and no measured benefit.** §6 is a design example. The benefit claimed is
  routing legibility, which is not a metric this page can measure.

## 10. Maintaining this page

The page is a maintained artifact, and it re-opens as a whole in three cases:

1. **A framework edition changes.** A new NIST SP 800-207 revision or a new CISA Zero
   Trust Maturity Model edition re-opens every framework-facing claim at once. The route
   is to detect the delta with `framework-edition-tracker`, then propose the specific
   edits with `framework-mapping-refresher` — a proposal for human review, never an
   auto-applied edit. This page holds no framework columns precisely so that such a delta
   cannot silently invalidate a cell that was never verified against framework text.
2. **A named owner is renamed or retired.** Every owner cell names a path or a skill. A
   retired skill makes its rows stale, and the rows are the page's whole substance.
3. **The Stage A record is revised.** The record is the pinned input; if a later revision
   changes a row's basis, the row moves with it and the pin table at the top is updated.

**Row changes are diffs, not rewrites.** A row is edited only against the revision it was
read at, with the command that shows the change, and the pin table records the new
revision. **A crosswalk cell is a mapping claim, not an operating result**, and what
[`multi-framework-crosswalk`](../.claude/skills/multi-framework-crosswalk/SKILL.md) requires
of a compliance crosswalk applies unchanged here: cover the design, label the residue,
mark what is unverified, and never infer operated satisfaction from a filled cell.
