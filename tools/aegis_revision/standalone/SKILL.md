---
name: automatic-revision-enforcement
description: Count and stop substantive revisions for any deliverable, install or run the executable revision guard, and verify host enforcement. Covers the stable deliverable count, atomic reservation, delivery and cold-resume checks, the one-shot Codex help request at revision five, verified scoped rulings before six, seven final for work, plans capped at five, host proof and install/upgrade. Use when starting, resuming, handing off or reviewing substantive work, or when wiring or checking a host guard. Do NOT use to grant approval, to design a feature, or for ordinary single-pass edits that declare no substantive revision.
---

# Automatic Revision Enforcement

**Reading key.** A *deliverable* is one named piece of work with one stable key.
A *substantive revision* is a change to its content, scope, plan decision or
specification, including a correction without a formal review. *Activation*
reserves a count before dispatch; *delivery* is the last check before an agent
actually starts. A *host* is the runtime that executes the agent; a *guard* is
the synchronous pre-dispatch check backed by a host-owned SQLite state store.
A *ruling* is a verified, scoped authority record. Codex is the help channel
named by the owner.

## Purpose

Enforce the owner's 2026-12-15 rule that every substantive revision of one
stable deliverable is counted once across sessions, branches, worktrees and
clones; that revision five stops for a one-shot Codex help request; that a
verified scoped ruling is required before six; that seven is final; and that
plans stop at four with one counted reopening at five. The executable controls
live in `tools/aegis_revision/` in the Aegis source library and are bundled
here under `scripts/_vendor/aegis_revision/` for a standalone copy of this
skill bundle.

## Use When

- Before activating, queueing, assigning, handing off, resuming or delivering
  any substantive revision, including issue-only, nested, aliased or reassigned
  work.
- When installing or upgrading the rule in a consumer repository, the starter
  package or an existing install.
- When wiring or verifying a host adapter, registering a live proof, or
  reporting a deliverable's count, stop or ruling at handoff.
- Do not use to approve work, choose what to build, or invent a ruling. A
  count is not an approval, and this skill grants no authority.

## Inputs to Inspect

1. Workspace role and governing instructions: the marked
   `AEGIS-REVISION-RULE` block in `AGENTS.md` (or the bundled rule at
   `scripts/_vendor/aegis_revision/shared-rule.md`), the repository's
   `AGENTS.md`/`CLAUDE.md`, and any stricter project policy.
2. The host's canonical project identity, state-store path (outside every
   checkout), policy path and whether an independent live proof is registered
   for the exact host, host version, adapter digest, route and launch config.
3. The deliverable's stable key, kind, current high-water count, aliases,
   active permit and any help/ruling record.
4. `scripts/_vendor/aegis_revision/CONTRACT.md` for the event fields, decision
   codes, proof checks, limits and operator commands.

## Workflow

1. **Check the rule and limits.** Read the marked rule block. Default limits:
   work 7 max with 5 stop/help; plan 5 max with 4→5 reopen ruling only;
   strict 4 max; spec frozen. A project policy may only tighten these.
2. **Establish the guard before any revision.** The trusted host supervisor
   must own the dispatch path and a host-owned state store outside the
   checkout. Never point production enforcement at an agent-writable
   repository-local copy; the host must execute a host-owned, digest-pinned
   copy of the guard and policy and register live proof for the exact route.
   If that is absent, the host must deny new substantive revisions; never claim
   enforcement from this skill's text or a local copy alone.
3. **Install or upgrade the local rule and copy (operator side).** Run
   `python scripts/run.py install --repo <consumer>` (or `upgrade`) from this
   skill copy or the Aegis checkout. It writes the marked rule block, the guard
   copy, manifest and, when absent, a policy, only inside that repository. It
   creates no state and no host hook. It preserves counts, stricter policy,
   private data and frozen revisions on upgrade. Then initialize the
   host-owned store exactly once:
   `python scripts/run.py init-state --state <outside-checkout-path> --project-id <canonical-project>`.
   Existing work orders require `import-seed` with stable key, kind, highest
   count, evidence, prior limits, exact `call_hash`, future `expires_at`, and
   the matching `project_id`.
4. **Register proof before allowing a host route.** A route is usable only
   after an independent verifier runs live proof on the actual host and you
   register it with `register-proof` (operator only). The proof must bind host
   version, adapter version and digest, launch-config digest and concrete route
   names, and cover every required check and route phase. Never register unit
   tests, simulated service results or this skill's reference proof as live
   proof. The shipped adapter (`scripts/run.py adapter`) is a real executable
   subprocess-supervisor pattern but is **not wired into a named host** and
   is not live-proven; DSH 0.2.2-rc.5 remains UNVERIFIED.
5. **Activate then deliver.** A host sends a canonical `aegis.revision-event/1`
   (or an `aegis.host-dispatch/1` request through the adapter) with trusted
   fields: `project_id`, `dispatch_id`, deliverable key/kind/aliases,
   origin, action, agent, session, exact call, harness bindings, authority
   source and limits proof. Activation reserves one count atomically. Delivery
   is checked again with the same dispatch/call/agent/session/harness bindings
   immediately before start. A second session, a changed call, a missing
   guard/state or an unproven host/route is denied. A denied request starts
   nothing and consumes no count; an allowed reservation consumes it even if
   the later start fails.
