# Cleanup guard — AEGIS-DESTRUCTIVE-CLEANUP-001

`tools/resource_audit/cleanup_guard.py` is the only permitted path for a
destructive cleanup under the local-resources rule in `AGENTS.md`. It is
dependency-free Python (standard library only), and Docker/Supabase are reached
only through injected callables, so the tests use fake engines and never touch a
real Docker daemon or the Supabase CLI.

**Phase 2 is not wired yet.** The PreToolUse hook that will deny a raw
destructive command does not exist in this change. Until it is wired, the
closeout gate is the enforcement point: a raw `supabase stop`, `docker rm`,
`docker volume rm`, prune or `docker compose down -v` command with no permit is
a hard-stop rule breach and the closeout cannot pass while it stands.

## Why the hard stop exists

On 2026-12-09 a lane ran `supabase stop --workdir . --no-backup` after
restoring `supabase/config.toml` to the repository default. The CLI resolved the
repo-default project instead of the lane project, and `--no-backup` deleted the
wrong stack's data volumes. The incident is reported by the owner and is not
independently verified here; the evidence path is
`C:/agents/reports/chronos/CLEANUP-INCIDENT-20261209T1735Z.md`.

## Commands

`inventory` and `audit` are read-only. `permit` writes a permit file. `run`
executes only with a valid permit, and re-reads the inventory and re-checks the
exact command immediately before execution.

```text
python tools/resource_audit/cleanup_guard.py inventory --target <target> --prefix <prefix> --lane <lane>

python tools/resource_audit/cleanup_guard.py permit --target <target> \
  --resources <id1,id2> --volumes|--no-volumes --approver <coordinator> \
  --expiry <ISO-8601> [--prefix <prefix>] [--lane <lane>] [--out permit.json]

python tools/resource_audit/cleanup_guard.py run --permit permit.json \
  --command "<exact command>" [--prefix <prefix>] [--lane <lane>] \
  [--config <config.toml>] [--snapshot-dir <dir>] [--ledger <ledger.jsonl>] [--dry-run]

python tools/resource_audit/cleanup_guard.py audit --permit permit.json \
  --before <before.json> --after <after.json> [--ledger <ledger.jsonl>]
```

If a permit omits `project_prefix`/`lane`, `permit` writes it with a warning and
`run` refuses until both are supplied; the permit alone is never enough.

## What `run` checks

1. **Explicit target.** `supabase stop` must name `--project-id`; `docker rm`
   and `docker volume rm` must name exact IDs; `docker compose down` must name
   `--project-name`/`-p`. A target that would come from `config.toml`, an
   environment variable or a default is denied.
2. **Target-filtered pre-cleanup inventory.** Every row must match the approved
   app prefix and lane. `foreign`, `shared` and `UNKNOWN` rows deny the call.
   The permit's exact resource list must exist in that inventory.
3. **Cleanup permit.** The coordinator, target ID, exact resource IDs, a JSON
   boolean `volumes`, and a future expiry are validated.
4. **Volumes preserved by default.** `--no-backup`, `-v`, `volume rm` and
   `compose down -v` require `permit.volumes=true`; without it the stop may
   proceed only with volumes preserved.
5. **Before/after proof.** The ledger records both snapshots and the diff. Only
   resources the permit names may disappear; a changed identity, an unexpected
   appearance, an undeclared disappearance, or an exact-ID resource that did not
   disappear fails the run.

Hard denials regardless of any permit: a repo-default or non-prefix target,
`--all`, `docker system prune`, `docker volume prune`, wildcard removal, a
target read from configuration, and shared/default/other-lane cleanup.

## Permit fields

| Field | Meaning |
| --- | --- |
| `permit_id` | Stable ID for the ledger row |
| `approver` | The coordinator; `self`, `lane` and `unknown` are rejected |
| `target` | Explicit `<prefix>-<lane>[-<purpose>]` project ID |
| `resources` | Exact container/volume IDs; no wildcards |
| `volumes` | JSON boolean; must be explicit |
| `expiry` | ISO-8601 instant; an expired permit is denied |
| `project_prefix`, `lane` | Approved policy for the target |
| `command` | Optional exact-command binding; a mismatch denies the run |

## Inventory statuses

- `owned` — the three `aegis.*` labels agree with the target and prefix/lane.
- `cli-named` — no `aegis.*` labels, but the name carries the prefix, lane and
  target (the Supabase CLI names its stack this way).
- `foreign`, `shared`, `unknown` — deny cleanup; the row is never deleted.

`docker rm` accepts only a 12-64 character hex container ID; a container name is
not an exact ID. `docker volume rm` accepts the exact volume name, which is the
volume's Docker identifier.

## Good example

1. Before touching `config.toml`, inventory the lane stack:
   `inventory --target waypoint-pm-563-p16qa --prefix waypoint-pm --lane 563-p16qa`.
2. Record the returned exact IDs, then ask the coordinator for a permit with
   `--no-volumes`.
3. Stop with volumes preserved: `supabase stop --project-id
   waypoint-pm-563-p16qa` (no `--no-backup`).
4. Only for a separately approved volume deletion, issue a second permit with
   `--volumes` and the exact volume IDs; `run` with
   `supabase stop --project-id waypoint-pm-563-p16qa --no-backup`, or
   `docker volume rm <exact-id>...`.
5. Keep the ledger and the `before.json`/`after.json` snapshots as the proof.

## Validation

```text
python -m unittest discover -s tools/resource_audit/tests -p 'test_*.py' -v
python scripts/validate-skills.py
```

The test suite covers the seven owner acceptance cases, foreign/unknown/shared/
changed fixtures, hard denials, permit expiry, the ledger and the CLI. No test
starts Docker or Supabase.

## Limits

- The inventory runner uses `docker ps -a` and `docker volume ls`; a host
  without Docker cannot produce a permit-grade inventory.
- `cli-named` classification is a name heuristic. Missing labels are reported
  as `cli-named` only when the name carries the prefix, lane and target; every
  other unlabelled row is `UNKNOWN` and retained.
- This change does not wire the phase-2 PreToolUse hook, add a CI job, or make a
  live Docker/Supabase call. It is independent of issue #1327 and the beginner
  release path.
