# Cleanup guard — AEGIS-DESTRUCTIVE-CLEANUP-001

`tools/resource_audit/cleanup_guard.py` is the only permitted path for a
destructive cleanup under the local-resources rule in `AGENTS.md`. It is
dependency-free Python (standard library only), and Docker/Supabase are reached
only through injected callables, so the tests use fake engines and never touch a
real Docker daemon or the Supabase CLI.

**Phase 2 is implemented but not registered.** `.claude/settings.json` is a
gate-guarded path, so this PR provides the template entry in
`tools/resource_audit/settings.example.json` for the owner/installer to install
after a path grant. Until then, the closeout gate is the only enforcement: a raw
`supabase stop`, `docker rm`, `docker network rm`, `docker volume rm`, prune,
`docker compose down -v`, `docker compose down --remove-orphans`,
`docker compose rm` or `docker compose up --remove-orphans` command, or a
cleanup command carrying `--prune`, with no permit is a hard-stop rule breach
and the closeout cannot pass while it stands.

**Permit v5 (schema `aegis.cleanup-permit/2`).** A supplied approver name is
not an identity. The permit must carry a verifiable issuer (GitHub login plus
the immutable issue/PR comment URL and numeric comment ID), a unique nonce,
`one_use: true`, `created_at`, an `expiry`, and the absolute intended
`checkout`. The hook and the guard bind the permit to that checkout and resolve
relative paths against it, record the permit's `permit_id`/`nonce` in the checkout's
append-only one-use ledger immediately before execution, and re-read the exact
target identity immediately before execution so a replaced container or volume
denies.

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
python tools/resource_audit/cleanup_guard.py inventory --target <target> \
  --prefix <prefix> --lane <lane> --checkout <absolute-checkout> [--config <config.toml>]

python tools/resource_audit/cleanup_guard.py permit --target <target> \
  --resources <id1,id2> --volumes|--no-volumes --checkout <absolute-checkout> \
  --issuer-login <github-login> --issuer-record-url <comment-url> \
  [--issuer-record-id <comment-id>] [--nonce <unique>] \
  --expiry <ISO-8601> [--prefix <prefix>] [--lane <lane>] [--out permit.json]

python tools/resource_audit/cleanup_guard.py run --permit <permit.json> \
  --command "<exact command>" --checkout <absolute-checkout> \
  [--prefix <prefix>] [--lane <lane>] [--config <config.toml>] \
  [--snapshot-dir <dir>] [--ledger <ledger.json>] [--dry-run]

python tools/resource_audit/cleanup_guard.py audit --permit <permit.json> \
  --before <before.json> --after <after.json> [--checkout <absolute-checkout>] \
  [--ledger <ledger.json>]
```

`--checkout` must be absolute. A relative `--permit`, `--config` or `--ledger`
path resolves against it, never against the current working directory. The
default ledger is `<checkout>/.aegis/cleanup-ledger.json`. If a permit omits
`project_prefix`/`lane`, `permit` writes it with a warning and `run` refuses
until both are supplied; the permit alone is never enough.

## What `run` checks

1. **Verifiable issuer identity.** The permit's `issuer.login` must be a
   GitHub login and `issuer.record_url` must be an immutable
   `https://github.com/<owner>/<repo>/{issues|pull}/<n>#issuecomment-<id>` link
   whose numeric comment ID equals `issuer.record_id`. A missing or placeholder
   issuer, a non-comment URL, a zero or mismatched ID, or a bare approver name
   denies before any inventory read.
2. **One-use and no replay.** `permit.permit_id` and `permit.nonce` are looked
   up in the append-only ledger before inventory. A second use, a reused nonce
   or an expired permit denies. On an allowed run the reservation is appended
   immediately before the executor call; a crash after the claim burns the
   permit rather than permitting a retry.
3. **Checkout binding.** The permit names an absolute `checkout` that must
   exist and must equal the guard's explicit `--checkout`. A relative
   `--permit`, `--config` or `--ledger` resolves against that checkout. A
   permit issued for one checkout is denied in another.
4. **Explicit target.** `supabase stop` must name `--project-id`; `docker rm`
   and `docker volume rm` must name exact IDs; `docker compose down` must name
   `--project-name`/`-p`. A target that would come from `config.toml`, an
   environment variable or a default is denied.
