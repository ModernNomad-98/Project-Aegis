# `docs/project-state.md` — schema and template

Companion to [project-orchestrator](../SKILL.md). SHA-256 is a file-content
digest; MVP means minimum viable product; `v1` means first release.

This is workspace-persisted memory after a verified write. Git-tracked, locally
committed and remote-persisted require their own verified evidence; this workflow
does not imply a push or backup. The
orchestrator **reads it first every session** (the latest STATE SNAPSHOT entry
locates the project on the lifecycle map), **appends** immutable evidence to it
as the project advances, and **refreshes** its mutable projection sections at
approved logical checkpoints — each write previewed (exact path + content) and
explicitly approved by the user before it happens, and the file itself created
at cold start only after the COMPLETE initial document has been previewed and
approved (the orchestrator's Capability 4 propose → approve → append/refresh
contract). It lives in the **user's product repo** at `docs/project-state.md` —
never in the skills library, and never confused with it.

Applicable existing current-session authorization remains valid: show and scope-check
the proposed write without demanding the same grant again. Obtain approval only for
missing authority. A delayed register transcription does not invalidate a direct grant.

## Composition (what this schema reuses, by name)

- **Decision log** composes `phased-work-handoff-designer`'s decision-ID
  register: every binding decision gets a stable ID and is carried forward;
  each entry declares whether it **still binds**; a changed decision is a **new
  entry that flags the deviation**, never a silent overwrite.
- **Approvals** composes `scoped-approval-register`'s citation pattern: Status /
  Scope allowed / **Scope FORBIDDEN** / Evidence, append-style, supersede-never-
  rewrite, deny-by-default. Derive effective status from the complete grant and
  lifecycle history under that skill's register-format contract; historical
  ACTIVE text cannot revive a revoked, expired, consumed or superseded grant.
  Append lifecycle events as new `A-*` rows naming target, event, effective and
  recorded time, evidence and any successor; never flip an old Status field.
  An effectively ACTIVE approval's allowed scope is
  **frozen to immutable evidence** — stated inline exactly, or referenced by a
  DECISION id or an accepted-artifact path + SHA-256, never by pointer to a
  mutable projection — so a later projection refresh cannot change what was
  approved; a scope change is a NEW superseding approval entry. **Scope
  agreement, spec acceptance, and design acceptance are NOT implementation
  authority** — that is a separate,
  explicitly previewed and separately recorded grant.
- **Plain-language summaries** are the house decision-log format: a human
  reading months later understands each entry without re-deriving it.

## Non-negotiable rules

1. **Three dated immutable entry types.** A log entry is exactly one of: a
   **DECISION** (a choice made — the decision log), an **APPROVAL** (an `A-*`
   scope/authority grant or later lifecycle event — the Approvals table, carrying its recorded status, its
   allowed scope, and its **FORBIDDEN** scope, each anchored to immutable
   evidence), or a **STATE SNAPSHOT** (where the project stands: current stage +
   next recommended action — the snapshots table). All three go through the same
   propose → approve → append flow (Capability 4). **Latest snapshot wins:** the
   newest snapshot row IS the current state; there is no mutable header field,
   and no immutable row is ever changed in place.
2. **Append-only immutable evidence.** The evidence sections — State snapshots,
   Decision log, Approvals, Deviations — are append-only. Never edit, delete,
   reorder, or silently replace a past row. A correction is a NEW dated entry
   that references and supersedes the old one, which stays unedited above — the
   Zero Trust AI Engineering Discipline (AI means artificial intelligence) applied to the build journey.
   For approvals, a superseding event names the old and new grants; revoking
   the successor never restores the predecessor. Legacy ACTIVE fields record
   initial states and never replace full lifecycle checks.
3. **Mutable projection, refreshed not rewritten as evidence.** The
   current-view sections (below) are mutable projections of the current truth.
   They are **re-derived from the authoritative immutable evidence** at approved
   checkpoints; they are never treated as evidence and never contradict it.
4. **Dated.** Every entry carries an ISO date (`YYYY-MM-DD`; add time where two
   entries land the same day and order matters).
5. **Plain language.** Summaries are readable by a non-developer. Technical
   terms, when unavoidable, are explained in the same line.
6. **Rationale required.** Every DECISION entry carries its **"(chosen over …,
   because …)"** clause — the main rejected alternative and the why, in plain
   language. An entry without it is not ready to propose.
7. **Attributed.** Every decision says who decided: `user` (a business decision
   the user authorized) or `orchestrator-via-<skill>` (an engineering decision
   the orchestrator made through the owning skill and explained).
