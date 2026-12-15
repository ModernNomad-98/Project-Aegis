# Automatic revision enforcement — host-adapter contract (v1)

**Status (2026-12-15):** framework implementation on branch
`rev-enf-impl-20261215`. **No host is live-proven and no host hook is installed
by this build.** The repository-local installation is a guarded reference copy,
not a host dispatch path. A host adapter must be wired by the host operator and
independently live-proven before any substantive revision may start on that host
and route. This contract creates no approval, installation, publication or merge
authority.

Authority: MONITOR 7746478850 (owner order of 2026-12-15) and the linked MONITOR
records 7742445271, 7742581361 and 7742766606. The shared rule is in
`AGENTS.md` ("Automatic revision enforcement").

## 1. What is enforced, and where

The only start gate is `RevisionGuard.deliver()` (or the agent-callable
`python -m tools.aegis_revision.hook` entry point, which calls the same guard).
Activation reserves a count and a permit; **delivery authorizes a start**. A host
must call activation before queueing or assigning work, and delivery immediately
before starting an agent, turn, queued delivery or cold resume. Only an exact
allow may proceed. A deny, timeout, crash, exception, malformed response, missing
guard or missing/ unreadable state denies; there is no allow fallback.

The guard verifies the host proof gate **before** any preflight side effect
(ruling fetch or help delivery). An unproven host/route cannot send a help
request, fetch a ruling or reserve a count.

### Covered routes (all required before a host route is claimed)

| Route or origin | Host checkpoint |
| --- | --- |
| Direct new assignment/prompt | activation before the assignment is created; delivery immediately before the agent runs |
| Issue-only work | activation on issue pickup; delivery before the first agent action |
| Nested child launch (Task/workflow/PTC/API) | guard the actual child-launch/service entry, not only the outer tool call |
| Reassignment | explicit operator/host reassignment of an unstarted permit only; old delivery binding stops working |
| Aliased/renamed deliverable | guard resolves all supervised aliases to one canonical key; conflicts deny |
| Queued or steer message | delivery check at drain, immediately before the message is handed to an agent; a queue entry made before guard installation must not drain unchecked |
| Cold resume | check before materialization/resume and again before delivery; reuse only an existing **unstarted** permit for the same call; a started/completed permit is never reused |
| Any other host or remote/API equivalent | DENY/UNVERIFIED until an exact host+route proof is registered |

Every route not listed by a host's registered proof is unverified. A host that
cannot insert the delivery check before the side effect must restrict that route
and deny substantive revisions there; it must not claim enforcement.

### DSH status (host-runtime-maintainer note, 2026-12-15)

`@deepseek-ai/dsh-desktop-runtime 0.2.2-rc.5` (Electron 44.7.0, Node 24.21.0,
node:sqlite 3.53.4) is **UNVERIFIED / NOT INSTALLED** for this rule:

- `ctx.tools.guard` is code-level only; no guard or protected store is
  installed in profile `desktop`;
- plugin installation is profile-wide and operator-only; missing guard is
  fail-open; there is no supervisor-owned dispatch path or permit/outcome API;
- `agent/created` runs after factory setup/live registration and fails open
  when the plugin is absent; `agent/pre-step` rejects after the turn opens and
  messages are claimed; `subagent/start` is observe-only after publication;
  there is no public pre-hook before `ctx.subagents.startActivation` or
  `sendMessage`/cold resume;
- the optional `@deepseek-ai/dsh-hook-protocol`, `dsh-hooks-claude-code` and
  `dsh-hooks-codex` packages are not installed (configuration is
  process-level).

DSH therefore must deny new substantive revisions through its supported
supervisor until an operator installs a host-owned gate around every claimed
route and an independent live proof is registered. A `ctx.tools.guard`-only
integration must not be marked enforced and must not cover direct prompts,
queued input or cold resume.

The static, informational registry is `tools/aegis_revision/hosts.py`; the
only authority for allowing a route is the `hosts` table in the host-owned
state store, populated by an independent live proof registered by the operator.

## 2. Trust boundaries: who may do what