5. **Target-filtered pre-cleanup inventory.** Every row must match the approved
   app prefix and lane. Only a row carrying all three required labels is
   `owned`; an unlabelled or partially labelled row is `UNKNOWN` and retained.
   `foreign`, `shared` and `UNKNOWN` rows deny the call. The permit's exact
   resource list must exist in that inventory.
6. **Object replacement.** The exact target identity is re-read immediately
   before execution. A same-name container with a different ID, a volume whose
   identity changed, or any target row whose identity hash changed between the
   two reads denies; the executor is not called.
7. **Cleanup permit.** The target ID, exact resource IDs, a JSON boolean
   `volumes`, `created_at`, and a future expiry are validated.
8. **Volumes preserved by default.** `--no-backup`, `-v`, `volume rm` and
   `compose down -v` require `permit.volumes=true`; without it the stop may
   proceed only with volumes preserved.
9. **Before/after proof.** The ledger records both snapshots and the diff. Only
   resources the permit names may disappear; a changed identity, an unexpected
   appearance, an undeclared disappearance, or an exact-ID resource that did not
   disappear fails the run.

Hard denials regardless of any permit: a repo-default or non-prefix target,
`--all`, `docker system prune`, `docker volume prune`, `docker rm -a`,
container/network prune, wildcard removal, a target read from configuration,
shared/default/other-lane cleanup, `supabase stop --prune`, and any
`docker compose ... --remove-orphans`.

## Phase 2 PreToolUse hook

`tools/resource_audit/cleanup_hook.py` is the tool-call-time gate. It reads one
Claude Code PreToolUse event as a JSON object from standard input, extracts
`tool_name` and, for `Bash`, `tool_input.command`, and classifies destructive
cleanup. It reuses `cleanup_guard.py` for command classification, permit
validation and inventory status rules; it does not keep a second copy of those
rules.

The hook classifies the Bash tool's command text. The text is split into
command segments at `;`, `&&`, `||`, `|`, `&`, parentheses and top-level line
breaks (a newline, a CRLF pair or a lone CR); every segment is classified, and
a destructive segment anywhere in the call denies the whole call. A line break
inside single or double quotes is data, not a separator. It recognizes a
destructive cleanup in the shapes it can unwrap: leading environment
assignments (`VAR=value`, `VAR+=value`, `VAR[0]=value`, repeated), leading
`!`, surrounding parentheses or subshells, `eval`, here-strings (`<<<`),
`bash -c`/`sh -c` scripts, `cmd /c` and PowerShell `-Command` scripts (both
take the rest of the line as the command), and the wrappers `command`,
`builtin`, `exec`, `time`, `nohup`, `setsid`, `sudo`, `env`, `nice`, `stdbuf`,
`timeout`, `xargs` and the package runners. Inside those shapes it recognizes
`supabase stop`, `docker rm`, `docker container rm`, `docker network rm`,
`docker volume rm`, Docker prune spellings, `docker compose down` /
`down -v` / `down --remove-orphans`, `docker compose rm`,
`docker compose up --remove-orphans`, and commands carrying `--no-backup`,
`--volumes`, `-v` on a cleanup verb, or `--prune`. A
shape it cannot parse safely is denied. A non-destructive Bash call is allowed.
A recognized non-Bash tool is allowed; an unknown tool name or a malformed
PreToolUse shape is denied conservatively.

`docker compose rm` and `docker compose up --remove-orphans` are in the
destructive scope: without a permit they deny, and with a permit they still go
through the guard's target and inventory checks. The guard's supported Compose
cleanup verb remains `down`, so those two shapes are currently denied even
with a permit (the guard reports an unsupported compose command) rather than
being allowed silently. `docker compose down` and `down -v` keep their existing
behavior. `docker compose down --remove-orphans` is a hard denial even with a
permit: `--remove-orphans` can remove resources outside the named, inventoried
resource list. `supabase stop --prune` is denied for the same reason:
`--prune` cannot name exact IDs. `docker network rm` is likewise in the
destructive scope and denies without a permit; the guard does not yet authorize
network removal, so it also denies with a permit.

A here-document (`<<` or `<<-`) body is not shell text the classifier can
prove. A heredoc shape is denied as unparseable instead of being followed or
split; only a here-string (`<<<`) payload is analyzed.

This is a text classifier, not a shell interpreter or an operating-system
sandbox. It does not follow a script file (`bash script.sh`), a program that
launches another program (`python -c ...`), a shell fed from a pipe
(`... | bash`), or a wrapper outside the list above. Those are accepted bypass
classes, recorded under Limits. A heredoc is not an accepted bypass: the hook
denies it.