8. **No secrets, no live identifiers.** Reference environments, tenants, and
   people by role or placeholder, never by credential or real name.
9. **Empty-state rows are preserved, not overwritten.** An empty-state
   placeholder row in an immutable table (e.g. the `SS-001 | <YYYY-MM-DD> | …`
   scaffolding row, or a decision-log row that reads `(none recorded)`) is
   template scaffolding. The first REAL entry is **appended after it**; the
   placeholder row is never edited into the real entry. A defined
   mutable-template-initialization may drop the scaffolding row ONCE, before any
   real evidence exists; once real evidence exists the immutable rows are
   append-only.
10. **Conflict detection — immutable evidence wins.** If a mutable projection
    disagrees with the immutable Decision log, Approvals, or an accepted spec,
    the immutable record is authoritative and the projection is stale. A stale
    projection is refreshed (from the records) before a stage is reported
    complete; the projection never overrides the evidence.

**Run-record sync (after a confirmed append/refresh).** Once a project-state
write is confirmed, probe in order and use the first candidate that works:
(a) an executable `.aegis/bin/aegis-run` →
`.aegis/bin/aegis-run sync --dir .aegis/run --project-state docs/project-state.md`;
(b) `command -v aegis-run` (on Windows: `where.exe aegis-run` or `Test-Path`) →
`aegis-run sync --dir .aegis/run --project-state docs/project-state.md`;
(c) from the Aegis root, a succeeding `python -c "import tools.aegis_run"` (no
`-P`) → `python -m tools.aegis_run sync --dir <ABS run dir> --project-state
<ABS state path>`; from elsewhere,
`PYTHONPATH=<checkout> python -P -m tools.aegis_run sync --dir <ABS run dir>
--project-state <ABS state path>` only when `PYTHONPATH` points at that
checkout — `-P` without `PYTHONPATH` is not a valid probe, otherwise `UNRUN`.
The relative `--dir .aegis/run --project-state docs/project-state.md` in (a)/(b)
belong to the product repo (the `.aegis/bin` wrapper), not the Aegis root;
(d) else `RUN-RECORD SYNC: UNRUN (tool unavailable)`, carried into the next
snapshot's next action.
Report success as `RUN-RECORD SYNC: SYNCED (n new)` — `SYNCED (0 new)` when
nothing was new, never implying new evidence; only a candidate that exists and
exits nonzero is `RUN-RECORD SYNC: FAILED (reason)`. Sync is idempotent, never
writes this file, creates no second run record, adds no entry type, gates
nothing and grants no authority, and a failure never blocks or rolls back the
confirmed state write.

## Section mutability — immutable evidence vs mutable projection

Two kinds of section, governed differently. A future session must find **one
coherent current truth**: the projections agree with the evidence, or they are
refreshed until they do.

**A. Immutable evidence history (append-only — rules 1, 2):**

- **State snapshots** — the dated stage + next-action log (latest row wins).
- **Decision log** — every binding decision, with its chosen-over rationale.
- **Approvals** — scope grants and irreversible-step authorizations.
- **Deviations** — a decision that changed course (superseding entries).

These are never edited, deleted, reordered, or replaced. Corrections append a
new superseding entry.

**B. Mutable current projection (refresh at approved checkpoints — rule 3):**

- **Project identity** — the project's recorded product slug and prefix, today.
- **Current product summary** — what the product is, today.
- **Current approved scope** — what v1 will and will not do, today.
- **Current users/roles** — who uses it, today.
- **Current success definition** — what "done enough" means, today.
- **Local resources** — containers, labels, scratch and the cleanup ledger,
  today.
- **Open questions** — what still needs the user, today.
- **Next recommended action** — when it is not simply the latest snapshot's.

The **Local resources** section carries the cleanup ledger: it is a projection
and adds no fourth immutable entry type. The project prefix changes only by a
DECISION in the decision log. The audit is a read-only inventory by default;
cleanup is a separate, explicit action, and completion alone retains. A
destructive cleanup is a hard stop under `AEGIS-DESTRUCTIVE-CLEANUP-001`: it
needs the permit, target-filtered inventory and before/after proof recorded in
this section before the call.

Each mutable section is marked **"Current projection — refresh from
authoritative recorded decisions and accepted artifacts."** It is re-derived
from the evidence at a logical recording checkpoint (not after every answer),
and the exact proposed refresh is previewed as part of the same low-risk
recording batch that the user approves. A projection never contradicts binding
evidence; if it would, it is stale and is refreshed first (rule 10). Nothing in
a projection is itself a binding decision or an approval.