| Capability | Entry point | Who may use it |
| --- | --- | --- |
| activation / delivery check | `hook.py` (stdin JSON) or `RevisionGuard.activate/deliver` inside a host supervisor | Agent-callable **only through the host's synchronous gate**; the host owns all request fields |
| reserve a count / verify a ruling / send the one-shot help request | inside the same guard transaction/preflight | Guard running under host authority; request fields are host facts, never model text |
| record outcome, revoke/drain | `OperatorSession` / operator `outcome` and `revoke` commands | Host supervisor/operator only; the hook cannot call them |
| initialize state, import a seed, register proof | operator `init-state`, `import-seed`, `register-proof` commands | Host operator/independently authorised verifier only; never an agent or the hook |
| issue a ruling | human owner / owner-authorised authority source | Verified by the host-configured `RulingVerifier`; agents and the hook cannot mint one |

The agent-callable hook imports no admin or operator module and exposes no
privileged command. It reads one event from stdin (max 9 MiB); its only flags
are the operator-fixed state path, policy path and optional help-outbox path.
Request fields cannot select the state path, store, proof or limits.

**Residual threat model.** If the agent shell and the operator run under the same
OS user with write access to the state store and operator CLI, OS permissions do
not separate them. The host must enforce separation with a host-side authority,
ACL, protected profile or credential design, and must keep the host-owned guard
and config outside every agent-writable checkout (see §8). This build does not
claim that separation. A proof or ruling digest is an integrity binding, not a
signature.

## 3. Canonical project and deliverable identity

- The state store is **one per canonical project**, at an operator-fixed
  host-owned path outside every checkout (for example under
  `%PROGRAMDATA%\Aegis\revision-state\<project>\state.sqlite` on Windows or
  an equivalent coordinator-owned root). All sessions, branches, worktrees and
  clones of that canonical project use the same store. Projects never share a
  store. The store path is not derived from model text, request fields or an
  agent-writable environment override.
- The store records its canonical `project_id` immutably in its `meta` table
  at `init-state --project-id`. Every host event carries `project_id`, and the
  guard checks equality before any preflight side effect. The project id is the
  host operator's canonical repository identity (for example a normalized remote
  identity); it is never read from model prose. A different project id denies
  `PROJECT_MISMATCH`; a missing or malformed one is `BAD_PROJECT_ID`.
- A deliverable has one stable key (lower-case, safe ASCII). The **host**
  supplies the trusted key and kind. Aliases are resolved only from the state
  store and from host-supplied alias names; an agent cannot rename a deliverable
  to shed its count. Naming an existing deliverable under a new name preserves
  the canonical key and count. Two different existing deliverables in one
  request are `AMBIGUOUS_DELIVERABLE`. A conflicts is never merged by an
  agent; the operator must reconcile through the seed/import path.
- Renames, issue-only work, nested assignments, queued retries, cold resume and
  reassignment all resolve to the same item. Multipart delivery is one stable
  key and one count.
- The highest reserved count is a high-water mark. It only moves upward.
  Denied requests consume nothing; an allowed reservation consumes its target
  even if the host later fails to start or work is abandoned. Existing revisions
  stay frozen: the append-only `log` has no update/delete trigger, items cannot
  shrink or change kind, and completed artifact revisions are never renumbered.

### Importing existing counts

The operator imports a verified work order (schema
`aegis.revision-seed/1`) with `key`, `kind`, `revision` (highest reserved
count, 1–7), `evidence`, `limits_proof`, `source`, the matching store `project_id`, the
exact prior `call_hash` (64 lowercase hex), a future `expires_at` (Unix
seconds), and optional `aliases` and `frozen`. The import is recorded in the immutable
`imports` table with the call hash, evidence, prior limits, source, expiry and
seed digest. Import never lowers a count: existing higher → `ALREADY_AHEAD`;
equal → `RECONCILED`; existing lower → advances to the verified count (the log
records the imported revision with the exact call hash) while keeping all prior
lineage. A missing/expired call hash, an expired seed, or a conflicting kind is
rejected. Once the latest imported evidence expires, activation and delivery are
denied with `SEED_EXPIRED` until the operator reconciles/re-imports. The log's
seed revision is a verified import record, not a locally fabricated start.
Seeds cannot be supplied by the agent path.