6. **Handle special paths.**
   - **Queued work:** activation at queue time; delivery at drain. Queue
     entries made before guard installation must not drain unchecked.
   - **Cold resume:** reuse only an existing unstarted permit in the bound
     session; a new session or agent needs explicit `reassign` on the
     unstarted permit (no count change). A started permit cannot be resumed or
     reassigned; record its outcome first.
   - **Reassignment:** explicit operator/host `action=reassign` with
     `previous_dispatch_id`; count unchanged; the old binding stops working.
   - **Aliases/renames:** host-supplied aliases resolve to one canonical key;
     conflicts or two existing keys in one request are denied.
7. **Respect the stops.** At revision five the guard requires the four help
   fields (`blocker`, `cause`, `batch_correction`, `test`) and delivers one
   idempotent help request through the configured transport before committing
   the reservation; if delivery is unavailable the activation is denied. It
   does not send a second request on replay. Work revisions six and seven
   require a verified scoped ruling; eight is `FINAL`. Plan 4→5 requires a
   verified `reopen` ruling; plan six is denied. A missing, stale, out-of-scope
   or unverified ruling is denied. The hook CLI cannot verify host-mode
   rulings at 6/7; fail closed unless the host supervisor injects its
   verifier or a configured GitHub owner inbox verifies the machine-readable
   ruling block.
8. **Record outcomes.** Only the host supervisor reconciles a started permit
   with `outcome` (exact dispatch id, fingerprint, outcome and receipt).
   Counts are never rolled back; pending/expired work blocks the next revision
   until the operator revokes or reconciles it. No automatic retry clears
   pending state.
9. **Report the count.** At every handoff state the deliverable key, kind,
   current count, next action and any open stop/ruling. Keep private project
   data out of help requests and reports.

## Output Format

Report one short block per affected deliverable:

```text
Deliverable: <stable-key> (<kind>)
Count: <high-water>/<max> — next action: <activate|deliver|help|ruling|final|frozen>
Stop/help: <none | ask Codex at 5 | awaiting verified ruling | ...>
Host: <host route + proof status | unverified — no new substantive revision>
Evidence: <decision code(s), state path, test/proof references>
```

For an install or upgrade report the repository, manifest version, whether the
policy was created or preserved, that state was not created, and the host
wiring/proof status. Never report enforcement as installed when only the
repository-local copy or rule text exists.

## Validation Checklist

- [ ] The marked rule block and canonical shared rule match; stricter project
      limits are preserved.
- [ ] Project identity, store, policy and host proof are present and match the
      host's actual runtime, adapter digest, route and launch configuration.
- [ ] Activation and delivery were both checked; a deny or missing component
      started nothing.
- [ ] A fifth revision produced exactly one durable help request with all four
      fields and no private data; replay did not duplicate it.
- [ ] A ruling (if used) came from the configured verifier, names the stable
      key, action, stop revision and scope, and was current.
- [ ] Plans stopped at four unless a verified reopen ruling allowed five, and
      no plan passed five; work never passed seven.
- [ ] State was not created, reset or rolled back by an install/upgrade; the
      operator commands stayed out of agent hands.
- [ ] Reference proof results were not registered as live proof.

## Gotchas

- A rule in `AGENTS.md` is not executable enforcement. A host without a
  synchronous pre-dispatch guard must deny new substantive revisions.
- A repository-local guard copy and policy can be edited by an agent with
  workspace write access. Only a host-owned, digest-pinned copy plus proof
  counts as enforcement.
- The event's authority source pattern check is a shape check, not authority
  verification. Host-mode rulings need a host-injected verifier; the hook CLI
  denies 6/7 in that mode by design.
- The help transport send happens in preflight before the reservation commits;
  a race can leave one idempotent request with no count consumed. Retrying
  reuses the same request id and never sends a second request.
- Imported evidence expires; after expiry activation and delivery deny with
  `SEED_EXPIRED` until the operator reconciles.
- Do not count a reservation as a start or completion. Do not clear a pending
  permit because a process died; reconcile its exact outcome.
- Global host installation, protected-path edits, gates, publication and merge
  authority are outside this skill and require separate authority.

## Stop Conditions

Stop and report (do not start the revision) when: the host has no verified
guard/state for the route; the project identity, dispatch call, agent, session
or harness binding does not match; the host proof is missing, expired or
mismatched; the deliverable is frozen or final; revision five's help request
cannot be delivered; a required ruling is missing, stale, out of scope or
unverified; a plan would pass five or work would pass seven; the state store is
missing, malformed or has a pending permit needing reconciliation; or an
install/upgrade would overwrite an invalid policy, reset state or modify a
protected path. Refer the stop to the owner/host operator; do not invent a
ruling or bypass the guard.

## Supporting Files

- [Shared rule](scripts/_vendor/aegis_revision/shared-rule.md) — canonical
  text also placed in `AGENTS.md`.
- [Host-adapter contract](scripts/_vendor/aegis_revision/CONTRACT.md) — event
  schema, trust boundaries, proof checks, cold-resume/reassignment and install
  rules.
- [Package usage](scripts/_vendor/aegis_revision/README.md) — commands and
  file map.
- [Standalone launcher](scripts/run.py) — `install`, `upgrade`, `doctor`,
  `init-state`, `import-seed`, `register-proof`, `status`, `hook` and
  `adapter` entry points for a skill-only copy.
- `scripts/_vendor/aegis_revision/` — runnable standard-library Python guard,
  store, proof harness, adapter and tests-free copy of `tools/aegis_revision`.