**C. Pending low-risk decision batch (conversation-only, not in the file yet).**
Low-risk, reversible product-definition decisions may accumulate in the
conversation as a visible pending batch. The batch is not binding and not
recorded; it is shown completely before approval and disappears after it is
recorded (append) or explicitly rejected. High-risk, authority-changing, or
irreversible actions are never batched — each takes its own explicit approval.

**Stage 2 owner status uses the existing DECISION entry type.** Under the
orchestrator's Stage 2 exit gate, each Stage 2 owner becomes ONE append-only
DECISION entry — product specification complete; prioritization complete or
`not applicable` (reason); roadmap complete or `not applicable` (reason);
commitment readiness complete, `not applicable` (reason), or `NOT COMMIT-ABLE`
(missing evidence + reassessment point). **A terminal analytical result does
NOT record itself.** Reaching a terminal result first puts the owner in an
`*-awaiting-record` state; the DECISION entry becomes recorded only after the
exact entry is previewed (exact path + id + date + byte-for-byte content),
explicitly approved by the user, appended, and confirmed — the Capability 4
flow. Until that append is confirmed the owner is NOT recorded and the exit gate
stays BLOCKED.

**The product-spec owner needs the user's acceptance of the specification —
not just an approval to append a row.** Approving the exact WORDING of a DECISION
entry (Capability 4) is a different act from the user accepting what the
specification actually says. So the product-spec owner records TWO append-only
decisions, in order: first the **user's acceptance of the specification**,
attributed to `user` and anchored to the accepted artifact by its path + a
SHA-256 of that artifact + the acceptance date (a status a later reader can
verify, never the bare token `spec`); then the **owner-completion** entry
(attributed to `orchestrator-via-product-spec-writer`) whose Evidence REFERENCES
that acceptance decision and the same artifact. Without a recorded,
artifact-anchored user acceptance the product-spec owner stays BLOCKED, and the
four-owner gate can never open — and Stage 3 never begins — on a specification no
human durably accepted. Pending, unclassified, and `*-awaiting-record` owner states may
appear in the orchestrator's current-turn output but are NOT persisted as
binding decisions. The Stage 3 STATE SNAPSHOT is appended only after all four
owner DECISION entries are recorded and satisfy the exit gate. This adds NO new
entry type — it uses the existing DECISION, APPROVAL, and STATE SNAPSHOT entry
types exactly as defined above.

---

## Template (copy into `docs/project-state.md`)