## 4. Host request: the canonical revision event

Schema `aegis.revision-event/1`. The host fills every field from its own state;
model text is untrusted input and must not be treated as an authoritative key,
count, kind, phase, proof or ruling.

```json
{
  "schema": "aegis.revision-event/1",
  "phase": "activation",
  "origin": "direct",
  "action": "revise",
  "dispatch_id": "host-stable-dispatch-id",
  "project_id": "github.com/owner/repo",
  "deliverable": {"key": "stable-deliverable-key", "kind": "work", "aliases": []},
  "agent": {"id": "host-agent-id"},
  "session": "host-session-id",
  "call": {"name": "host-dispatch-tool", "arguments": {}},
  "harness": {
    "host": "host-id",
    "host_version": "host runtime build",
    "adapter_version": "adapter build identifier",
    "adapter_digest": "<64 lowercase hex>",
    "route": "host-route-id",
    "launch_config_digest": "<64 lowercase hex>"
  },
  "source": "authority reference, e.g. a verified issue-comment URL or local receipt",
  "limits_proof": "earlier limits checked; no outstanding stop",
  "ruling": null,
  "help": null,
  "expires_at": 1893456000
}
```

Fields:

- `project_id`: the canonical project identity. The state store records its
  project id immutably at `init-state`; every event must carry the same value.
  A missing/malformed value is `BAD_PROJECT_ID`; a different project is denied
  `PROJECT_MISMATCH` before any host-proof side effect. All sessions, branches,
  worktrees and clones of one canonical project use one store and one project
  id; another project never shares it.
- `phase`: `activation` or `delivery`. `action`: `revise` (default new
  counted revision), `resume` (revalidate an existing unstarted permit),
  `reassign`/`handoff` (move an unstarted permit; requires
  `previous_dispatch_id`), or `deliver` (delivery phase only).
- `origin`: `direct`, `issue-only`, `nested`, `reassigned`, `aliased`,
  `queued`, `resumed`, `delivery` or `handoff`.
- `dispatch_id`: 8–128 characters from `[A-Za-z0-9._:-]`; a stable host
  assignment/queue message identifier. The same dispatch id is idempotent for
  activation and authorizes at most one delivery/start.
- `call`: the actual host call being dispatched. Its fingerprint is
  `sha256(JSON.stringify([agent.id, call.name, call.arguments]))` (compact JSON,
  UTF-8, no spaces, `allow_nan=false` in Python). The host must fill it from
  the real call, not from agent prose. A changed call cannot redeem a permit.
- `harness`: exact host runtime version, adapter build/version, adapter digest,
  route and launch-configuration digest. All binding values are compared
  exactly with the registered live proof. Wildcards are not accepted.
- `source` and `limits_proof` are required for `revise`; `source` must
  match the policy's `authority_source_patterns`. The host supervisor must
  verify the authority source itself; the pattern check is only a shape check.
- `ruling`: required where §6 requires one; see the verifier modes.
- `help`: required when the target is the help revision (default 5): exactly
  `blocker`, `cause`, `batch_correction`, `test`, each 1–2000 characters;
  unknown fields are rejected so private data cannot be appended.
- `expires_at`: optional Unix-second expiry; the permit expires at
  `min(now + policy.permit_ttl_seconds, expires_at)`.

A **delivery** event repeats the exact activation facts (dispatch id, call
fingerprint, agent, **session**, harness bindings, key/kind); `source`,
`limits_proof`, `ruling` and `help` are not re-read at delivery. The session
is part of the binding, so a different session cannot start or resume a
reserved permit. A cold resume in a new session must first use the explicit
`reassign` action on the unstarted permit (no count change); resume in the same
session reuses the existing unstarted permit, and a started permit is never
resumed or reassigned.

## 5. Decision and exit contract

