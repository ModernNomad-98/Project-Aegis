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
| Stage A design record for this page | `SA-ZTAA-2026-12-12-R3.md`, 104,610 B, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473` — publicly captured in issue [#1352](https://github.com/ModernNomad-98/Project-Aegis/issues/1352) as parts [7667564128](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564128), [7667564452](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564452) and [7667564754](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564754), with the reconstruction rule in the parts and the publication record [7667568420](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667568420); cited below as "the Stage A record" |
| The doctrine the pillars come from | [Zero Trust AI Engineering Discipline](ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md), blob `a6d5c2236f27128cd979ff0238f6610bd2b975b5`, 10,865 B, 191 lines |
| The nine practice areas | The owner's list of "the five Zero Trust domains (identity, devices/workloads, networks, apps/tools, data), cross-cutting governance, visibility/analytics, automation/orchestration, response and recovery", as quoted in the Stage A record §1.2 |
| Framework editions | NIST SP 800-207 and the CISA Zero Trust Maturity Model v2.0 are named by the owner as foundations. **Neither text is restated, quoted or mapped here.** The two naming facts the Stage A record checked are recorded in its §1.4 and are not re-derived on this page. |

**No cell in this page is verified against framework text in hand.** That is the honest
status of a crosswalk built from a doctrine page and an owner list rather than from
framework text: the rows map Aegis's own owners, and the framework columns
are deliberately absent rather than guessed (§10).

**Identifiers used below.** ZTAA is the owner's Zero Trust Agent Architecture request, mapped
here under the existing discipline rather than as a parallel framework; WP1 is the work
package whose errata entry ([`docs/design/ztata-r3-errata-2026-12-12.md`](https://github.com/ModernNomad-98/Project-Aegis/blob/52435f04230bda7ff195260d51e85d4a0cc2094e/docs/design/ztata-r3-errata-2026-12-12.md) at `main` `52435f04`) proposes clause (h) to the Stage A inventory; WS6 is the
host-qualification workstream for the Claude CLI, Cursor and Gemini CLI host sessions;
AZ-8 is the Stage A record's §11 fail-before acceptance row that tests the duplicate-check
citations. SD-F is the final independent PR code review stage. The GitHub records cited on this page are
[#910](https://github.com/ModernNomad-98/Project-Aegis/issues/910) (the review lane),
[#1215](https://github.com/ModernNomad-98/Project-Aegis/pull/1215) (the Cursor retest),
[#1352](https://github.com/ModernNomad-98/Project-Aegis/issues/1352) (the framework-wide
standard lane; its comments
[7667564128](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564128),
[7667564452](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564452)
and [7667564754](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564754)
capture the Stage A record, recorded at
[7667568420](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667568420)),
and comments on PR #951:
[6472776627](https://github.com/ModernNomad-98/Project-Aegis/pull/951#issuecomment-6472776627)
(SD-F PASS), [6474213196](https://github.com/ModernNomad-98/Project-Aegis/pull/951#issuecomment-6474213196)
(the merge receipt), and on issue #1345:
[7642317241](https://github.com/ModernNomad-98/Project-Aegis/issues/1345#issuecomment-7642317241)
(the pilot's r2 ACCEPT); the pilot's status comment is cited in §8, where its
measures are stated.

## 1. How to read this page: the routing index

Start from the question, not from the framework. Every route below lands on an artifact
that exists at the base revision. A **MANUAL-ONLY** marker qualifies only the skill it
immediately follows: that skill is never auto-applied and is used only when a human names
it explicitly ([manual-only policy](manual-only-policy.md)).

| If the question is | Area | Route to |
| --- | --- | --- |
| Who may act, and as whom? | ZT-1 | [`agent-identity-privilege-reviewer`](../.claude/skills/agent-identity-privilege-reviewer/SKILL.md), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md), [`agent-authorization-matrix`](../.claude/skills/agent-authorization-matrix/SKILL.md) (**MANUAL-ONLY**) |
| Is this host contained, and what is its evidence? | ZT-2 | [Aegis enforcement host matrix](aegis-enforcement/README.md), the [L3 Claude container profile](aegis-enforcement/L3-claude-container.md) and [L3 Codex container profile](aegis-enforcement/L3-codex-container.md), and [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md) |
| Can this action reach the network? | ZT-3 | [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md), [`tools/aegis_guard`](../tools/aegis_guard) and the L3 egress allow-list proxy ([L3 Claude container profile](aegis-enforcement/L3-claude-container.md), [L3 Codex container profile](aegis-enforcement/L3-codex-container.md)) |
| May the agent run this tool, with these arguments? | ZT-4 | [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md), [`tools/aegis_guard`](../tools/aegis_guard) (per-tool policy), [`agentic-loop-designer`](../.claude/skills/agentic-loop-designer/SKILL.md) |
| What may enter the model's context, and what was excluded? | ZT-5 | [`model-context-designer`](../.claude/skills/model-context-designer/SKILL.md), [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md), [`tools/aegis_guard`](../tools/aegis_guard) built-in secret-path denials ([host matrix](aegis-enforcement/README.md) L112–L119), [`structured-output-validator`](../.claude/skills/structured-output-validator/SKILL.md) |
| Is this action granted, by whom, until when? | ZT-6 | [`human-approval-boundary`](../.claude/skills/human-approval-boundary/SKILL.md), [approval register](approvals/APPROVAL_REGISTER.md), [approval lifecycle grading](approval-lifecycle-grading.md), [`agent-governance-audit`](../.claude/skills/agent-governance-audit/SKILL.md), [delivery workflow](delivery-workflow.md) |
| What happened, and can I show it later? | ZT-7 | [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md) for the design of durable evidence; [`observability-operator`](../.claude/skills/observability-operator/SKILL.md) (**MANUAL-ONLY**) for diagnostics only |
| Is this automated step allowed to dispatch? | ZT-8 | [`tools/aegis_delivery_control`](../tools/aegis_delivery_control/README.md) |
| How is authority withdrawn, or the damage stopped? | ZT-9 | [`authority-invalidation-architect`](../.claude/skills/authority-invalidation-architect/SKILL.md), [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md), [`tools/resource_audit`](../tools/resource_audit/README.md) |

Two corrections a reader should carry into every row. First, the six pillars are
**engineering-process** pillars with an execution-environment tail, not a security-domain
taxonomy; treating them as "Aegis's answer to the five domains" overstates them (§3).
Second, a row's state records how far the control gets, never that the area is covered;
the last column of §4 is non-empty in every row.

## 2. The four states, reported as four columns

Each §4 row reports the four columns separately, from a closed set of four. Each row
scores one applicability system, named in §4 (the Role B design-method system or Aegis's
own coding-agent host); its overall state is the furthest column its own control reaches
on that system, while evidence from the other system is context only. These definitions
are this page's and are per system; the Stage A record's §4.1 uses the same four labels,
and the finer Stage A record §1.3 tokens are quoted in the columns so a reviewer can test
each assignment without re-deriving it.

| State | What it means here |
| --- | --- |
| `design` | A control is designed for this system — the design names a mechanism this system could perform and its failure modes — but nothing performs it. |
| `implemented` | Code or an operative procedure performs the control; no test or recorded run exercises it in the scope it claims. |
| `tested-in-scope` | A named test or recorded live run exercises the control, within a scope stated in the same row. |
| `unsupported-or-unrun` | No control is designed for this system; what exists is vocabulary, a record schema or a plan, not a mechanism. |

None of the four states records whether the control is installed, registered or in force in
this host; where that matters, the row states it separately in its Unsupported or unrun cell
or its limitation. The four states record what the row's own control can show, not an
enforcement claim.

**The assignment rule, stated so it can be overturned.** A row takes the furthest of the
four that this revision can show, with four qualifiers that are part of the rule rather
than footnotes. (a) A test of synthetic inputs only does not advance a row past
`implemented`, because the control was never exercised on the thing it claims to govern.
(b) An operative procedure that humans and agents follow advances a row to
`implemented`, and to `tested-in-scope` only when a recorded run exercises it. (c) Where
no control is designed for this system, the row falls to `unsupported-or-unrun` even when
design vocabulary exists, because the state describes the control's standing here rather
than the literature's. (d) A `partial` that a row attributes to another row's control
does not advance the row; ZT-1 says so in its Implemented column.

**ZT-5's two bases are its own, so rule (d) does not reach them — but neither advances
the row under rule (b).** Rule (d) lowers a row only when the `partial` the row reports is
another row's control. The Stage A record's `partial` names two bases the Data row itself
owns: the guard's built-in secret-path denials, and `model-context-designer`'s
context-design method. The denial control is bounded to the guard's **guarded path
denials**: it refuses a path argument a tool call asks the guard to allow when that value
matches the always-denied patterns in `docs/aegis-enforcement/README.md` L112–L119. The
list is thirteen patterns, all at L114–L118: `.env`, `.env.*`, `.envrc`, `.envrc.*`,
`.ssh/**`, `.aws/**`, `.gnupg/**`, `.git-credentials`, `id_rsa*`, `*.pem`, `*.key`,
`secrets/**` and `credentials*`; they are denied "in addition to `denied_paths`", and the
policy list "cannot remove these" (L119). The Stage A record's §1.2 row for ZT-5 lists the
guard's built-in secret paths under Data, while its ZT-4 row carries the per-tool
permission matrix, argument validation and approval. Neither basis meets (b). The guard is
not registered in this repository: ZT-4's Unsupported cell records
`implemented-not-active`, and no hook is installed. The guard's secret-path denial is
therefore `implemented-not-active` in this host — it constrains a call only when the guard
is invoked, and it is not in force for the agents working here. No recorded live run
exercises the secret-path denial either: its unit suite uses synthetic inputs (rule (a)),
and the 2026-11-23 Cursor secret-read denial is UI-observed only, not a proven hook
decision.
`model-context-designer` is a pure design skill: its own text says it "produces a context
specification", and §5.1 says the skills are "design methods that produce a specification
for someone else's runtime". That is design material for a product runtime, not a designed
control for Aegis's own host and not an operative procedure that performs the control, so
it meets neither the `design` definition nor rule (b). The Design cell's `present` reaches
`design` only through the guard's built-in secret-path denial, which is a control designed
for this system but is not registered here and has no recorded live run, so it performs
nothing for the agents working here. Because that denial is a control designed for this
system, rule (c) does not send the row to `unsupported-or-unrun`; because nothing performs
it, the row stops at `design`. It is not the ZT-1 case, where the `partial` is expressly
ZT-6's grant lifecycle. ZT-5's §4 row records `design`, and its Implemented column records
`no`.

**Design material is not a designed control.** A `present` in the Design column reports
that design material exists; it reaches `design` only when the material designs a control
for this system. A taxonomy, a record schema or a plan is design material, not a designed
control, so a row with only those falls to `unsupported-or-unrun` under (c).

The Stage A record §1.3 tokens reused in the status columns mean what that record says
they mean. They are finer than the four states, they are adopted from that record with the
local qualifiers (a)–(d), and a cell may carry more than one. Each token maps to the column
it advances:

- **Design:** `present` — design material exists, and reaches `design` only when it
  designs a control for this system.
- **Implemented:** `yes`, `yes, procedurally`, `partial` and `synthetic-only` — a
  control, or an operative procedure, performs; `no` records that none performs and does
  not advance a row. `partial` does not advance a row when it is another row's control
  (d), and `synthetic-only` is capped here by (a).
- **Tested in scope:** no finer token; the cell states the named test or recorded run in
  prose.
- **Unsupported or unrun:** the five closed row tokens are `not-built`, `not-enforced`,
  `implemented-not-active`, `synthetic-only` and `design-only`; the last is the leading
  token of the Stage A record's `design-only in machine terms`, which ZT-6 uses in full
  (Stage A record §1.3). Each names the residual gap or why its control is not in force.

Host-qualification labels in ZT-2's Unsupported or unrun cell — `unqualified`,
`uncontained`, `instruction-only`, `functional smoke test`, `L2 partial`, `L2 UNKNOWN`
and `L3 UNRUN` — are the labels in the [host matrix](aegis-enforcement/README.md)
reported in §5.2, not part of the five-token closed set.

**`no` is not one of those five.** It is the generic Stage A record §1.3 token for "no
code performs the control", it appears in ZT-5's and ZT-7's Implemented columns, and no
Unsupported-or-unrun cell starts with it.

**ZT-8's two `synthetic-only` uses are one token in two roles.** In its Implemented column
the token says the offline suites perform the control on synthetic inputs only, which
reaches Implemented and no further under (a). In its Unsupported or unrun column the same
token names the residual gap: the real-dispatch path is hard-denied and no real adapter
exists. It is not a second state for the control, and it does not move the row past
Implemented.

**What a state is not.** `tested-in-scope` never means "in force", and none of the four
states implies that the control is installed or registered here. A hook that is
implemented, tested and not registered in this repository is tested in its own scope and
constrains nothing; row ZT-4 says so in its Unsupported or unrun cell
(`implemented-not-active`), and §5.2 says no hook is registered here. A guard's built-in
denial that is designed for this host, not registered, and not exercised by a recorded
live run supplies no operative procedure and leaves its row at `design`; ZT-5 states that
basis and stops at `design`. Registration and in-force status are reported in the row,
never inferred from a state.

## 3. The six pillars, in the doctrine's own words

Quoted from the [doctrine page](ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md) at the pinned
blob. **Six is the whole set; this page adds no seventh pillar**, and it renames none.

| Pillar | The doctrine's own words (line) | Areas it reaches (§4) |
| --- | --- | --- |
| **Track** | "record the decision, scope and current state where another contributor can find them." (L15–16) | Governance; Data; Visibility/analytics |
| **Verify** | "run or inspect the check on the exact version being changed; record failures and skips as they occurred." (L17–18) | Applications/tools; Visibility/analytics |
| **Govern** | "confirm the action fits a current human grant and the delivery gate before executing or merging." (L19–20) | Governance; Identity; Response/recovery; Automation |
| **Hand off** | "leave enough file, command and evidence detail for the next contributor to continue without guessing." (L21–22) | Governance; Response/recovery |
| **Constrain** | "Enforce permissions in the system that accepts the action. Instructions to the agent alone do not create an access control." (L139–140) | Identity; Devices/workloads; Networks; Applications/tools; Automation |
| **Curate** | "Choose and bound the information sent to a model. Keep a record of what was included and what was excluded when that affects the result." (L158–159) | Data |

The doctrine groups them itself (L64–66): "Track, Verify, Govern and Hand off govern
project work. Constrain and Curate govern the AI agent's execution environment, including
its allowed tools, loop bounds, inputs and outputs." And it states its own ceiling
(L173–177): "This page describes the discipline; deploying a particular control plane
requires its own design and proof."

**The mapping consequence, stated before the table so it is not read into it.** Four
pillars (Track, Verify, Govern, Hand off) reach the governance and visibility areas
directly and by policy. For a consumer target repository, two (Constrain, Curate) reach
their areas by design method only, because their subject is an agent runtime Aegis does
not itself operate.

## 4. The nine practice areas, mapped to the six pillars

Nine rows, each reporting the four status columns separately. Each row's overall state
scores one applicability system, named per row here: **ZT-1 scores the Role B design-method
system (§5.1); ZT-2 through ZT-9 score Aegis's own coding-agent host (§5.2).** The Design
column lists design material for the area; evidence or design material from the system a row
does not score is context only and does not advance that row. The owner cell of every row names at least one
artifact that exists at the base revision, and the Unsupported or unrun cell of every row is non-empty: no
row can be read as covered. Row IDs are this page's; the Stage A record's §1.2 uses the
same nine.

| # | Practice area | Pillar(s) | Owner — existing skill or artifact | Design | Implemented | Tested in scope | Limitation | Unsupported or unrun |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ZT-1 | Identity | Govern, Constrain | [`agent-identity-privilege-reviewer`](../.claude/skills/agent-identity-privilege-reviewer/SKILL.md), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md), [`agent-authorization-matrix`](../.claude/skills/agent-authorization-matrix/SKILL.md) (**MANUAL-ONLY**) | `present` — the design and its failure modes | `partial` — Aegis's own host, context only (not scored here): a grant lifecycle is procedural, and it is ZT-6's row; no authenticator performs identity | none — no product runtime is tested by Aegis | Aegis's own host, context only: no session or token revocation; no federation, IdP, workload identity or JIT/PAM — each an optional, risk-driven integration, not a prerequisite (§6.1) | `not-built` — Aegis's own host, context only (not scored here): no credential-based caller identity at tool-call time |
| ZT-2 | Devices / workloads | Constrain | [enforcement host matrix](aegis-enforcement/README.md) (L253–L299, host rows L272–L281), the two L3 container profiles ([`L3-claude-container.md`](aegis-enforcement/L3-claude-container.md), [`L3-codex-container.md`](aegis-enforcement/L3-codex-container.md)), [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md) | `present` — host matrix, L3 profiles and containment review | `partial` — two container launch paths evidenced; one `L3 qualified`, one `L3 containment` | Recorded live container runs 2026-11-22: Claude CLI container `L3 qualified (container launch only)`; Codex CLI container `L3 containment (container launch only; not Aegis tool policy)` | "Aegis Guard does not detect host versions" ([aegis-enforcement README](aegis-enforcement/README.md) L255–256); per-host states are in §5.2, and the WS6 qualification record is UNRUN | `not-built` — device inventory, posture, compliance state. Per host: Claude VS Code `unqualified`; native Codex CLI `unqualified`; Codex VS Code `instruction-only; functional smoke test; uncontained`; Cursor `L2 partial — UI-observed; raw hook exit codes/JSON not logged; L3 UNRUN; uncontained`; Gemini `L2 UNKNOWN — no Aegis tool-gate result proven` (the host was exercised) |
| ZT-3 | Networks | Constrain | [`tools/aegis_guard`](../tools/aegis_guard) built-in network tokens, the L3 egress allow-list proxy ([`L3-claude-container.md`](aegis-enforcement/L3-claude-container.md), [`L3-codex-container.md`](aegis-enforcement/L3-codex-container.md)), [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md) | `present` — guard tokens and the egress profile | `partial` — lexical deny inside the guard (not registered here); egress bounded only inside the container profile | Recorded live container runs 2026-11-22 (direct egress unreachable; a non-allow-listed target refused by the proxy); the unit suite is context only and does not qualify (rule (a)) | No segmentation, mTLS, service identity or native egress proof | `not-enforced` natively — "The command scanner is defense-in-depth, not a sandbox" ([aegis-enforcement README](aegis-enforcement/README.md) L166–167) |
| ZT-4 | Applications / tools | Constrain, Verify | [`agent-tool-safety-guard`](../.claude/skills/agent-tool-safety-guard/SKILL.md) (per-tool permission matrix, argument validation, approval on high-impact actions), [`agent-harness-architect`](../.claude/skills/agent-harness-architect/SKILL.md), [`tools/aegis_guard`](../tools/aegis_guard) (per-tool policy: `allowed_tools`, `denied_tools`, `bash_allowlist`), [`agentic-loop-designer`](../.claude/skills/agentic-loop-designer/SKILL.md) | `present` — permission matrix, argument validation and approval design | `yes` — the guard exists and its rules are unit-tested | Recorded live run 2026-11-22 (Claude CLI, disposable repository; host matrix L274): a protected Write and a Bash call were denied by the hook — tool-denial scope only; argument validation and high-impact approval were not exercised | A host that never invokes the check is not constrained; nested-argument path bypass is documented ([aegis-enforcement README](aegis-enforcement/README.md) L216–L218) | `implemented-not-active` — no hook is registered in this repository |
| ZT-5 | Data | Curate, Track | [`model-context-designer`](../.claude/skills/model-context-designer/SKILL.md), [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md), [`tools/aegis_guard`](../tools/aegis_guard) built-in secret-path denials ([host matrix](aegis-enforcement/README.md) L112–L119), [`structured-output-validator`](../.claude/skills/structured-output-validator/SKILL.md) | `present` — the guard's built-in secret-path denial; design material only: context design, audit schema and output validation | `no` — no control performs in this host: the secret-path denials are `implemented-not-active` (the guard is not registered), and the context-design method produces a specification, not an operative procedure | None qualifies: the unit suite uses synthetic inputs (rule (a)); the 2026-11-23 Cursor secret-read denial is UI-observed only, not a proven hook decision; and the 2026-11-24 Cursor retest (PR #1215) recorded README and secret-read UI outcomes without a logged hook decision, so it does not qualify here (§5.2) | No runtime record of what a model saw was **found by search**, not proven absent | `not-built` — classification, labelling, data-loss prevention, residency |
| ZT-6 | Governance (cross-cutting) | Govern, Track, Hand off | [approval register](approvals/APPROVAL_REGISTER.md), [`human-approval-boundary`](../.claude/skills/human-approval-boundary/SKILL.md), [approval lifecycle grading](approval-lifecycle-grading.md), [`agent-governance-audit`](../.claude/skills/agent-governance-audit/SKILL.md), [delivery workflow](delivery-workflow.md) | `present` — the register, the stage rules and the approval boundary | `yes, procedurally` — grants, scopes, stages, reviews and receipts are operative | The repository's own merge and review history, named: AEGIS-APR-155 (the approval-register entry recording PR #951's merge) records SD-F PASS comment 6472776627 at exact head `e7ee40d9` and merge receipt 6474213196 ([approval register](approvals/APPROVAL_REGISTER.md) L7419–7431) | The review coverage is procedural; no machine check verifies the narrative record | `design-only in machine terms` — "No machine check verifies the narrative content of the 'Aegis skills applied' section, the review-coverage record or the reuse assessment" ([`role-a-source-library-rules.md`](role-a-source-library-rules.md) L96) |
| ZT-7 | Visibility / analytics | Verify, Track | [`audit-log-architect`](../.claude/skills/audit-log-architect/SKILL.md) (event taxonomy, record schema, append-only), [`observability-operator`](../.claude/skills/observability-operator/SKILL.md) (**MANUAL-ONLY**) | `present` — event taxonomy and record schema | `no` — no telemetry pipeline was found by search | none — no telemetry path in the tracked tree | The absence is a search result, not a host observation | `not-built` — no correlation store, retained event stream or dashboards; host logs belong to the host, not to Aegis |
| ZT-8 | Automation / orchestration | Constrain, Govern | [`tools/aegis_delivery_control`](../tools/aegis_delivery_control/README.md) — authority → intent → dispatch → receipt → validator | `present` — the delivery-control stages and the CI checks | `synthetic-only` — offline suites exercise synthetic inputs only | None qualifies: the offline suites are synthetic, so rule (a) caps the row at `implemented` | No policy-driven auto-remediation; no real adapter | `synthetic-only` — "`require_real_dispatch` still always denies a real dispatch" (delivery-control README L845–849) |
| ZT-9 | Response / recovery | Govern, Hand off | [`authority-invalidation-architect`](../.claude/skills/authority-invalidation-architect/SKILL.md), [`agent-containment-reviewer`](../.claude/skills/agent-containment-reviewer/SKILL.md), [`tools/resource_audit`](../tools/resource_audit/README.md) cleanup permits | `present` — revocation mechanics, kill switches and cleanup permits | `partial` — revocation mechanics for coordinator keys and grants; permits expire and carry a one-use nonce | None qualifies: the unit suites use synthetic inputs, and no live permit run is recorded | No incident-response automation; no restore or rollback proof for a coding-agent host | `not-built` — no live session or token revocation for this host |

**Reading the table as a whole.** The furthest column on each row's scored system:
two rows are `design` (ZT-1, ZT-5), two are `implemented` (ZT-8, ZT-9), four are
`tested-in-scope` (ZT-2, ZT-3, ZT-4, ZT-6) and one is `unsupported-or-unrun` (ZT-7). ZT-1
stays `design` on the Role B design-method system
because its Implemented `partial` is the grant lifecycle, which the row attributes to
ZT-6, not an identity mechanism. ZT-5 is `design` on Aegis's own host because the guard's
built-in secret-path denial is designed for this host but the guard is not registered, so
nothing performs it; `model-context-designer` supplies design material for a product
runtime only (§2). ZT-7 is `unsupported-or-unrun` because its Design `present` is an event
taxonomy and record schema — design material, not a designed telemetry control — so (c)
applies. All nine carry a non-empty limitation cell. The distribution is not a score: it
counts where each control stands, and the limitation cell beside it carries the meaning.

### 4.1 The consequential-action evidence contract

These are the repository owner's five groups for the consequential-action evidence contract, as designed in the Stage A record §3.2. Each group names at least one existing owner artifact; all cited paths resolve in this repository at this revision. This section defines no record schema and adds no gate, service or approval step. Ownership here names the design or owner artifact responsible for the group, not an implementation claim; the §4 table above remains the record of implementation status and caveats such as `MANUAL-ONLY` and `implemented-not-active`.

1. **Field group 1 — task / actor / scope; source / context references.** Owners: `agent-identity-privilege-reviewer` ([`.claude/skills/agent-identity-privilege-reviewer/SKILL.md`](../.claude/skills/agent-identity-privilege-reviewer/SKILL.md)), [`docs/approvals/APPROVAL_REGISTER.md`](approvals/APPROVAL_REGISTER.md), and `model-context-designer` ([`.claude/skills/model-context-designer/SKILL.md`](../.claude/skills/model-context-designer/SKILL.md)).
2. **Field group 2 — proposed action and policy version / decision.** Owner: [`tools/aegis_guard`](../tools/aegis_guard).
3. **Field group 3 — applicable grant / expiry.** Owner: [`docs/approval-lifecycle-grading.md`](approval-lifecycle-grading.md).
4. **Field group 4 — execution receipt and independently verified result.** Owner: [`tools/aegis_delivery_control`](../tools/aegis_delivery_control/README.md).
5. **Field group 5 — correlation, errors/unknowns, time and cost.** Owners: `audit-log-architect` ([`.claude/skills/audit-log-architect/SKILL.md`](../.claude/skills/audit-log-architect/SKILL.md)), `observability-operator` ([`.claude/skills/observability-operator/SKILL.md`](../.claude/skills/observability-operator/SKILL.md)), and [`tools/aegis_delivery_control`](../tools/aegis_delivery_control/README.md).

## 5. Applicability: two systems, reported separately

These are **two different systems** and every row above keeps them apart: each row scores
exactly one of them, named in §4, and evidence from the other system is context only. Merging them is the error that would turn a product-design method into a false claim
about Aegis's own runtime.

### 5.1 Designing agent-enabled products

Aegis designing for a product team, or a consumer repository — Role B. The skills are
**design methods** that produce a specification for someone else's runtime;
`agent-harness-architect` says it itself: "Auto-invocable: a pure design skill — it
produces a spec and changes no live system, wires no credentials, and grants no
authority."

| State | Designing agent-enabled products |
| --- | --- |
| Design | Present: six design areas carry the design method for identity, tools, context, audit, authority invalidation and the harness (ZT-1, ZT-4, ZT-5, ZT-6, ZT-9). |
| Implemented | Not Aegis's to claim — a product's implementation belongs to the product repository. |
| Tested in scope | Skill evaluations only (`evals.json` per skill; `trigger-evals.json` where triggers overlap). No product runtime is tested by Aegis. |
| Unsupported or unrun | No maturity claim for any product; device posture, network segmentation, data-loss prevention and the optional federation integrations are unbuilt in the methods themselves. |

### 5.2 Aegis's own coding-agent host

The agents working in this repository. The controls are the repository's own rules and
gates, plus the components that are **not installed here**.

The 2026-11-22 container runs and the 2026-11-23 hosted runs below are recorded in the
[host matrix](aegis-enforcement/README.md); they are not the WS6 qualification run. The
WS6 record is **UNRUN** — `Status: UNRUN`, "No host session has run. No one-run grant is
recorded" — and it moves no host-table label.

The two L3 container profiles are [`L3-claude-container.md`](aegis-enforcement/L3-claude-container.md)
and [`L3-codex-container.md`](aegis-enforcement/L3-codex-container.md); the L3 egress
allow-list proxy is the one those profiles define.

| State | Aegis's own coding-agent host |
| --- | --- |
| Design | Present: the doctrine, the register, the stage rules and the host matrix exist and are maintained. |
| Implemented | Partial: CI checks are implemented and run; the guard and the cleanup hook are implemented and **not registered**; the delivery control is **synthetic-only**. |
| Tested in scope | Recorded runs: two live container runs dated 2026-11-22 (Claude CLI container `L3 qualified (container launch only)`; Codex CLI container `L3 containment (container launch only; not Aegis tool policy)`); one live Claude CLI run dated 2026-11-22 (`L2 tool gate; L1 UNRUN`); hosted runs dated 2026-11-23: Codex VS Code (`instruction-only; functional smoke test; uncontained`), Cursor (`L2 partial — UI-observed; raw hook exit codes/JSON not logged; L3 UNRUN; uncontained`); Gemini (external record, not a repository-hosted run; `L2 UNKNOWN — no Aegis tool-gate result proven`, the host was exercised); the Cursor retest dated 2026-11-24 at PR #1215 (the empty-string `cwd` Shell path was retested in 3.24.18 session A and a 3.31.15 E1 run; sessions B/C recorded README and secret reads as host-level UI outcomes, and the Cursor row's raw hook exit codes/JSON were not logged, so the retest does not qualify ZT-5's secret-path denial; merged in `626d304`; the empty-string Read default remains unit-tested only). Context only, not qualifying: the unit suites for the guard, the cleanup control and the delivery control (synthetic inputs, rule (a)). Claude VS Code and native Codex CLI are unqualified. |
| Unsupported or unrun | No registered hook; no runtime telemetry; no session revocation; no device inventory, posture or compliance state; the WS6 host-qualification record is **UNRUN** (`Status: UNRUN`, "No host session has run."), a separate qualification run and not a denial of the 2026-11-22/23 records above. |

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
to this case**, not "covered": an N/A row is not a pass, and the pillar mappings and
row IDs are §4's so this table can be checked against the crosswalk.

| Row | Case verdict | What actually applies here | Explicitly N/A, with the reason |
| --- | --- | --- | --- |
| ZT-1 Identity | Applies — attribution only | The record names the human principal (`github:ada-dev`) and the acting agent together; the local operating-system account is the only executor identity. | N/A: a separate agent identity, federation, an identity provider, workload identity and JIT/PAM are optional upgrades this case does not take — one person, one account, one machine, so no directory and no second principal exist. Limitation: the record attributes, it does not authenticate. |
| ZT-2 Devices / workloads | Applies minimally; fleet controls N/A | One workstation is the whole estate: patched OS, full-disk encryption, a standard (non-admin) user, the agent instructed to stay within the repository directory (not enforced). | N/A: device inventory, posture, compliance state, a management plane, fleet quarantine — there is no fleet and no management plane, and a one-row inventory would be the machine itself. |
| ZT-3 Networks | Mostly N/A; outbound only | The install makes outbound calls to the package registry and the agent makes calls to the model API: pin the exact version, review install scripts, run no listening service. | N/A: segmentation, mTLS, service identity, east-west policy, an egress proxy — there is no service-to-service traffic, no tenants and no server. Limitation: the host firewall is the only boundary. |
| ZT-4 Applications / tools | Applies — the highest-risk row | The dependency install is a code-execution action: exact argv (no shell string), one package only, a one-time approval, review of `postinstall`, validation of the resulting lockfile. | N/A: an enterprise app catalog, an SSO tool registry, per-tenant tool policy — one user, one toolchain. Limitation: no Aegis hook is registered, so the host's own permission mechanism is the gate, and the crosswalk records the Aegis guard as implemented but not active. |
| ZT-5 Data | Applies | Minimize context: no secrets, no registry token in a file, no raw prompt bodies; record hashes of the manifest and the lockfile; exclude `.env` by default. | N/A: tenant scoping, data residency, data-loss prevention, classification labels — one tenant (the developer), one machine and one jurisdiction. Limitation: local logs are not a durable audit store. |
| ZT-6 Governance | Applies | The human is owner, approver and operator: a one-time grant for this action, recorded as a self-grant. `human-approval-boundary` says proceed only within a current grant. | N/A: four-eyes separation, an approval committee, delegated administration — one human, so no second approver exists. Compensating limit: the record marks the self-grant and the self-review, and **an operation whose applicable assurance requires an independent approver is refused or deferred, never self-approved.** |
| ZT-7 Visibility / analytics | N/A for telemetry; minimal local record | Keep the host transcript, command output and git history locally; they are diagnostic. | N/A: dashboards, a correlation store, a SIEM, a retention policy and external telemetry are optional and none is operated here — no team and no operated pipeline, and Aegis operates none (the Implemented column records `no`, **found by search**). Limitation: local logs are not tamper-evident durable evidence. |
| ZT-8 Automation / orchestration | N/A for orchestration; CI only if present | If the repository runs GitHub Actions, CI is the automated check; otherwise tests run locally. | N/A: multi-agent orchestration, policy-driven auto-remediation, real dispatch, fleet automation — one agent and one developer, and `tools/aegis_delivery_control` is synthetic-only and is not used. |
| ZT-9 Response / recovery | Applies minimally | Stop the agent; remove the package and restore the lockfile; `git revert`; rotate the GitHub token if an install script could have read it; inspect `postinstall`. | N/A: live session or token revocation, incident-response automation, fleet containment, host rollback proof — there is no session store and no control plane, so revocation here means stop-and-rotate. |

**What this case buys: nothing.** No row requires a new account, subscription, service,
vault or hardware. The optional upgrades are choices, not prerequisites: an independently
controlled reviewer — a second person, or a reviewer account administered independently of
the operator — upgrades ZT-6's four-eyes gap; a hosted CI with retained logs
upgrades the ZT-7 and ZT-8 evidence; a secrets manager upgrades ZT-5 custody; a
device-management plane upgrades ZT-2 posture. Each purchase is optional and each buys
only the row or rows named.

**The refusal that does not bend.** In this case one human holds every role, so the
temptation is to let the operator approve the operator. A **protected action** is an action
whose applicable assurance — the skill, policy or repository rule that governs it —
requires an independent approver; a merge, a release, a credential change or a destructive
cleanup is protected when, and only when, that assurance says so. A protected action is
**refused or deferred, never self-approved**. Where the case has no independent approver,
that action waits; the absence of a second person is a reason to defer, never a reason to
sign twice. An action that does not require an independent approver may proceed under an
active scoped grant with the self-grant recorded.

### 6.3 What this case cannot show, and must say so

The `key: value` strings in the last column below are illustrative local labels, not field
names, not a schema and not a record format (§9).

| Cannot show | Why (crosswalk evidence) | What a local record could say (illustrative labels, not fields) |
| --- | --- | --- |
| Authenticated agent identity | No credential-based caller identity at tool-call time; one operating-system account | `authenticated_identity: not available`; attribution only |
| Enforcement by Aegis | No hook registered; the guard and the cleanup hook are implemented-not-active | Only the host's own permission mechanism is the gate; instructions to the agent are not an access control; Aegis supplies design guidance, not enforcement; the developer keeps the local record |
| Independent human review | One human; four-eyes is N/A | `self_grant: true`, with the self-review limit stated |
| Durable, tamper-evident audit | No telemetry or retention pipeline (ZT-7, found by search) | The local transcript is diagnostic; durable evidence goes to the repository's own record |
| Live revocation | No session or token store | Stop-and-rotate; no revocation claim |
| Device posture, network segmentation, data-loss prevention, the optional federation integrations | No fleet, no services, no tenants, no directory | Each of those sub-items is marked N/A with its reason, not "covered" |

**What it does not prove either:** that `ada-dev` is who the account says, that the
package is safe, or that the action was wise. It records authority and result, not
judgment.

## 7. Reuse: existing work that must not be duplicated, and the #1345 pilot

**The #1345 reuse statement.** This page reuses the **#1345 controlled pilot** and does
not duplicate it. It runs no pilot, no host session, no test matrix and no ledger change;
it adds no test design to that pilot's scope and does not reopen its verdict. Where this
page needs a measurement, it cites the pilot's own definitions as the Stage A record
§7.3 records them (§8), and it states which of them have no pilot instrument rather than
borrowing an identifier for them.

| Existing work | State at the base revision | Why this page does not duplicate it | Citation |
| --- | --- | --- | --- |
| #1345 controlled pilot | Recorded in the Stage A record §6 and not re-checked here: open, with plan r2 an ACCEPT for design only | No pilot run, no host session, no test matrix, no ledger change; the pilot's verdict is untouched | Issue #1345; its r2 design-only ACCEPT comment and the #910 review lane are cited, with the four other work-area tokens, in §7.1. The WP1 errata entry proposes the requirement (clause (h)); the citations are here, not in the errata. |
| Host, credential and enforcement work | [`docs/aegis-enforcement/README.md`](aegis-enforcement/README.md) (28,037 B), the two L3 profiles, `tools/aegis_guard` | No host row changes, no host test runs, no hook is installed; these artifacts are mapped as owners and their limits are quoted | [`docs/aegis-enforcement/README.md`](aegis-enforcement/README.md), [`L3-claude-container.md`](aegis-enforcement/L3-claude-container.md), [`L3-codex-container.md`](aegis-enforcement/L3-codex-container.md), [`tools/aegis_guard`](../tools/aegis_guard) — each resolves at the base revision |
| Cleanup control | [`tools/resource_audit`](../tools/resource_audit/README.md) under AEGIS-DESTRUCTIVE-CLEANUP-001; the hook is implemented and not registered | The cleanup permit is cited as the ZT-9 owner; no permit, ledger, anchor or hook changes | Path above |
| Behavioral Eval Runner | [`tools/behavioral_eval_runner`](../tools/behavioral_eval_runner) — a protected path | No eval case, runner file or gate is touched; this page adds no evaluation | Path above |
| Consumer readiness | [`docs/evidence/consumer-readiness`](evidence/consumer-readiness) (19 tracked files, including the UNRUN host qualification) | The page is source-only and is not in the pinned starter set, so no re-pin follows | Path above |
| The framework-wide standard lane (#1352) | A separate lane with its own Stage A record and owner directive, as recorded in the Stage A record §6 | That lane amends plan and audit owners; this page amends no stage, gate, checklist or bound field | Issue #1352; its state is recorded in the Stage A record §6 |

### 7.1 Duplicate-check citations (WP1 errata clause (h))

The WP1 errata entry proposes clause (h) to the Stage A inventory: a duplicate-check section
must cite the #1345 controlled pilot, its r2 design-only ACCEPT comment, the #910 review
lane, and the four other work areas by path, using the exact tokens AZ-8's closure greps.
**The errata proposes the requirement, not the citations; the citations are carried here.**
This is a citation-rule check, not the AZ-8 duplicate-check closure; AZ-8 remains UNRUN.
The Exact token column reproduces the seven fixed-string tokens of the AZ-8 closure in the
Stage A record §11 (each is grepped with `git grep -c -F`). Each token below appears verbatim.

| Work area | Exact token | Citation |
| --- | --- | --- |
| #1345 controlled pilot | `issues/1345` | Issue #1345 — the controlled pilot this page reuses (§7) |
| r2 design-only ACCEPT | `7642317241` | The pilot's r2 ACCEPT comment [7642317241](https://github.com/ModernNomad-98/Project-Aegis/issues/1345#issuecomment-7642317241) on issue #1345 |
| #910 review lane | `issues/910` | Issue #910 — the review-lane record |
| Host, credential and enforcement work | `aegis-enforcement` | [docs/aegis-enforcement/README.md](aegis-enforcement/README.md) — the host matrix |
| Cleanup control | `resource_audit` | [tools/resource_audit](../tools/resource_audit/README.md) — cleanup permits |
| Behavioral Eval Runner | `behavioral_eval_runner` | [tools/behavioral_eval_runner](../tools/behavioral_eval_runner) — a protected path |
| Consumer readiness | `consumer-readiness` | [docs/evidence/consumer-readiness](evidence/consumer-readiness) — 19 tracked files |

**Standing holds retained.** No implementation, no protected edit, no merge, no tracker
write, no host access and no spend follows from anything on this page.

## 8. Measurement: the six measures and their pilot slot

The owner requires that a later change be measured on accepted work, latency, token and
rework cost, false denials, user interventions and compatibility, against a
risk-appropriate baseline rather than an arbitrary overhead threshold. **No baseline
exists today**, and this page does not invent one.

| Measure (owner's name) | Pilot slot | Current state |
| --- | --- | --- |
| Accepted work | **M1** Accepted requirements | The pilot records "0 of 5 acceptance receipts located in the searched sources"; its [status comment 7638965624](https://github.com/ModernNomad-98/Project-Aegis/issues/1345#issuecomment-7638965624) records "M1 0 accepted/5 proposed" and "M2–M6 missing" |
| Latency | no pilot slot | `UNRUN` — the pilot defines no denominator for latency |
| token and rework cost | **M5** Token and rework cost | The pilot records it as MISSING |
| False denials | no pilot slot | `UNRUN` — M2 is *false-green* outcomes, a different measure |
| User interventions | **M6** Human interventions | The pilot records it as MISSING, with no intervention log |
| Compatibility | no pilot slot | `UNRUN` — no instrument exists |

**Three of the six have a pilot slot and three have none.** The pilot also measures
three things the owner did not name — false-green outcomes, unique security findings and
review coverage — and this page does not reassign those identifiers to the owner's
measures. Where a measure has no instrument, the honest value is `UNRUN`, not a borrowed
number. The pilot's status comment is cited in the M1 row above, where the measure is
stated, not deferred to §7.

## 9. What this page does not carry, and what is not claimed

- **No record schema; the §2 reporting vocabulary is page-local.** The five-group
  evidence contract is summarised in §4.1, with its groups and owner citations. The
  authoritative statement remains the [Stage A record §3.2](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667564128)
  (see the pinned inputs above); §4.1 is a crosswalk summary only and does not restate the full
  contract. This page defines no record schema or record format; do not cite it as a contract
  or as a record schema.
- **No ZTAA compliance is claimed.** No Aegis artifact conforms to ZTAA, no row above
  uses a compliance token, and the four states describe design, code, tests and absence —
  never conformance. Nor is any framework conformance claimed: NIST SP 800-207 and the
  CISA Zero Trust Maturity Model v2.0 are named as foundations, no maturity stage is
  mapped, and no framework text was read to fill a cell.
- **No runtime enforcement.** The status columns, the basis statements and the limitation
  cells name what is not in force; the guard and the cleanup hook are
  implemented-not-active. A documentation page cannot move an enforcement row, and this
  one does not.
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

The page is a maintained artifact, and it re-opens as a whole in four cases:

1. **A framework column is added, or a framework edition changes after one is added.**
   This page holds no framework columns today, so no cell is a framework-facing claim. If a
   framework column is ever added, a new NIST SP 800-207 revision or a new CISA Zero Trust
   Maturity Model edition re-opens every cell in that column at once. The route is to
   detect the delta with
   [`framework-edition-tracker`](../.claude/skills/framework-edition-tracker/SKILL.md),
   then propose the specific edits with
   [`framework-mapping-refresher`](../.claude/skills/framework-mapping-refresher/SKILL.md)
   — a proposal for human review, never an auto-applied edit. The absence of framework
   columns is what keeps a delta from silently invalidating a cell that was never verified
   against framework text.
2. **A named owner is renamed or retired.** Every owner cell names a path or a skill. A
   retired skill makes its rows stale, and the rows are the page's whole substance.
3. **The Stage A record is revised.** The record is the pinned input; if a later revision
   changes a row's basis, the row moves with it and the pin table at the top is updated.
4. **A cited input file or a cited line changes.** The line references and quoted text on
   this page were read at the pinned base revision. If a cited file, its quoted text or its
   line numbering changes, re-read and update the affected cell before relying on it; the
   pin table records the revision read.

**Row changes are diffs, not rewrites.** A row is edited only against the revision it was
read at, with the command that shows the change, and the pin table records the new
revision. **A crosswalk cell is a mapping claim, not an operating result**, and what
[`multi-framework-crosswalk`](../.claude/skills/multi-framework-crosswalk/SKILL.md) requires
of a compliance crosswalk applies unchanged here: cover the design, label the residue,
mark what is unverified, and never infer operated satisfaction from a filled cell.