```markdown
# Project State — <plain project name>

<!-- IMMUTABLE EVIDENCE (append-only) — never edit, delete, reorder, or replace a row -->

## State snapshots (append-only) — the LATEST row is the current state

| ID | Date | Current stage (plain language) | Next recommended action |
|----|------|--------------------------------|-------------------------|
| SS-001 | <YYYY-MM-DD> | <e.g. "Design: how it will be built"> | <one plain-language sentence> |

## Decision log (append-only)

| ID | Date | Decision (plain language) | Who decided | Still binding? | Evidence / next gate |
|----|------|---------------------------|-------------|----------------|----------------------|
| (none yet) | — | (none recorded — no decision has been recorded yet) | — | — | — |

<!-- Real entries are APPENDED here one approved decision at a time — a fresh copy starts
     with NO recorded decisions. Never pre-populate this table: the spec-acceptance
     lifecycle (user acceptance anchored to the artifact by path + SHA-256 → owner
     completion referencing it → per-owner n/a verdicts → gate MET) must be EARNED
     entry by entry; it is demonstrated in the worked example below, not copied. -->

## Approvals (irreversible steps & scope grants)

| ID | Status | Date / who | Scope allowed | Scope FORBIDDEN | Evidence |
|----|--------|-----------|---------------|-----------------|----------|
| (none yet) | — | — | — | — | (none recorded — no approval has been granted yet) |

## Deviations (a decision changed course)

- <PS-00x superseded by PS-00y on <date>: what changed and why — the old entry
  stays above, unedited>

<!-- MUTABLE PROJECTION — refresh from the authoritative records above at approved checkpoints; never contradicts them -->

## Project identity — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- Project prefix (`project_prefix`): `<one-lower-case-slug — the app/project
  name>` (changed only by a dated DECISION in the decision log)

## Current product summary — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- What the business does: <one line>
- What goes wrong today: <the problem, in the user's words>
- Who the customers/users are: <one line>
- What "done enough to ship" means (MVP): <the agreed first-release scope>

## Current approved scope — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- In scope for v1: <bullet list — what the first release WILL do>
- Explicitly OUT of scope for v1: <bullet list — what it deliberately will NOT do>
- Basis: approved by <user> on <YYYY-MM-DD> (see Approval A-001 and Decision PS-001)

## Current users/roles — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- <role — what they do with the product>

## Current success definition — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- <the observable outcome that means v1 worked, derived from the accepted spec>

## Local resources — projection and cleanup ledger (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.
> This is the cleanup ledger. It is a projection and adds no fourth immutable
> entry type; a deletion needs its audit row here, recorded BEFORE the delete.
> The audit is a read-only inventory by default; cleanup is a separate, explicit
> action. Completion alone retains: delete only after the work is completed AND
> the change is merged to the default branch.

> **Destructive cleanup hard stop (`AEGIS-DESTRUCTIVE-CLEANUP-001`, not
> advisory).** A destructive cleanup may only target resources identified by
> an explicit immutable project ID and resource list, verified against a
> pre-cleanup inventory and approved by the coordinator. It covers `supabase
> stop`, `docker rm`, `docker volume rm`, `docker system prune`, `docker
> volume prune`, `docker compose down -v`, and any `--no-backup` /
> `--volumes` / `-v` / `--prune`. Configuration/environment-derived targets,
> `--all`, wildcards and volume deletion without separate approval are
> prohibited. A permit records the issuer's GitHub login and immutable
> comment record, a unique nonce, `one_use: true`, the absolute checkout,
> `created_at`, an expiry, the target ID, exact resource list and volume
> policy. At execution the guard fetches that comment and requires its author
> to be the issuer login and its repository to be this project's repo; an
> unavailable fetch denies. Volumes are preserved unless
> `permit.volumes=true`, and a before/after snapshot plus ledger row must
> prove only the named resources disappeared. Use
> `tools/resource_audit/cleanup_guard.py` as the only permitted path; the
> phase-2 PreToolUse hook is NOT wired yet.

**Project prefix used for resources** — the recorded product slug
`project_prefix`: `<slug>`. The three label keys are fixed as
`aegis.project`, `aegis.item` and `aegis.owner`.

**Cleanup permits — issuer approval before a destructive cleanup**

The permit is schema `aegis.cleanup-permit/2`. `Approver` is an optional
display label only; the issuer login plus the immutable comment record is the
identity, and execution fetches that record. A row without the issuer record,
nonce, `one_use: true`, checkout, `created_at` and a future expiry is not a
usable permit.

| Permit ID | Issuer login | Issuer comment record (URL / numeric ID) | Nonce | One-use | Checkout | Target project ID | Exact resource IDs | Volumes allowed | Created at | Expiry | Exact command | Approver label | Status |
|-----------|--------------|-----------------------------------------|-------|---------|----------|-------------------|--------------------|-----------------|------------|--------|---------------|----------------|--------|
| (none recorded) | — | — | — | — | — | — | — | — | — | — | — | — | — |

**Containers**

| Item | Exact container ID | Container name | Compose project / service | `aegis.project` | `aegis.item` | `aegis.owner` | Status | Cleanup |
|------|-------------------|----------------|---------------------------|-----------------|--------------|---------------|--------|---------|
| (none recorded) | — | — | — | — | — | — | — | — |

**Volumes and networks created for an item**

| Item | Type | Exact ID | Name | Compose project | Labels | Owner | Status |
|------|------|----------|------|-----------------|--------|-------|--------|
| (none recorded) | — | — | — | — | — | — | — |

**Scratch outside the repository**

| Item | Canonical path (`<prefix>-<item>-*`) | Inside repository? | Owner | Status |
|------|--------------------------------------|--------------------|-------|--------|
| (none recorded) | — | — | — | — |

**Label-only exceptions — correctly named resource that cannot carry labels (UNKNOWN, retained)**

| Item | Exact container ID | Container name | Tool | Why labels cannot be set | Owner | Review date | Status |
|------|-------------------|----------------|------|--------------------------|-------|-------------|--------|
| (none recorded) | — | — | — | — | — | — | — |

A label-only exception is always UNKNOWN and retained. A missing or unparseable
review date is an explicit retention reason and the row cannot be treated as
reviewed; a due review date schedules a review and never authorizes deletion.

**External evidence ledger pointer (source library) — one pointer, supplied by the custodian or marked unverified**

| Field | Value |
|-------|-------|
| Evidence ledger location | `<absolute path or https:// URL>` |
| Evidence ledger SHA-256 | `sha256:<64 lower-case hex>` |
| Evidence custodian | `<agent/session or person>` |
| State | `supplied` or `unverified` |
| Recorded at | `<ISO-8601>` |