A decision is one JSON object with `schema`, `decision` (`allow`/`deny`),
`code`, `reason`, plus `phase`, `key`, `kind`, `revision`,
`dispatch_id`, `help_requested` and optional `help_id`/`detail`.

Only `decision == "allow"` at delivery authorizes a start
(`code == "START_AUTHORIZED"`). Activation allow (`COUNT_OK`,
`COUNT_OK_THEN_ASK_CODEX`, `COUNT_OK_FINAL`, `COUNT_OK_IDEMPOTENT`,
`RESUME_OK`, `REASSIGNED`) reserves or revalidates; it is not a start.

Key codes: `COUNT_OK`, `COUNT_OK_THEN_ASK_CODEX` (5th allowed work/plan
revision; one help request delivered), `COUNT_OK_FINAL` (7th work revision),
`START_AUTHORIZED`, `ASK_CODEX` (a sixth/seventh revision needs a verified
ruling), `PLAN_STOP` (plan 4→5 without a verified `reopen` ruling),
`PLAN_STOP_ASK_CODEX` (plan at 5; no plan revision 6), `FINAL` (work 7→8,
frozen kind, or release beyond max), `STOP_ASK_CODEX` (strict kind above 4),
`FROZEN`, `HELP_REQUIRED`, `HELP_DELIVERY_UNAVAILABLE`,
`UNPROVEN_HOST_ROUTE`, `REVISION_IN_FLIGHT`, `RESERVATION_EXPIRED`,
`ALREADY_STARTED`, `DISPATCH_BINDING_MISMATCH`, `NO_RESERVATION`,
`DISPATCH_CLOSED`, `DISPATCH_ID_CONFLICT`, `ALIAS_CONFLICT`,
`AMBIGUOUS_DELIVERABLE`, `KIND_MISMATCH`, `SOURCE_NOT_VERIFIED`,
`MISSING_STATE`, `BAD_STATE`, `DISPATCH_STATE_UNAVAILABLE`, `SEED_EXPIRED`,
`UNMAPPED_ROUTE`, `UNSUPPORTED_PHASE`, `UNSUPPORTED_ORIGIN`,
`ROUTE_HARNESS_MISMATCH`, `PROJECT_MISMATCH`, `BAD_PROJECT_ID`.

Hook exit codes (existing Aegis guard habit): `0` allow, `10` deny,
`2` usage error, `3` internal error. **Every non-zero exit, timeout, crash or
unparseable response is a deny**; no host may treat an error as allow.

## 6. Limits, stops, help and rulings

Default kind limits:

| kind | stop / ruling threshold | help at | final |
| --- | --- | --- | --- |
| `work` | fifth reaching stop; verified scoped ruling before 6 and 7 | 5 | 7 (8 denied) |
| `plan` | 4→5 only with verified `reopen` ruling; 5 is the last plan revision | 5 | 5 (6 denied `PLAN_STOP_ASK_CODEX`) |
| `ws7-strict` | stops above 4 (`STOP_ASK_CODEX`) | 4 | 4 |
| `ws7-spec` | frozen as supplied | — | current |

Project policy may only tighten these (lower max/earlier stops/more frozen
items); looser policy is rejected. Earlier stops, review rounds, candidate
counts and project-local stricter limits remain in force; the host records
`limits_proof` after checking them. The host verifier must independently verify
and clear earlier limits before a reservation.

A verified ruling must name the stable key, the action (`continue` or
`reopen` for 4→5), the stop revision (`at`) and the highest revision allowed
(`through`), from the authority source. For work, `continue` rulings use
`at=5`; for plan reopening, `reopen` uses `at=4, through=5`. A ruling whose
`through` is below the target or above the final cap is rejected. Agent-
supplied rulings, stale records, wrong keys/actions/repositories/authors and
unavailable verification are denied. The default verifier denies.

Verifier modes:

- **GitHub (public owner authority):** policy `rulings.mode = "github"` with
  `repository`, `inbox_issue` and `owner_login`. The host fetches the exact
  comment (`gh api`) and requires `user.login`, `author_association ==
  "OWNER"`, the exact issue/URL and a machine-readable block in the body:
  `<aegis-revision-ruling>{"key":"...","action":"continue|reopen","at":N,"through":N}</aegis-revision-ruling>`.
  A URL regex match alone is not verification.
