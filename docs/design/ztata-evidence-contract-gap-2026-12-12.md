# ZTAA consequential-action evidence contract — gap analysis (WP3)

**Record:** WP3 gap analysis · **Work item:** "Evidence contract gap proof for the ZTAA
consequential-action record" (WP3, the third package of the ZTAA programme) · **Disposition:**
analysis only. **Result:** **no contract needed for the action classes whose operation an Aegis
owner records; one material gap remains** — guard-mediated tool calls that produce no published PR,
comment or commit, whose proposed operation and actor attribution no Aegis owner records.
**Residual:** the narrowed merge-verification residual (9 of the 299 in-window two-parent commits have
an unsuccessful D60 run — 5 failed, 4 cancelled; that is 9 of the 300 window runs, the 300th window
run being the successful pre-window #1000 merge — plus register coverage) is **returned to the
owner** (§7).
**Qualifications carried with that result.** Row 4.2's ALREADY is order-fixed by T4 Order A and
merge-class only: the bound post-merge D60 run validates repository/skills consistency, not the
merged change, and 9 of the 299 in-window merges have a failed or cancelled run. For a cleanup, the
operation-bound post-execution comparison is performed by the same guard that executes the command,
not an independent verifier; whether that satisfies Row 4.2 is an owner/T4 question. Row 5.4's
materiality is an open owner decision under F5; on the accepted reading used here it is not
material (§4.4, §7).
**No ZTAA compliance is claimed.** This record is not a certification, a compliance statement, an
implementation, or a claim that anything is enforced at runtime.

| Field | Value |
| --- | --- |
| Base revision | `origin/main` `37df3d7e3cb44f63a1f4028ea87b06232d511a05` (2026-12-12 18:50:45 -0800); every repository quotation below is read from a blob at that revision |
| Census / authority snapshot | Later than the repository analysis base, not a repository quotation: the D60 census (issue #1352 comment `7705927745`) was reproduced from the issue #1352 records on 2026-12-14 and is not reproducible in this repository (§2); the T4 order is 2026-12-14, and later corrections are 2026-12-19. Of the 299 in-window two-parent main merges, 297 precede `37df3d7e`, `37df3d7e` is itself one of the 299, and one post-dates it — PR #1378, merge commit `ca2502525ac3f5d5894c82cb56dbc161851570ae`, committed 2026-12-13T23:07:51Z. The census is a later read-only snapshot; all repository quotations remain at the base revision |
| Branch | `docs/ztata-wp3-gap-20261212`, cut from `origin/main` (the original branch name also keeps the `ztata` spelling; the programme is written **ZTAA**, and this correction renames neither the file nor that branch) |
| Pinned input | `SA-ZTAA-2026-12-12-R3.md` (r3, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`), §3.2's five field groups. Its public byte-exact capture is issue #1352 comments [7667550155](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667550155), [7667550540](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667550540) and [7667550913](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667550913); concatenating the three record texts in order with one newline between parts reproduces the 104,610 bytes and that sha256. **r3 was not edited**; the corrections this analysis makes to it are in §8 |
| Authored by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `zt-wp3`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review-response revision by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `wp3-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Approved-fix revision by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `wp3-f12`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| R-1 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent name `wp3-r1-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| T4 correction by | DeepSeek V4 Flash — DeepSeek Harness lane applying `WP3-T4-CONTINGENCY-2026-12-13` Variant A, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| P2 correction by | DeepSeek V4 Flash — DeepSeek Harness lane `wp3-p2-correction-4969857793-4969857804` (commit `ae8180c1132fa6215a0269046f45bfee4396d95e`), configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| DeepSeek-review correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-deepseek-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review 6426927837 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-newreview-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review 6427024340 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-newreview2-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review 6427068957 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-newreview3-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review 6427133329 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-newreview4-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review 6427259455 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-newreview5-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Review 6427380049 correction by | DeepSeek V4 Flash — DeepSeek Harness subagent `ztaa-wp3-newreview6-fix`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| First written | 2026-12-12, America/Los_Angeles (timing in §11) |
| Last revised | 2026-12-19, America/Los_Angeles (this review 6427380049 correction) |
| Output path | `docs/design/ztata-evidence-contract-gap-2026-12-12.md` (this file, in the repository). The path keeps the original `ztata` spelling fixed at the first commit; the programme is written **ZTAA** throughout this record, and this correction does not rename the file |
| Scope | Read-only analysis of existing owners; one documentation file added. No new code, schema, register, gate, tool, skill, spec or separate measurement artifact was written. No host run, ledger change, paid call, merge or push to `main`. The census in §4.6 reproduces a prior read-only measurement (issue #1352 comment `7705927745`); no new census was run for this revision |

**What this record is.** The bounded answer to one question the directive makes decisive: *does the
evidence contract r3 §3.2 proposes fill a proven gap, or do the existing owners already carry every
field?* The directive forbids a new register, gate or schema without a proven gap and makes "no
contract needed" an allowed outcome, so this record tests each field against the artifact that would
own it, quotes that artifact and line, and then states one conclusion.

**What this record is not.** It is not the contract, a draft of it, or a substitute for one. It
writes no new field list, no schema, no template and no spec; Appendix A reproduces r3's field
wording and the authority excerpts only. If it found a gap, the instruction was to
stop and return the gap for the owner's decision — §7 records the material gap and the narrowed
merge residual it found, why the earlier universal was withdrawn, and what would change the
judgment again.

## 0. The test, and the vocabulary

**Test applied to each field.** r3 §3.2 says what a consequential-action record "must carry". For
each such item this record asks: **is that item recorded by an owner that exists at
`origin/main` and is in force for this repository's work, for every in-scope operating action
class?** A field is covered only when every in-scope class has an owner that records it; where an
owner covers only a named subset of the classes, the field is **PARTIALLY** (weakest-class
aggregation; §4.5). A procedural or text-based owner counts, because a contract's only job here
would be to *route* a field to the owner that records it. Ownership is decided by the artifact's own
text, not by a listing that mentions the same names. The one exception is Row 4.2, fixed at ALREADY
RECORDED by the T4 order as stated below.

**Status vocabulary (closed, so a reviewer can test it):**

- **ALREADY RECORDED** — an existing owner has a defined field, record shape, event or rule that
  carries this item, and §3 quotes it.
- **PARTIALLY** — an existing owner carries part of the item, or carries it only for a named subset
  of actions; §4 states the subset and whether the remainder is material.
- **NOT RECORDED** — no owner at `origin/main` carries the item anywhere.

Two qualifications are carried without adding a fourth status. An **order-fixed** ALREADY (Row 4.2)
is ALREADY because the T4 order fixes it, not because §0's test alone reaches it. A **conditional**
qualifier (the guard-class pointer in Row 1.5, Rows 2.2 and 2.3, and the guard-path denial support
in Row 3.3) keeps the row's class but is qualified on host retention of the emitted guard decision
object (§3.2). Neither qualification moves a row in the count; whether non-retention reclassifies a
row remains the owner/T4 question.

**Scope of each verdict.** Each field is judged across every in-scope operating action class — a
repository change, a merge, a cleanup and a guard-mediated tool call — not against its best class. An
owner that carries the item only for a named subset of those classes makes the field **PARTIALLY**,
even where the owner is precise. The delivery-control kernel is **synthetic**: it is never counted as an
operating class or as evidence that an action happened, and every citation that uses it marks it
*synthetic shape*. Seven rows move to PARTIALLY on this rule (§4.5); §2's count
line records the lineage and the T4-fixed total.

**"Acting agent" (actor), as used here.** The term is the attribution the operating record names for
the action: the AI model named under the role-a rule for published text (with the git author for a
change), and the permit issuer/approver provenance for a cleanup. It is not a claim that the
per-invocation executor, a host-agent name/version, or an authenticated caller identity is recorded;
r3's N6 records that the guard has no authenticator, token or principal at the point of action. For guard-mediated calls that
produce no published PR, comment or commit, no owner supplies even the model attribution. Whether
"acting agent" must name a host agent or executor rather than the AI model/issuer provenance the
accepted mapping uses is an owner/lead decision; the accepted mapping is not changed here.

**Exception fixed by the T4 order.** The 7/11/0 count and Row 4.2's ALREADY RECORDED are fixed by the
monitor's T4 Order A (issue #1352 comment `7692153158`, adopted at `7692854833`) and retained at
`7705213092`; the other §2 verdicts are the accepted mapping the order left unchanged ("moves no
other row or count"). This revision does not re-derive or change them. **Row 4.2** is ALREADY RECORDED
under that order although the D60 lane it relies on binds only the merge class; it is an express
exception to the subset rule above, not an application of it. The order applies Row 4.2's test as
primary-record coverage — a post-merge run bound to the executed merge exists — rather than as
semantic confirmation of the merged change (§4.6 states the validate-skills scope and the owner/lead
questions left open). The count is fixed by that order, not derived from §0's test alone; §4.5's
limit records that a different application of §0 would produce a different count.

**Terms used for the external records.** **D60** is the `.github/workflows/validate-skills.yml`
`push: branches: [main]` validation lane; **T4** is the monitor's WP3 question — whether a rule
requires the post-merge record for every merge — resolved by the T4 Order A (issue #1352 comment
`7692153158`, adopted at `7692854833`); **F5** is the monitor's cost finding (comment `7681712506`:
include cost in the materiality question, label unavailable actuals with their reason, keep metering
outside scope), kept open at `7705213092`. In §2, **Owner** names the artifact that records the
item, not an accountable human.

**What "accepted mapping" and "accepted reading" mean here.** *Accepted mapping* is the §2 verdict
mapping as accepted at page commit `e02610d0` (ACCEPT comment `7689710508`: 6 ALREADY RECORDED /
12 PARTIALLY / 0 NOT RECORDED, with Row 4.2 PARTIALLY); the rows other than Row 4.2 are therefore
6 ALREADY RECORDED / 11 PARTIALLY / 0 NOT RECORDED, and the T4 Order A left those unchanged by its
"moves no other row or count" clause while fixing Row 4.2 at ALREADY RECORDED. It is an external
accepted result, not this record's interpretation. *Accepted reading* is this record's interpretation where the cited text
does not itself decide — used for the register's coverage rule (§4.3, §4.5) and Row 5.4's bound
(§4.4). It is not an external ruling; the open owner/T4 questions say where it could change. The
order's operative sentence is quoted verbatim in Appendix A.

**What "material" means here.** A field is material if, without it, a reader cannot answer the
question the contract exists to answer: *who did what, under which authority, did an independent
check confirm the result, and what did it cost?* — where **"what did it cost" means a recorded
bound, or an explicit unknown with its reason, and never an inferred zero** (corrected plan text, issue #1352 comment `7684618540`). A field that is not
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
this rule keeps Row 1.2 PARTIALLY (the cnc contract's `responsibleActor` is a vocabulary entry, not
an operating record), keeps Rows 2.2 and 3.2 PARTIALLY on the guard's policy hash and the grant lifecycle
alone, leaves Rows 4.1 and 4.3 PARTIALLY on the change, pre-merge and cleanup records rather than on the synthetic
kernel's ledgers, records Row 4.2 ALREADY on the D60 post-merge lane (§4.6), and leaves Row 5.4 PARTIALLY on
the register's ceilings alone. The count
therefore depends on this weighting.

## 1. Read set and byte identity

The checkout the session started in is **not** the revision analysed: `git rev-parse HEAD` there
returned `370bc8db75faf251b28ad0e328e559cbcd320866`. The
analysis therefore ran in a clean worktree of `origin/main` (`37df3d7e`), and every artifact below
was identified by its blob id at that revision (`git rev-parse origin/main:<path>`,
`git cat-file -s`), which is the byte-identity check for this read set. Line numbers cited below
are to those blobs at `37df3d7e`; they are not claimed to hold on a later `main`.

| Artifact (owner, or quoted method) | Blob (SHA-1) at `origin/main` | Bytes |
| --- | --- | --- |
| `AGENTS.md` | `3cf287e51e7eaa02081c7b3c66767cbeeccc3035` | 46,471 |
| `docs/delivery-workflow.md` | `4f2e6f97909f2cee1cad189aa0191a2c73b60a08` | 109,713 |
| `docs/role-a-source-library-rules.md` | `eec19191e8a1a42af9187720e88103d8ee3d67af` | 17,038 |
| `docs/aegis-enforcement/README.md` | `b2e852f46759fb2de2d8f02b7b7c936e197a5e7b` | 28,037 |
| `tools/aegis_guard/README.md` | `e6e6b47ea324a1506dbfa73ea821adabcebe88fe` | 14,631 |
| `tools/aegis_guard/cli.py` | `cf8f5e70066e462793e4034474e4f31f59fed47e` | 37,170 |
| `tools/resource_audit/cleanup_guard.py` | `31fbeebbe9d713d0c29a45481c9b6f101cfa6e70` | 163,085 |
| `tools/resource_audit/tests/test_cleanup_guard.py` (test evidence for the cleanup guard's post-execution record; §3.4) | `9d2e92e7b38e5b7629f969ac5b35c228387479ff` | 142,178 |
| `docs/approvals/APPROVAL_REGISTER.md` | `794582855f9a9da3eda818b587fce882ef694e3a` | 709,329 |
| `docs/approval-lifecycle-grading.md` | `156351ccd3431ea57e6338be106135be3f2e5634` | 6,751 |
| `tools/aegis_delivery_control/README.md` | `d7df8aaaf466f8196495fcbdc7d41bea7cb63cfc` | 51,114 |
| `tools/aegis_delivery_control/contracts.py` | `65c119b0724c287d9866c38648234e3f51710a30` | 116,673 |
| `tools/aegis_delivery_control/cnc/cnc-evidence-contract-v2.json` | `25dc3c0a4e1af61644c6a3da008e5503eb6e5de4` | 4,690 |
| `.claude/skills/audit-log-architect/SKILL.md` | `cf76e9f6041230d8cfaa5d302339a55acece0637` | 12,137 |
| `.claude/skills/observability-operator/SKILL.md` | `26d3a992bafd5cd1f752d40a32185aee016644c6` | 11,094 |
| `.claude/skills/usage-metering-and-cost-attribution-pipeline-designer/SKILL.md` | `ead530e651111931fb9e8845ea5defa8733ec1fa` | 14,103 |
| `.claude/skills/model-context-designer/SKILL.md` (method, not a record owner — §2 Row 1.5) | `1f1f7d9dcdd8a48072ce0d05f85504ff1fc088bf` | 19,611 |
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

**The four operating classes, as used in this record.** *Repository change* — the candidate content
change fixed by `SD-C` (head, tree, base); its executed delivery is recorded in the merge class.
*Merge* — the execution of a reviewed change into the target branch, recorded by the merge commit,
its tree and parents, the exact head merged, and the D60 post-merge run; a PR merge is counted as a
merge, not as a second repository-change execution. *Cleanup* — a destructive cleanup executed under
a cleanup permit, recorded by the `cleanup_guard` ledger. *Guard-mediated tool call* — a proposed
tool call judged allow/deny by `aegis_guard`; the actor/operation gap in this record concerns calls
that produce no published PR, comment or commit, because a guard-mediated call that also produces
published text is covered for actor naming by the role-a rule (L40–43).

| # | Field (r3 §3.2 wording, split into atomic items) | Verdict | Owner that records it | Where |
| --- | --- | --- | --- | --- |
| 1.1 | task / work item | ALREADY RECORDED | approval register entry (each grant names its work); delivery workflow plan-of-record and `SD-C` head/tree/base; delivery-control `item_id`/`plan_id` (synthetic shape — not counted); AGENTS.md "name and time every work item" | register L153–167; workflow L197; contracts.py L394–406; AGENTS.md L409–421 |
| 1.2 | acting agent | PARTIALLY (§4.1) — **material for guard-mediated calls that produce no published PR, comment or commit** | role-a rule naming the AI in PR/commit/comment text; cleanup ledger permit issuer/approver (`issuer.login`, `issuer.record_id`, `approver`, `signing_fingerprint`) and the linked issuer comment; git commit author; **no actor field in the guard's decision (guard-mediated call)** | role-a L40–43; AGENTS.md L156; cleanup_guard L3363–3373; cli.py L156–169 |
| 1.3 | human principal | ALREADY RECORDED | approval register `Date / Grantor` | register L155 |
| 1.4 | granted scope (allowed and forbidden) | ALREADY RECORDED | approval register `Scope allowed` / `Scope FORBIDDEN`; grant `target` | register L158–162; approval-lifecycle L53–59 |
| 1.5 | source / context references | ALREADY RECORDED — **guard-class pointer conditional on host retention of the emitted decision object; retention unverified — §3.2** | role-a skills table (source revision or SKILL.md sha256); the guard's `policy_sha256` points to the exact policy bytes for a guard-mediated call; the cleanup ledger's `issuer.record_url`/`record_id`, `checkout` and `target` point to the cleanup permit and object; `SD-C`'s head/tree/base and the merge facts' exact head point to the change and merge; the checked-in evidence-binding record (`source_revision`, per-record `bytes`+`sha256`) is an example of the pointer shape, not the operating owner | role-a L77; cli.py L156–169; cleanup_guard L3363–3373; workflow L197; example only: evidence-binding L2–8, L22–25; method (not a record owner): model-context-designer L28–31 |
| 2.1 | the exact proposed operation | PARTIALLY (§4.2) — **material for guard-mediated calls that produce no published PR, comment or commit** | the change record fixes it (`SD-C`: commit SHA + tree + base); the merge fixes it by the `SD-F` verdict naming the exact head; a cleanup is fixed by the guard ledger's command, target and declared resource IDs (cleanup_guard L3344–3403); delivery-control intent records the effect's digest (synthetic shape — not counted); the guard's decision object does **not** carry it, and no Aegis owner records the operation of a guard-mediated tool call that produces no published PR, comment or commit | workflow L197, L200, L374; cleanup_guard L3344–3403; delivery-control L323–330; contracts.py L286–301; guard README L48–51 |
| 2.2 | policy identity / version | PARTIALLY (§4.5) — guard subset **conditional on host retention of the emitted decision object; retention unverified — §3.2** | guard `policy_sha256` over the exact policy bytes (the policy file's `schema` is `aegis.policy/1`, not a key of the three-key decision object; the object is emitted to stdout only — §3.2 durability limit) — the guard path only; delivery-control `budget_policy_digest`, `plan_schema_version` (synthetic shape — not counted) | aegis-enforcement L72–79, L88–90; guard README L48–51; contracts.py L394–411 |
| 2.3 | the decision and its reason | ALREADY RECORDED — **guard-decision coverage conditional on host retention of the emitted object; retention unverified — §3.2** | guard `decision`+`reason` (emitted to stdout only — §3.2 durability limit); register GRANT / POLICY DECISION / EXPIRED events; stage verdicts `SD-A`–`SD-G` | guard cli.py L156–169; register L30–33; workflow L185–211 |
| 3.1 | applicable grant, its terms and expiry | PARTIALLY (§4.5) | grant terms `usage`, nullable `expires_at`, immutable `approval_id`; register `Expiry / use limit` — the register's coverage rule, on the accepted reading, requires a covering grant for every action, but the guard's decision is made on the policy and carries no grant terms; the T4-fixed mapping keeps this row PARTIAL | approval-lifecycle L51–59; register L8–11, L167 |
| 3.2 | expiry / revocation / consumption state, at an effective time | PARTIALLY (§4.5) | approval-lifecycle events with `event_id`, `approval_id`, `target`, effective `at`, `successor_id`; register append-only lifecycle events; delivery-control authority-lifecycle fact (synthetic shape — not counted) | approval-lifecycle L61–71; register L8–11; contracts.py L161–183 |
| 3.3 | "or the fact that none applies" | PARTIALLY (§4.3) — **guard-path denial support conditional on host retention of the emitted decision object; retention unverified — §3.2** | a deny decision records that no policy allowed the call; escalation records absent authority; no owner has an affirmative "no grant applies" field | guard README L36–46; AGENTS.md L368–371 |
| 4.1 | execution receipt | PARTIALLY (§4.5) | the change record's head/tree/base fix the candidate, not an execution receipt; the executed merge's record is the register's "Merge facts (verified)" (merge commit, tree, parents and exact head merged) where an entry accounts for the merge (AEGIS-APR-155 L7424; AEGIS-APR-153 condition (vii) L7396); the `SD-G` receipt is a pre-merge status table over `MG1`–`MG5` plus the `SD-F` comment ID, not the executed merge; a cleanup is fixed by the guard ledger's command, declared resources, permit issuer/approver provenance, execution status, exit code, before/after inventories and outcome errors (cleanup_guard L3344–3403, L3363–3373); delivery-control's separate ledgers are the synthetic shape, labeled separately and not counted | workflow L197, L201, L276–289; AGENTS.md L156–158, L192–193; cleanup_guard L3344–3403, L3363–3373; register L7396, L7424; delivery-control L331–334, L371 (synthetic shape — not counted) |
| 4.2 | independently verified result | ALREADY RECORDED — **merge class only; order-fixed by T4 Order A, exception to §0; 9-of-299 unsuccessful-run outcome exception (9/300 window runs); validate-skills consistency, not semantic verification — §4.6** | "no agent performs two stages"; the `SD-F` posted verdict by a non-author, accepted at `MG2` — a check of the **candidate** at the exact head **before** execution; and the D60 `push: main` lane's post-merge run, whose `head_sha` is the merge commit for 299 of 299 in-window two-parent main commits (the 295 of 295 `Merge pull request #…` title subset — runs present, not success — plus #1212, #1225, #1228 and #1229), created after the merge — a primary, post-execution record bound to the executed merge, on the merge class only; the T4 order fixes this row at ALREADY as an express exception to §0 (§4.6); the run succeeded for 290 of those 299, and 9 of those 299 have a failed or cancelled run (9 of the 300 window runs), an outcome exception disclosed in §4.6, not an absent record; the register's "Merge facts (verified)" is the same check recorded per entry; delivery-control's validator ledger is the synthetic shape, labeled separately | AGENTS.md L359–367; workflow L200, L374; validate-skills.yml L8–15, L21–23; register L7396, L7424, L1466–1467, L2891–2892; delivery-control L331–334 (synthetic shape — not counted) |
| 4.3 | verification bound to the exact operation, not a later one | PARTIALLY (§4.5) — **kept PARTIAL by the T4 order; D60 binds merges only** | `MG2` binds the verdict to the exact head and a bound-fields hash — the head reviewed, not the merge as executed; the register's "Merge facts (verified)" binds the merge commit to the exact head merged and is a post-execution check by an agent other than the merger where an entry accounts for the merge (AEGIS-APR-155 L7424; AEGIS-APR-153 condition (vii) L7396); the D60 run binds the executed merge commit for 299 of 299 in-window two-parent main commits, on the merge class only (validate-skills.yml L8–15, L21–23); the cleanup guard compares the after inventory with the before inventory against the exact permit after execution, but the same guard performs the comparison; `dispatch.py`'s receipt comparison is the synthetic shape, labeled separately | workflow L374; register L7396, L7424; validate-skills.yml L8–15, L21–23; cleanup_guard L3306–3395; delivery-control L372 (synthetic shape — not counted) |
| 5.1 | correlation key | PARTIALLY (§4.5) | delivery-control id set (`repository_id`, `run_id`, `item_id`, `logical_effect_id`, `attempt_id`, `event_id`), synthetic and labeled separately; PR number + head SHA for repository actions; the audit taxonomy's `correlation/request id` is a method — a guard-mediated call that produces no published PR, comment or commit has no correlation key | contracts.py L286–301 (synthetic shape — not counted); audit-log-architect L83–87; workflow L200, L374; register L7424 |
| 5.2 | errors and unknowns, stated as such | ALREADY RECORDED | "Report the gap, never fill it"; `SD-E`'s "`UNRUN` is never `PASS`"; delivery-control `UNKNOWN` never upgraded, `not_recorded` token (synthetic shape — not counted); evidence-binding `classification: "UNRUN"` (example only — not counted); cnc evidence labels (vocabulary only — not counted) | AGENTS.md L60; workflow L211; delivery-control L493, L730–757; example only: evidence-binding L38–43; vocabulary only: cnc contract L13–21 |
| 5.3 | time | PARTIALLY (§4.5) | register date + expiry and AGENTS.md start/finish timing for granted work; CI job durations for pushed work; the audit taxonomy's `timestamp` is a method; `recorded_at_utc`/`effective_at_utc` are the synthetic kernel's; no guard decision carries a time | audit-log-architect L83–87; contracts.py L182–183 (synthetic shape — not counted); register L155, L167; AGENTS.md L409–421 |
| 5.4 | cost | PARTIALLY (§4.4) | register spend and token **ceilings**, and the uncertain-billing stop rule; delivery-control budget units (reserved / worst-case / cap / actual, held / charged; synthetic shape — not counted); cnc `cost_provenance` (vocabulary only — not counted) and its "unknown is null with a reason" rule | register L4004–4016, L5630, L5642–5644; contracts.py L286–301, L3155–3167, L3227–3236; cnc contract L63–79, L81 |

**Counts (18 items; the count is the accepted mapping fixed by the T4 order and retained by this
revision without re-derivation): ALREADY RECORDED 7 · PARTIALLY 11 · NOT RECORDED 0.** The lineage is
historical, not a re-derivation: before §0's scope rule the table had 14 ALREADY and 4 PARTIALLY;
the rule moved seven rows (Rows 2.2, 3.1, 3.2, 4.1, 4.3, 5.1 and 5.3) to PARTIALLY, giving 7/11; the
monitor ruling `7681712506` then put Row 4.2 PARTIALLY, giving the accepted mapping at page commit
`e02610d0` of 6 ALREADY / 12 PARTIALLY / 0 NOT RECORDED (Appendix A); T4 Order A fixes Row 4.2 at
ALREADY on the D60 post-merge lane, giving the current 7/11/0 (7 + 11 + 0 = 18). Row 4.2 is an
express exception to §0 recorded in §0 and §4.6; the order "moves no other row or count." The
synthetic delivery-control kernel is labeled *synthetic shape* in the rows that cite it and is not
counted as an operating class.

**Census provenance limit.** The D60 run figures used in Rows 4.2 and 4.3 and §4.6 — the 299 of 299
merge commits with a run, 290 success / 5 failed / 4 cancelled (9 of the 299 in-window merges
unsuccessful), the 295 of 295 title subset (runs present, not success), 9 of the 300 window runs not
successful, and the 323-second #1312 latency — are externally sourced from issue #1352 comments
`7705927745` and `7705213092`. They were not re-run for this revision and are not reproducible from this
diff: no census script, query or output is committed, and this revision adds none. The run figures are
unverified in-repo and are carried as the external snapshot they are; the 299 in-window first-parent
commits themselves are re-counted read-only in §4.6. The operative T4 order is quoted verbatim in
Appendix A.

**Lead acceptance of this limitation (review 6427133329, finding 7; 2026-12-19).** The lead accepts
the disclosed limitation: the D60 census figures are externally sourced from issue #1352 comments
and are not reproducible from this diff, and no census query, script, output, checker or 300-merge
appendix is required for this review. This is a lead scope/precision resolution, not a change to the
evidence or to any owner authority; a future owner direction to add the artifact remains available
separately. The figures remain an external snapshot; this record claims no in-repo reproducibility.
The disposition is recorded in the lead's host-local
`WP3-REVIEW-6427133329-LEAD-DISPOSITIONS-20261219.md` (not a repository artifact).

## 3. The evidence, field group by field group

Quotations are exact and line-numbered at the blobs in §1, except three JSON blocks — the
evidence-binding excerpt in §3.1, the cnc `cost_provenance` quote in §3.5 and the cnc status/scope
quote in §5 — which are reflowed to the page width and marked "reflowed for width" where they
appear: their values are verbatim, their line layout is not. "…" marks an elision inside a quote; no
elision changes a meaning. The quote check is manual; no checker, raw JSON excerpt or other quote
artifact is committed.

### 3.1 Group 1 — task / actor / scope; source and context references

**Row 1.1 — task.** The approval register is not an anonymous list of permissions: each entry names the
work it authorises ("PR #91", "five paths", a PR number), and the delivery workflow fixes a
change's exact identity. The register entry shape (L153–155, L167):

> - **Event:** GRANT … - **Date / Grantor:** Peter Nguyen; … - **Expiry / use limit:** None stated;
>   recurring use, not a one-use grant.

and the change record (`SD-C`, workflow L197):

> **COMPLETE** or **INCOMPLETE**. **COMPLETE requires an immutable head: the commit SHA, the tree it
> resolves to (`git rev-parse <head>^{tree}`), and the base commit the change is against, all recorded**

The delivery-control operation (synthetic shape — not counted) carries `repository_id`, `run_id`,
`item_id`, `plan_id`, `revision_digest` (contracts.py L394–406), and AGENTS.md makes naming and timing
the work item a rule (L409–412):

> **Source-library owner preference: name and time every work item.** In Role A, before each agent or
> delegated subagent starts an item, tell the owner the item's name and estimated active-work duration
> (ETA), and record its start timestamp.

**Row 1.2 — acting agent.** There is a rule that records it, in the text a reader actually reads
(role-a L40–43):

> any text an agent publishes under the owner account — a pull-request comment, a review, a PR body,
> or a commit message — states which AI model produced it. **If the work was not done by DeepSeek, the
> text names the model that did it**

and, for a destructive action, the ledger itself (AGENTS.md L156):

> the ledger MUST record what was deleted, when, by whom, and that audit result.

The cleanup guard's own ledger row records the permit issuer (`issuer.login`, `issuer.record_url`,
`issuer.record_id`), the `approver` label and `signing_fingerprint` (cleanup_guard L3363–3373); the
executing process is not separately named. The issuer record is a published comment, so the role-a
model-naming rule reaches that text where an agent published it.

**Row 1.3 — human principal.** The register names the grantor in every entry (L155: "**Date / Grantor:** Peter
Nguyen"). The register preamble states the consequence (L8–11):

> Grant entries are immutable. Append later revocation, expiry, consumption or supersession events with
> unique IDs and the affected grant ID; do not edit old entries. An action is covered only by an
> effectively ACTIVE human grant whose scope includes it, after considering the full history and any
> actual limits.

**Row 1.4 — scope.** Every entry carries both halves (register L158–162):

> - **Scope allowed:** … Read-only agents for Project Aegis may be used without asking again.
> - **Scope FORBIDDEN:** None additionally stated. This is a read-only-agent grant; authority for other
>   actions comes from their applicable task instructions.

and the grader's grant terms bind the exact target (approval-lifecycle L58–59): "Match the exact
`target`; interpreting broader real-world scope is outside this grader."

**Row 1.5 — source and context references.** The checked-in conformance evidence binding is an
example of the pointer shape — pointers and hashes rather than bodies (evidence-binding L2–8,
L22–25; reflowed for width) — not counted as the operating owner for this row:

> `"schema": "aegis.evidence-binding/1"`, `"catalog": {"path": …, "bytes": 32101, "sha256": …}`,
> `"source_revision": "5158a973…"` … `"stdout_path": "evidence/validate-skills.stdout.txt",
> "stdout_bytes": 842, "stdout_sha256": "9dee03ca…"`

The PR's skills table requires the same shape for skill sources (role-a L77: "the sha256 of the exact
SKILL.md bytes read"), and the context-design method requires that what a model saw be reconstructible and
that exclusions be designed (model-context-designer L28–31: "reconstructibility — what the model saw on
any past call can be established afterward; and (6) designed exclusions … so absence is a decision
rather than an accident"). The row's verdict rests on that role-a requirement and the remaining class
pointers: a guard-mediated call's decision carries `policy_sha256` over the exact policy bytes (guard
README L48–51; cli.py L156–169); a cleanup's ledger carries the permit's
`issuer.record_url`/`record_id`, `checkout` and `target` (cleanup_guard L3363–3373); and `SD-C`'s
head/tree/base and the register's merge facts bind the change and the merge to their exact commits.
For the guard-mediated class the pointer is the emitted decision object's `policy_sha256`, which
shares the host-retention limit in §3.2; the accepted mapping retains Row 1.5's class with the same
conditional qualifier, and this record records the limit without re-scoring it.

### 3.2 Group 2 — proposed action and policy version / decision

**The guard's decision object is three keys, and that is the whole shape** (guard README L48–51):

> A deny or allow decision is printed as one JSON object with keys `decision`, `reason` and
> `policy_sha256`; the SHA-256 is over the exact policy bytes.

The code is the same statement (cli.py L156–172): the frozen `Decision` dataclass has exactly
`decision`, `reason`, `policy_sha256`; `as_dict` emits those three (L164–169), and `as_json` returns
`json.dumps(self.as_dict())` (L171–172), which L995 writes. The policy's identity is
carried by `policy_sha256` over the exact policy bytes; the policy file's `schema` field is
`aegis.policy/1` (aegis-enforcement L88–90: "`schema` | string | Must be `aegis.policy/1`"; L78–79:
"The SHA-256 covers the exact policy bytes") — the schema is not a key of the three-key decision
object (§7). **Durability limit.** The guard writes the decision object to standard output only
(cli.py L995: `sys.stdout.write(decision.as_json() + "\n")`); this analysis establishes no Aegis-owned
durable sink for it, and r3's ZT-7 puts host logs outside Aegis. The accepted mapping counts the
emitted decision object for the guard-mediated class in Rows 2.2 and 2.3; whether an emitted-only
object is "recorded", and whether Row 2.3 remaining ALREADY (or Row 2.2's guard subset) depends on a host
retaining it, is an owner/T4-level question. If the object is not retained, the emitted fields are
not durably recorded and the guard gap would include the decision, reason and policy identity, the
source/context pointer that `policy_sha256` supplies to Row 1.5 and the deny record that Row 3.3
relies on for the guard path, as well as the tool/arguments and actor; that broader gap is not
scored here. The same non-retention would remove the guard-class supports for Rows 1.5 and 3.3; their
accepted-mapping classes are retained with the same conditional qualifier, that limit is recorded
and not scored, and any change is the same owner/T4-level revisit. The §2 verdicts for Rows 2.2 and
2.3, and the guard-class pointer recorded in Row 1.5 and the guard-path denial recorded in Row 3.3,
therefore carry the conditional qualifier on host retention of the emitted object; that retention
is unverified here, the condition is shown in the verdict cells, and the verdicts themselves are not
re-scored.

The asymmetry with host logs cuts both ways: r3's ZT-7 puts host logs outside Aegis and the accepted
mapping does not count them for Rows 1.2 and 2.1, while it counts the emitted guard stdout on which
Rows 2.2 and 2.3, the Row 1.5 guard pointer and the Row 3.3 guard-path denial depend, on the
unverified condition that a host retains it. If host logs were accepted as the record they could also
carry the tool, arguments and actor; if emitted stdout is not retained, those guard-class supports
have no durable Aegis record. The criterion — a durable Aegis-owned record, emitted output, or a host log —
is an owner/T4 question; this revision applies the accepted mapping and changes no verdict.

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

**Row 2.3 — the decision.** The guard records allow/deny and the reason it fired (guard README L53–54:
"`{"decision": "deny", "reason": "path denied by pattern '**/.env' for file_path: .env", "policy_sha256": …}`").
The register separately records authority decisions as events (L30–33): "Event types are GRANT, POLICY
DECISION (selects a policy target, grants no work), CONSUMED … and EXPIRED", and every stage verdict in
the workflow is a recorded decision (`SD-A`–`SD-G`, workflow L185–211).

### 3.3 Group 3 — applicable grant and expiry

**Row 3.1 — terms.** The grant fields are explicit and immutable (approval-lifecycle L53–59):

> A grant adds `usage: "STANDING" | "SINGLE_USE"` and an explicitly nullable UTC `expires_at`. Expiry
> cannot precede the grant's `at`; an equal timestamp is a valid interval that is already inactive. Its
> `approval_id` and terms are immutable.

and the register records the per-entry limit in its own field (L167: "**Expiry / use limit:** None
stated; recurring use, not a one-use grant").

**Row 3.2 — change to the grant.** The lifecycle events carry identity, target and an effective time
(approval-lifecycle L63–69):

> Lifecycle events use `APPROVAL_REVOKED` (withdrawn), `APPROVAL_CONSUMED` (single use spent),
> `APPROVAL_EXPIRED` (time limit reached), or `APPROVAL_SUPERSEDED` (replaced by a later grant). Each
> carries a unique `event_id`, the target grant's `approval_id`, its exact target, and its effective `at`.
> Supersession additionally requires `successor_id` referencing a distinct, already-recorded human grant
> and evidence that the predecessor was replaced.

The register's preamble is the same rule in prose (L8–9), and the delivery-control authority fact (synthetic
shape — not counted) records `grant_id`, `action`, `scope_digest`, `fact_kind` and both `recorded_at_utc` and
`effective_at_utc` (contracts.py L161–183) — the worst case the lifecycle page warns about (a
late-transcribed invalidation) is a recorded distinction, not a lost one.

### 3.4 Group 4 — execution receipt and independently verified result

**Rows 4.1–4.3.** The receipt model is explicit about separation, for the synthetic kernel it describes
(delivery-control README L331–334; the shape is labeled separately):

> 4. **Record receipts and validation.** The synthetic target and validator keep separate durable
>    ledgers. A receipt or validator result is checked against the exact operation, then applied once.
>    An uncertain result retains the slot and worst-case liability until authoritative reconciliation.

and the file table names the mechanism (L371–373): "`adapters.py` | Provide the synthetic execution and
validator targets with separate durable receipt ledgers"; "`dispatch.py` | … compare a returned
receipt with the exact committed operation before intake"; "`evidence.py` | Canonicalize a synthetic
evidence record, create a new evidence file and return its SHA-256 hash".

**The Stage G receipt is a pre-merge status table, not an execution receipt.** `SD-G` is **MERGED** or
**NOT MERGED**, with its receipt "recording a status per `MG` ID" (workflow L201), and the receipt's
own definition says what it carries (workflow L276–289):

> The receipt is a **status table keyed to the `MG` IDs**. It records **outcomes**, never requirements:
> it says **whether** the evidence exists, and **links** to the condition whose requirement it is
> reporting on. Recording it does not satisfy the conditions — a receipt is a record, not a gate.
> …
>
> | ID | Evidence |
> | --- | --- |
> | `SD-F` template answer | `answered` |
> | `SD-F` verdict comment ID | posted + comment ID; names the exact 40-character head and bound-fields hash |

The `MG1`–`MG5` cells are `present` / `absent` / `not applicable` (L283–287). Nothing in the receipt
records the merge commit, the merged tree, the target branch, or a post-execution check.

**For a cleanup, the guard records execution and a post-execution comparison bound to the exact permit.**
`tools/resource_audit/cleanup_guard.py` `run` executes the permitted command (L3306), re-reads the
target inventory after execution (L3308), calls
`compare_snapshots(before, after, permit, permit.volumes, required_disappeared=required)` (L3329–3331),
and appends a ledger row recording the command, declared resources, the permit's issuer/approver
provenance (`issuer.login`, `issuer.record_url`, `issuer.record_id`, `approver`,
`signing_fingerprint`), execution status and exit code, before/after inventories and outcome errors
(L3334; `_ledger` L3344–3403; provenance at L3363–3373). Its provenance fields are literal
(L3363–3368, leading indentation omitted):

> "issuer": {
> "login": permit.issuer_login,
> "record_url": permit.issuer_record_url,
> "record_id": permit.issuer_record_id,
> },
> "approver": permit.approver,

and L3373 is `"signing_fingerprint": permit.signing_fingerprint,`. The executing process is not separately
named. The row's `status` is
`proved` only when `diff.ok` (L3390–3395), and `compare_snapshots` sets errors for undeclared or
missing resources, resources that appeared or changed identity, and volumes removed without
`permit.volumes=true` (L1859–1911). AGENTS.md requires the before/after proof and the ledger row
(L192–193). The test `test_case_6_valid_lane_cleanup_with_permit_and_proof_is_allowed` asserts the
executed run, exit 0, the disappeared resource, and a `permit-use` then `cleanup-run` ledger row with
`status` `proved`, `disappeared` and `declared_resources` (test_cleanup_guard.py L360–386); it
does not assert the issuer/approver provenance fields, which are read from `_ledger` at L3363–3373.
The same
guard process performs the inventory, execution and comparison, so this is an operation-bound
post-execution record, not an independent verifier.

For real work, separation is a repository rule, not a tool (AGENTS.md L359–363):

> **No agent performs two stages on the same change:** the author never reviews or merges its own work,
> no reviewer — code or security — merges it, and a separate agent holding the applicable authority
> performs the merge only after every required review has passed at the exact head being merged

and `MG2` binds the verdict to that head (workflow L374): "The final PR review is **posted as a PR
issue comment and accepted**, and the posted comment names that exact head and the bound-fields hash."

**Row 4.3 — freshness.** The receipt is compared to the *committed* operation, and the verdict to the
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
`Merge pull request #…` title subset is within those 299 (runs present, not success), and #1212,
#1225, #1228 and #1229 fall
outside that filter and also have runs. Of the 300 window runs, the 300th belongs to the pre-window
#1000 merge (success); nine of the 299 in-window merges have a failed or cancelled run (9 of the
300 window runs), so not every in-window merge's verification succeeded (§4.6). The register's per-entry record
is narrower than that lane, and whether it closes the row is left open (§4.6, §7).

### 3.5 Group 5 — correlation, errors / unknowns, time and cost

**Row 5.1 — correlation.** The audit record schema names the field (audit-log-architect L83–87):

> **Define the record schema**: actor (user/service/support-grant id, never just "admin"),
> on-behalf-of for impersonation, tenant id, action (from the taxonomy), target (type + id), outcome
> (success/denied/failed), timestamp, correlation/request id, origin …, and a redacted details payload.
> Schema versioned from day one.

The delivery-control id set (synthetic shape — not counted) is the machine correlation key for an
operation (contracts.py L286–301: `repository_id`, `run_id`, `item_id`, `command_id`, `event_id`,
`logical_effect_id`, `attempt_id`), and, as an inference from the record shapes rather than a quoted rule, the repository's own actions correlate on PR number + head SHA (the `SD-F` verdict is posted on the PR and names the exact head, workflow L200, L374; the register's merge facts pair PR #951 with the exact head merged, register L7424).

**Row 5.2 — errors and unknowns.** The two general operating rules carry the discipline:
AGENTS.md L60 ("**Report the gap, never fill it.** … `unsure`, `unknown`, or `not derivable` is a
required and acceptable answer") and the workflow's `SD-E` (L211: "**`UNRUN` is never `PASS`.** A check
that did not run is named, not absorbed"). The synthetic delivery-control kernel states the same
discipline too (L730–733, L749–753; synthetic shape — not counted):

> The checkpoint status is `SAVED` or `FAILED`. The execution status vocabulary is `STOPPED`, `ACTIVE`,
> `UNKNOWN` and `PAUSE INCOMPLETE` … An empty operation list is therefore never `STOPPED`: it reports
> `UNKNOWN` with a reason naming the missing operation report. … An operation reported `UNKNOWN` keeps
> `UNKNOWN` and is never upgraded

A literal token for "no value" exists too (L493: "an unrecorded value is the literal token
`not_recorded`"), the conformance record carries an unrun item as data (evidence-binding L38–43:
`"evidence_id": "L4-U-01" … "classification": "UNRUN"`; example only — not counted), and the cnc
contract's `evidenceLabels` name the same unrun/unknown vocabulary (cnc contract L13–21; vocabulary
only — not counted; §5).

**Row 5.3 — time.** The audit schema requires `timestamp` (L85). The register dates every entry and every
limit (L155, L167). AGENTS.md requires start and finish times and forbids inventing them (L409–421).
Delivery-control (synthetic shape — not counted) records `recorded_at_utc` and `effective_at_utc` on an
authority fact (contracts.py L182–183), and bound evidence reads `authoritative_queried_at_utc` (L1808). CI job
durations are read by `ci-durations` with honest `not_recorded`/`not_applicable` tokens
(delivery-control L376, L523–536).

**Row 5.4 — cost.** Cost is recorded in two shapes and one rule. The register records **ceilings** —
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

In this section and in §2, `§4.1`–`§4.6` name subsections; a table item is cited as `Row x.y`
(for example `Row 4.1`), never as a bare number.

A partial verdict is only worth recording if it is tested, so each of the eleven is tested here in both
directions: what is carried, what is not, and whether the missing part is material under §0's
definition. §4.1–§4.4 test the four cells that were already partial; §4.5 tests the seven class-limited
cells §0's scope rule moves, and §4.6 examines Row 4.2, which is ALREADY RECORDED on the D60 lane.

**§4.1 Acting agent — recorded in text and metadata, not as a machine field; material for
guard-mediated calls that produce no published PR, comment or commit.** The rules record *who*
(role-a L40–43; AGENTS.md L156), and a change's author
is in git metadata. What does not exist is a machine actor field in the delivery-control contracts or
the guard's decision object: the portable-ERE `git grep -nE
'(^|[^[:alnum:]_])(actor|principal|agent_id)([^[:alnum:]_]|$)' 37df3d7e -- tools/aegis_delivery_control/contracts.py`
returns **0** matches (re-run for this revision; a search for those three names, not an exhaustive
field-name proof), and the guard's
`Decision` is exactly `decision`, `reason` and `policy_sha256`, with `as_dict` emitting those three
(cli.py L156–169). The cleanup guard's ledger is a third machine record: it records the permit issuer
and approver, not a separately named executor (§3.4). The cnc contract's `responsibleActor` (its `recordFields`, quoted in §5) is a
vocabulary entry in an artifact whose own status line is "Local evidence/coordination contract; not
repository policy" (cnc L4); under §0's weighting rule it is not an operating record and does not
upgrade this cell. **Is that material?** It depends on the action class. For a repository change or a merge, the actor
is recorded textually or procedurally: the published text names the model
by rule (role-a L40–43) and a change's author is in git metadata. For a cleanup, the guard ledger
records the permit issuer and approver (`issuer.login`, `issuer.record_url`, `issuer.record_id`,
`approver`, `signing_fingerprint`; cleanup_guard L3363–3373) with the issuer record pointing to a
published comment; the executing process is not separately named, and the accepted reading relies on
that issuer/approver provenance for the cleanup actor. Whether an executor field is required is an
owner scope question, not decided here; if "acting agent" is read as the executor, the cleanup class
is a second open actor-attribution question alongside the no-published-text guard class, and the
accepted mapping still counts issuer/approver provenance for the cleanup. The delivery-control operation is
explicitly synthetic and offline, so its missing actor field records no
real action. For a **guard-mediated tool call that produces no published PR, comment or commit**, the
role-a rule does not supply the actor: it governs published text (L40–43), and the guard's decision
carries no actor key (cli.py L156–169). No Aegis operating record supplies the actor for that class.
**Material for guard-mediated calls that produce no published PR, comment or commit: yes.** Under §0's "who did what" test, actor attribution is
unanswered there even if the owner adopts §7's tool-and-arguments record; recording the operation
alone does not name the actor. **Limit stated:** actor identity is *textual and procedural* for a
repository change and a merge, and *issuer/approver provenance* for a cleanup; no machine actor field is
defined in the delivery-control contracts or the guard's decision object, the cleanup ledger has no
separate executor field, and this record does not claim otherwise. The §0 actor definition distinguishes
AI-model attribution, a host-agent name/version and an executor; this record counts the first (and
issuer/approver provenance for a cleanup) and claims neither of the others for the guard-mediated class.

**§4.2 The exact proposed operation — recorded for three operating classes and one synthetic shape,
not for a guard-mediated tool call that produces no published PR, comment or commit.** An allow decision reads
`{"decision": "allow", "reason": "allowed by policy", "policy_sha256": …}` (aegis-enforcement L74–76);
it does not echo the tool or arguments, so a host that logs only guard output cannot reconstruct what
was allowed. **Is that material?** It depends on the action class, and the earlier draft's universal —
that the operation is recorded by another owner "for every action class" — was false. The operation
**is** recorded for three operating classes plus one synthetic shape: a repository change is fixed
by head + tree + base (`SD-C`); a merge is fixed by the `SD-F` verdict comment, which names the exact
40-character head; a delivery-control effect is fixed by the intent's `effect_descriptor_digest`
before contact, but that kernel is synthetic and records no real action; a cleanup is fixed by the
guard ledger's command, target and declared resource IDs (cleanup_guard L3344–3403; AGENTS.md
L157–158). It is
**not** recorded for a guard-mediated tool call that produces no published PR, comment or commit: the only Aegis artifact is the three-key decision object, r3's ZT-7 records no telemetry or
correlation store and puts host logs outside Aegis, and the earlier draft's §7 list did not include
this class. **Material: yes, for that class.** Under §0 a reader cannot answer "who did what" when the
only Aegis record is the decision; "what" is missing, and actor attribution is missing as well (§4.1).
The remainder is a material gap, not a property of the guard's output shape to be waved through.
**Boundary of the gap.** The accepted mapping draws the line at published text: a guard-mediated call
that produces a PR, comment or commit is treated as covered for actor naming by role-a's model
attribution and for operation by the published artifact, although the guard's own decision carries
neither tool nor arguments; a call that produces no such text has neither owner. Whether model-level
attribution and the published record are sufficient for r3's "acting agent" and "exact proposed
operation" — or whether the guard's tool and arguments must also be recorded when the call publishes
text — is an owner/lead decision recorded here, not decided; the accepted mapping keeps the material
gap at the no-published-text class.
**Limit stated:** this record does not decide whether the closure is a guard or adapter change, a host
log that Aegis accepts, or a minimal record; §7 returns that gap and the §4.1 actor gap to the owner.

**§4.3 "The fact that none applies."** For the guard path a denial *is* the record that no policy
allowed the call (guard README L36–46: "`10` | deny | Block"), carried by the emitted decision
object and so sharing the host-retention limit in §3.2 (recorded, not scored); the register's coverage rule is worded
as a necessary condition — "An action is covered only by an effectively ACTIVE human grant"
(register L8–11) — and this record's accepted reading takes it to require a covering grant for the
action; under that reading the guard policy is an additional tool-call check, not a substitute for the
grant. Whether the wording affirmatively requires a grant for every guard-mediated action is part of
the T4-level question recorded in §4.5. For the grant path, an action with no
applicable grant cannot proceed: `MG4` requires the merge agent to confirm its own authority, with
absence escalating ("doubt escalates to the owner", AGENTS.md L368–371). **Runtime case.** The
guard decides on policy only and carries no grant state or grant terms (§3.2, §4.5); its allow
therefore does not prevent a policy-allowed guard-mediated call that has no covering grant. The
register's coverage rule is an authority rule ("An action is covered only by an effectively ACTIVE
human grant", L8–11), not a runtime block; `MG4`'s confirmation is a merge-stage rule for the grant
path, and this record cites no other runtime control that prevents that case. Whether it makes Row 3.3 materially unrecorded for the guard-mediated class is an owner/T4 question; it is recorded here,
not scored, and Row 3.3 remains PARTIALLY under the accepted mapping. **Is that material?** On the
accepted reading no action may proceed without a covering grant, and a direct owner instruction
supplies textually before transcription (L12–13), but the register's rule is a prohibition, not a
guard-time control. No owner has an affirmative "no grant applies" field — the *negative outcome* is
recorded only as a deny or a refusal. That is a missing affirmative form and the runtime case above,
not a missing record of the action; whether either is material for the guard-mediated class is the
owner/T4 question, not scored here.

**§4.4 Cost — limits and provenance, not a per-action invoice.** Nothing operated by Aegis meters
money per action: the delivery-control kernel is "**offline synthetic**" — under §0's weighting rule
its budget units are a shape, not a real-action record, and the register's ceilings are the operating
record — and its own README says
"A selected source and host, independent freshness proof, actual evidence and billing policy remain open
work-package 003 gates" (L25–27), while the usage/metering skill is a
*design* method for a product's billing pipeline, not an operating meter
(usage-metering L82–90 designs the usage-event table). What exists is the ceiling (register), the
budget units and settlement (kernel), and the provenance rule with "unknown is null with a reason"
(cnc contract). **Is that material?** The contract asks the record to carry cost; it does not require
Aegis to buy metering it does not operate. The register's spend and token ceilings make the
authorised bound a recorded fact, and the stop rule keeps worst-case liability for an unknown amount.
**Reading limit.** The quoted definition says "a recorded bound" but does not expressly identify a
grant-level ceiling as the per-action bound; treating the register's ceiling as that bound is this
record's accepted reading. The monitor's comment `7705213092` keeps F5 open; this record does not close
F5 or decide per-action money actuals. The materiality of Row 5.4 is therefore an open owner decision
under F5; the "not material" statement in §7 is made only on that accepted reading.
**What no operating owner does** is state a per-action amount as unknown with its reason: the
"unknown is null with a reason" rule is the cnc contract's vocabulary, which §0 does not count as
repository policy, and the kernel's units are the synthetic shape. **Limit stated:** no per-action
monetary actual or per-action unknown is recorded for Aegis's own work; that is a metering gap, not
an evidence-contract gap, and §7
returns it as a separate named gap if the owner judges money-actuals material.

**§4.5 The scope-rule class-limited cells — carried for a named subset.** Eight rows in this
subsection are the class-limited cells that §0's scope rule moves or excepts. Seven are **PARTIALLY**
under that rule and are tested here: Rows 2.2, 3.1, 3.2, 4.1, 4.3, 5.1 and 5.3. Row 4.2 is the
eighth and the only express exception: the T4 Order A applies its test as primary-record coverage and
excepts it from §0's subset rule, fixing it at ALREADY RECORDED while it keeps Row 4.3 PARTIAL and
moves no other row or count. Rows 1.2 and 2.1 are also subset-only — each is material only for
guard-mediated calls that produce no published PR, comment or commit — but they were PARTIALLY
before the scope rule moved these rows, are tested in §4.1 and §4.2, and are not among the eight
rows here. Under the same order the D60 lane binds only the merge class, which is why Row 4.2 is ALREADY while Row 4.3 stays
PARTIAL; Row 4.2 is examined separately in §4.6.

- **Row 2.2 policy identity / version.** Carried for a guard-mediated call by the guard's `policy_sha256`
  over the exact policy bytes; the policy file's `schema` is `aegis.policy/1`, not a key of the
  three-key decision object, and the object is emitted to stdout only (§3.2 durability limit); the
  delivery-control `budget_policy_digest`/`plan_schema_version` are the synthetic shape and are not
  counted (§0).
  **Subset:** guard-mediated calls. **Remainder:** a repository change, merge or cleanup has no
  versioned policy identity. **Not separately material:** those classes are governed by the approval
  grant (Rows 1.4 and 3.1) and the workflow's stage verdicts (Row 2.3); the policy identity answers the guard's
  decision, which is the one place a policy in the `aegis.policy/1` sense is applied.
- **Row 3.1 applicable grant, its terms and expiry.** Carried by the grant fields (`usage`, nullable
  `expires_at`, immutable `approval_id`) and the register's `Expiry / use limit`. The accepted
  reading of the register's coverage rule (L8–11) requires a covering grant for a guard-mediated call
  as for other actions, but the guard's decision is made on the policy and carries no grant terms; the
  accepted T4-fixed mapping therefore reads the grant terms as carried only for approval-path actions.
  **Subset:** approval-path actions. **Remainder:** the guard-mediated call's decision record carries no
  grant terms. **Not separately material:** the covering grant remains a register fact, the call-time
  authority is Row 2.2's `policy_sha256`, and "no grant applies" is Row 3.3's finding; the accepted mapping
  keeps this row PARTIAL.
- **Row 3.2 expiry / revocation / consumption state.** Carried for approval-path actions by the
  grant-lifecycle events (`event_id`, `approval_id`, target, effective `at`, `successor_id`) and
  the register's append-only events; the delivery-control authority fact is the synthetic shape and is
  not counted. The accepted reading of the register's coverage rule still requires a covering grant for
  a guard-mediated call, but the guard's decision carries no grant state and no per-call record binds
  the grant to it; the accepted T4-fixed
  mapping therefore reads this state as carried only for approval-path actions. **Subset:**
  approval-path actions. **Remainder:** the guard-mediated call's decision record carries no grant
  state. **Not separately material**, for the reason Row 3.1's remainder is not; the accepted mapping
  keeps this row PARTIAL.
- **Row 4.1 execution receipt.** `SD-C`'s head, tree and base fix the **candidate** for a repository
  change; they are not an execution receipt. The execution of a delivered repository change is its
  merge, recorded in the merge class by the register's "Merge facts (verified)" for a merge its
  consumption entry accounts for (§4.6); the D60 run is evidence for Row 4.2's independently verified result,
  not an execution receipt for Row 4.1. Carried for a cleanup by the guard ledger's command, declared
  resources, permit issuer/approver provenance, execution status, exit code and before/after
  inventories (cleanup_guard L3344–3403, L3363–3373); the Stage G receipt is a pre-merge status table
  (§3.4), and the synthetic ledgers are labeled separately. **Subset:** cleanups and merges a
  register entry accounts for. **Remainder:** a repository change as candidate (its execution is
  counted in the merge class), a merge that no register entry accounts for, and a guard-mediated tool
  call that produces no published PR, comment or commit. **Not separately material on the evidence read:**
  the register's merge facts cover the
  merges its entries account for, and this record does not exhibit an executed merge without one;
  the D60 lane supplies a post-merge run bound to the merge commit for 299 of 299 in-window two-parent
  main commits (290 success; 5 failed, 4 cancelled) and binds merges only. The absent receipt for
  guard-mediated calls that produce no published PR, comment or commit is
  already inside the material operation-and-actor gap (§4.1, §4.2). The D60 lane is evidence for Row 4.2,
  not an execution receipt for Row 4.1.
- **Row 4.3 verification bound to the exact operation.** `MG2` binds the verdict to the exact candidate
  head and a bound-fields hash; the binding is to the head reviewed, not to the merge as executed; the
  register's merge facts bind the merge commit to the exact head merged and are a post-execution check
  by an agent other than the merger where an entry accounts for the merge; the D60 run binds the
  executed merge commit for 299 of 299 in-window two-parent main commits, and only the merge class;
  the cleanup guard compares the after inventory with the before inventory against the exact permit
  after execution and records the result in the ledger (cleanup_guard L3306–3395), but the same guard
  executes the command and performs the comparison; `dispatch.py`'s comparison is the synthetic shape.
  **Subset:** the merge candidate, the merges a register entry accounts for, the D60 binding for the
  299 in-window two-parent main commits, and the cleanup guard's operation-bound post-execution
  comparison. **Remainder:** guard-mediated tool calls that produce no published
  PR, comment or commit have no owner binding a
  verification to the executed operation (the guard's decision carries neither tool nor arguments);
  a repository change's execution is counted in the merge class, whose D60 binding reaches only the
  299 in-window two-parent main commits and whose register merge facts cover only merges an entry
  accounts for; the change record by itself fixes candidate identities only. For a cleanup, the
  post-execution comparison is not an independent verifier: the guard that executes the command
  performs it (AGENTS.md L192–193 requires the before/after proof and ledger row, not a separate
  verifier). That independent-verifier shortfall is distinct from an absent operation binding; the
  count keeps Row 4.3 PARTIALLY.
- **Row 5.1 correlation key.** Carried for repository actions by PR number + head SHA; the delivery-control
  id set is synthetic and labeled separately; the audit taxonomy is a method. **Subset:** repository
  actions. **Remainder:** a guard-mediated call that produces no published PR, comment or commit has no
  correlation key. **Not separately material:**
  the missing key is the missing operation record of Row 2.1; closing Row 2.1 supplies the identity a key would
  point at.
- **Row 5.3 time.** Carried for granted work by the register's dates and AGENTS.md's start/finish rule, and
  for pushed work by CI durations; the kernel's `recorded_at_utc`/`effective_at_utc` is synthetic.
  **Subset:** granted and pushed work. **Remainder:** no guard decision carries a time. **Not
  separately material:** like Row 5.1, it is a property of the operation record Row 2.1 says is absent.

**Rows 1.3 and 1.4 are not class-limited on the owners' own text; Rows 3.1 and 3.2 are kept PARTIAL by the
accepted T4-fixed mapping.** The register's coverage rule
is general and worded as a necessary condition — "An action is covered only by an effectively ACTIVE
human grant whose scope includes it" (register L8–11); it does not itself say every action has such a
grant. This record's accepted reading takes it to require a covering grant for every action, so the
register's `Date / Grantor` and `Scope allowed` / `Scope FORBIDDEN` are the principal and scope record
for the guard-mediated class as well; under that reading the guard policy is an additional tool-call
check, not a substitute for the human grant. The same accepted reading engages the covering grant's
terms and lifecycle state, but the guard's decision is made on the policy and carries neither; the
accepted mapping, fixed with the T4 count, therefore keeps Rows 3.1 and 3.2 PARTIAL rather than
reclassifying them here. Row 5.2 is carried by general operating rules
(AGENTS.md L60; `SD-E`'s "`UNRUN` is never `PASS`"), which apply to every class; §0 counts a rule
or text owner. Rows 1.3, 1.4 and 5.2 therefore remain ALREADY RECORDED; Rows 3.1 and 3.2 remain PARTIALLY,
and the count does not move. That asymmetry — Rows 1.3/1.4 ALREADY while Rows 3.1/3.2 PARTIAL — is the
accepted T4-fixed mapping, not a derivation from §0's test. The accepted mapping treats the
register's principal and scope fields as general records and the guard's absence of per-call grant
terms or state as limiting only Rows 3.1 and 3.2; applying one per-call binding standard to Rows 1.3/1.4 as
well would be a new T4-level decision, not made here.

**Limit stated.** This subsection tests the eight class-limited rows moved or excepted by §0's scope
rule; Rows 1.2 and 2.1 are also subset-only and are tested in §4.1 and §4.2. §0's rule is general:
a reader who reads another row as subset-only would move the count, and §2's lineage would be re-run
rather than defended. The T4 Order A count 7/11/0 and Row 4.2's ALREADY are
fixed by that order and retained at `7705213092`; this revision does not reclassify another row or
re-derive that count. The general coverage rule and the accepted T4-fixed mapping are both stated: if
the owner or lead reads the coverage rule as requiring Rows 3.1 and 3.2 to move to ALREADY RECORDED, or
reads its necessary-condition wording as not requiring a covering grant for every action, either is a
new T4-level decision that could change the count, and this revision makes neither.

**§4.6 Independently verified result — a candidate review and a post-merge lane bound to the 299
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
tree, parents and exact head merged (L7424; excerpt):

> **Merge facts (verified):** PR #951 merged as merge commit `61df398fa3b1c7f28f59fd4256383cde942d73c3` (tree `c0e903c2363d0cb266fe01e77ad37f3acc4d12e4`; parents `8a72aad18f8f0a51470779d1afe43dbd8875c759` main-before + `e7ee40d94914ab40e5758a4794ec857bea588c33` PR head). The exact head merged is `e7ee40d9` (the second parent). …

The entry is produced by AI agent `register-state-update-author`, which the register records as "not an
approval, reviewer or merger" (L7431). The recorder is therefore an agent other than the merger, and the record reads the merge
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
main commits. `validate-skills.yml`'s `validate-skills` job is the repository validation lane: it
runs the hash-locked dependency and environment checks, validator and CI self-tests, the skill
validator, the tracked Markdown link checker, the BER suite and the Scenario A acceptance test (DCO
and PR-body checks run only on pull requests) (L281–480). It validates repository and skills
consistency, not the semantic correctness of an arbitrary merged change. The census is issue #1352 comment `7705927745`, reproducing the join ordered at
`7705213092`; it was not re-run for this revision. The window post-dates the repository analysis base:
one of the 299 in-window merges, PR #1378 (`ca2502525ac3f5d5894c82cb56dbc161851570ae`, committed
2026-12-13T23:07:51Z), post-dates `37df3d7e`; the other 298 are at or before it (297 precede it and
`37df3d7e` is itself one of the 299). The census is a later
read-only snapshot, not a repository quotation at the base. It takes the 300-run window by run `created_at`
(2026-11-08T15:17:56Z through 2026-12-13T23:07:54Z; a **window run** is a run whose `created_at` is in
the window regardless of its head commit's date, so the 300th is the pre-window #1000 merge) and lists
main's first-parent commits by
committer time: 299 two-parent commits fall in it, and all 299 have a `validate-skills` run whose
`head_sha` equals the merge commit — 290 success, 5 failed, 4 cancelled. The 300 window runs have 300
distinct head SHAs; 299 of those heads are the 299 in-window two-parent main commits, and the 300th is
the pre-window #1000 merge (success), committed four seconds before the window (2026-11-08T15:17:52Z).
Each in-window commit maps to exactly one run at its head; the nine non-success runs are nine distinct
merge commits (#1002, #996, #1025, #1026, #1029, #1030, #1033, #1284, #1305). The `Merge pull request
#…` title subset is 295 of 295 runs present at the merge commit (a run-existence count, not a success
count; the nine non-success runs are among the 299); the four commits outside that subject filter —
#1212, #1225, #1228 and #1229 — also have runs, all successful. Run start latency is not fixed: across the 300 window runs, run
`created_at` minus commit committer time ranges 2–323 seconds; #1312's merge commit maps to run
47901304419 323 seconds later. So the rule-coverage claim does not survive: the record exists and binds
for the 299 in-window two-parent commits, and the verification did not pass for 9 of the 299
in-window merges (5 failed, 4 cancelled; 9 of the 300 window runs) — an exception class, disclosed, not
a missing rule. What the register does not carry is the
lane's run for all 299 in-window two-parent commits; whether that register coverage closes the row is
left open (§7).

**Two-parent scope.** The 299 are first-parent `main` commits in the window, all two-parent merges. A
read-only first-parent check at `main` `52435f04230bda7ff195260d51e85d4a0cc2094e` (a later tip than the
census snapshot) finds 299 first-parent commits in the window and all 299 have two parents, so no
single-parent, squash or direct `main` commit exists in the window outside the count. The 300 window
runs remain a separate set selected by run `created_at`.

**Is that material?** No longer as a rule-coverage gap, and not enough to hold Row 4.2 partial. Under
§0's question — "did an independent check confirm the result?" — the D60 lane supplies a primary
record created after the merge and bound to the merge commit for 299 of 299 in-window two-parent
commits (the 295 of 295 title subset — runs present, not success — plus #1212, #1225, #1228 and
#1229); the run concluded success for 290 of those 299 and failed or was cancelled for 9 (5 failed,
4 cancelled). The lane therefore supplies a bound post-execution record for the merge class, not a
successful confirmation for all 299. Two limits remain and are disclosed rather than converted into
a missing rule: 9 of the 299 in-window merges have a failed or cancelled D60 run (5 failed, 4
cancelled; 9 of the 300 window runs; the 300th window run, for the pre-window #1000 merge, succeeded),
so for those nine merges the lane's verification result is **unverified**, not a successful
confirmation; and the register carries the lane's run only for entries that account for a merge, so a
merge no entry accounts for has no register binding. Whether the platform run alone closes the
register-coverage question is left open (§7). The synthetic
validator ledger is not a substitute; it is labeled separately as a synthetic shape. **Limit
stated:** the residual is the nine unsuccessful-run outcome exception (9 of the 299 in-window merges;
9 of the 300 window runs) plus register coverage, not the absence of a rule; the executed-merge
record is required (L7396, L7619) and the D60 lane supplies a post-merge run bound to the merge commit
for 299 of 299 in-window two-parent main commits (290 success; 5 failed, 4 cancelled). §7 returns the
residual.

**What the T4 order fixes — and what it does not decide.** The monitor's earlier ruling `7681712506`
would make Row 4.2 partial unless a primary record independently verifies the executed action and
binds it to that operation. The T4 Order A fixes Row 4.2 at ALREADY RECORDED on this lane although
`validate-skills` checks repository/skills consistency and nine runs did not succeed. This record
therefore reads the order as applying the row's test as **primary-record coverage** — a post-merge
run bound to the executed merge commit exists — rather than as semantic confirmation that the merged
change is correct; the row's "independently verified result" label is retained only in that
order-fixed sense. Two questions are recorded, not decided, for the owner/lead: (i) whether the row
requires semantic verification rather than bound-run coverage; (ii) whether the nine failed or
cancelled runs are a disposition item or hold the row partial. Any answer that changes the row or
count is a new T4-level decision; this revision does not reopen the row.

**The D60 binding reaches the merge class only, for the 299 in-window two-parent main commits
measured above.** Its `head_sha` equals the merge commit, so it binds the post-merge run to
the executed merge for those 299. It creates no operation record for a guard-mediated tool call that
produces no published PR, comment or commit (Row 2.1), and it does not bind a verification to the executed
operation for a repository change or such a guard-mediated call (Row 4.3); for a cleanup, the cleanup guard
separately binds the after inventory
to the exact permit after execution (cleanup_guard L3306–3395), with no independent verifier. That missing
operation binding for the repository-change class and guard-mediated calls that produce no published PR,
comment or commit keeps Row 4.3 PARTIALLY (§4.5);
Row 4.2 remains ALREADY RECORDED as the monitor's T4 Order A fixed it, an express exception to §0's
subset rule; the D60 lane itself reaches only the merge class.

The ruling this classification applies is the monitor's comment `7681712506` on issue #1352
(2026-12-13 14:31 PST; it addresses PR #1379): "classify row 4.2 as partial unless a primary record
independently verifies the executed action and binds it to that operation." The D60 lane's runs are primary
records bound to their merge commits for 299 of 299 in-window two-parent commits; they succeeded for 290 of
those 299 (5 failed, 4 cancelled). The T4 order fixes Row 4.2 at ALREADY RECORDED on that merge-class
binding, with the nine unsuccessful runs disclosed as an outcome exception, not an absence of the
record. The row is not reclassified here; the register-coverage judgment remains open (§7).

**Three different records are at issue.** SDP-2 requires the merge SHA in the next STATUS
(L7619) — a reporting entry, not a register grant. A dedicated approval entry that accounts for a
merge records "Merge facts (verified)" for that merge (AEGIS-APR-155 L7424; AEGIS-APR-153 condition
(vii) L7396). The register also records a post-merge main run for some entries (L1466–1467,
L2891–2892), but it does not carry the D60 run for all 299 in-window commits. "Register coverage" in
this record means the absence of a dedicated register entry or run record for every merge, not the
absence of the STATUS SHA or of the D60 platform run; the page leaves that residual open (§7).

The monitor's T4 order of 2026-12-14 (Order A, issue #1352 comment `7692153158`, adopted at
`7692854833`) fixes Row 4.2 at ALREADY RECORDED on the D60 lane, the count at 7 ALREADY / 11 PARTIALLY /
0 NOT RECORDED, and the residual at the 9-of-300 failed-or-cancelled runs plus register coverage (the
nine are 9 of the 299 in-window merges and 9 of the 300 window runs; the operative sentence is quoted
verbatim in Appendix A). Row 4.2 is an order-fixed express exception to §0's subset rule; the order
moves no other row or count.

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
   **7 are ALREADY RECORDED and 11 are PARTIALLY**. Two partials are material, both on
   guard-mediated tool calls that produce no published PR, comment or commit: Row 2.1's operation (§4.2)
   and Row 1.2's actor attribution (§4.1) — no owner records
   the operation or the actor of a guard-mediated call that produces no published text. The merge class
   is no longer a material gap: the D60 lane has a `validate-skills` run at the merge commit for
   299 of 299 in-window two-parent main commits (290 success, 5 failed, 4 cancelled; the 295 of 295
   `Merge pull request #…` title subset is runs present, not success, plus #1212, #1225, #1228 and
   #1229 outside that filter). The window's 300th run is the pre-window #1000 merge (success); 9 of
   the 299 in-window merges have an unsuccessful run (9 of the 300 window runs), so for those nine
   the verification result is unverified (§4.6), and the register-coverage limit is left open (§7).
   The need is one class-level gap, plus a disclosed merge residual, not the five-group contract.
2. **Reuse** — every field routes to an owner or to the disclosed merge residual (§2), and a
   vocabulary for the same fields exists in `cnc-evidence-contract-v2.json` (§5). Reuse is
   available for the covered classes.
3. **Ownership** — each field's owner is named with its line (§3). One material gap was found, on
   guard-mediated tool calls that produce no published PR, comment or commit: the operation (§4.2) and
   actor attribution (§4.1) have no Aegis owner. The
   merge residual is not a missing owner: the
   D60 lane owns the post-merge verification, and register coverage is left open (§4.6, §7).
4. **Minimum-safe action** — for the covered classes, nothing new is required. For the gap, the
   smallest action is an owner decision among three: accept host logs outside Aegis as the record,
   have the guard or its adapter record tool + arguments and actor attribution, or write a minimal
   record. For the merge residual, the
   smallest action is likewise an owner decision (§7 names three shapes). This record chooses none.
5. **Complexity justification** — a new five-group contract would add another representation, its
   own version and its validation burden, and the covered classes give it nothing to carry. A
   minimal record for the gap or the residual would be smaller than the five-group contract and is
   not written here.

## 7. Conclusion

**No contract needed for the classes whose operation is recorded; one material gap — guard-mediated
tool calls that produce no published PR, comment or commit, where the operation and the actor are both
unrecorded — is returned to the owner, with a narrowed merge residual (a bound post-merge D60 run
that checks repository/skills consistency, not the merged change, with 9 unsuccessful runs of the
299) and the cleanup guard's same-guard comparison, not an independent verifier. Row 5.4's
materiality is an open owner decision under F5; on the accepted reading used here it is not
material (§4.4).**

For the three operating classes whose operation an Aegis owner records — a repository change, a
merge and a cleanup — the five field groups r3 §3.2 proposes route to operating records that already
exist at `origin/main`. Two limits qualify that routing: for a cleanup the post-execution
comparison is operation-bound but performed by the same guard that executes the command, not an
independent verifier (§3.4, §4.5), and Row 4.2's ALREADY is merge class only and order-fixed by the
T4 Order A. Whether that comparison satisfies Row 4.2's independent-verification test for cleanups
is an owner/T4 question, not scored here. The records are: the approval register (task, grantor,
scope, expiry/use limit, spend ceiling),
the grant-lifecycle terms and events (identity, usage, nullable expiry, revocation/consumption/
supersession with an effective time), the guard's decision object (decision, reason, `policy_sha256`
over the exact policy bytes), the change record and `MG2` (exact head, tree, base; a posted,
non-author verdict), the register's merge facts and the D60 lane for the merge class, and AGENTS.md's
rules (name the AI, name and time the item, report the gap). The policy's schema `aegis.policy/1` is
a field of the policy file whose bytes `policy_sha256` hashes (aegis-enforcement L88–90), not a key
of the guard's three-key decision object. The audit methodology (`audit-log-architect`), the cnc
evidence/coordination contract and the synthetic delivery-control kernel supply field shape or
vocabulary; §0 does not count any of them as an operating record or as evidence that an action
happened. Eleven items are partially carried; **none of the 18 is NOT RECORDED**, and §4 tests each
partial in both directions rather than waving it through. Seven of the eleven are partial under §0's
scope rule, and the delivery-control kernel they also cite is labeled a synthetic shape there, not
counted as an operating class.

Row 5.4 is PARTIALLY recorded, and its materiality is an open owner decision under F5; this record
does not close F5. On the accepted reading used here it is not material. The approved definition
(corrected plan text, issue #1352
comment `7684618540`) reads: **"what did it cost" means a recorded bound, or an explicit unknown with
its reason, and never an inferred zero**. On this baseline the recorded bound is the register's
grant-level spend and token ceiling; the accepted reading is an **authorised bound**, not a per-action
monetary actual. The quoted definition says "a recorded bound" but does not expressly identify the
grant-level ceiling as that bound; the identification is this record's accepted reading. The monitor's
comment `7705213092` keeps F5 open. The limit is stated, not hidden: that bound can be satisfied for any granted action
without recording what that action cost, and no Aegis operating record states a per-action amount as
unknown with its reason — the "unknown is null with a reason, never inferred zero" rule is the cnc
contract's vocabulary, which §0 does not count as repository policy, and the delivery-control units
are the synthetic shape. Its partial coverage therefore does not change the conclusion on this
reading; whether per-action money actuals are required is the owner's decision (§4.4), with metering
outside scope. The alternative reading — that a global authorization ceiling does not answer what the
action cost — would make Row 5.4 a second material gap and the conclusion would be recomputed; this
record does not decide that question.

**Two partials are material, both on the same class, and they change the conclusion.** Row 2.1 is
not fully carried for a guard-mediated tool call that produces no published PR, comment or commit: the
guard's decision object emits the decision,
the reason and the policy hash, but not the tool or arguments; r3's ZT-7 records no telemetry or
correlation store and puts host logs outside Aegis; and the earlier draft's class list did not cover
that class. Row 1.2's actor attribution is not carried for a guard-mediated tool call that produces
no published PR, comment or commit: the role-a rule governs published text, the guard's decision
object carries only `decision`, `reason` and `policy_sha256`, and no Aegis operating record supplies
the actor (§4.1). Row 4.2 is ALREADY RECORDED for the 299 in-window two-parent commits on the D60
lane, by the T4 order and as an express exception to §0 (merge class only): the lane has a `validate-skills`
run at the merge commit for 299 of 299 in-window two-parent commits — 290 success, 5 failed,
4 cancelled; the 295 of 295 title subset (runs present, not success); 9 of the 299 in-window merges
have an unsuccessful run (9 of the 300 window runs), so for those nine the verification result is
unverified; the SD-F verdict and MG2 acceptance check
the candidate at the exact head before the merge runs, and the post-merge run is bound to the executed
merge commit (§4.6) — a validate-skills check of repository/skills consistency, not of semantic
correctness (§4.6). That nine-run outcome exception (9 of the 299 in-window merges; 9 of the 300
window runs) and the register-coverage limit
are disclosed but do not hold the row partial. Under §0's test
one material gap remains — one class, guard-mediated tool calls that produce no published PR, comment
or commit, with two unrecorded fields
(operation and actor attribution) — so "the existing owners cover the fields" is true of the three
operating classes enumerated in §4.2, not universally and not on the one surface just named.
The earlier draft's universal — the operation is recorded "for every action class" — is withdrawn.

**Decision-object durability (§3.2) is a recorded limit, not a scored gap.** If the owner treats the
guard's emitted-only decision object as unrecorded, the guard gap would add the decision, reason and
policy identity to the operation and actor gap; Row 2.3 (ALREADY) and the count would then be a
T4-level revisit. This revision neither makes that change nor hides the limit.

**What is returned to the owner.** The material gap is *guard-mediated tool calls that produce no
published PR, comment or commit: the exact proposed operation and the actor attribution*. The narrowed merge residual is *the nine failed-or-cancelled runs (9 of the 299 in-window merges; 9 of the 300 window runs) and the register's per-entry coverage*: the bound D60 run exists for the 299 in-window two-parent commits, validates repository/skills consistency rather than the merged change, and did not pass for nine runs, and the register carries the run only where an entry accounts for a merge. This record does
not decide the closure. For the first, the options are (a) an owner decision that host logs outside
Aegis are the record, (b) a guard or adapter change that records tool + arguments and actor
attribution, or (c) a minimal record. For the second, they are (a) an owner decision that the register's per-entry
coverage is sufficient because the platform run is the record, (b) a rule requiring the register to
carry the run for all 299 in-window two-parent commits, or (c) a disposition of the nine
failed-or-cancelled runs. Each has a different cost and a different authority holder. It writes none
of them. **Also returned:** the cleanup guard's post-execution comparison is operation-bound but
performed by the same guard, not an independent verifier (§3.4, §4.5); whether it satisfies Row 4.2
for cleanups is part of the owner/T4 question on Row 4.2. That shortfall is not scored as a new gap
here.

**Owner/T4 questions recorded in this page and not scored.** None changes a row class or the 7/11/0
count; the returned items are those named above, and these are left open:

- Row 4.2: whether the row requires semantic verification of the merged change or bound-run coverage
  alone, whether the platform run alone closes the register-coverage question, and whether the nine
  failed-or-cancelled runs are a disposition item or hold the row partial (§4.6).
- Rows 3.1 and 3.2: whether the register's coverage rule requires a covering grant for every action,
  and whether the Rows 1.3/1.4 ALREADY mapping stands with it; either answer is a new T4-level
  decision (§4.3, §4.5).
- Row 3.3: whether the missing affirmative "no grant applies" field or the policy-only guard's allow
  with no covering grant makes the row materially unrecorded for the guard-mediated class (§4.3).
- Actor definition: whether "acting agent" must name a host agent or executor rather than the AI
  model or the issuer/approver provenance the accepted mapping uses, including the cleanup executor
  identity, and whether a guard-mediated call that publishes text needs its tool and arguments
  recorded (§0, §4.1, §4.2).
- Guard decision-object durability: whether an emitted-only decision object is "recorded" or depends
  on host retention, including the Row 1.5 pointer, the Row 3.3 guard-path denial and Rows 2.2/2.3
  (§3.2).
- Row 4.2 for a cleanup: whether the same-guard, operation-bound post-execution comparison satisfies
  the row for cleanups (§3.4, §4.5; also returned above).
- Row 5.4 / F5: whether cost materiality requires per-action money actuals or is answered by the
  recorded grant-level ceiling; F5 remains open at `7705213092` (§4.4).
- Separate named gaps: whether a machine actor field for the other three classes, or per-action
  money actuals, should be treated as separate material gaps (§4.4, §7).

**Scope questions also recorded, not decided.** Whether a tracked census query/script and output
should be added (the lead accepted the disclosed limitation for review 6427133329; a future owner
direction remains available, §2), and whether AC2's manual quote check should gain a committed
citation checker or record an accepted drift risk (AC2).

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
- an action class whose record is not kept at all — **this occurred**: guard-mediated tool calls that
  produce no published PR, comment or commit (§4.2), which is why the universal was withdrawn and the
  gap returned;
- the absence of a rule that binds a post-execution check to the merge — **this did not survive**: the
  D60 `push: branches: [main]` lane supplies a post-merge run bound to the merge commit for 299 of 299
  in-window two-parent main commits (§4.6), which is why Row 4.2 moved to ALREADY on the merge class
  and only the nine unsuccessful-run outcome exception (9 of the 299 in-window merges; 9 of the 300
  window runs) is retained; the run succeeded for 290 of those 299, and 5 failed and 4 were
  cancelled;
- an owner whose record is not durable (the register is append-only, the change and verdict records
  are bound to an exact head, and the evidence binding pins a catalog and source revision; the
  kernel's records are synthetic, and §4.4 says so);
- an owner that exists only as a design method for *someone else's* product, with no operating
  record, for an item that Aegis's own actions require. §4.1–4.4 name the two places closest to
  that — actor and money-actuals. Actor attribution has a textual or ledger record for the other
  three classes but none for guard-mediated calls that produce no published PR, comment or commit
  (§4.1); money-actuals has only a limit-shaped
  record (§4.4).

**Therefore no schema, register, gate, tool or spec is written by this record.** The five-group
contract is not proposed; the named gap and residual are returned for the owner's decision rather
than filled.
If the owner judges a machine actor field for the other three classes, or per-action money actuals
(§4.4), material as well, those remain different named gaps for the owner.

## 8. Corrections to r3 §3.2 (r3 is pinned; corrections live here)

r3 `SA-ZTAA-2026-12-12-R3.md` (hash `dfaf85ed…`) was **not edited**. Its §3.2 cells corrected here are
row 1's owner cell (item 1), row 2's requirement and owner cells (item 2), row 3's requirement cell
(item 3), and row 5's owner cell (item 1's last sentence) — five cell corrections in all. Item 4
qualifies D6, which is not a §3.2 cell, and item 5 clarifies §3.2's closing sentence. This analysis
read the same blobs and found the cells attributed the field to a different kind of artifact than the
one that records it.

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
   `effect_descriptor_digest` (synthetic shape — not counted) — and, for a guard-mediated tool call that
   produces no published PR, comment or commit, by no Aegis owner (§4.2).
3. **Row 3's "or the fact that none applies" has no affirmative owner.** A denial or a refusal records
   the negative outcome; no owner has a field that says "no grant applies". §4.3 states why that is not
   material for an action that proceeds.
4. **D6's "no such artifact exists" needs a qualifier.** A *repository-policy* consequential-action
   evidence contract does not exist; an evidence/coordination contract **does** —
   `cnc-evidence-contract-v2.json`, which records its own status as "Local evidence/coordination
   contract; not repository policy" and whose `recordFields` already carry `responsibleActor`,
   `sourceSHA256`, `retrievedAt`, `scope`, `execution_evidence` and `accepted_completion_scope`;
   `cost_provenance` is a metrics `eventFields` field, not a `recordFields` field.
5. **§3.2's closing sentence, "Four of the five groups already emit a machine shape somewhere", needs
   a qualifier.** Groups 1, 2, 3 and 4 have machine shapes in Aegis operating owners. Group 5 has only
   synthetic or non-policy shapes — the delivery-control kernel's `not_recorded`/`not_applicable`
   tokens (synthetic shape — not counted) and the cnc contract's labels and `cost_provenance`
   (vocabulary only — not counted) — plus the audit taxonomy design method; Aegis operates no audit
   store (r3's own ZT-7 says so). The sentence is therefore true for groups 1–4 in Aegis operating
   owners and needs that qualifier for group 5. The clarification alone does not change the conclusion:
   the field is still recorded, as a token that names its own absence; §7 records the changes that do.

## 9. What is not claimed, and what was not done

- **No ZTAA compliance is claimed**, and no maturity stage is claimed for any control, product or host.
- No schema, register, gate, tool, skill, template or spec was added. This file is the only added
  file; Appendix A only quotes r3's field wording and the authority excerpts, and proposes no new
  field list.
- No host run, ledger change, paid external call, merge or push to `main` was performed by this
  analysis; the census in §4.6 reproduces the read-only measurement at issue #1352 comment
  `7705927745` and was not re-run for this revision. The original analysis's commands were read-only
  git and file reads (`git rev-parse`, `git cat-file`, `git grep`), plus
  `python scripts/validate-skills.py` (exit 0: `OK: 264 skill(s) valid, 0 warning(s)`) and an
  attempted `python scripts/tests/test_validator.py` that produced no output and was cancelled after
  about ten minutes — recorded **UNRUN**, not passed. The only tracked repository write was this file on
  its own branch; work records under the status root were also written.
- r3 was not edited; its corrections are §8 here. The approved-fix revision (F1–F2) applied the
  monitor's 2026-12-13 ruling at issue #1352 comment `7681712506` and was verified with
  `python scripts/ci/check-markdown-links.py` and a §2 row-identity check. No merge, push or sign-off.
- The review 6427068957 correction was checked locally on this revision's content with
  `python scripts/ci/check-markdown-links.py docs/design/ztata-evidence-contract-gap-2026-12-12.md`,
  `python scripts/tests/test_markdown_links.py`, `python scripts/validate-skills.py` and a §2
  row-identity check (all exited 0: 0 broken links; 23 tests OK; 264 skills valid; 18 rows,
  7/11/0). No GitHub check status at a delivered head is claimed here.
- The review 6427133329 correction was checked locally on this revision's content with the same
  commands and a §2 row-identity check (all exited 0: 0 broken links; 23 tests OK; 264 skills valid;
  18 rows, 7/11/0, no row class changed). No GitHub check status at a delivered head is claimed here.
- The review 6427259455 correction was checked locally on this revision's content with the same
  commands and a §2 row-identity check (all exited 0: 0 broken links; 23 tests OK; 264 skills valid;
  18 rows, 7/11/0, no row class changed). No GitHub check status at a delivered head is claimed here.
- The review 6427380049 correction was checked locally on this revision's content with the same
  commands and a §2 row-identity check (all exited 0: 0 broken links; 23 tests OK; 264 skills valid;
  18 rows, 7/11/0, no row class changed); the repository configures no Markdown line-length lint
  (no markdownlint configuration or MD013 rule at this revision). No GitHub check status at a
  delivered head is claimed here.
- This is not a Stage B audit and claims **no ACCEPT**; the independent reviewer's verdict is theirs to
  give.

## 10. Acceptance criteria (for the implementation audit)

- **AC1** — §2's table has one row per atomic item, and every row names an owner and a location.
- **AC2** — every quoted line in §3 exists at the cited `origin/main` blob and line, except the JSON
  blocks marked "reflowed for width" (three in this page, two of them in §3), whose values are
  verbatim and whose line layout is not (the blob ids are in §1). The quote check is manual; no
  quote-check script or raw JSON excerpt artifact is committed.
- **AC3** — the counts line states 18 items: 7 ALREADY RECORDED, 11 PARTIALLY, 0 NOT RECORDED; its
  lineage is 14 ALREADY / 4 PARTIALLY before the scope rule, 7/11 after seven rows move under §0's
  scope rule, the accepted mapping 6/12 at page commit `e02610d0` after the monitor ruling
  `7681712506` puts Row 4.2 PARTIALLY, and 7/11/0 after T4 Order A fixes Row 4.2 ALREADY;
  7 + 11 + 0 = 18.
- **AC4** — §7 states the outcome (no contract needed for the classes whose operation is recorded;
  one material gap — guard-mediated tool calls that produce no published PR, comment or commit, whose
  operation and actor attribution are
  unrecorded — returned to the owner, with the
  narrowed merge residual of nine failed-or-cancelled runs (9 of the 299 in-window merges; 9 of the
  300 window runs) and register coverage), and lists what
  changed the judgment and what would change it again.
- **AC5** — no new artifact other than this file is added; the diff is documentation only.
- **AC6** — `SA-ZTAA-2026-12-12-R3.md` is byte-unchanged (it is outside this repository, in
  `C:\src\Project Aegis\_A\status\`; sha256
  `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`; this change does not touch it).
  Its public byte-exact capture is the three issue #1352 comments linked in §1; concatenating their
  record texts in order with one newline between parts reproduces the 104,610 bytes and that sha256,
  so a repository reader can verify the Appendix A excerpt and the pinned hash against that public
  capture. The host-local file's byte-unchanged status remains a host-local check.

## 11. Timing

| Item | Value |
| --- | --- |
| Work item | "Evidence contract gap proof for the ZTAA consequential-action record" (WP3) — a read-only field-by-field test of r3 §3.2 against existing owners |
| Start | 2026-12-12 23:30:44 America/Los_Angeles (session's first time sample) |
| Finish (first complete draft) | 2026-12-12 23:53 America/Los_Angeles — first complete draft; editorial corrections followed before the commit |
| Measured wall time (to the first complete draft) | ≈ 22 minutes (22 min 16 s) from the start above; wall time includes waiting, and no active/wait split was measured |
| Commit and PR | The first commit and draft PR followed the first complete draft; the later revisions are listed below. The work record under `C:\src\Project Aegis\_A\status\` carries the commit SHA (`11d31b4c…`) and the draft PR number (#1375); PR #1375 was the closed first draft PR on the original branch, the monitor ruling quoted in §4.6 was made on PR #1379, and this record's PR is #1386. It does not carry separate push or PR timestamps, and none is predicted here. The commit timestamp is read from the commit object (`git log -1 --format=%cI`), not from the work record |
| Review-response revision (B1–B3, N1–N6) | 2026-12-13, America/Los_Angeles; the exact start and finish and the new head are in the fix record under `C:\src\Project Aegis\_A\status\` |
| Approved-fix revision (F1–F2) | 2026-12-13, America/Los_Angeles; the monitor's 14:31 PST ruling at issue #1352 comment `7681712506` is the authority for re-deriving the count; the commit timestamp is read from the commit object (`git log -1 --format=%cI`), not predicted here |
| Local adversarial revision (three P1/P2 corrections) | 2026-12-13, America/Los_Angeles; the exact head, checks and finding dispositions are in `C:\src\Project Aegis\_A\status\WP3-LOCAL-ADV-2026-12-13.md` |
| R-1 correction (gap 2 re-described as rule coverage) | 2026-12-13, America/Los_Angeles; the exact head, page edit and evidence are in `C:\src\Project Aegis\_A\status\WP3-R1-FIX-2026-12-13.md` |
| T4 correction (evidence governs: Row 4.2 ALREADY, count 7/11/0, gap 2 narrowed) | 2026-12-14, America/Los_Angeles (the T4 resolution is dated 2026-12-13 22:46 PST and the contingency record 2026-12-13; Order A followed, issued 2026-12-14 00:20 PST at issue #1352 comment `7692153158` and adopted 00:50 PST at `7692854833`); the exact head, proposed edit and evidence are in `C:\src\Project Aegis\_A\status\WP3-T4-CONTINGENCY-2026-12-13.md`, Variant A |
| P2 correction (cleanup proof; guard actor) | 2026-12-19, America/Los_Angeles; commit `ae8180c1132fa6215a0269046f45bfee4396d95e`; the exact checks and independent review are in the PR #1386 record |
| DeepSeek-review correction | 2026-12-19, America/Los_Angeles; commit `ceccaa4d546f48b0f87f4971c783ec0f07e483c7`; the exact checks and independent review are in the PR #1386 record |
| Review 6426927837 correction | 2026-12-19, America/Los_Angeles; commit `86ad9b63e60b2983545473c049e403ba58221e7e` |
| Review 6427024340 correction | 2026-12-19, America/Los_Angeles; commit `e717ec20e38244a7c5f0403ff2b7ba0cd9c65527` |
| Review 6427068957 correction | 2026-12-19, America/Los_Angeles; commit `87ef83c2dc1bf58d180c6d5f63f23432705dc867` |
| Review 6427133329 correction | 2026-12-19, America/Los_Angeles; commit `97e0070f0f30d760815a1bac1efb1fd2ab1d4845` (read from the commit object) |
| Review 6427259455 correction | 2026-12-19, America/Los_Angeles; commit `96d39413cbd77ac42d7edbbdce7885167dec4d9e` (read from the commit object) |
| Review 6427380049 correction (this revision) | 2026-12-19, America/Los_Angeles; the commit hash is read from the commit object after the commit and is not predicted here |
| Active time | **Not measured.** No timer was run, so no active/wait split is claimed and no comparison with an ETA is made |

Paths under `C:\src\Project Aegis\_A\status\` in this section and §10 are host-local work-record
references, not repository artifacts; the repository-verifiable identifiers are the issue comment IDs
and commit SHAs.

## Appendix A — Authority excerpts relied on (outside the repository)

These excerpts are quoted from the named records as they stood at this revision; they are not repository
files and are not edited by this change. r3 is `SA-ZTAA-2026-12-12-R3.md`, sha256
`dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`, with its public byte-exact
capture in the three issue #1352 comments linked in §1; the monitor comments are on issue #1352.

**r3 §3.2 — "What the record must carry" for the five field groups (verbatim):**

| Field group (owner's words) | What the record must carry |
| --- | --- |
| 1. task / actor / scope; source / context references | the task, the acting agent **and** the human principal, the granted scope, and pointers to the sources |
| 2. proposed action and policy version / decision | the exact proposed operation and the policy that judged it, with the policy's identity |
| 3. applicable grant / expiry | the grant, its scope, its use policy and its expiry, or the fact that none applies |
| 4. execution receipt and independently verified result | the target's receipt, compared with the committed operation, and an independent check of the result |
| 5. correlation, errors/unknowns, time and cost | the correlation key, the errors and unknowns stated as such, and the time and cost |

**r3 §1.2 ZT-7 row (L164), verbatim excerpts (ellipses mark omitted cells):** "**no** — no telemetry
pipeline operated by this repository was found by search (§2.5, F7)" … "**not-built / unrun**: no
correlation store, no retained event stream, no dashboards **found by search** (§2.5, F7); host logs
belong to the host, not to Aegis".

**r3 §2.5, "Not enforced at runtime" (L313–323), verbatim:**

> | # | Not enforced | Evidence |
> | --- | --- | --- |
> | N1 | Per-tool policy in this checkout | no `settings.json` (2.4); "ships no installed host hooks" (L6) |
> | N2 | A session-level gate | matrix: "L1 UNRUN"; "the SessionStart hook exited 2, but the session continued, so the L1 session gate is not achieved" (L274) |
> | N3 | Egress control outside the two container launch paths | "defense-in-depth, not a sandbox" (L166); container rows are "container launch only" (L275, L278) |
> | N4 | Cleanup permits at tool-call time | "Phase 2 is implemented but not registered" (L9) |
> | N5 | Real dispatch and real authority decisions | "`require_real_dispatch` still always denies a real dispatch" (L847) |
> | N6 | Caller identity at the point of action | `tools/aegis_guard/cli.py` evaluates tool, arguments, paths and policy — no authenticator, no token, no principal (README §"What the check does", L31–L57) |
> | N7 | Revocation of a live session or credential | ZT-9 row: `authority-invalidation-architect` designs it; no host mechanism is recorded |

**r3 §2.5, D3 and D6 (L331, L334), verbatim:**

> | D3 | Which owner supplies each field of a consequential-action record | five field groups are each implemented in a different artifact (§3.2), with no cross-reference |
> | **D6** | **A single consequential-action evidence contract** | §3.2: no such artifact exists; the five field groups are owned separately; §4.1 already records "no evidence contract" under unsupported/unrun. **Moved here from r1's N8 (Stage B F6):** an artifact that does not exist is a documentation absence, not a runtime control that is unenforced. |

The bounded caveat on those absence claims is r3 L342–343: "Both statements are **not found by search**
over the tracked tree; they are **not** proof of absence on a host Aegis does not observe, and the cells
say so."

**Monitor ruling `7681712506` (2026-12-13 14:31 PST, issue #1352), operative sentences:** "For F1 use
the page's existing rule across all in-scope operating action classes. Count subset-only evidence as
partial and label synthetic evidence separately. Keep all 18 row identities. For F2 classify row 4.2 as
partial unless a primary record independently verifies the executed action and binds it to that
operation. Recompute the totals, AC3, §7 and the PR body together. For F5 include cost in the materiality
question, label unavailable actuals with their reason, and keep metering outside scope."

**ACCEPT `7689710508` at page `e02610d0` (2026-12-14), excerpt:** "The 18-row count still reproduces at **6 ALREADY · 12 PARTIALLY · 0 NOT RECORDED**, R-4 is
closed in row 4.2's Where cell, and **F5 remains OPEN**." It names
the 64,575 B page / `82044485…`; §0's accepted-mapping definition relies on this pre-order mapping
for the rows other than Row 4.2.

**T4 Order A — issue #1352 comment `7692153158`, adopted at `7692854833` (2026-12-14), operative
sentence verbatim (Order A §2.1; the 1,706 B digest is `2f2fc5f1`):**

> A-1 order (WP3 T4). The monitor, under the direct authority recorded in `7681712506` and consistent with the head ruling `7689951267`, rules WP3's T4 question for the evidence — row 4.2 ALREADY RECORDED on the D60 `push: branches: [main]` lane, the count 7 ALREADY / 11 PARTIALLY / 0 NOT RECORDED, GAP 2 narrowed to the 9-of-300 failed-or-cancelled runs plus register coverage — and orders the WP3 lane, in this sequence and no other, to (1) apply Variant A of `WP3-T4-CONTINGENCY-2026-12-13.md` as its 32 named block replacements on `docs/design/ztata-evidence-contract-gap-2026-12-12.md` at `e02610d0`, (2) add as the final paragraph of §4.6 the exact clause in §2.2 of this record verbatim and with its line breaks, producing the projected page 66,134 B / sha256 `6c8d02d7d86886d5de91666ef3d652f11953288e00261b9d66fffd1deef1d9f1` / blob `b63a6df0c8841661f4beb3c38d2cfd52dba4d669` / tree `7e9d78ff45bc061a6271cb473e0c34ad02db36f1` (projected; no byte is written by this order), (3) commit that page on a new local branch `wp3-t4-a-20261214` parented to `e02610d0` and submit the new head to a fresh independent review by a lane that did not author the page, this record or the AZ-3′ substitution, and (4) append — not edit — the AZ-3′ correction that withdraws “both gaps retained” as to GAP 2 and records the narrowed residual, so that the new head and the correction, not the accepted 64,575 B object, are what WP6 verifies; it withdraws the universal sentence “no rule requires such an independent verification for every merge” in all seven occurrences, moves no other row or count, leaves F5 OPEN, and grants no signature, push, merge, PR edit, approval, acceptance or WP6 PASS.

**Adoption at `7692854833`, verbatim excerpt:** "I adopt §2.1 Order A, digest `2f2fc5f1`, including the verbatim §2.2 clause. Apply the 32 replacements on `e02610d0`, verify the projected bytes, review the new head independently, append the AZ-3′ correction and rebuild the carrier. D60 covered 295/295 observed merge commits. Row 4.2 becomes ALREADY, totals **7/11/0**. Preserve the post-merge scope, the 9/300 failed or cancelled runs and register limits. F5 stays open."

**Monitor `7705213092` (2026-12-14 08:01:45 PST):** "Retain Order A 7/11/0 and F5 open. Keep 4.3
PARTIALLY. D60 binds merges only. Explain missing operation binding across other classes. Reproduce our
SHA join in a census addendum. 299/299 in-window two-parent main commits have runs (290 success, 5
failed, 4 cancelled). 295/295 is the title subset. Include #1212, #1225, #1228 and #1229 outside the
subject filter. #1312 to run 47901304419 took 323 seconds. Strike universal 3–4s, correct synthetic
labels and citation. Return revised local diff."

**Census addendum `7705927745` (2026-12-14):** 300 window runs / 300 distinct heads; 299 of 299
in-window two-parent main commits with a run at the merge commit; 290 success, 5 failed, 4 cancelled;
the 300th run is the pre-window #1000 merge; 295 of 295 is the title subset; #1212, #1225, #1228 and
#1229 lie outside the subject filter; #1312's run was created 323 seconds after the merge commit.

**Corrected plan text — issue #1352 comment `7684618540`, WP3 Stage A addendum:** "A field is material
if, without it, a reader cannot answer: *who did what, under which authority, did an independent check
confirm the result, and what did it cost* — where **"what did it cost" means a recorded bound, or an
explicit unknown with its reason, and never an inferred zero**."
