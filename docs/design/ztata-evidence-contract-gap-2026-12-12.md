# ZTAA consequential-action evidence contract — gap analysis (WP3)

**Record:** WP3 gap analysis · **Work item:** "Evidence contract gap proof for the ZTAA
consequential-action record" (WP3, the third package of the ZTAA programme) · **Disposition:**
analysis only; the result is **no contract needed for the action classes whose operation an Aegis
owner records, with one material gap — the operation of a guard-mediated tool call — and a narrowed
merge-verification residual (9 of 300 window runs not successful — the 299 in-window two-parent
commits at 290 success, 5 failed and 4 cancelled, plus the pre-window #1000 run — and register coverage)
returned to the owner** (§7).
**No ZTAA compliance is claimed.** This record is not a certification, a compliance statement, an
implementation, or a claim that anything is enforced at runtime.

| Field | Value |
| --- | --- |
| Base revision | `origin/main` `37df3d7e3cb44f63a1f4028ea87b06232d511a05` (2026-12-12 18:50:45 -0800); every repository quotation below is read from a blob at that revision |
| Branch | `docs/ztata-wp3-gap-20261212`, cut from `origin/main` |
| Pinned input | `SA-ZTAA-2026-12-12-R3.md` (r3, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`), §3.2's five field groups. **r3 was not edited**; the corrections this analysis makes to it are in §8 |
| Authored by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `zt-wp3`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review-response revision by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `wp3-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Approved-fix revision by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `wp3-f12`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| R-1 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `wp3-r1-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| T4 correction by | DeepSeek V4 Flash — DeepSeek Harness lane applying `WP3-T4-CONTINGENCY-2026-12-13` Variant A, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Written | 2026-12-12, America/Los_Angeles (timing in §11) |
| Output path | `docs/design/ztata-evidence-contract-gap-2026-12-12.md` (this file, in the repository) |
| Scope | Read-only analysis of existing owners; one documentation file added. No schema, register, gate, tool, skill, spec or measurement was written. No host run, ledger change, paid call, merge or push to `main` |

**What this record is.** The bounded answer to one question the directive makes decisive: *does the
evidence contract r3 §3.2 proposes fill a proven gap, or do the existing owners already carry every
field?* The directive forbids a new register, gate or schema without a proven gap and makes "no
contract needed" an allowed outcome, so this record tests each field against the artifact that would
own it, quotes that artifact and line, and then states one conclusion.

**What this record is not.** It is not the contract, a draft of it, or a substitute for one. It
writes no field list, no schema, no template and no spec. If it found a gap, the instruction was to
stop and return the gap for the owner's decision — §7 records the material gap and the narrowed
merge residual it found, why the earlier universal was withdrawn, and what would change the
judgment again.

## 0. The test, and the vocabulary

**Test applied to each field.** r3 §3.2 says what a consequential-action record "must carry". For
each such item this record asks: **is that item recorded by an owner that exists at
`origin/main` and is in force for this repository's work?** A field is covered when at least one
owner records it, even if the owner is procedural or text-based, because a contract's only job here
would be to *route* a field to the owner that records it. Ownership is decided by the artifact's own
text, not by a listing that mentions the same names.

**Status vocabulary (closed, so a reviewer can test it):**

- **ALREADY RECORDED** — an existing owner has a defined field, record shape, event or rule that
  carries this item, and §3 quotes it.
- **PARTIALLY** — an existing owner carries part of the item, or carries it only for a named subset
  of actions; §4 states the subset and whether the remainder is material.
- **NOT RECORDED** — no owner at `origin/main` carries the item anywhere.

**Scope of each verdict.** Each field is judged across every in-scope operating action class — a
repository change, a merge, a cleanup and a guard-mediated tool call — not against its best class. An
owner that carries the item only for a named subset of those classes makes the field **PARTIALLY**,
even where the owner is precise. The delivery-control kernel is **synthetic**: it is never counted as an
operating class or as evidence that an action happened, and every citation that uses it marks it
*synthetic shape*. Seven rows move to PARTIALLY on this rule (§4.5), and §2's
count line does the arithmetic.

**What "material" means here.** A field is material if, without it, a reader cannot answer the
question the contract exists to answer: *who did what, under which authority, did an independent
check confirm the result, and what did it cost?* — where **"what did it cost" means a recorded
bound, or an explicit unknown with its reason, and never an inferred zero.** A field that is not
machine-enforced but is recorded by rule or in text is **not** a missing field — enforcement is a
different question, and r3 already separates "not enforced at runtime" from "not documented" (§2.5,
N1–N7 vs D1–D6).

**Consequence of the test.** A gap exists when an item is **NOT RECORDED** anywhere **or when the
unrecorded part of a PARTIALLY item is material for an action class the contract covers** — a
partial verdict is not a free pass. "Scattered across four owners with no index" is the
cross-reference absence r3 records as **D3**, and an index is not evidence: adding one records no
field.

**How owners are weighted, uniformly.** A definition, vocabulary or design method is cited for the
*shape* of a field, never counted as the record of an actual action: the cnc contract says of itself
"not repository policy" and supplies vocabulary, and a skill supplies a method. A synthetic or
offline kernel is cited for the shape of a receipt, not as evidence that a real action happened. An
owner counted for a verdict must record Aegis's own work at `origin/main`. Applied to the table,
this rule keeps item 1.2 PARTIALLY (the cnc contract's `responsibleActor` is a vocabulary entry, not
an operating record), keeps 2.2 and 3.2 PARTIALLY on the guard's policy hash and the grant lifecycle
alone, leaves 4.1 and 4.3 PARTIALLY on the change and pre-merge records rather than on the synthetic
kernel's ledgers, records 4.2 ALREADY on the D60 post-merge lane (§4.6), and leaves 5.4 PARTIALLY on
the register's ceilings alone. The count
therefore depends on this weighting.

## 1. Read set and byte identity

The checkout the session started in is **not** the revision analysed: `git rev-parse HEAD` there
returned `370bc8db75faf251b28ad0e328e559cbcd320866`. The
analysis therefore ran in a clean worktree of `origin/main` (`37df3d7e`), and every artifact below
was identified by its blob id at that revision (`git rev-parse origin/main:<path>`,
`git cat-file -s`), which is the byte-identity check for this read set.

| Artifact (owner, or quoted method) | Blob (SHA-1) at `origin/main` | Bytes |
| --- | --- | --- |
| `AGENTS.md` | `3cf287e51e7eaa02081c7b3c66767cbeeccc3035` | 46,471 |
| `docs/delivery-workflow.md` | `4f2e6f97909f2cee1cad189aa0191a2c73b60a08` | 109,713 |
| `docs/role-a-source-library-rules.md` | `eec19191e8a1a42af9187720e88103d8ee3d67af` | 17,038 |
| `docs/aegis-enforcement/README.md` | `b2e852f46759fb2de2d8f02b7b7c936e197a5e7b` | 28,037 |
| `tools/aegis_guard/README.md` | `e6e6b47ea324a1506dbfa73ea821adabcebe88fe` | 14,631 |
| `tools/aegis_guard/cli.py` | `cf8f5e70066e462793e4034474e4f31f59fed47e` | 37,170 |
| `docs/approvals/APPROVAL_REGISTER.md` | `794582855f9a9da3eda818b587fce882ef694e3a` | 709,329 |
| `docs/approval-lifecycle-grading.md` | `156351ccd3431ea57e6338be106135be3f2e5634` | 6,751 |
| `tools/aegis_delivery_control/README.md` | `d7df8aaaf466f8196495fcbdc7d41bea7cb63cfc` | 51,114 |
| `tools/aegis_delivery_control/contracts.py` | `65c119b0724c287d9866c38648234e3f51710a30` | 116,673 |
| `tools/aegis_delivery_control/cnc/cnc-evidence-contract-v2.json` | `25dc3c0a4e1af61644c6a3da008e5503eb6e5de4` | 4,690 |
| `.claude/skills/audit-log-architect/SKILL.md` | `cf76e9f6041230d8cfaa5d302339a55acece0637` | 12,137 |
| `.claude/skills/observability-operator/SKILL.md` | `26d3a992bafd5cd1f752d40a32185aee016644c6` | 11,094 |
| `.claude/skills/usage-metering-and-cost-attribution-pipeline-designer/SKILL.md` | `ead530e651111931fb9e8845ea5defa8733ec1fa` | 14,103 |
| `.claude/skills/model-context-designer/SKILL.md` (method, not a record owner — §2 row 1.5) | `1f1f7d9dcdd8a48072ce0d05f85504ff1fc088bf` | 19,611 |
| `docs/conformance/evidence-binding-v1.json` | `f2dc2cb567365432441f984e704d9ff7cca53f82` | 1,303 |
| `.github/workflows/validate-skills.yml` (D60 `push: main` lane; §3.4, §4.6) | `81435528e019843efdcb7cdddf857bec376f94e6` | 45,703 |

Eight of these blob ids reproduce r3's own read set exactly (`4f2e6f97…`, `eec19191…`,
`b2e852f4…`, `79458285…`, `156351cc…`, `d7df8aaa…`, `f2dc2cb5…`, and `1f1f7d9d…`, r3 L83), so this
analysis reads the same bytes r3 quoted. §2.5's negative claims were not re-run; this record cites
them as r3's. It adds one bounded absence claim of its own: the 0-match grep recorded in §4.1 for
`actor`, `principal` and `agent_id` in `tools/aegis_delivery_control/contracts.py`.

## 2. The per-field table

r3 §3.2's five groups are split here into 18 atomic items, so a reviewer can test one verdict at a
time. The "Owner" column names the artifact that records the item; the "Where" column gives the exact
lines quoted in §3.

| # | Field (r3 §3.2 wording, split into atomic items) | Verdict | Owner that records it | Where |
| --- | --- | --- | --- | --- |
| 1.1 | task / work item | ALREADY RECORDED | approval register entry (each grant names its work); delivery workflow plan-of-record and `SD-C` head/tree/base; delivery-control `item_id`/`plan_id` (synthetic shape — not counted); AGENTS.md "name and time every work item" | register L153–167; workflow L197; contracts.py L394–406; AGENTS.md L409–421 |
| 1.2 | acting agent | PARTIALLY (§4.1) | role-a rule naming the AI in PR/commit/comment text; cleanup ledger "by whom"; git commit author | role-a L40–43; AGENTS.md L156 |
| 1.3 | human principal | ALREADY RECORDED | approval register `Date / Grantor` | register L155 |
| 1.4 | granted scope (allowed and forbidden) | ALREADY RECORDED | approval register `Scope allowed` / `Scope FORBIDDEN`; grant `target` | register L158–162; approval-lifecycle L53–59 |
| 1.5 | source / context references | ALREADY RECORDED | evidence-binding record (`source_revision`, per-record `bytes`+`sha256`); role-a skills table (source revision or SKILL.md sha256) | evidence-binding L2–8, L22–25; role-a L77; method (not a record owner): model-context-designer L27–31 |
| 2.1 | the exact proposed operation | PARTIALLY (§4.2) — **material for the guard-mediated class** | the change record fixes it (`SD-C`: commit SHA + tree + base); delivery-control intent records the effect's digest (synthetic shape — not counted); the guard's decision object does **not** carry it, and no Aegis owner records the operation of a guard-mediated tool call | workflow L197; delivery-control L323–330; contracts.py L286–301; guard README L48–51 |
| 2.2 | policy identity / version | PARTIALLY (§4.5) | guard `policy_sha256` over the exact policy bytes and schema `aegis.policy/1` — the guard path only; delivery-control `budget_policy_digest`, `plan_schema_version` (synthetic shape — not counted) | aegis-enforcement L72–79, L88–90; guard README L48–51; contracts.py L394–411 |
| 2.3 | the decision and its reason | ALREADY RECORDED | guard `decision`+`reason`; register GRANT / POLICY DECISION / EXPIRED events; stage verdicts `SD-A`–`SD-G` | guard cli.py L156–169; register L30–33; workflow L185–211 |
| 3.1 | applicable grant, its terms and expiry | PARTIALLY (§4.5) | grant terms `usage`, nullable `expires_at`, immutable `approval_id`; register `Expiry / use limit` — both exist for actions that run through the approval path, and the guard path decides on a policy, not a grant's terms | approval-lifecycle L51–59; register L167 |
| 3.2 | expiry / revocation / consumption state, at an effective time | PARTIALLY (§4.5) | approval-lifecycle events with `event_id`, `approval_id`, `target`, effective `at`, `successor_id`; register append-only lifecycle events; delivery-control authority-lifecycle fact (synthetic shape — not counted) | approval-lifecycle L61–71; register L8–11; contracts.py L161–183 |
| 3.3 | "or the fact that none applies" | PARTIALLY (§4.3) | a deny decision records that no policy allowed the call; escalation records absent authority; no owner has an affirmative "no grant applies" field | guard README L36–46; AGENTS.md L368–371 |
| 4.1 | execution receipt | PARTIALLY (§4.5) | the change record's head/tree/base fix what was to run; the `SD-G` receipt is a pre-merge status table over `MG1`–`MG5` plus the `SD-F` comment ID, not the executed merge; a cleanup is fixed by the ledger's exact IDs; the register's "Merge facts (verified)" records the merge commit, tree, parents and exact head merged where an entry accounts for the merge (AEGIS-APR-155 L7424; AEGIS-APR-153 condition (vii) L7396); delivery-control's separate ledgers are the synthetic shape, labeled separately and not counted | workflow L197, L201, L276–289; AGENTS.md L156–158; register L7396, L7424; delivery-control L331–334, L371 (synthetic shape — not counted) |
| 4.2 | independently verified result | ALREADY RECORDED | "no agent performs two stages"; the `SD-F` posted verdict by a non-author, accepted at `MG2` — a check of the **candidate** at the exact head **before** execution; and the D60 `push: main` lane's post-merge run, whose `head_sha` is the merge commit for 299 of 299 in-window two-parent main commits (the 295 of 295 `Merge pull request #…` title subset plus #1212, #1225, #1228 and #1229), created after the merge — a primary, post-execution record bound to the executed merge, on the merge class only; 9 of 300 window runs failed or were cancelled, an outcome exception disclosed in §4.6, not an absent record; the register's "Merge facts (verified)" is the same check recorded per entry; delivery-control's validator ledger is the synthetic shape, labeled separately | AGENTS.md L359–367; workflow L200, L374; validate-skills.yml L8–15, L21–23; register L7396, L7424, L1466–1467, L2891–2892; delivery-control L331–334 (synthetic shape — not counted) |
| 4.3 | verification bound to the exact operation, not a later one | PARTIALLY (§4.5) | `MG2` binds the verdict to the exact head and a bound-fields hash — the head reviewed, not the merge as executed; `dispatch.py`'s receipt comparison is the synthetic shape, labeled separately | workflow L374; delivery-control L372 (synthetic shape — not counted) |
| 5.1 | correlation key | PARTIALLY (§4.5) | delivery-control id set (`repository_id`, `run_id`, `item_id`, `logical_effect_id`, `attempt_id`, `event_id`), synthetic and labeled separately; PR number + head SHA for repository actions; the audit taxonomy's `correlation/request id` is a method — a guard-mediated call has no correlation key | contracts.py L286–301 (synthetic shape — not counted); audit-log-architect L83–87 |
| 5.2 | errors and unknowns, stated as such | ALREADY RECORDED | "Report the gap, never fill it"; `SD-E`'s "`UNRUN` is never `PASS`"; delivery-control `UNKNOWN` never upgraded, `not_recorded` token (synthetic shape — not counted); evidence-binding `classification: "UNRUN"`; cnc evidence labels | AGENTS.md L60; workflow L211; delivery-control L493, L730–757; evidence-binding L38–43; cnc contract L13–21 |
| 5.3 | time | PARTIALLY (§4.5) | register date + expiry and AGENTS.md start/finish timing for granted work; CI job durations for pushed work; the audit taxonomy's `timestamp` is a method; `recorded_at_utc`/`effective_at_utc` are the synthetic kernel's; no guard decision carries a time | audit-log-architect L83–87; contracts.py L182–183 (synthetic shape — not counted); register L155, L167; AGENTS.md L409–421 |
| 5.4 | cost | PARTIALLY (§4.4) | register spend and token **ceilings**, and the uncertain-billing stop rule; delivery-control budget units (reserved / worst-case / cap / actual, held / charged; synthetic shape — not counted); cnc `cost_provenance` and its "unknown is null with a reason" rule | register L4004–4016, L5630, L5642–5644; contracts.py L286–301, L3155–3167, L3227–3236; cnc contract L63–79, L81 |

**Counts (18 items, re-derived under §0's weighting rule and its scope rule): ALREADY RECORDED 7 ·
PARTIALLY 11 · NOT RECORDED 0.** Seven rows moved from ALREADY RECORDED to PARTIALLY under §0's scope
rule, all tested in §4.5 (2.2, 3.1, 3.2, 4.1, 4.3, 5.1, 5.3): 14 − 7 = 7, 4 + 7 = 11, and
7 + 11 + 0 = 18; 4.2 is ALREADY on the D60 post-merge lane (§4.6). The synthetic delivery-control
kernel is labeled *synthetic shape* in the rows that cite it and is not counted as an operating class.

## 3. The evidence, field group by field group

Quotations are exact and line-numbered at the blobs in §1, except three JSON blocks — the
evidence-binding excerpt in §3.1, the cnc `cost_provenance` quote in §3.5 and the cnc status/scope
quote in §5 — which are reflowed to the page width and marked "reflowed for width" where they
appear: their values are verbatim, their line layout is not. "…" marks an elision inside a quote; no
elision changes a meaning.

### 3.1 Group 1 — task / actor / scope; source and context references

**1.1 task.** The approval register is not an anonymous list of permissions: each entry names the
work it authorises ("PR #91", "five paths", a PR number), and the delivery workflow fixes a
change's exact identity. The register entry shape (L153–155, L167):

> - **Event:** GRANT … - **Date / Grantor:** Peter Nguyen; … - **Expiry / use limit:** None stated;
>   recurring use, not a one-use grant.

and the change record (`SD-C`, workflow L197):

> **COMPLETE** or **INCOMPLETE**. **COMPLETE requires an immutable head: the commit SHA, the tree it
> resolves to (`git rev-parse <head>^{tree}`), and the base commit the change is against, all recorded**

The delivery-control operation (synthetic shape — not counted) carries `repository_id`, `run_id`,
`item_id`, `plan_id`, `revision_digest` (contracts.py L394–406), and AGENTS.md makes naming and timing
the work item a rule (L409–411):

> **Source-library owner preference: name and time every work item.** In Role A, before each agent or
> delegated subagent starts an item, tell the owner the item's name and estimated active-work duration
> (ETA), and record its start timestamp.

**1.2 acting agent.** There is a rule that records it, in the text a reader actually reads
(role-a L40–42):

> any text an agent publishes under the owner account — a pull-request comment, a review, a PR body,
> or a commit message — states which AI model produced it. **If the work was not done by DeepSeek, the
> text names the model that did it**

and, for a destructive action, the ledger itself (AGENTS.md L156):

> the ledger MUST record what was deleted, when, by whom, and that audit result.

**1.3 human principal.** The register names the grantor in every entry (L155: "**Date / Grantor:** Peter
Nguyen"). The register preamble states the consequence (L8–11):

> Grant entries are immutable. Append later revocation, expiry, consumption or supersession events with
> unique IDs and the affected grant ID; do not edit old entries. An action is covered only by an
> effectively ACTIVE human grant whose scope includes it, after considering the full history and any
> actual limits.

**1.4 scope.** Every entry carries both halves (register L158–162):

> - **Scope allowed:** … Read-only agents for Project Aegis may be used without asking again.
> - **Scope FORBIDDEN:** None additionally stated. This is a read-only-agent grant; authority for other
>   actions comes from their applicable task instructions.

and the grader's grant terms bind the exact target (approval-lifecycle L58–59): "Match the exact
`target`; interpreting broader real-world scope is outside this grader."

**1.5 source and context references.** The conformance evidence record already uses pointers and
hashes rather than bodies (evidence-binding L2–8, L22–25; reflowed for width):

> `"schema": "aegis.evidence-binding/1"`, `"catalog": {"path": …, "bytes": 32101, "sha256": …}`,
> `"source_revision": "5158a973…"` … `"stdout_path": "evidence/validate-skills.stdout.txt",
> "stdout_bytes": 842, "stdout_sha256": "9dee03ca…"`

The PR's skills table requires the same shape for skill sources (role-a L77: "the sha256 of the exact
SKILL.md bytes read"), and the context-design method requires that what a model saw be reconstructible and
that exclusions be designed (model-context-designer L28–31: "reconstructibility — what the model saw on
any past call can be established afterward; and (6) designed exclusions … so absence is a decision
rather than an accident").

### 3.2 Group 2 — proposed action and policy version / decision

**The guard's decision object is three keys, and that is the whole shape** (guard README L48–51):

> A deny or allow decision is printed as one JSON object with keys `decision`, `reason` and
> `policy_sha256`; the SHA-256 is over the exact policy bytes.

The code is the same statement (cli.py L156–169): the frozen `Decision` dataclass has exactly
`decision`, `reason`, `policy_sha256`, and `as_dict` emits those three. The policy's identity is
therefore recorded twice over — a hash of the exact bytes and a schema version
(aegis-enforcement L88–90: "`schema` | string | Must be `aegis.policy/1`"; L78–79: "The SHA-256
covers the exact policy bytes").

**The proposed operation is recorded for a change and for an effect, but not by the guard.** It is
fixed by the change record (`SD-C` above: head + tree + base determine the diff) and, for an effect,
by the delivery-control intent (README L323–330; synthetic shape — not counted):

> 1. **Accept an exact plan.** The kernel binds a repository, source revision, item, policy and
>    validation checks to one immutable operation identity. … 3. **Commit intent before contact.** A
>    transaction records permission use, budget liability, the operation intent and its expected target
>    identity.

The intent's operative field is `effect_descriptor_digest` (contracts.py L286–301), alongside
`budget_policy_digest`. The granted permission scope is not in the intent: it is
`permission_scope_digest` in the plan-acceptance record, whose `PlanAcceptanceRequest` fields begin
at L394 and include that digest at L404 (and in its validation at L481). So the action's identity,
the scope and the policy are each bound before contact — identity and policy in the intent, the
scope in the plan acceptance that precedes it. For a guard-mediated tool call neither owner
applies, and the decision object's three structured keys do not carry the tool or arguments (a deny
`reason` may name a path in prose, as the guard README L54 example does): that is the material gap §4.2
returns.

**2.3 the decision.** The guard records allow/deny and the reason it fired (guard README L53–54:
"`{"decision": "deny", "reason": "path denied by pattern '**/.env' for file_path: .env", "policy_sha256": …}`").
The register separately records authority decisions as events (L30–33): "Event types are GRANT, POLICY
DECISION (selects a policy target, grants no work), CONSUMED … and EXPIRED", and every stage verdict in
the workflow is a recorded decision (`SD-A`–`SD-G`, workflow L185–211).

### 3.3 Group 3 — applicable grant and expiry

**3.1 terms.** The grant fields are explicit and immutable (approval-lifecycle L53–59):

> A grant adds `usage: "STANDING" | "SINGLE_USE"` and an explicitly nullable UTC `expires_at`. Expiry
> cannot precede the grant's `at`; an equal timestamp is a valid interval that is already inactive. Its
> `approval_id` and terms are immutable.

and the register records the per-entry limit in its own field (L167: "**Expiry / use limit:** None
stated; recurring use, not a one-use grant").

**3.2 change to the grant.** The lifecycle events carry identity, target and an effective time
(approval-lifecycle L63–68):

> Lifecycle events use `APPROVAL_REVOKED` (withdrawn), `APPROVAL_CONSUMED` (single use spent),
> `APPROVAL_EXPIRED` (time limit reached), or `APPROVAL_SUPERSEDED` (replaced by a later grant). Each
> carries a unique `event_id`, the target grant's `approval_id`, its exact target, and its effective `at`.

The register's preamble is the same rule in prose (L8–9), and the delivery-control authority fact (synthetic
shape — not counted) records `grant_id`, `action`, `scope_digest`, `fact_kind` and both `recorded_at_utc` and
`effective_at_utc` (contracts.py L161–183) — the worst case the lifecycle page warns about (a
late-transcribed invalidation) is a recorded distinction, not a lost one.

### 3.4 Group 4 — execution receipt and independently verified result

**4.1–4.3.** The receipt model is explicit about separation, for the synthetic kernel it describes
(delivery-control README L331–334; the shape is labeled separately):

> 4. **Record receipts and validation.** The synthetic target and validator keep separate durable
>    ledgers. A receipt or validator result is checked against the exact operation, then applied once.
>    An uncertain result retains the slot and worst-case liability until authoritative reconciliation.

and the file table names the mechanism (L371–373): "`adapters.py` | Provide the synthetic execution and
validator targets with **separate** durable receipt ledgers"; "`dispatch.py` | … compare a returned
receipt with the exact committed operation before intake"; "`evidence.py` | Canonicalize a synthetic
evidence record, create a new evidence file and return its SHA-256 hash".

**The Stage G receipt is a pre-merge status table, not an execution receipt.** `SD-G` is **MERGED** or
**NOT MERGED**, with its receipt "recording a status per `MG` ID" (workflow L201), and the receipt's
own definition says what it carries (workflow L276–289):

> The receipt is a **status table keyed to the `MG` IDs**. It records **outcomes**, never requirements:
> it says **whether** the evidence exists, and **links** to the condition whose requirement it is
> reporting on. Recording it does not satisfy the conditions — a receipt is a record, not a gate.
> …
> | `SD-F` template answer | `answered` |
> | `SD-F` verdict comment ID | posted + comment ID; names the exact 40-character head and bound-fields hash |

The `MG1`–`MG5` cells are `present` / `absent` / `not applicable` (L283–287). Nothing in the receipt
records the merge commit, the merged tree, the target branch, or a post-execution check.

For real work, separation is a repository rule, not a tool (AGENTS.md L359–361):

> **No agent performs two stages on the same change:** the author never reviews or merges its own work,
> no reviewer — code or security — merges it, and a separate agent holding the applicable authority
> performs the merge only after every required review has passed at the exact head being merged

and `MG2` binds the verdict to that head (workflow L374): "The final PR review is **posted as a PR
issue comment and accepted**, and the posted comment names that exact head and the bound-fields hash."

**4.3 freshness.** The receipt is compared to the *committed* operation, and the verdict to the
*exact* head (delivery-control L372; workflow L374 quoted above; workflow L319–323: "A result at a
superseded head does not satisfy the condition that cites it").

**What the receipt does not record.** Every rule above fixes the **candidate**: the verdict names the
exact head before the merge runs, and the Stage G receipt reports whether the pre-merge evidence
exists. The receipt table itself carries no merge commit, merged tree, target branch or post-execution
check. The approval register is a different artifact and does record executed merges for the entries
that account for them: AEGIS-APR-155's "Merge facts (verified)" records the merge commit, tree,
parents and exact head merged (L7424) and is produced by an agent the register records as "not an
approval, reviewer or merger" (L7431) — for the merge it covers, a post-execution check by an agent
other than the merger, bound to the merge commit; AEGIS-APR-153's condition (vii) requires a receipt
to record the merge commit (L7396); the standing merge authorization's reporting rule (SDP-2) puts
the merge SHA in the next STATUS (L7619); and several entries record a post-merge main run
(L1466–1467, L2891–2892). A rule does require a post-execution record for a merge. The reproduced census
measures the D60 `push: branches: [main]` lane (`.github/workflows/validate-skills.yml` L21–23,
added 2026-07-22): it has a `validate-skills` run whose `head_sha` equals the merge commit for
299 of 299 in-window two-parent main commits — 290 success, 5 failed, 4 cancelled. The 295 of 295
`Merge pull request #…` title subset is within those 299, and #1212, #1225, #1228 and #1229 fall
outside that filter and also have runs. The window's 300th run belongs to the pre-window #1000
merge (success), so 9 of 300 window runs are not successful (§4.6). The register's per-entry record
is narrower than that lane, and whether it closes the row is a judgment §4.6 states rather than
decides.

### 3.5 Group 5 — correlation, errors / unknowns, time and cost

**5.1 correlation.** The audit record schema names the field (audit-log-architect L83–87):

> **Define the record schema**: actor (user/service/support-grant id, never just "admin"),
> on-behalf-of for impersonation, tenant id, action (from the taxonomy), target (type + id), outcome
> (success/denied/failed), timestamp, correlation/request id, origin …, and a redacted details payload.
> Schema versioned from day one.

The delivery-control id set (synthetic shape — not counted) is the machine correlation key for an
operation (contracts.py L286–301: `repository_id`, `run_id`, `item_id`, `command_id`, `event_id`,
`logical_effect_id`, `attempt_id`), and the repository's own actions correlate on PR number + head SHA.

**5.2 errors and unknowns.** Three owners state the same discipline from different sides:
AGENTS.md L60 ("**Report the gap, never fill it.** … `unsure`, `unknown`, or `not derivable` is a
required and acceptable answer"); the workflow's `SD-E` (L211: "**`UNRUN` is never `PASS`.** A check
that did not run is named, not absorbed"); and delivery-control (L730–733, L749–753; synthetic
shape — not counted):

> The checkpoint status is `SAVED` or `FAILED`. The execution status vocabulary is `STOPPED`, `ACTIVE`,
> `UNKNOWN` and `PAUSE INCOMPLETE` … An empty operation list is therefore never `STOPPED`: it reports
> `UNKNOWN` with a reason naming the missing operation report. … An operation reported `UNKNOWN` keeps
> `UNKNOWN` and is never upgraded

A literal token for "no value" exists too (L493: "an unrecorded value is the literal token
`not_recorded`"), and the conformance record carries an unrun item as data (evidence-binding L38–43:
`"evidence_id": "L4-U-01" … "classification": "UNRUN"`).

**5.3 time.** The audit schema requires `timestamp` (L87). The register dates every entry and every
limit (L155, L167). AGENTS.md requires start and finish times and forbids inventing them (L409–421).
Delivery-control (synthetic shape — not counted) records `recorded_at_utc` and `effective_at_utc` on an
authority fact (contracts.py L182–183), and bound evidence reads `authoritative_queried_at_utc` (L1808). CI job
durations are read by `ci-durations` with honest `not_recorded`/`not_applicable` tokens
(delivery-control L376, L523–536).

**5.4 cost.** Cost is recorded in two shapes and one rule. The register records **ceilings** —
L4004–4006: "**220 actual provider requests** · **US$50 total API spend** …", L4015–4016: "**US$50 is a
LIMIT, not a target, and not evidence of affordability.**"; L5630: "Spend ceiling: **USD $0 external
spend**" — and a billing-uncertainty **stop rule** (L5642–5644):

> **Uncertain claim or uncertain billing**: any charge, any cost estimate that is not derivable from
> the account's own billing evidence, or a billing surface the grant did not name. **Unknown amount
> keeps worst-case liability and the slot; no assumed zero charge or refund.**

The kernel records budget **units** — `reserved_units`, `worst_case_units`, `cap_units`
(contracts.py L298–301; synthetic shape — not counted) and settlement `held_units`/`charged_units`
(L3227–3236) — and the local evidence contract records cost **provenance** with an explicit no-inference
rule (cnc contract L78, L81; reflowed for width):

> `"cost_provenance"` … `"missing": "Unknown is null with a reason, never inferred zero. Quotes,
> reservations, reported usage, estimated price and invoices remain separate."`

## 4. The PARTIAL cells, examined

A partial verdict is only worth recording if it is tested, so each of the eleven is tested here in both
directions: what is carried, what is not, and whether the missing part is material under §0's
definition. §4.1–§4.4 test the four cells that were already partial; §4.5 tests the seven class-limited
cells §0's scope rule moves, and §4.6 examines row 4.2, which is ALREADY RECORDED on the D60 lane.

**4.1 Acting agent — recorded in text and metadata, not as a machine field.** The rules record *who*
(role-a L40–43; AGENTS.md L156), and a change's author is in git metadata. What does not exist is a
machine actor field in the two machine records: `git grep -nE '\bactor\b|\bprincipal\b|\bagent_id\b'
origin/main -- tools/aegis_delivery_control/contracts.py` returns **0** matches, and the guard's
decision object has no actor key (cli.py L156–169). The cnc contract's `responsibleActor` (its
`recordFields`, quoted in §5) is a vocabulary entry in an artifact whose own status line is "Local
evidence/coordination contract; not repository policy" (cnc L4); under §0's weighting rule it is not an
operating record and does not upgrade this cell. **Is that material?** For the contract's question —
who did what — no: the published text that carries the action also carries the model, by rule, and the
delivery-control operation is explicitly synthetic and offline, so its missing actor field records no
real action. **Limit stated:** actor identity is *textual and procedural*; no machine actor field
exists in either machine record, and this record does not claim otherwise.

**4.2 The exact proposed operation — recorded for three operating classes and one synthetic shape,
not for a guard-mediated tool call.** An allow decision reads
`{"decision": "allow", "reason": "allowed by policy", "policy_sha256": …}` (aegis-enforcement L74–76);
it does not echo the tool or arguments, so a host that logs only guard output cannot reconstruct what
was allowed. **Is that material?** It depends on the action class, and the earlier draft's universal —
that the operation is recorded by another owner "for every action class" — was false. The operation
**is** recorded for three operating classes plus one synthetic shape: a repository change is fixed
by head + tree + base (`SD-C`); a merge is fixed by the `SD-F` verdict comment, which names the exact
40-character head; a delivery-control effect is fixed by the intent's `effect_descriptor_digest`
before contact, but that kernel is synthetic and records no real action; a cleanup is fixed by the
ledger's exact IDs (AGENTS.md L157–158). It is
**not** recorded for a guard-mediated tool call: the only Aegis artifact is the three-key decision object, r3's ZT-7 records no telemetry or
correlation store and puts host logs outside Aegis, and the earlier draft's §7 list did not include
this class. **Material: yes, for that class.** Under §0 a reader cannot answer "who did what" when the
only Aegis record is the decision; "what" is missing. The remainder is a material gap, not a property
of the guard's output shape to be waved through. **Limit stated:** this record does not decide whether
the closure is a guard or adapter change, a host log that Aegis accepts, or a one-field record; §7
returns that gap to the owner.

**4.3 "The fact that none applies."** For the guard path a denial *is* the record that no policy
allowed the call (guard README L36–46: "`10` | deny | Block"). For the grant path, an action with no
applicable grant cannot proceed: `MG4` requires the merge agent to confirm its own authority, with
absence escalating ("doubt escalates to the owner", AGENTS.md L368–371). **Is that material?** Only if
an action could proceed with no recorded authority — which the register's coverage rule forbids
("An action is covered only by an effectively ACTIVE human grant", L8–11) and a direct owner
instruction supplies textually before transcription (L12–13). No owner has an affirmative "no grant
applies" field; the *negative outcome* is recorded as a deny or a refusal. That is a missing
affirmative form, not a missing record of the action.

**4.4 Cost — limits and provenance, not a per-action invoice.** Nothing operated by Aegis meters
money per action: the delivery-control kernel is "**offline synthetic**" — under §0's weighting rule
its budget units are a shape, not a real-action record, and the register's ceilings are the operating
record — and its own README says
"billing policy remain open work-package 003 gates" (L26–27), while the usage/metering skill is a
*design* method for a product's billing pipeline, not an operating meter
(usage-metering L82–90 designs the usage-event table). What exists is the ceiling (register), the
budget units and settlement (kernel), and the provenance rule with "unknown is null with a reason"
(cnc contract). **Is that material?** The contract asks the record to carry cost; it does not require
Aegis to buy metering it does not operate. The register's spend and token ceilings make the
authorised bound a recorded fact, and the stop rule keeps worst-case liability for an unknown amount.
**What no operating owner does** is state a per-action amount as unknown with its reason: the
"unknown is null with a reason" rule is the cnc contract's vocabulary, which §0 does not count as
repository policy, and the kernel's units are the synthetic shape. **Limit stated:** no per-action
monetary actual or per-action unknown is recorded for Aegis's own work; that is a metering gap, not
an evidence-contract gap, and §7
returns it as a separate named gap if the owner judges money-actuals material.

**4.5 The class-limited cells — carried for a named subset.** Seven rows name an owner that exists for
some classes and not others, and §0's scope rule makes each **PARTIALLY**. All seven are tested here;
row 4.2 is ALREADY RECORDED on the D60 lane and is examined separately in §4.6.

- **2.2 policy identity / version.** Carried for a guard-mediated call by the guard's `policy_sha256`
  over the exact policy bytes and the `aegis.policy/1` schema; the delivery-control
  `budget_policy_digest`/`plan_schema_version` are the synthetic shape and are not counted (§0).
  **Subset:** guard-mediated calls. **Remainder:** a repository change, merge or cleanup has no
  versioned policy identity. **Not separately material:** those classes are governed by the approval
  grant (1.4, 3.1) and the workflow's stage verdicts (2.3); the policy identity answers the guard's
  decision, which is the one place a policy in the `aegis.policy/1` sense is applied.
- **3.1 applicable grant, its terms and expiry.** Carried by the grant fields (`usage`, nullable
  `expires_at`, immutable `approval_id`) and the register's `Expiry / use limit` for actions that run
  through the approval path; a guard-mediated call is decided on a policy, not on a grant's terms.
  **Subset:** approval-path actions. **Remainder:** the guard path's authority is recorded by 2.2's
  `policy_sha256`, and "no grant applies" is 3.3's finding. **Not separately material:** it raises no
  question that 2.2 and 3.3 do not already answer.
- **3.2 expiry / revocation / consumption state.** Carried for approval-path actions by the
  grant-lifecycle events (`event_id`, `approval_id`, target, effective `at`, `successor_id`) and
  the register's append-only events; the delivery-control authority fact is the synthetic shape and is
  not counted. **Subset:** approval-path actions. **Remainder:** a guard-mediated call has no grant
  whose state could change; its authority is the policy hash of 2.2 and "no grant applies" is 3.3's
  finding. **Not separately material**, for the reason 3.1's remainder is not.
- **4.1 execution receipt.** Carried for a change by `SD-C`'s head, tree and base (fixed before the
  audit and the merge), for a cleanup by the ledger's exact IDs, and for a merge that a register
  consumption entry accounts for by that entry's merge facts (§4.6); the Stage G receipt is a
  pre-merge status table (§3.4), and the synthetic ledgers are labeled separately. **Subset:**
  changes, cleanups, and merges a register entry accounts for. **Remainder:** a merge that no register
  entry accounts for. **Not separately material on the evidence read:** the register's merge facts
  cover the merges its entries account for, and this record does not exhibit a merge without one; the
  D60 lane supplies the independent post-execution check at the merge commit for 299 of 299
  in-window two-parent main commits, so 4.2 does not carry this receipt.
- **4.3 verification bound to the exact operation.** `MG2` binds the verdict to the exact candidate
  head and a bound-fields hash; the binding is to the head reviewed, not to the merge as executed; the
  register's merge facts bind the merge commit to the exact head merged and are a post-execution check
  by an agent other than the merger where an entry accounts for the merge; the D60 run binds the
  executed merge commit for 299 of 299 in-window two-parent main commits, and only the merge class;
  `dispatch.py`'s comparison is the synthetic shape.
  **Subset:** the merge candidate, the merges a register entry accounts for, and the D60 binding for
  the 299 in-window two-parent main commits. **Remainder:** across the other action classes — a
  repository change, a cleanup and a guard-mediated tool call — no owner binds a verification to the
  executed operation; the change record and cleanup ledger fix candidate identities, the guard's
  decision carries neither tool nor arguments, and the D60 binding reaches only the 299 in-window
  two-parent main commits. The count keeps 4.3 PARTIALLY.
- **5.1 correlation key.** Carried for repository actions by PR number + head SHA; the delivery-control
  id set is synthetic and labeled separately; the audit taxonomy is a method. **Subset:** repository
  actions. **Remainder:** a guard-mediated call has no correlation key. **Not separately material:**
  the missing key is the missing operation record of 2.1; closing 2.1 supplies the identity a key would
  point at.
- **5.3 time.** Carried for granted work by the register's dates and AGENTS.md's start/finish rule, and
  for pushed work by CI durations; the kernel's `recorded_at_utc`/`effective_at_utc` is synthetic.
  **Subset:** granted and pushed work. **Remainder:** no guard decision carries a time. **Not
  separately material:** like 5.1, it is a property of the operation record 2.1 says is absent.

**Limit stated.** These are the class-limited rows this record identifies by their owner's own text.
§0's rule is general: a reader who reads another row as subset-only would move the count, and §2's
arithmetic would be re-run rather than defended.

**4.6 Independently verified result — a candidate review and a post-merge lane bound to the 299
in-window two-parent main commits.** Row 4.2 was ALREADY RECORDED on two owners: "no agent performs
two stages", and the `SD-F` posted verdict by a non-author, accepted at `MG2`. Those are **pre-execution** checks.
`SD-F` is "**ACCEPT** or **REVISE**, on the exact
40-character head" (workflow L200); `MG2` requires the posted comment to name "that exact head and the
bound-fields hash" (workflow L374); and AGENTS.md allows the merge "only after every required review
has passed at the exact head being merged" (L359–363). The Stage G receipt that follows reports
pre-merge `MG` statuses and the `SD-F` comment ID, and "a receipt is a record, not a gate" (workflow
L279).

**The register supplies the execution record and, for the merge its entry accounts for, the
independent check.** AEGIS-APR-155's "Merge facts (verified)" records the executed merge's commit,
tree, parents and exact head merged (L7424), and it is produced by AI agent
`register-state-update-author`, which the register records as "not an approval, reviewer or merger"
(L7431). The recorder is therefore an agent other than the merger, and the record reads the merge
commit, tree and parents from Git and re-derives the patch-ids and numstat (L7424, L7428). For the
merge that entry accounts for, that is a post-execution check by an agent other than the merger,
bound to the merge commit — the test this row applies. It is not disqualified by being a record
rather than a review: the test does not require a reviewer, and the recorder's own evidence line says
the facts were read from Git and the patch-ids re-derived.

**What remains is an outcome exception and register coverage, not an absent rule.** The register's
merge facts exist for the merges its entries account for. SDP-2's reporting rule requires each
merge's SHA in the next STATUS (L7619), and AEGIS-APR-153's condition (vii) requires a receipt to
record the merge commit (L7396); those require the record, not an independent check of it.
The D60 lane has a `validate-skills` run at the merge commit for 299 of 299 in-window two-parent
main commits. The reproduced census takes the 300-run window by run `created_at` (2026-11-08T15:17:56Z
through 2026-12-13T23:07:54Z) and lists main's first-parent commits by committer time: 299 two-parent
commits fall in it, and all 299 have a `validate-skills` run whose `head_sha` equals the merge commit —
290 success, 5 failed, 4 cancelled. The `Merge pull request #…` title subset is 295 of 295; the four
commits outside that subject filter — #1212, #1225, #1228 and #1229 — also have runs, all successful.
The window's 300th run belongs to the pre-window #1000 merge (success), so 9 of 300 window runs are
not successful. Run start latency is not fixed: #1312's merge commit maps to run 47901304419 323
seconds later. So the rule-coverage claim does not survive: the record exists and binds for the 299
in-window two-parent commits, and the verification did not pass for 9 runs (5 failure, 4 cancelled) —
an exception class, disclosed, not a missing rule. What the register does not carry is the lane's run
for all 299 in-window two-parent commits; whether that register coverage closes the row is a judgment
this record states rather than decides.

**Is that material?** No longer as a rule-coverage gap, and not enough to hold row 4.2 partial. Under
§0's question — "did an independent check confirm the result?" — the D60 lane gives the answer for
the 299 in-window two-parent commits in the census: a primary record created after the merge, bound
to the merge commit, for 299 of 299 in-window two-parent commits (the 295 of 295 title subset plus
#1212, #1225, #1228 and #1229). Two limits remain and are disclosed rather than converted into a
missing rule:
9 of 300 window runs failed or were cancelled (5 failure, 4 cancelled), so for those merges the
outcome was not a successful verification; and the register carries the lane's run only for entries
that account for a merge, so a merge no entry accounts for has no register binding. Whether the
platform run alone closes the register-coverage question is a judgment this record states rather
than decides. The synthetic validator ledger is not a substitute; it is labeled separately as a
synthetic shape. **Limit stated:** the residual is the 9-of-300 outcome exception plus register
coverage, not the absence of a rule; the executed-merge record is required (L7396, L7619) and the
D60 lane supplies the post-execution check at the merge commit for 299 of 299 in-window two-parent
main commits. §7 returns the residual.

**The D60 binding reaches the merge class only, for the 299 in-window two-parent main commits
measured above.** Its `head_sha` equals the merge commit, so it binds the post-merge verification to
the executed merge for those 299. It creates no operation record for a guard-mediated tool call
(2.1), and it does not bind a verification to the executed operation for a repository change, a
cleanup or a guard-mediated tool call (4.3). That missing operation binding across the other classes
keeps 4.3 PARTIALLY (§4.5); row 4.2 remains ALREADY RECORDED as the monitor's T4 Order A fixed it.

The ruling this classification applies is the monitor's comment `7681712506` on issue #1352
(2026-12-13 14:31 PST; it addresses PR #1379): "classify row 4.2 as partial unless a primary record
independently verifies the executed action and binds it to that operation." The D60 run is such a
record for the merge class: its `head_sha` equals the merge commit for 299 of 299 in-window
two-parent commits, so the exception's condition is met for that class. The nine failed-or-cancelled
runs are an outcome exception disclosed above, not an absence of the record. The row is ALREADY
RECORDED on the rule's operation; the register-coverage judgment remains stated, not decided.

The monitor's T4 order of 2026-12-14 fixes row 4.2 at ALREADY RECORDED on the D60 lane, the
count at 7 ALREADY / 11 PARTIALLY / 0 NOT RECORDED, and the residual at the 9-of-300
failed-or-cancelled runs plus register coverage.

## 5. What already exists that a new contract would duplicate

The repository already contains a file named for this concept:
`tools/aegis_delivery_control/cnc/cnc-evidence-contract-v2.json` (4,690 bytes, blob
`25dc3c0a…`). Its own scope line is the honest limit (L3–5; reflowed for width):

> `"status": "Local evidence/coordination contract; not repository policy"`, `"scope": "Common
> vocabulary and evidence bookkeeping only. Each project owns all workflow, approval, model,
> concurrency, review, merge and production rules."`

Its `recordFields` (L22–41) already include `project`, `task`, `source`, `sourceSHA256`,
`retrievedAt`, `firstObservedAt_or_unknown`, `responsibleActor`, `scope`,
`authority_original_locator`, `authority_confidence`, `candidate_identity`,
`dependencies_and_holds`, `execution_evidence`, `accepted_completion_scope`, `next_action` and
`next_check_or_due_reason`; its `evidenceLabels` (L13–21) are `Observed`, `Reported`, `Inferred`,
`Planned`, `UNRUN`, `Unknown`, `Historical`; and its metrics event fields (L65–79) include
`source_and_hash`, `first_observed`, `last_observed`, `acceptance_and_scope`,
`wall_window_basis`, `active_effort_or_unknown` and `cost_provenance`.

So the field vocabulary r3 §3.2 would define **already exists** in a bounded artifact that the
delivery-control README states is byte-pinned (L56–58: "byte-pins both: the contract to the SHA-256
below and the adapter to …"), and that artifact explicitly refuses to be repository policy. A second contract would duplicate these fields unless it incorporated the vocabulary by reference;
a repository-policy contract above a "not policy" vocabulary neither duplicates nor contradicts it. In
neither case is a gap being filled; the necessity conclusion rests on §2 and §6, not on this section.

## 6. The five necessity questions, answered against this finding

The workflow's Stage A owes five answers (workflow L136–154); this analysis owes them because it is
what decides whether new machinery is warranted.

1. **Necessity** — the need would be a field no owner records. Measured: **0 of 18 is NOT RECORDED**;
   **7 are ALREADY RECORDED and 11 are PARTIALLY**. One partial is material: 2.1 for the
   guard-mediated class (§4.2) — no owner records a guard-mediated call's operation. The merge class
   is no longer a material gap: the D60 lane has a `validate-skills` run at the merge commit for
   299 of 299 in-window two-parent main commits (290 success, 5 failed, 4 cancelled; the 295 of 295
   `Merge pull request #…` title subset plus #1212, #1225, #1228 and #1229 outside that filter). The
   window's 300th run is the pre-window #1000 merge (success), so 9 of 300 window runs are not
   successful (§4.6), and the register-coverage limit is stated, not decided.
   The need is one class-level gap, plus a disclosed merge residual, not the five-group contract.
2. **Reuse** — every field routes to an owner or to the disclosed merge residual (§2), and a
   vocabulary for the same fields exists in `cnc-evidence-contract-v2.json` (§5). Reuse is
   available for the covered classes.
3. **Ownership** — each field's owner is named with its line (§3). One material gap was found: the
   operation of a guard-mediated tool call (§4.2). The merge residual is not a missing owner: the
   D60 lane owns the post-merge verification, and register coverage is stated, not decided (§4.6).
4. **Minimum-safe action** — for the covered classes, nothing new is required. For the gap, the
   smallest action is an owner decision among three: accept host logs outside Aegis, have the guard
   or its adapter record tool + arguments, or write a one-field record. For the merge residual, the
   smallest action is likewise an owner decision (§7 names three shapes). This record chooses none.
5. **Complexity justification** — a new five-group contract would add another representation, its
   own version and its validation burden, and the covered classes give it nothing to carry. A
   one-field record for the gap or the residual would be smaller than the five-group contract and is
   not written here.

## 7. Conclusion

**No contract needed for the classes whose operation is recorded; one material gap is returned to the
owner, with a narrowed merge residual.**

For the three operating classes whose operation an Aegis owner records — a repository change, a
merge and a cleanup — the five field groups r3 §3.2 proposes are carried by owners that already exist
at `origin/main`: the approval register (task, grantor, scope, expiry/use limit, spend ceiling), the
grant-lifecycle terms and events (identity, usage, nullable expiry, revocation/consumption/supersession
with an effective time), the guard's decision object (decision, reason, `policy_sha256` over the exact
policy bytes, schema `aegis.policy/1`), the audit taxonomy (actor, action, target, outcome, timestamp,
correlation id), the change record and `MG2` (exact head, tree, base; a posted, non-author verdict),
the local evidence contract (record fields, evidence labels, cost provenance), and AGENTS.md's rules
(name the AI, name and time the item, report the gap). Eleven items are partially carried; **none of
the 18 is NOT RECORDED**, and §4 tests each partial in both directions rather than waving it through.
Seven of the eleven are partial under §0's scope rule, and the delivery-control kernel they also cite
is labeled a synthetic shape there, not counted as an operating class.

Item 5.4 is not material on this baseline: the approved definition accepts "a recorded bound", and the
register's spend and token ceilings are the only bound recorded. That bound is a grant-level ceiling,
not a per-action actual, so the definition can be satisfied for any granted action without recording
what it cost; and no Aegis operating record states a per-action amount as unknown with its reason —
the "unknown is null with a reason, never inferred zero" rule is the cnc contract's vocabulary, which
§0 does not count as repository policy, and the delivery-control units are the synthetic shape. Its
partial coverage therefore does not change the conclusion, but the definition does not make per-action
cost material. Whether per-action money actuals are required is the owner's decision (§4.4), with
metering outside scope; if adopted it would be a second material gap and the conclusion would be
recomputed.

**One partial is material, and it changes the conclusion.** Item 2.1 is not fully carried for a
guard-mediated tool call: the guard's decision object records the decision, the reason and the policy
hash, but not the tool or arguments; r3's ZT-7 records no telemetry or correlation store and puts host
logs outside Aegis; and the earlier draft's class list did not cover that class. Item 4.2 is fully
carried for the 299 in-window two-parent commits on the D60 lane: the lane has a `validate-skills`
run at the merge commit for 299 of 299 in-window two-parent commits — 290 success, 5 failed,
4 cancelled; the 295 of 295 title subset; the window's 300th run is the pre-window #1000 merge
(success), so 9 of 300 window runs are not successful; the SD-F verdict and MG2 acceptance check
the candidate at the exact head before the merge runs, and the post-merge run verifies the executed
merge at the merge commit (§4.6). The 9-of-300 outcome exception and the register-coverage limit
are disclosed but do not hold the row partial. Under §0's test
one material gap remains, one class, so "the existing owners cover the fields" is true of the
three operating classes enumerated in §4.2, not universally and not on the one surface just named.
The earlier draft's universal — the operation is recorded "for every action class" — is withdrawn.

**What is returned to the owner.** The material gap is *the exact proposed operation of a
guard-mediated tool call*. The narrowed merge residual is *the 9-of-300 failed-or-cancelled
window runs and the register's per-entry coverage*: the record exists and binds for the 299
in-window two-parent commits on the D60 lane, but the verification did not pass for nine runs, and
the register carries the run only where an entry accounts for a merge. This record does
not decide the closure. For the first, the options are (a) an owner decision that host logs outside
Aegis are the record, (b) a guard or adapter change that records tool + arguments, or (c) a minimal
one-field record. For the second, they are (a) an owner decision that the register's per-entry
coverage is sufficient because the platform run is the record, (b) a rule requiring the register to
carry the run for all 299 in-window two-parent commits, or (c) a disposition of the nine
failed-or-cancelled runs. Each has a different cost and a different authority holder. It writes none
of them.

What is genuinely absent beyond that gap is **not a field but an index**: r3's **D3**, "which owner
supplies each field of a consequential-action record", with no cross-reference. An index is not
evidence. Recording a pointer does not record a fact, and the repository's own rule for derived lists
already says a derived list "may carry IDs, statuses and pointers. It may not carry a condition's
requirement text" (workflow L301–306). If the owner wants that index, it is a pointer table and needs
no schema, register, gate or new contract; this record does not write it, because writing it was not
the package and because an index would not close the gap or the residual.

**What changed this judgment, and what would change it again** — each is a test a reviewer can
re-run:

- a field in §2 marked **NOT RECORDED**, which did not occur;
- an action class whose record is not kept at all — **this occurred**: the guard-mediated class
  (§4.2), which is why the universal was withdrawn and the gap returned;
- a rule that requires the record of an execution but not an independent verification of it — **this
  did not survive**: the D60 lane is such a rule and covers 299 of 299 in-window two-parent main commits
  (§4.6), which is why
  the merge row moved to ALREADY and only the 9-of-300 exception is retained;
- an owner whose record is not durable (the register is append-only, the change and verdict records
  are bound to an exact head, and the evidence binding pins a catalog and source revision; the
  kernel's records are synthetic, and §4.4 says so);
- an owner that exists only as a design method for *someone else's* product, with no operating
  record, for an item that Aegis's own actions require. §4.1–4.4 name the two places closest to
  that — actor and money-actuals — and both have a textual or limit-shaped record that keeps the
  item answerable.

**Therefore no schema, register, gate, tool or spec is written by this record.** The five-group
contract is not proposed; the named gap and residual are returned for the owner's decision rather
than filled.
If the owner judges either §4.1 (a machine actor field) or §4.4 (per-action money actuals) material
as well, those remain different named gaps for the owner.

## 8. Corrections to r3 §3.2 (r3 is pinned; corrections live here)

r3 `SA-ZTAA-2026-12-12-R3.md` (hash `dfaf85ed…`) was **not edited**. Four of its §3.2 cells are
corrected here and one sentence is clarified, because this analysis read the same blobs and found the cell attributed
the field to a different kind of artifact than the one that records it.

1. **Row 1's owner cell names design skills, not records.** `agent-identity-privilege-reviewer` and
   `model-context-designer` carry the *method* (attribution to both principals; reconstructibility and
   designed exclusions). `agent-identity-privilege-reviewer` is r3's cited skill, not an entry in
   §1's byte-identity table; its method characterization is inherited from r3. The *record* is carried by
   the register's `Date / Grantor`, `Scope allowed`/`Scope FORBIDDEN` fields, by
   `evidence-binding-v1.json`'s `source_revision` +
   `bytes`+`sha256` pointers, and by the role-a skills table's source-revision requirement. The same
   correction applies to row 5's `observability-operator`, which is MANUAL-ONLY and diagnostic and
   explicitly hands audit back ("audit events stay with `audit-log-architect`", frontmatter).
2. **Row 2's "What the record must carry" cell overstates the guard's decision object; the owner cell
   names only the guard.** The requirement cell says "the exact proposed operation and the policy that
   judged it"; the owner cell names the guard's `{"decision","reason","policy_sha256"}` object, which
   supplies the policy's identity and the decision but not the operation — an allow reads
   `"reason": "allowed by policy"` with no tool or arguments. The operation is fixed by the change
   record (`SD-C`) and, for an effect, by the delivery-control intent's
   `effect_descriptor_digest` (synthetic shape — not counted) — and, for a guard-mediated tool call,
   by no Aegis owner (§4.2).
3. **Row 3's "or the fact that none applies" has no affirmative owner.** A denial or a refusal records
   the negative outcome; no owner has a field that says "no grant applies". §4.3 states why that is not
   material for an action that proceeds.
4. **D6's "no such artifact exists" needs a qualifier.** A *repository-policy* consequential-action
   evidence contract does not exist; an evidence/coordination contract **does** —
   `cnc-evidence-contract-v2.json`, which records its own status as "Local evidence/coordination
   contract; not repository policy" and whose `recordFields` already carry `responsibleActor`,
   `sourceSHA256`, `retrievedAt`, `scope`, `execution_evidence` and `accepted_completion_scope`;
   `cost_provenance` is a metrics `eventFields` field, not a `recordFields` field.
5. **§3.2's closing sentence, "Four of the five groups already emit a machine shape somewhere", is
   true for groups 1, 2, 3 and 4 but not for group 5.** Group 5's machine shapes are the synthetic
   delivery-control kernel's `not_recorded`/`not_applicable` tokens (synthetic shape — not counted)
   and the cnc contract's labels and `cost_provenance`; the
   audit taxonomy is a design method and Aegis operates no audit store (r3's own ZT-7 says so). The
   clarification alone does not change the conclusion: the field is still recorded, as a token that
   names its own absence; §7 records the changes that do.

## 9. What is not claimed, and what was not done

- **No ZTAA compliance is claimed**, and no maturity stage is claimed for any control, product or host.
- No schema, register, gate, tool, skill, template, field list or spec was written. This file is the
  only added file.
- No host run, ledger change, measurement run, paid external call, merge or push to `main`. Commands
  run were read-only git and file reads (`git rev-parse`, `git cat-file`, `git grep`), plus
  `python scripts/validate-skills.py` (exit 0: `OK: 264 skill(s) valid, 0 warning(s)`) and an
  attempted `python scripts/tests/test_validator.py` that produced no output and was cancelled after
  about ten minutes — recorded **UNRUN**, not passed. The only write was this file on its own branch.
- r3 was not edited; its corrections are §8 here. The approved-fix revision (F1–F2) applied the
  monitor's 2026-12-13 ruling at issue #1352 comment `7681712506` and was verified with
  `python scripts/ci/check-markdown-links.py` and a §2 row-identity check. No merge, push or sign-off.
- This is not a Stage B audit and claims **no ACCEPT**; the independent reviewer's verdict is theirs to
  give.

## 10. Acceptance criteria (for the implementation audit)

- **AC1** — §2's table has one row per atomic item, and every row names an owner and a location.
- **AC2** — every quoted line in §3 exists at the cited `origin/main` blob and line, except the JSON
  blocks marked "reflowed for width" (three in this page, two of them in §3), whose values are
  verbatim and whose line layout is not (the blob ids are in §1).
- **AC3** — the counts line states 18 items: 7 ALREADY RECORDED, 11 PARTIALLY, 0 NOT RECORDED, with
  the arithmetic 14 − 7 = 7 and 4 + 7 = 11.
- **AC4** — §7 states the outcome (no contract needed for the classes whose operation is recorded;
  one material gap — the operation of a guard-mediated tool call — returned to the owner, with the
  narrowed merge residual of 9-of-300 failed-or-cancelled runs and register coverage), and lists what
  changed the judgment and what would change it again.
- **AC5** — no new artifact other than this file is added; the diff is documentation only.
- **AC6** — `SA-ZTAA-2026-12-12-R3.md` is byte-unchanged (it is outside this repository, in
  `C:\src\Project Aegis\_A\status\`; sha256
  `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`; this change does not touch it).

## 11. Timing

| Item | Value |
| --- | --- |
| Work item | "Evidence contract gap proof for the ZTAA consequential-action record" (WP3) — a read-only field-by-field test of r3 §3.2 against existing owners |
| Start | 2026-12-12 23:30:44 America/Los_Angeles (session's first time sample) |
| Finish (first complete draft) | 2026-12-12 23:53 America/Los_Angeles — first complete draft; editorial corrections followed before the commit |
| Measured wall time (to the first complete draft) | ≈ 22 minutes (22 min 16 s) from the start above; wall time includes waiting, and no active/wait split was measured |
| Commit and PR | Made after this file's last write. The work record under `C:\src\Project Aegis\_A\status\` carries the commit SHA (`11d31b4c…`) and the draft PR number (#1375); it does not carry separate push or PR timestamps, and none is predicted here. The commit timestamp is read from the commit object (`git log -1 --format=%cI`), not from the work record |
| Review-response revision (B1–B3, N1–N6) | 2026-12-13, America/Los_Angeles; the exact start and finish and the new head are in the fix record under `C:\src\Project Aegis\_A\status\` |
| Approved-fix revision (F1–F2) | 2026-12-13, America/Los_Angeles; the monitor's 14:31 PST ruling at issue #1352 comment `7681712506` is the authority for re-deriving the count; the commit timestamp is read from the commit object (`git log -1 --format=%cI`), not predicted here |
| Local adversarial revision (three P1/P2 corrections) | 2026-12-13, America/Los_Angeles; the exact head, checks and finding dispositions are in `C:\src\Project Aegis\_A\status\WP3-LOCAL-ADV-2026-12-13.md` |
| R-1 correction (gap 2 re-described as rule coverage) | 2026-12-13, America/Los_Angeles; the exact head, page edit and evidence are in `C:\src\Project Aegis\_A\status\WP3-R1-FIX-2026-12-13.md` |
| T4 correction (evidence governs: row 4.2 ALREADY, count 7/11/0, gap 2 narrowed) | 2026-12-13, America/Los_Angeles; the exact head, proposed edit and evidence are in `C:\src\Project Aegis\_A\status\WP3-T4-CONTINGENCY-2026-12-13.md`, Variant A |
| Active time | **Not measured.** No timer was run, so no active/wait split is claimed and no comparison with an ETA is made |