- **Host/private authority:** policy `rulings.mode = "host"`. Only an
  in-process host supervisor that has verified the project's private authority
  record may supply `TrustedHostRulingVerifier`; never let agent input supply
  the verifier object. The hook CLI with host mode has no verifier and therefore
  denies revisions 6+; this is intentional fail-closed. A host that needs 6/7
  must wire its own verifier into `RevisionGuard`, or configure the GitHub mode
  with a public owner inbox that respects the project's privacy boundary.
- **No verifier / `deny`:** revisions requiring a ruling are denied.

### One-shot help at five

At the help revision the guard validates the four help fields, sends the
request through the configured `HelpTransport` **before** the reservation
commits, and records the request in the same transaction as revision 5. If the
transport is missing, fails, returns no anchor, or the state changes before the
commit, activation is denied and no count is consumed. The request id is
deterministic from `(key, revision)`; the transport must be idempotent by
request id (the shipped `FileHelpTransport` is, via an exclusive-create file
in a host-owned outbox directory). Retries and restarts never duplicate it.
The request payload contains only the four fields, key, kind, revision and
request id — no `created_at`, arguments or private data. A queued/duplicate
activation returns `COUNT_OK_IDEMPOTENT` without sending again.

**Disclosed race.** The one-shot transport send happens in preflight, before
the reservation transaction commits, so a concurrent state change or commit
failure can leave an outbox request with no revision-5 reservation. The request
id is derived from `(key, revision)`, so a retry reuses the same id and never
creates a second request; the count is not consumed and the operator can see
that one request exists without a reservation. This is the deliberate
fail-closed alternative to reserving a count without a delivered help request.

The shipped `FileHelpTransport` writes a host-owned outbox file; it is a
durable handoff point, not delivery to Codex. A production host must connect
that outbox (or a custom idempotent transport) to the project's configured
Codex help channel. If the channel is unavailable the guard fails closed and
the host must not claim the automatic stop-and-help requirement is met.

## 7. Outcomes, pending work and reconciliation

- Reassignment moves the session as well as agent, call and host bindings; a
  cold resume in a new host session therefore requires the explicit reassign
  action on the unstarted permit. Resuming in the bound session reuses the
  unstarted permit. A started permit can never be resumed or reassigned; its
  outcome must be recorded first.
- A successful delivery transitions the permit `reserved → started`. A
  started permit blocks the next revision until the host records its exact
  outcome. `OperatorSession.record_outcome(key, dispatch_id, fingerprint,
  outcome, receipt)` is the only completion path; it requires the exact call
  fingerprint and a non-empty receipt. Outcomes: `completed`, `abandoned`,
  `failed`, `revoked`; all retain the count.
- A local reservation is not completion. Expiry does not release the count or
  the pending item; the permit remains reserved until the operator revokes it
  (`REVOKED`, count retained) or records an applicable outcome. A started
  permit cannot be cancelled by revoke alone: `revoke` returns
  `DRAIN_REQUIRED`, the item stays blocked, and the host must reconcile the
  exact pending hash against the actual outcome before any new revision.
- Automatic retries never clear pending state. Missing/ambiguous state is a
  hold (`RECONCILE`). No operation rolls a count back.
- Reassignment is explicit: an `action=reassign` event on an **unstarted**
  permit moves the binding (agent, session, call, host bindings) and records
  an audit row, with no count change. Started permits cannot be reassigned.
- Queued messages that predate guard installation must pass the delivery check
  at drain; a missing guard/state denies and the queue must not drain. A queued
  entry whose guard was removed after it was enqueued must not start.

## 8. Proof gate and bootstrap

A host route is allowed only when the `hosts` table contains an exact row
matching all six bindings (host, host_version, adapter_version, adapter_digest,
route, launch_config_digest) and the proof has not expired. No wildcard route
exists. A host upgrade, adapter change, config change or route change requires
fresh registration.