The custodian supplies the location and digest, or records the state as
`unverified`. A missing, relative or malformed pointer, a missing digest or an
unnamed custodian is `unverified`, never evidence. The read-only check is
`python tools/resource_audit/closeout_review.py --state <excerpt.json>`; it
returns `0` only when every label-only exception has a usable review date and
the pointer is supplied.

**Deferred creation — prefix or name could not be set; nothing was created**

| Item | Tool | Why the prefix/name could not be set | Deferred until | Owner |
|------|------|--------------------------------------|----------------|-------|
| (none recorded) | — | — | — | — |

**Retained — known reason; not a cleanup candidate**

| Date | Item | Exact ID or path | Reason retained | Owner |
|------|------|------------------|-----------------|-------|
| (none recorded) | — | — | — | — |

**Cleanup ledger — one row per deletion; record the permit and audit before the delete**

| Date | Permit ID | Item | Exact IDs deleted | Owner | Merge evidence | Canonical containment | Dependencies | Uncommitted work | Before/after snapshot | Evidence | Identity recheck | By |
|------|-----------|------|-------------------|-------|----------------|-----------------------|--------------|------------------|-----------------------|----------|------------------|----|
| (none recorded) | — | — | — | — | — | — | — | — | — | — | — | — |

**UNKNOWN retained — never deleted while any audit field is UNKNOWN**

| Date | Item | Exact ID or path | UNKNOWN field | Retained because |
|------|------|------------------|---------------|------------------|
| (none recorded) | — | — | — | — |

## Open questions — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.
> An answered question is removed here once its DECISION is recorded above.

- <one plain-language question at a time; the decision it unblocks>
```

---

## Worked example (generic maintenance-company illustration)

```markdown
# Project State — Maintenance job-tracking app

## State snapshots (append-only) — the LATEST row is the current state

| ID | Date | Current stage (plain language) | Next recommended action |
|----|------|--------------------------------|-------------------------|
| SS-001 | 2026-02-20 | Defining the product (the need is understood) | Approve the first-release scope, then I hand it to the product-spec skill. |
| SS-002 | 2026-03-04 | Design: how it will be built | Answer one question about customer data separation, then I hand the data design to the multi-tenant data skill. |

## Decision log (append-only)

| ID | Date | Decision (plain language) | Who decided | Still binding? | Evidence / next gate |
|----|------|---------------------------|-------------|----------------|----------------------|
| PS-001 | 2026-02-20 | Ship a small first version: create/assign/complete a job + a customer status link (chosen over a bigger first release, because a small v1 ships sooner and teaches us more). Everything else waits. | user | yes | brief above; unblocks product spec |
| PS-002 | 2026-02-24 | User accepted the product specification — the actual spec content, not merely this row's wording (chosen over proceeding on an unread draft, because Stage 3 must build the spec the user endorsed). | user | yes | accepted artifact `docs/specs/maintenance-job-tracker-v1.md` @ sha256:<64-hex of that file>; accepted by user on 2026-02-24 |
| PS-003 | 2026-02-24 | Product specification owner complete — Stage 2 can classify the remaining owners (chosen over jumping straight to design, because the accepted spec is the Stage 2 foundation). | orchestrator-via-product-spec-writer | yes | references PS-002 (user acceptance) + `docs/specs/maintenance-job-tracker-v1.md`; unblocks Stage 2 owner classification |
| PS-004 | 2026-02-25 09:00 | Prioritization not applicable (chosen over ranking, because there is one bounded MVP and no competing initiative to rank). | orchestrator-via-project-orchestrator | yes | Stage 2 exit gate |
| PS-005 | 2026-02-25 09:05 | Roadmap planning not applicable (chosen over sequencing horizons, because there is one bounded release and no sequencing decision). | orchestrator-via-project-orchestrator | yes | Stage 2 exit gate |
| PS-006 | 2026-02-25 09:10 | Commitment readiness not applicable (chosen over a delivery promise, because no deadline or delivery commitment was requested). | orchestrator-via-project-orchestrator | yes | Stage 2 exit gate MET → design may begin |
| PS-007 | 2026-02-27 | Build it as one connected system for now (chosen over many separate services, because one system is cheaper and simpler for a small team and a few hundred users). | orchestrator-via-architecture-advisor | yes | advisor output; unblocks data design |
| PS-008 | 2026-03-04 | Status links stop working when the job closes (chosen over "expire in 30 days" / "last forever", because a closed job's details shouldn't stay reachable). | user | yes | unblocks share-link design |

