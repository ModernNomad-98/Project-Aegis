# tools/aegis_revision — automatic revision enforcement

Executable implementation of the shared rule in `AGENTS.md` ("Automatic
revision enforcement"): one stable deliverable, one atomic count, counted
stops, a one-shot Codex help request at revision five, verified scoped rulings
before six, seven final for work, plans capped at five, and a proof-gated host
adapter contract.

The **authoritative host-adapter contract is
[CONTRACT.md](CONTRACT.md)**. This README is the package-usage summary.

## Status

- No host route is live-proven and no host hook is installed by this build.
- DSH desktop 0.2.2-rc.5 is **UNVERIFIED / NOT INSTALLED** (see
  [hosts.py](hosts.py) and CONTRACT §1). A `ctx.tools.guard`-only integration
  is not enforcement for direct prompts, queued input or cold resume.
- The repository-local copy installed by `install` is a guarded reference copy,
  not automatic enforcement: a host must execute a host-owned, digest-pinned
  guard and configuration and register independent live proof for the exact
  host/route bindings.
- An unverified host or route denies substantive activation and delivery.
  Missing guard, missing state, malformed state or any hook error denies.

## Commands

```text
# Agent-callable dispatch gate. One canonical event JSON on stdin.
# Exit: 0 allow, 10 deny, 2 usage, 3 internal. Every non-zero exit is a deny.
python -P -m tools.aegis_revision.hook --state S --policy P [--help-outbox DIR]

# Executable host adapter (subprocess-supervisor pattern): gate, then launch.
python -m tools.aegis_revision.adapter --state S --policy P --request REQ.json \
  [--help-outbox DIR] [--record-outcome] -- <child command...>

# Operator-only commands (never reachable through the hook).
python -m tools.aegis_revision init-state --state S --project-id PROJECT_ID
python -m tools.aegis_revision import-seed --state S --seed SEED.json
python -m tools.aegis_revision register-proof --state S --proof PROOF.json [--ttl-seconds N]
python -m tools.aegis_revision outcome --state S --key K --dispatch-id D --fingerprint F --outcome completed --receipt TEXT
python -m tools.aegis_revision revoke --state S --key K --dispatch-id D --reason TEXT
python -m tools.aegis_revision status --state S [--key K]
python -m tools.aegis_revision check-policy --policy P
python -m tools.aegis_revision install --repo R [--authority-source-regex REGEX ...] [--with-skill]
python -m tools.aegis_revision upgrade --repo R [--with-skill]
python -m tools.aegis_revision doctor --repo R
python -m tools.aegis_revision proof --out PROOF.json
```

`init-state`, `import-seed`, `register-proof`, `outcome` and `revoke` are
privileged. The host operator must keep them away from agents. The hook imports
no admin or operator module.

The state store is one SQLite database per canonical project, at an
operator-fixed path outside every checkout, and records its canonical
`project_id` immutably at `init-state`. Every event must carry that same
project id. The guard never creates, resets, migrates or falls back to another
store. A missing store is `MISSING_STATE`; a
malformed store or schema mismatch is `BAD_STATE`.

## Default limits

| kind | behaviour |
| --- | --- |
| `work` | revision 5 needs a delivered one-shot help request (`COUNT_OK_THEN_ASK_CODEX`); 6 and 7 need a verified scoped ruling; 8 is `FINAL` |
| `plan` | 4→5 only with a verified `reopen` ruling plus the help request; plan 6 is `PLAN_STOP_ASK_CODEX` |
| `ws7-strict` | 4 is the last; above it is `STOP_ASK_CODEX` |
| `ws7-spec` | frozen as supplied; no new revision |

Project policy may only tighten limits, add frozen keys, and choose authority
patterns/ruling verification mode. Looser policy is rejected.

## Files

- `core.py` — `RevisionGuard`: activation reservation, delivery start gate,
  resume, reassignment, ruling scope and help preflight.
- `store.py` — SQLite schema, `BEGIN IMMEDIATE` transactions, immutable log
  and lineage triggers.
- `policy.py` — strict policy loader; tightening only.
- `ruling.py` — GitHub owner-comment verifier and trusted-host verifier; the
  default verifier denies.
- `help.py` — four-field help validation, deterministic request id,
  idempotent `FileHelpTransport`.
- `admin.py` — seeded high-water import and live-proof registration.
- `operator.py` — outcome reconciliation and revoke/drain.
- `proof.py` — reference proof harness (not a host live proof) and test
  fixtures.
- `install.py` — repository-local rule/guard install, upgrade and doctor.
- `hosts.py` — informational host status (DSH unverified).
- `hook.py` / `cli.py` — agent-callable hook and operator CLI.
- `standalone/` — standalone skill bundle (`SKILL.md`, launcher, vendored
  package copy, evals) for a skill-only installation; `install --with-skill`
  copies it under `.claude/skills/automatic-revision-enforcement/`.
- `adapter.py` — executable subprocess-supervisor host adapter: translates
  `aegis.host-dispatch/1` requests, applies an explicit route map, calls the
  hook and launches the child agent process only after a delivery allow. It is
  not wired into a named host and is not live-proven.
- `CONTRACT.md`, `shared-rule.md` — host contract and canonical shared rule.

## Install and upgrade

`install --repo R` writes the marked rule block into `R/AGENTS.md` and
`R/CLAUDE.md`, copies the package under `R/.aegis/revision/`, writes
`policy.json` when absent and a manifest. With `--with-skill` it also copies
the standalone skill bundle to `.claude/skills/automatic-revision-enforcement/`. It writes nothing outside `R`, sets
up no host hook and creates no state store. `upgrade` is the same command:
counts, external state, stricter policy, private data and rule-block
surroundings are preserved. `doctor` is read-only and reports tampering.
Default installed policy uses `rulings.mode: "host"`; the hook CLI cannot
verify host-mode rulings and fails closed at 6/7 until the host supervisor
injects its verified authority record. See CONTRACT §6 and §10.

## Tests

```text
python -B -m unittest discover -s tools/aegis_revision/tests -p "test_*.py" -v
```

The reference proof runner (`proof --out FILE`) exercises the guard and the
real hook in separate processes, including restart and concurrent duplicates.
Its output has `live_proof: false`; registration rejects it. Real hosts need
independent live proof on the actual host runtime.