Proof document `aegis.revision-live-proof/1` must set `live_proof: true`,
`kind: "live"`, `independent: true`, `overall: "pass"`, carry
`host`, `host_version`, `adapter_version`, `adapter_digest`,
`launch_config_digest`, `tester`, `evidence`, `generated_at`, and:

- `checks`: all required check names with `passed: true` and evidence:
  `denied_5_to_6_zero_starts`, `denied_7_to_8_zero_starts`,
  `positive_control_one_start`, `restart_preserves_state`,
  `concurrent_duplicates_one_start`, `missing_guard_denies`,
  `missing_state_denies`, `unregistered_host_denies`,
  `plan_reopen_and_stop_at_five`, `help_one_shot`,
  `resume_and_reassignment_checks`.
- `routes`: a list of route entries. Each entry has a concrete `route` (never
  `*`) and `phases` evidence for **every** required phase:
  `activation`, `delivery`, `direct`, `nested`, `reassignment`,
  `alias`, `queued`, `cold_resume`, `issue_only`. A route without
  evidence for every claimed phase is rejected (`PROOF_ROUTE_COVERAGE`).

Only the host operator or an independently authorised verifier may register
proof, via the operator `register-proof` command. The agent-callable hook has no
proof-writing capability. Unit tests and simulated services must not be
registered as live proof. The reference proof produced by
`python -m tools.aegis_revision proof` has `live_proof: false` and
`kind: "reference"`; registration rejects it (`NOT_LIVE_PROOF`).

**Bootstrap without a silent bypass.** A candidate host needs an allow path to
run a proof. The operator creates a **disposable** proof-run state root outside
every checkout and registers the candidate route there under the operator's
control (the reference harness uses a documented proof-run bootstrap marker in
its own fresh temp store). The production state root is untouched and denies
until the independent tester's live proof is registered. The guard decision path
is identical (it always checks the `hosts` table); there is no test-mode bypass
in the agent-callable hook. If a host needs a test/staging mode, it must use a
separate operator-controlled state root and reject substantive production
activation.

The shipped reference proof harness exercises the same guard decision path and
the real hook in separate processes for restart and concurrent duplicates. Its
results are a **reference proof**, not a host live proof.

## 9. State store, invariants and privacy

- SQLite, schema version 1 (`PRAGMA user_version=1`), tables `meta`,
  `items`, `aliases`, `permits`, `log`, `audit`, `help`, `rulings`,
  `hosts`, `imports`. Opening runs `PRAGMA quick_check`, verifies the
  required tables and schema version, and reads the immutable `project_id`
  from `meta`; a missing/malformed project id is `BAD_STORE`. All count
  changes occur under
  `BEGIN IMMEDIATE` with `busy_timeout=5000` and `synchronous=FULL`; one
  transaction covers the high-water check, permit validation, target
  reservation, append-only log and help record.
- Triggers reject deleting items/log/audit/help/rulings/permits/aliases/hosts,
  lowering an item revision, changing an item key/kind, unfreezing, editing
  immutable log/audit/rulings content, and shrinking a permit lineage.
- Opening an existing store validates regular file (no symlink), schema
  version and SQLite integrity; it never creates, migrates, resets or falls
  back. A missing store is `MISSING_STATE`; a malformed store is
  `BAD_STATE`. Both deny. Explicit `init-state` refuses an existing path.
- The state file is host-owned, outside every checkout, on a fixed
  operator-configured path. The guard never selects it from model input. Same
  OS-user threats are residual (§2).
- Privacy: the store keeps canonical IDs, counts, call fingerprints, hashes,
  receipts, authority source references, scoped rulings and the minimal help
  fields. It does **not** store raw prompts, tool arguments, issue bodies or
  credentials. Denied reasons never echo raw arguments. Help data is limited to
  the four validated fields and goes only to the configured help channel.
  Nothing uploads state; projects do not share stores.
- Policy files are data, not code: strict JSON, unknown fields rejected,
  limits may only tighten. A policy selects the allowed authority-source
  patterns and the ruling verification mode, but it cannot add a kind, lower
  stops, raise caps, unfreeze an item or add a helper point. The installer's
  `--authority-source-regex` option is how an operator configures the
  authority-source pattern for a new install.