### Hook command

```text
python -P -B <absolute-checkout>/tools/resource_audit/cleanup_hook.py \
  --checkout <absolute-checkout> --prefix <prefix> --lane <lane> \
  --permit .aegis/cleanup-permit.json \
  [--ledger .aegis/cleanup-ledger.json] [--config <config.toml>]
```

`--checkout` is required for a destructive call and must be absolute. The hook
resolves a relative `--permit`, `--config` or `--ledger` against it, never
against the working directory; the resolved path must stay inside the checkout.
`--prefix` and `--lane` are the approved policy. The hook also accepts their
values from the permit when the command line omits them; if neither source is
complete, a destructive call is denied. `--permit` is required for a destructive
call: without it the hook denies, because no cleanup can be proven. `--ledger`
defaults to `<checkout>/.aegis/cleanup-ledger.json`. `--config` is optional and
is used only to detect the configured default target; it never chooses a target.

The hook never executes the proposed command. It reads the permit, checks the
issuer identity, checkout, expiry and replay state before inventory, performs the
read-only `docker ps -a` and `docker volume ls` inventory through
`cleanup_guard.SubprocessRunner`, re-reads the exact target identity immediately
before allowing, and appends the permit's `permit_id`/`nonce` to the one-use
ledger immediately before the host executes the command. Tests inject fixture
inventory rows and never start Docker or Supabase.

### Registration (example; gate-guarded install)

This PR does **not** install the entry: `.claude/settings.json` is a gate-guarded
path and requires the owner's path grant. The template entry is provided in
`tools/resource_audit/settings.example.json`; the owner or adapter installer
copies it after that grant and replaces the `<absolute-checkout>`, `<prefix>`,
`<lane>` and permit paths. Every path in the example is absolute and includes
the explicit `--checkout`: the command must never resolve the hook or the permit
against whatever working directory the host happens to use.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python -P -B \"<absolute-checkout>/tools/resource_audit/cleanup_hook.py\" --checkout \"<absolute-checkout>\" --prefix <prefix> --lane <lane> --permit \"<absolute-checkout>/.aegis/cleanup-permit.json\" --ledger \"<absolute-checkout>/.aegis/cleanup-ledger.json\""
          }
        ]
      }
    ]
  }
}
```

Add `--config "<absolute-checkout>/supabase/config.toml"` only when that file
exists; a missing config file makes a destructive call deny. Quote any path that
contains whitespace. **Without this entry in the effective settings — for the
source checkout or a consumer — the PreToolUse hook does not run and the closeout
gate remains the only enforcement.**

### Deny contract

| Outcome | Exit | Standard output | Standard error |
| --- | --- | --- | --- |
| allow | `0` | empty | empty |
| deny | `2` | empty | exactly one JSON error object |

A deny object has this shape (one line on standard error):

```json
{"allowed":false,"decision":"deny","error":"<first reason>","reasons":["<reason>"],"rule_id":"AEGIS-DESTRUCTIVE-CLEANUP-001","schema":"aegis.cleanup-hook-deny/1","target":"<target-or-null>","tool_name":"Bash"}
```

The hook denies malformed JSON, an empty or non-object payload, a missing or
non-string `tool_name`, a non-object `tool_input`, a Bash call without a
non-empty string command, an unknown tool name, a destructive command with no
explicit target, no readable permit, an incomplete or invalid policy, an
unreadable inventory, any foreign/shared/UNKNOWN inventory row, and any cleanup
that the guard would deny. If the target, inventory or permit cannot be proven,
the hook denies.

### What the hook requires

1. **Verifiable issuer identity.** `issuer.login` plus an immutable
   `#issuecomment-<id>` URL whose numeric ID equals `issuer.record_id`. A
   missing or placeholder issuer, a bare approver name, or a mismatched record
   denies before inventory.
2. **One-use permit and no replay.** The permit's `permit_id` and `nonce` must
   not already appear in the checkout's append-only ledger; an expired permit
   denies. A second use, a reused nonce or a permit already consumed denies.
3. **Checkout binding.** `--checkout` is required, absolute, and must equal the
   permit's `checkout`. A relative `--permit`, `--config` or `--ledger` resolves
   against the checkout and must stay inside it.
4. **Explicit immutable target.** `supabase stop` must name `--project-id`;
   `docker rm`, `docker container rm` and `docker volume rm` must name exact
   IDs; `docker compose down` must name `--project-name`/`-p`. A target that
   would come from `supabase/config.toml`, an environment variable or a default
   is denied.