## Approvals (irreversible steps & scope grants)

| ID | Status | Date / who | Scope allowed | Scope FORBIDDEN | Evidence |
|----|--------|-----------|---------------|-----------------|----------|
| A-001 | ACTIVE | 2026-02-20 / user | The v1 scope EXACTLY as recorded in immutable Decision PS-001: create/assign/complete a job + a customer status link — the agreed first-release scope. (Authority source: Decision PS-001, not the mutable current-scope projection.) | Scope agreement ONLY — this is NOT authority to write code, install packages, run a migration, commit, push, or deploy. Implementation authority is a separate later approval. Adding invoicing or a mobile app needs a new decision. | Decision PS-001; brief sign-off, this file |

## Deviations (a decision changed course)

- (none recorded — no prior decision has been superseded)

## Current product summary — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- What the business does: dispatches maintenance crews to customer sites.
- What goes wrong today: jobs get missed because they're tracked on paper.
- Who the customers/users are: office dispatchers (internal) and site contacts
  (external, who want a status link).
- What "done enough to ship" means (MVP): create a job, assign a crew, mark it
  done, and send the site contact a status link.

## Current approved scope — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- In scope for v1: job create/assign/complete; customer status link.
- Explicitly OUT of scope for v1: invoicing, scheduling optimization, a mobile app.
- Basis: approved by user on 2026-02-20 (see Approval A-001 and Decision PS-001).

## Current users/roles — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- Office dispatchers create, assign and complete jobs; site contacts view the
  status link for their own job.

## Current success definition — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.

- A dispatcher can create a job, assign a crew, and mark it done, and the site
  contact receives a working status link — with no job lost on paper.

## Open questions — projection (refresh from records)

> Current projection — refresh from authoritative recorded decisions and accepted artifacts.
> An answered question is removed here once its DECISION is recorded above.

- Should every customer's data sit in its own separate space, or share one space
  with strict rules keeping them apart? (Separate costs more; shared is cheaper
  and still safe when done right.) — unblocks the data design.
```

Note how the user only ever answered **business** questions (what to ship, when a
link should die, how separate customer data should feel), while the
"one connected system vs many services" call was made by the orchestrator through
`architecture-advisor` and recorded as `orchestrator-via-…` — explained in plain
language, never handed to the user as a technical choice. Every decision row
carries its "(chosen over …, because …)" clause. Where the project stands lives
in the snapshots table — the stage advance on 2026-03-04 is a NEW snapshot row
(SS-002), not an edit to a header or to SS-001. SS-002 advances to design only
after the user's own recorded spec acceptance (PS-002, attributed to `user` and
anchored to the accepted artifact by path + SHA-256 — an append approval is not a
content acceptance) and the four Stage 2 owner decisions — PS-003 (product-spec
owner complete, whose Evidence references PS-002) and PS-004 / PS-005 / PS-006
(prioritization / roadmap / commitment readiness each *not applicable*, with a
reason) — the Stage 2 exit gate, recorded as ordinary append-only DECISION
entries, each after its own previewed approval. The
current-view sections are **projections**: they render today's truth from the
records and are refreshed at checkpoints, while Approval A-001 makes explicit
that agreeing the scope is **not** authority to build — implementation is a
separate grant taken later.

### Worked lifecycle append (separate from the copyable empty template)

Suppose `A-010` is an evidenced standing grant for staging validation. Leave that
entire original row unchanged when its human grantor later revokes it. Append:

| ID | Status/event at recording | Date / Grantor or recorder | Scope allowed | Scope FORBIDDEN | Evidence |
|---|---|---|---|---|---|
| A-011 | REVOKED; target A-010; successor none | Recorded 2026-09-12T03:00:00Z / recorder | No new authority; effective 2026-09-12T02:00:00Z | Target grant A-010 is no longer usable from its evidenced effective time | Dated verbatim human withdrawal and source pointer; target grant A-010 |

The effective time differs from the recording time; the historical ACTIVE text
in A-010 remains unchanged. Evaluate the full history using
`scoped-approval-register/references/register-format.md`. This illustrative row
does not grant or revoke any real project permission.