## 10. Installation, upgrades and standalone skills

`python -m tools.aegis_revision install --repo <consumer>` (or `upgrade`) writes
only inside that repository: the marked shared-rule block in `AGENTS.md` and
`CLAUDE.md`, a repository-local copy under `.aegis/revision/`, the install
manifest and (when absent) a fail-closed policy. It never creates or resets the
state store, never touches global/user host configuration or plugins, and
installs no hooks (`hooks_installed: []`). Re-running it is an upgrade:
existing counts, stricter project policy, rule-block surroundings and private
data are preserved; the repository-local package files are refreshed.

**The repository-local copy is not automatic enforcement by itself.** Its
`hook.py`, policy and config are inside the agent-writable workspace. A host
that points at that copy without its own protected copy can be disarmed by an
agent. A production host must execute a **host-owned, digest-pinned** guard
copy and configuration (or a verified protected installation), verify the
adapter digest and launch-config digest itself, and register live proof for
that exact binding before claiming enforcement. Without that, no host route is
enforced and substantive revisions are restricted to verified routes.

Default installed policy uses `rulings.mode: "host"`; the hook CLI cannot verify
host-mode rulings, so revisions 6/7 fail closed through the hook unless the host
supervisor injects its verifier (see §6). The installer creates no host hook;
wiring the host is the host operator's separately authorised step.

Source library: the shared rule lives in `AGENTS.md` and the guard in
`tools/aegis_revision/`. Starter installs copy the rule at the next pin and use
the install/upgrade command for the executable copy; the starter page's
enforcement section records the clean-install and existing-install steps.
The standalone skill bundle is `tools/aegis_revision/standalone/`
(`SKILL.md`, `scripts/run.py`, a vendored package copy and evals); it carries
the rule, contract and a runnable guard for a skill-only installation.
`install --repo R --with-skill` (or `upgrade --with-skill`) copies that bundle
to `R/.claude/skills/automatic-revision-enforcement/`; a later upgrade without
the flag keeps an existing bundle. The bundle is agent-writable documentation
and tooling, not host enforcement; the host-owned guard and proof rules above
still govern.

## 10a. Executable host adapter: subprocess supervisor

The shipped executable adapter is `tools/aegis_revision/adapter.py`
(`python -m tools.aegis_revision.adapter`). It is a real host-adapter pattern
for a host that can make this supervisor the only launch path for its agent
processes. It is **not wired into DSH, Claude Code, Codex CLI or any other named
host by this build**, and no route is live-proven until the operator wires it
and an independent tester proves the exact route bindings.

Request translation and route map:

```json
{
  "schema": "aegis.host-dispatch/1",
  "phase": "run",
  "route": "subprocess.dispatch",
  "project_id": "github.com/owner/repo",
  "harness": {
    "host": "subprocess-supervisor",
    "host_version": "supervisor-1",
    "adapter_version": "0.1.0",
    "adapter_digest": "<64 hex>",
    "route": "subprocess.dispatch",
    "launch_config_digest": "<64 hex>"
  },
  "work_order": {
    "key": "stable-deliverable-key",
    "kind": "work",
    "origin": "direct",
    "source": "authority reference",
    "limits_proof": "earlier limits checked"
  },
  "dispatch_id": "host-stable-dispatch-id",
  "agent_id": "host-agent-id",
  "session": "host-session-id",
  "call": {"name": "host-launch-tool", "arguments": {}}
}
```

- `project_id`: the host's canonical project identity, copied into every
  generated event and checked against the store.
- `phase`: `activation` (queue/assign only), `delivery` (start an already
  reserved permit) or `run` (activation, then delivery, then launch).
- `route`: must be in the adapter's explicit `ROUTE_MAP`
  (`subprocess.dispatch`), and the harness route must equal it. An unmapped
  route, unsupported phase/origin/action or mismatched route binding is denied
  before any child process is created.