5. **Target-filtered pre-cleanup inventory.** Every row must match the approved
   prefix and lane. Any foreign, shared or UNKNOWN row denies.
6. **Object replacement.** The hook reads the target inventory twice and compares
   the exact identities. A same-name container with a different ID, a volume
   whose identity changed, or any target row whose identity hash changed between
   the reads denies before the host executes the command.
7. **Volumes preserved by default.** `--no-backup`, `--volumes`, `-v` on
   `docker rm`, `volume rm` and `compose down -v` require
   `permit.volumes=true`.
8. **Prove or deny.** An unreadable inventory, a missing permit, a malformed
   event or a target that does not match the policy denies before execution.

## Permit fields (schema `aegis.cleanup-permit/2`)

| Field | Meaning |
| --- | --- |
| `schema` | Must be `aegis.cleanup-permit/2`; a v1 permit is rejected |
| `permit_id` | Stable ID for the ledger row; placeholders are rejected |
| `nonce` | Unique 16-128 character token; one-use and checked for replay |
| `one_use` | Must be the JSON boolean `true`; a reusable permit is rejected |
| `issuer.login` | GitHub login that issued the approval |
| `issuer.record_url` | Immutable GitHub issue or pull-request comment link with a `#issuecomment-<id>` anchor |
| `issuer.record_id` | Numeric comment ID; must equal the ID in `record_url` |
| `approver` | Optional display label only; an approver name is not an identity |
| `checkout` | Absolute intended checkout; must exist and match `--checkout` |
| `target` | Explicit `<prefix>-<lane>[-<purpose>]` project ID |
| `resources` | Exact container/volume IDs; no wildcards |
| `volumes` | JSON boolean; must be explicit |
| `created_at` | ISO-8601 issue instant; a future value is denied |
| `expiry` | ISO-8601 instant; an expired permit is denied |
| `project_prefix`, `lane` | Approved policy for the target |
| `command` | Optional exact-command binding; a mismatch denies the run |

## One-use permit ledger

The default ledger is `<checkout>/.aegis/cleanup-ledger.json`. Every row is
hash-chained: it carries `previous_record_sha256` and `record_sha256`, so a
deleted, reordered or edited row fails the next read and the guard denies rather
than treating the ledger as empty. A `permit-use` row records the
`permit_id`, `nonce`, issuer, checkout, target, resources, volume policy,
command and timestamp. The guard appends that reservation after the final
identity re-read and immediately before the executor call; the hook appends it
immediately before it allows the host to execute. A second use of the same
`permit_id`, or a different permit with the same `nonce`, denies. A denied or
dry-run attempt does not consume the permit.

## Checkout binding and object replacement

The permit is bound to one absolute checkout. Both the guard and the hook
resolve a relative `--permit`, `--config` or `--ledger` against `--checkout`;
the hook additionally requires those paths to stay inside the checkout and, when
the checkout contains `tools/resource_audit/cleanup_hook.py`, requires the
running hook to be that file. A permit issued for another checkout denies.

Immediately before execution both layers re-read the target inventory and
compare exact identities. The permitted container or volume ID must still exist
with the same name, labels and status; a same-name container replaced by a new
ID, a volume whose identity changed, or any target row whose identity hash
changed denies. The executor is not called when the object changed. This closes
the window between inventory and execution where a container can be recreated
under the same name.

## Inventory statuses

- `owned` — the row carries all three required labels `aegis.project`,
  `aegis.item` and `aegis.owner`, with a non-empty item and owner, a project
  equal to the approved prefix, and a name or `aegis.target` that matches the
  target. `aegis.lane` is optional and never substitutes for a required label.
- `foreign`, `shared`, `unknown` — deny cleanup; the row is never deleted.
  A row with no `aegis.*` label, or with any of the three required labels
  missing or empty, is `unknown` even when its name matches the prefix, lane
  and target. There is no deletable name-only status.

`docker rm` accepts only a 12-64 character hex container ID; a container name is
not an exact ID. `docker volume rm` accepts the exact volume name, which is the
volume's Docker identifier.

## Good example

1. Before touching `config.toml`, inventory the lane stack:
   `inventory --target waypoint-pm-563-p16qa --prefix waypoint-pm --lane 563-p16qa --checkout <absolute-checkout>`.