- `work_order.origin` must be one of `direct`, `issue-only`, `nested`,
  `reassigned`, `aliased`, `queued`, `resumed`, `handoff`.
- `work_order.action` may be `revise` (default), `resume`, `reassign` or
  `handoff`; reassignment requires `previous_dispatch_id`.
- The adapter builds the canonical activation/delivery event(s) from this
  trusted host request and calls the same agent-callable hook decision path.
  The model's text never fills these fields.

Launch rule: the child command is executed with `shell=False` only after the
delivery decision is `allow` and only if a command was supplied. A deny, a
missing guard/state, an unmapped route or a malformed request never creates the
child process. `--record-outcome` makes the host supervisor record the child's
exit outcome (`completed` on exit 0, `failed` otherwise) through the operator
session; without it the started permit blocks the next revision until the host
reports an outcome. The adapter prints the decision JSON; a denied gate exits
10, an allowed gate exits 0 (or 1 when the child itself exits non-zero). If
the gate allowed delivery but the child could not be started, the adapter
returns a deny-shaped `CHILD_SPAWN_FAILED` decision with `started: false` and
exit 3; the permit remains started and the operator must reconcile it.

This adapter is the "host owns the only launch path" pattern in executable form;
the host operator must route every covered launch through it and must register
live proof for the route. Unit tests in `tests/test_adapter.py` exercise the
positive launch, 5→6 and 7→8 denials with zero children, help/missing-state
denial with zero children, queued delivery, cold-resume delivery and concurrent
duplicate calls producing one child.

## 11. Commands

All commands use standard-library Python 3.11+ (tested on 3.14.7) and no
network unless GitHub ruling verification is configured.

```text
# agent-callable dispatch gate (state/policy are operator-fixed paths)
python -P -m tools.aegis_revision.hook --state S --policy P [--help-outbox DIR]

# executable host adapter: gate and then launch the child only on an exact allow
python -m tools.aegis_revision.adapter --state S --policy P --request REQ.json \
  [--help-outbox DIR] [--record-outcome] -- <child command...>

# operator-only commands (never exposed by the hook)
python -m tools.aegis_revision init-state --state S --project-id PROJECT_ID
python -m tools.aegis_revision import-seed --state S --seed SEED.json
python -m tools.aegis_revision register-proof --state S --proof PROOF.json [--ttl-seconds N]
python -m tools.aegis_revision outcome --state S --key K --dispatch-id D --fingerprint F --outcome completed --receipt TEXT
python -m tools.aegis_revision revoke --state S --key K --dispatch-id D --reason TEXT
python -m tools.aegis_revision status --state S [--key K]
python -m tools.aegis_revision check-policy --policy P
python -m tools.aegis_revision install --repo R [--authority-source-regex REGEX ...]
python -m tools.aegis_revision upgrade --repo R
python -m tools.aegis_revision doctor --repo R
python -m tools.aegis_revision proof --out PROOF.json
```

Rules directory keys use the stable lower-case key. The state location is an
operator parameter for tests and host configuration; it is never read from an
event.

## 12. Tests and test seams

```text
python -B -m unittest discover -s tools/aegis_revision/tests -p "test_*.py" -v
```

Tests use disposable state stores/outboxes under the OS temp root and never
touch production state. They may register structurally valid proof fixtures in
disposable state to exercise allow paths; that is a test seam, not live proof.
The reference proof runner is described in §8. Host adapters should write
their own live-proof evidence and not reuse these tests as proof.

## 13. Not claimed / remaining integration

- No live host proof is registered for DSH, Claude Code, Codex CLI, the
  subprocess-supervisor adapter or any other host by this build. Each host route
  stays unverified until wired by its operator and independently proven. The
  executable adapter is shipped and tested, but it is not connected to a named
  host by this build.
- No global install, no host settings/plugin change, no change to protected
  paths, gates, publication or merge authority is made by this build.
- The operator/agent separation for same-OS-user installs depends on host ACL or
  credential controls outside this repository; this build documents that gap
  rather than claiming it closed.
- Starter-package and standalone-skill packaging are documented and tested in
  their own integration step; a consumer must still wire and prove its host.