2. Record the returned exact IDs, then ask the coordinator for a permit with
   `--no-volumes`, the absolute `--checkout`, the issuer login and the
   immutable comment URL that records the approval. The permit gets a unique
   nonce, `one_use: true`, `created_at` and an expiry.
3. Stop with volumes preserved: `supabase stop --project-id
   waypoint-pm-563-p16qa` (no `--no-backup`).
4. Only for a separately approved volume deletion, issue a second permit with
   `--volumes` and the exact volume IDs; `run` with
   `supabase stop --project-id waypoint-pm-563-p16qa --no-backup`, or
   `docker volume rm <exact-id>...`.
5. Keep the ledger and the `before.json`/`after.json` snapshots as the proof.

## Docker plan v2 decisions (D1-D7)

The plan v2 decisions and how v5 resolves each are recorded in
[Docker plan v2 decisions D1-D7 and how cleanup v5 resolves them](../../docs/design/cleanup-v5-d1-d7-mapping.md).

## Validation

```text
python -m unittest discover -s tools/resource_audit/tests -p 'test_*.py' -v
python -P -B scripts/validate-skills.py
```

The suite is 124 tests (57 guard + 67 hook) at the v5 head. It covers the seven
guard acceptance cases, the three-required-label rule (full labels owned;
project+lane, missing owner and missing item UNKNOWN with cleanup denied and no
execution), unlabelled rows retained as UNKNOWN, foreign/unknown/shared/changed
fixtures, hard denials, permit expiry, the one-use ledger (second use, reused
nonce and hash-chain integrity), issuer missing/placeholder/mismatched record,
checkout binding from a different working directory, object replacement (same
name different ID and a replaced volume), the ledger and the guard CLI. It also
covers the hook's eight owner cases, the
literal allow/deny exit contract through a real subprocess, malformed input,
unknown tool shapes, the hardened shell spellings (environment assignments
including `+=` and array forms, negation, parentheses, `eval`, here-strings,
`cmd /c`, PowerShell `-Command` and wrappers), command composition, top-level
newline/CRLF/CR separators (including inside `bash -c`, `eval`, here-strings and
parentheses), benign multiline commands, quoted line breaks, heredoc denial,
the Compose cleanup scope (`rm`, `up --remove-orphans`, `down`,
`down --remove-orphans` denial), `supabase stop --prune` denial,
`docker network rm` and the volume-permit rule.
The hook tests inject fake inventory rows and permit fixtures; no test starts
Docker or Supabase.

## Limits

- The inventory runner uses `docker ps -a` and `docker volume ls`; a host
  without Docker cannot produce a permit-grade inventory.
- A name that carries the prefix, lane and target is not an ownership proof.
  A row with no `aegis.*` label, or missing any of `aegis.project`,
  `aegis.item` and `aegis.owner`, is `UNKNOWN` and retained; there is no
  deletable `cli-named` fallback.
- The issuer record is verified structurally (GitHub comment URL shape and
  matching numeric comment ID), not fetched over the network. A reader or the
  closeout stage must still open the record to confirm the approval. The check
  runs with no network access by design.
- The one-use ledger is local and append-only with a hash chain. It detects an
  edited, reordered or removed row on the next read, but a user who can delete
  the whole file can reset it; the project cleanup ledger and the closeout
  review remain the independent record. The claim is appended before execution,
  so a crash after the claim burns the permit rather than allowing a retry.
- This change implements the phase-2 PreToolUse hook but does not register it in
  any effective Claude Code settings file. Until the registration step above is
  performed, the closeout gate remains the only enforcement. The change does not
  add a CI job or make a live Docker/Supabase call in its tests.
- The hook classifies the command text passed to the Bash tool. It is a
  tool-call gate, not an operating-system sandbox: a process started by another
  command can still reach Docker directly. Accepted bypass classes are a cleanup
  run by an interpreter (`python -c ...`), a script file (`bash script.sh`), a
  shell fed from a pipe (`... | bash`), a cleanup verb or argument supplied by
  shell expansion (for example `docker $VERB ...` or `docker r$X ...`), and
  any wrapper outside the classifier's list. A heredoc (`bash <<EOF`) is not an
  accepted bypass: it denies as
  unparseable. Because `<<` is treated as an unparseable heredoc operator, the
  rare arithmetic shift `$((1<<2))` also denies; that false positive is accepted
  rather than widening the tokenizer. Shell escape syntax is not decoded either:
  a newline expressed with ANSI-C quoting is not treated as a separator, and a
  dynamic program or script position is denied as unresolvable.
