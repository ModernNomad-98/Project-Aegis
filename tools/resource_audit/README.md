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

**Permit schema `aegis.cleanup-permit/3`.** A supplied approver name is
not an identity, and a shared GitHub login cannot separate the coordinator from
a lane agent. The permit is authorized by a **coordinator-only Ed25519
signature** over the exact operation: `permit_id`, `target`, the ordered
`resources`, the `volumes` consent, the signed `scope` (`project_prefix`,
`lane`, `checkout`, optional exact `command`), `expiry` and the one-use
`nonce`. The guard trusts a public key only when the **fixed** coordinator
trust store (outside every checkout: `%PROGRAMDATA%\Aegis\coordinator-keys.json`
on Windows, `/etc/aegis/coordinator-keys.json` elsewhere) lists its fingerprint
as an active coordinator key. The store's location is not selectable: a
`--coordinator-keys` argument or an `AEGIS_COORDINATOR_KEYS` environment value
is refused. The store must be owned by the coordinator (Administrators or SYSTEM
on Windows; uid 0 on POSIX), must not be a symlink, and must have no
lane-writable ACL entry, mode or parent directory; an absent or lane-created
default denies. A permit that carries a self-generated key, or a signature over
any different field, is denied before any fetch, inventory read or executor call.

The permit also carries a verifiable **provenance record** (GitHub login plus an
immutable issue/PR comment URL and numeric comment ID). At execution the hook
and guard fetch that comment through the API and require the fields the real
issue-comment payload actually contains: `id`, `user.login`, `html_url`,
`issue_url` and `body`. `repository_url` is **not** required (the real payload
has no such field); when a proxy or future API supplies it, a mismatched value
still denies. The body must carry exactly one canonical
`AEGIS-CLEANUP-PERMIT` binding block naming the permit's `permit_id`,
`target`, exact ordered `resources` and `volumes` (R1 option C, retained as a
bounded result). The signature, not the comment, is the authorization.

The one-use reservation is recorded in a **single shared trusted ledger outside
every checkout** (`%PROGRAMDATA%\Aegis\cleanup-state\cleanup-ledger.json` on
Windows, `/var/lib/aegis/cleanup-state/cleanup-ledger.json` elsewhere), so two
checkouts that address the same resources cannot each consume the same permit.
The state root is fixed: no `--state-dir` argument, `AEGIS_CLEANUP_STATE_DIR`
value or other alternate root is accepted. `--ledger` may only restate that
exact path; a checkout-local ledger, a redirected path, a symlink or junction
that resolves outside the root, and a state root that overlaps the checkout all
deny. Reservation is serialized with an `O_CREAT|O_EXCL` lock file.

Every ledger append also advances a **forward-integrity anchor** in a separate
fixed coordinator directory (`%PROGRAMDATA%\Aegis\cleanup-anchors\<ledger-hash>.anchor.json`
or `/etc/aegis/cleanup-anchors/<ledger-hash>.anchor.json`), an HMAC over the exact
ledger path, head hash, row count and origin using the coordinator-only key
`%PROGRAMDATA%\Aegis\cleanup-ledger-anchor.key` (or
`/etc/aegis/cleanup-ledger-anchor.key`). The anchor is outside the lane-writable
state root, and the guard checks the fixed coordinator root and every descendant
it uses on every read and write, plus the root's immediate parent for a
delete-child grant. Truncating the last permit-use row changes the head and row count, so
the next reservation denies before replay; a missing anchor is never recreated
implicitly (delete-both denies), a bad MAC and an anchor copied from another
ledger also deny. The append and the anchor write are separate file operations,
so a crash in the narrow window between them leaves a ledger that denies until
the coordinator restores or backfills the anchor (fail closed). The
`migrate-ledger --checkout ... --expect-rows N` command backfills the fixed
anchor for an existing hash-chain-verified ledger without deleting or rewriting
any row. `--expect-rows` is required in every mode. A missing or empty ledger
is refused unless the deliberate fresh deployment passes both
`--allow-empty-genesis` and `--expect-rows 0`; the flag alone is not a
request to write a 0-row genesis. `--dry-run` runs every precondition the real
write runs (existing anchor, anchor-directory/state-root check, anchor-key
availability) and returns the same refusal, so its exit status predicts the
real run without writing. Both layers re-read the exact target identity immediately before
execution; a volume that was already a replacement at the first inventory is
denied because the permit carries the identity hash captured at issuance, and
an object whose replacement cannot be distinguished is retained (R2). A
replacement created after the immediate pre-execution read and before the
name-addressed `docker volume rm` is a **documented residual (M1-1a)**: the
Docker CLI addresses a volume name and has no daemon-level object reference, so
this last window is not closed.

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
  --expiry <ISO-8601> --signing-key-file <coordinator-seed-file> \
  [--prefix <prefix>] [--lane <lane>] [--out permit.json]

python tools/resource_audit/cleanup_guard.py run --permit <permit.json> \
  --command "<exact command>" --checkout <absolute-checkout> \
  [--prefix <prefix>] [--lane <lane>] [--config <config.toml>] \
  [--snapshot-dir <dir>] [--dry-run]

python tools/resource_audit/cleanup_guard.py audit --permit <permit.json> \
  --before <before.json> --after <after.json> [--checkout <absolute-checkout>] \
  [--ledger <shared-ledger>]
```

`--checkout` must be absolute. A relative `--permit` or `--config` path
resolves against it, never against the current working directory. The only
accepted one-use ledger is the shared trusted ledger
`<trusted-state-root>/cleanup-ledger.json`, where the root is the fixed
`%PROGRAMDATA%\Aegis\cleanup-state` on Windows and
`/var/lib/aegis/cleanup-state` elsewhere. No option or environment variable can
move it. The root must not overlap the checkout and must be provisioned so lane
agents cannot write it. A relative `--ledger` resolves against that root; any
file that is not the trusted ledger, including a checkout-local one, denies. If
a permit omits `project_prefix`/`lane`, `permit` writes it with a warning and
`run` refuses until both are supplied; the permit alone is never enough. The
coordinator key store is the fixed
`%PROGRAMDATA%\Aegis\coordinator-keys.json` on Windows and
`/etc/aegis/coordinator-keys.json` elsewhere.

## Canonical issuer-comment binding block

The approval comment must contain this block exactly once, carrying the values
of the permit it authorizes:

```text
AEGIS-CLEANUP-PERMIT
permit_id: CP-20261209T180000Z
target: waypoint-pm-563-p16qa
resources: aaaaaaaaaaaa, bbbbbbbbbbbb, vol-lane-1
volumes: false
```

`cleanup_guard.py permit` prints the block to standard error after it writes
the permit; paste it into the issuer comment unchanged. The verifier fetches
the comment and requires the marker exactly once, immediately followed by the
four lines in that order. `resources` must hold the permit's exact IDs in the
permit's order, and `volumes` must be the literal `true` or `false`. A
missing body, a missing or duplicate block, a placeholder value, an
unparseable line and any mismatch deny before inventory or execution. The
guard and the hook call the same `verify_issuer`/`binding_errors` code; there
is no second parser.

The block binds the comment to this exact operation (R1 option C, retained as a
bounded result). It is not the authorization: the coordinator's Ed25519
signature over the same operation is, and it is verified first against the trust
store. The block still prevents a genuine comment from being reused for a
different `permit_id`, target, resource list or volume policy. See Limits.

## What `run` checks

1. **Coordinator signature first.** `permit.signature.algorithm` must be
   `ed25519`; the declared fingerprint must equal the SHA-256 of the declared
   32-byte public key; that fingerprint must be an active `coordinator` entry
   in the trust store; and the 64-byte signature must verify over the canonical
   operation payload. The trust store is re-read on every check, so a revoked
   key stops authorizing immediately. A missing, malformed, unregistered or
   mismatched signature denies before the provenance fetch, any inventory read
   and any executor call. The trust store must be outside the checkout; a
   lane-writable store is denied.
2. **GitHub provenance (execution time).** The permit's `issuer.login` must be
   a GitHub login and `issuer.record_url` an immutable
   `https://github.com/<owner>/<repo>/{issues|pull}/<n>#issuecomment-<id>` link
   whose numeric comment ID equals `issuer.record_id`. The guard fetches
   `https://api.github.com/repos/<owner>/<repo>/issues/comments/<id>` and uses
   the fields the real issue-comment response contains: `id`, `user.login`,
   `html_url`, `issue_url` and `body`. It requires the comment ID to match,
   the author to equal `issuer.login`, and `html_url`/`issue_url` to name
   this project's `ModernNomad-98/Project-Aegis` repository and permitted
   issue/PR. `repository_url` is not required; if present it must match. The
   fetched body must contain exactly one canonical `AEGIS-CLEANUP-PERMIT`
   binding block whose `permit_id`, `target`, `resources` (exact IDs, permit
   order) and `volumes` equal the permit's; a missing, duplicate, placeholder,
   unparseable or mismatched block denies. A missing or placeholder issuer,
   another repository, a forged login, a nonexistent comment or an unavailable
   fetch also denies before any inventory read. No network access in tests: a
   fake fetcher or the captured real response fixture is used.
3. **One-use and no replay, shared across checkouts.** `permit.permit_id` and
   `permit.nonce` are looked up in the one shared trusted ledger before
   inventory, and again inside the reservation lock. A second use from either
   checkout, a reused nonce or an expired permit denies. On an allowed run the
   reservation is appended immediately before the executor call while the
   `O_CREAT|O_EXCL` lock is held; a crash after the claim burns the permit
   rather than permitting a retry. Two checkouts addressing the same resources
   contend for the same ledger and lock: exactly one reservation can succeed.
4. **Checkout binding.** The permit's signed `scope.checkout` names an absolute
   `checkout` that must exist and must equal the guard's explicit
   `--checkout`. A relative `--permit` or `--config` resolves against that
   checkout. A permit issued for one checkout is denied in another. The ledger
   is not per checkout: the permit cannot choose another ledger to evade replay,
   and a checkout-local or redirected ledger denies.
5. **Explicit target.** `supabase stop` must name `--project-id`; `docker rm`
   and `docker volume rm` must name exact IDs; `docker compose down` must name
   `--project-name`/`-p`. A target that would come from `config.toml`, an
   environment variable or a default is denied.
6. **Target-filtered pre-cleanup inventory.** Every row must match the approved
   app prefix and lane. Only a row carrying all three required labels is
   `owned`; an unlabelled or partially labelled row is `UNKNOWN` and retained.
   `foreign`, `shared` and `UNKNOWN` rows deny the call. The permit's exact
   resource list must exist in that inventory.
7. **Object replacement and ambiguous identity.** The exact target identity is
   re-read immediately before execution. A same-name container with a different
   ID, a volume whose identity changed, or any target row whose identity hash
   changed between the two reads denies; the executor is not called. An
   inventory in which two rows share an ID or a kind and name cannot distinguish
   a replacement, so the call is denied and every object is retained.
8. **Cleanup permit.** The target ID, exact resource IDs, a JSON boolean
   `volumes`, `created_at`, and a future expiry are validated.
9. **Volumes preserved by default.** `--no-backup`, `-v`, `volume rm` and
   `compose down -v` require `permit.volumes=true`; without it the stop may
   proceed only with volumes preserved.
10. **Before/after proof.** The ledger records both snapshots and the diff. Only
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
  [--ledger <shared-ledger>] [--config <config.toml>]
```

`--checkout` is required for a destructive call and must be absolute. The hook
resolves a relative `--permit` or `--config` against it, never against the
working directory; those paths must stay inside the checkout. A relative
`--ledger` resolves against the trusted state root, not the checkout, and must
equal `<trusted-state-root>/cleanup-ledger.json`; a checkout-local ledger
denies. The trust store and state root are fixed (see above); the hook has no
`--coordinator-keys` or `--state-dir` option. `--prefix` and
`--lane` are the approved policy. The hook also accepts their values from the
permit when the command line omits them; if neither source is complete, a
destructive call is denied. `--permit` is required for a destructive call:
without it the hook denies, because no cleanup can be proven. `--config` is
optional and is used only to detect the configured default target; it never
chooses a target.

The hook never executes the proposed command. It reads the permit, verifies the
coordinator signature against the trust store, fetches and verifies the GitHub
provenance comment only after the signature holds, and checks the checkout,
expiry and replay state before inventory; performs the read-only `docker ps -a`
and `docker volume ls` inventory through `cleanup_guard.SubprocessRunner`;
re-reads the exact target identity immediately before allowing; and appends the
permit's `permit_id`/`nonce` to the shared trusted ledger under the reservation
lock immediately before the host executes the command. Tests inject fixture
inventory rows and a fake issuer fetcher, and never start Docker, Supabase or a
network call.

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
            "command": "python -P -B \"<absolute-checkout>/tools/resource_audit/cleanup_hook.py\" --checkout \"<absolute-checkout>\" --prefix <prefix> --lane <lane> --permit \"<absolute-checkout>/.aegis/cleanup-permit.json\""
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

1. **Coordinator signature first.** The permit's Ed25519 signature must verify
   over the exact operation against an active coordinator key in the trust
   store, and the store must be outside the checkout. The hook denies a
   missing, malformed, unregistered, revoked or mismatched signature before the
   GitHub fetch, before the inventory read and before allowing the host command.
2. **Verified GitHub provenance (execution time).** `issuer.login` plus an
   immutable `#issuecomment-<id>` URL whose numeric ID equals
   `issuer.record_id`. The hook fetches the comment and uses the fields the real
   issue-comment payload contains (`id`, `user.login`, `html_url`,
   `issue_url`, `body`); `repository_url` is optional. It requires the author,
   repository, issue/PR number and comment ID to match. It also requires exactly
   one canonical `AEGIS-CLEANUP-PERMIT` binding block in the fetched body,
   matching the permit's `permit_id`, `target`, exact `resources` and
   `volumes`; missing, duplicate, placeholder, unparseable and mismatched
   blocks deny. A missing or placeholder issuer, a bare approver name, another
   repository, a forged login, a nonexistent comment or an unavailable fetch
   also denies.
3. **One-use permit and no replay.** The permit's `permit_id` and `nonce` must
   not already appear in the shared trusted ledger outside every checkout; an
   expired permit denies. A second use, a reused nonce or a permit already
   consumed denies. Reservation is atomic under an `O_CREAT|O_EXCL` lock file,
   so two checkouts addressing the same resources have exactly one winner.
4. **Checkout binding.** `--checkout` is required, absolute, and must equal the
   permit's signed `scope.checkout`. A relative `--permit` or `--config`
   resolves against the checkout and must stay inside it. The only accepted
   `--ledger` is the shared trusted ledger
   `<trusted-state-root>/cleanup-ledger.json`; a checkout-local or redirected
   file denies.
5. **Explicit immutable target.** `supabase stop` must name `--project-id`;
   `docker rm`, `docker container rm` and `docker volume rm` must name exact
   IDs; `docker compose down` must name `--project-name`/`-p`. A target that
   would come from `supabase/config.toml`, an environment variable or a default
   is denied.
6. **Target-filtered pre-cleanup inventory.** Every row must match the approved
   prefix and lane. Any foreign, shared or UNKNOWN row denies.
7. **Object replacement.** The hook reads the target inventory twice and compares
   the exact identities, and the signed permit carries the identity hash captured
   at issuance for every volume it names. A volume that was already a replacement
   at the first inventory is denied because its identity is not the permit's; a
   same-name container with a different ID, a volume whose identity changed, or
   any target row whose identity hash changed between the reads also denies
   before the host executes the command. An ambiguous identity (duplicate ID or
   duplicate kind and name) is retained.
8. **Volumes preserved by default.** `--no-backup`, `--volumes`, `-v` on
   `docker rm`, `volume rm` and `compose down -v` require
   `permit.volumes=true`.
9. **Prove or deny.** An unreadable inventory, a missing permit, a malformed
   event or a target that does not match the policy denies before execution.

## Permit fields (schema `aegis.cleanup-permit/3`)

| Field | Meaning |
| --- | --- |
| `schema` | Must be `aegis.cleanup-permit/3`; a v1 or v2 permit is rejected |
| `permit_id` | Stable ID for the ledger row; placeholders are rejected |
| `nonce` | Unique 16-128 character token; one-use and checked for replay |
| `one_use` | Must be the JSON boolean `true`; a reusable permit is rejected |
| `issuer.login` | GitHub login on the provenance comment; execution fetches the comment and requires this author |
| `issuer.record_url` | Immutable GitHub issue or pull-request comment link with a `#issuecomment-<id>` anchor; its repository must be `ModernNomad-98/Project-Aegis` |
| `issuer.record_id` | Numeric comment ID; must equal the ID in `record_url` and the fetched comment's ID |
| `approver` | Optional display label only; an approver name is not an identity |
| `scope.checkout` | Absolute intended checkout; must exist and match `--checkout` |
| `scope.project_prefix`, `scope.lane` | Approved policy for the target |
| `scope.command` | Optional exact-command binding; a mismatch denies the run |
| `target` | Explicit `<prefix>-<lane>[-<purpose>]` project ID |
| `resources` | Exact container/volume IDs in permit order; no wildcards |
| `resource_kinds` | Map of exact resource ID to `container` or `volume`, taken from the read-only inventory at issuance (never from the resource name); included in the coordinator signature |
| `resource_identities` | Map of exact resource ID to the 64-hex object identity hash captured at issuance; required for a resource the inventory classifies as a volume and included in the coordinator signature |
| `volumes` | JSON boolean; must be explicit |
| `created_at` | ISO-8601 issue instant; a future value is denied |
| `expiry` | ISO-8601 instant; an expired permit is denied |
| `signature.algorithm` | Must be `ed25519` |
| `signature.public_key` | Base64 of the 32-byte coordinator public key |
| `signature.fingerprint` | `sha256:` plus the hex SHA-256 of the public key; must be an active entry in the coordinator trust store |
| `signature.value` | Base64 of the 64-byte signature over the canonical operation payload |

A permit issued before `resource_kinds` existed has no inventory kind and is
refused; re-issue it so the kind and the volume identity are captured from the
read-only inventory. Keys in `resource_identities` and `resource_kinds` are
stripped once and compared case-insensitively for duplication; two entries that
normalize to the same resource ID deny the permit rather than letting the signed
mapping and the looked-up mapping differ. The issuer comment is not a permit field, but it must
repeat `permit_id`, `target`, `resources` (same IDs, same order) and
`volumes` in the canonical binding block shown above. `permit` prints that block to standard error so the
issuer can paste it; a comment edited to name a different operation denies.

## One-use permit ledger

The only accepted ledger is exactly
`<trusted-state-root>/cleanup-ledger.json`. The root is the fixed
`%PROGRAMDATA%\Aegis\cleanup-state` on Windows and
`/var/lib/aegis/cleanup-state` elsewhere; no `--state-dir` or
`AEGIS_CLEANUP_STATE_DIR` selection is accepted, so one permit cannot reserve
in root A and replay in root B. It must not overlap the checkout and must be
provisioned outside lane write access. `--ledger` may only restate the exact
trusted ledger path; a relative value resolves against the root. A
checkout-local ledger, another file, a symlink or junction that resolves outside
the root, a relative root and a root inside the checkout all deny. Because the ledger is shared, two checkouts that address the same
resources read and write the same file and contend for the same lock: exactly
one reservation can succeed.

Every row is hash-chained: it carries `previous_record_sha256` and
`record_sha256`, so a deleted, reordered or edited row fails the next read and
the guard denies rather than treating the ledger as empty. A `permit-use` row
records the `permit_id`, `nonce`, signing fingerprint, resource-scope digest,
issuer, checkout, target, resources, volume policy, command and timestamp, plus
the lock path used.

Every append is also summarized by a forward-integrity anchor in the fixed
coordinator anchor directory, named from the ledger's canonical path. It carries
the ledger's canonical path, head hash, row count and origin, MACed with the
coordinator-only key at the fixed anchor-key path. A ledger whose tail was
truncated or replaced no longer matches the anchor, so `permit-use` replay
denies even when the remaining rows are individually valid; deleting the ledger
and the anchor both denies because the guard never creates a genesis anchor
implicitly. `migrate-ledger` is the only initializer and it never rewrites a
row; it refuses a missing or empty ledger unless `--allow-empty-genesis` and
`--expect-rows 0` are both explicitly supplied. The HMAC key never enters the
ledger.

Reservation is atomic. The guard creates `<ledger>.lock` with
`O_CREAT|O_EXCL`, then reads the ledger, checks `permit_id`/`nonce`, and appends
the `permit-use` row while still holding the lock. A second process either
fails to create the lock or, after the first releases it, sees the consumed row
and denies; two processes cannot both claim one permit. A stale lock left by a
crashed process denies until a human proves no cleanup is running and removes
it; the guard never steals a lock automatically. A crashed holder burns the
permit, which is the safe direction. A denied or dry-run attempt does not
consume the permit. The ledger's integrity is one layer; the project cleanup
ledger and external evidence ledger remain the independent records.

## Checkout binding, replacement and retention

The permit is bound to one absolute checkout through the signed
`scope.checkout`. Both the guard and the hook resolve a relative `--permit`
and `--config` against `--checkout`; the hook additionally requires those
paths to stay inside the checkout and, when the checkout contains
`tools/resource_audit/cleanup_hook.py`, requires the running hook to be that
file. A permit issued for another checkout denies.

Immediately before execution both layers re-read the target inventory and
compare exact identities. The permitted container or volume ID must still exist
with the same name, labels and status; a same-name container replaced by a new
ID, a volume whose identity changed, or any target row whose identity hash
changed denies. The executor is not called when the object changed. If two
inventory rows share an ID or a kind and name, a replacement cannot be
distinguished: the call is denied and every object is retained. An unreadable
pre-execution re-read also denies and retains rather than proceeding on a guess.

## R3: review dates and the external evidence ledger

A label-only exception is always `UNKNOWN` and retained; a review date
schedules a review, it never authorizes deletion. A missing or unparseable
`Review date` is an explicit retention reason: the resource stays retained and
the row cannot be treated as reviewed until the date is recorded. A due review
date adds a review reason and still does not authorize deletion.

The source-library evidence ledger is external to the repository, and the
evidence custodian supplies exactly one pointer (an absolute path or an HTTPS
URL plus a `sha256:` digest) or records it as unverified. An absent,
malformed or relative pointer, a missing digest or an unnamed custodian is
recorded as `unverified`, never silently accepted. `closeout_review.py` is the
read-only check:

```text
python tools/resource_audit/closeout_review.py --state <local-resources.json> \
  --repository-root <absolute-checkout> [--today YYYY-MM-DD]
```

`--repository-root` is required: an absolute pointer that resolves inside the
checkout, or a relative pointer that resolves inside it, is `unverified`, so a
lane cannot cite a file it controls as external evidence. It returns `0` only
when every label-only exception has a usable review date and a supplied
external-ledger pointer; otherwise it returns `2`. It never
reads or writes Docker and never edits project-state.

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
   immutable comment URL that records the approval. The coordinator runs
   `permit` with the coordinator-only seed file (`--signing-key-file`); the
   permit gets a unique nonce, `one_use: true`, `created_at`, an expiry and
   the Ed25519 signature over the exact operation. `permit` refuses to write a
   permit whose key is not in the coordinator trust store. Paste the canonical
   `AEGIS-CLEANUP-PERMIT` binding block it prints into that comment exactly
   once; the verifier parses the fetched body and requires an exact match.
3. Stop with volumes preserved: `supabase stop --project-id
   waypoint-pm-563-p16qa` (no `--no-backup`), through `run`; the trust store
   and state root are fixed, and neither is passed on the command line.
4. Only for a separately approved volume deletion, issue a second permit with
   `--volumes` and the exact volume IDs; `run` with
   `supabase stop --project-id waypoint-pm-563-p16qa --no-backup`, or
   `docker volume rm <exact-id>...`.
5. Keep the shared ledger and the `before.json`/`after.json` snapshots as the
   proof, and record the external evidence-ledger pointer or mark it
   unverified.

## Docker plan v2 decisions (D1-D7)

The plan v2 decisions and how cleanup resolves each (including R1, R2 and R3),
current through cleanup v5.7, are recorded in
[Docker plan v2 decisions D1-D7 and how cleanup resolves them (current through
cleanup v5.7)](../../docs/design/cleanup-v5-d1-d7-mapping.md).

## Validation

```text
python -m unittest discover -s tools/resource_audit/tests -p 'test_*.py' -v
python -P -B scripts/validate-skills.py
```

The suite is 301 tests (157 guard + 84 hook + 35 signing + 25 closeout). It
covers the seven guard acceptance cases, the three-required-label rule (full
labels owned; project+lane, missing owner and missing item UNKNOWN with cleanup
denied and no execution), unlabelled rows retained as UNKNOWN,
foreign/unknown/shared/changed fixtures, hard denials, permit expiry, RFC 8032
Ed25519 vectors and trust-store rules (role, status, fingerprint, duplicate and
empty stores), the coordinator signature over every signed field including
resource order, scope, expiry and nonce, unregistered/unsigned/tampered permits
denied before fetch and inventory, the real GitHub issue-comment payload shape
(no `repository_url`; exact fixture accepted once the binding body is
supplied), the comment-body binding (valid block allows; missing/empty body,
missing block, duplicate block, placeholder, unparseable block, wrong
`permit_id`/`target`/`resources`/`volumes` and reversed resource order deny
before inventory and execution; the hook delegates to the same verifier), the
shared trusted ledger (checkout-local, redirected, symlinked, relative and
overlapping roots denied; second use and reused nonce denied; a held lock; the
replay check under the lock; one winner for two threads and for two separate
checkout processes), checkout binding from a different working directory,
object replacement (same name different ID, a volume re-created with the same
name and labels but a different `docker volume inspect` `CreatedAt`, and an
ambiguous duplicate identity retained), the fixed trust anchor (caller-,
environment- and CLI-selected stores refused; absent and lane-created defaults
denied; Windows SID/ACL and POSIX uid/mode checks), the fixed state root
(alternate roots and environment roots refused) and the ledger anchor
(truncating the last permit-use row detected; replay after truncation denied;
an anchor copied from another ledger denied; one winner for concurrent
reservations), R3 review-date retention and external-ledger pointer containment
(absolute and relative pointers inside the repository are unverified), and the
guard CLI. It also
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
The v5.5 tests add the external anchor location, state-root/ledger/anchor ACL
denial, rollback and delete-both denial, a 70-row anchor migration, a crash
after the claim, the permit-time volume identity and first-inventory
replacement denial, the full inspect-shape identity, UNC/device/8.3/junction
evidence-pointer aliases, repository-root existence, a due review date making
`ok` false, a real-path coordinator-owned ACL acceptance test, a real-path
lane-owned denial, NULL DACL and bounded root/delete-child checks, anchor-key
creation order and read privacy,
a trust-store symlink, the restored signature-before-inventory-and-fetch test
and the restored inside-checkout store test. The v5.6 tests add
duplicate-normalized-key rejection for `resource_identities` and
`resource_kinds` (including a real Ed25519 permit whose signature verifies over
the collapsed map), the POSIX delete-child mode policy, NULL-DACL and
inherit-only parent handling, and `migrate-ledger --dry-run` exit parity with
the real run. The hook tests inject fake inventory rows and permit fixtures; no
test starts Docker or Supabase.

## Limits

- The inventory runner uses `docker ps -a` and `docker volume ls`; a host
  without Docker cannot produce a permit-grade inventory.
- A name that carries the prefix, lane and target is not an ownership proof.
  A row with no `aegis.*` label, or missing any of `aegis.project`,
  `aegis.item` and `aegis.owner`, is `UNKNOWN` and retained; there is no
  deletable `cli-named` fallback.
- **The signature is the authorization; GitHub is provenance.** The permit's
  Ed25519 signature is verified first against the coordinator trust store. The
  GitHub issue comment (`repos/<owner>/<repo>/issues/comments/<id>`) is then
  read through the fields the real payload contains: `id`, `user.login`,
  `html_url`, `issue_url` and `body`. `repository_url` is not required; a
  present value must match. The body must contain exactly one canonical
  `AEGIS-CLEANUP-PERMIT` binding block whose `permit_id`, `target`, exact
  resource list in permit order and `volumes` equal the permit's; missing,
  duplicate, placeholder, unparseable or mismatched blocks deny. The host must
  reach `api.github.com`; an offline or rate-limited fetch denies by design. A
  GitHub token (`GITHUB_TOKEN` or `GH_TOKEN`) is used when present and is not
  required for a public repository. All tests inject a fake fetcher or the
  captured real response fixture and make no network call.
- **The coordinator key is the new boundary.** The guard ships a self-contained,
  RFC 8032-verified Ed25519 implementation in `cleanup_signing.py`; it adds no
  third-party dependency, so there is no package to install or pin on a lane
  host. The private seed is coordinator-only and must be provisioned outside
  lane access (the CLI refuses a group/world-readable seed on POSIX and never
  prints the seed). The trust store is re-read on every check, so removing an
  entry revokes that key. Key generation, distribution, rotation, backup and
  the ACL that makes the trust store and state root coordinator-controlled are
  deployment responsibilities, not properties this code can prove. A stolen
  coordinator seed is the new compromise boundary; losing every copy makes new
  permits impossible until a new key is generated and trusted.
- **The state root and the anchor rely on coordinator-provisioned filesystem
  controls, and the guard does not create those paths.** The ledger path and the
  trust-store path are fixed outside every checkout and cannot be redirected into
  a checkout. The hash chain detects an edited or reordered row. The HMAC anchor
  now lives in a separate fixed coordinator directory
  (`%PROGRAMDATA%\Aegis\cleanup-anchors` or `/etc/aegis/cleanup-anchors`),
  not beside the ledger. The guard checks the fixed coordinator root
  (`%PROGRAMDATA%\Aegis`, `/etc/aegis`, `/var/lib/aegis`) and every
  descendant it uses: the state root, the anchor directory, the anchor file, the
  trust store and the anchor key. A lane-writable root or descendant, a NULL
  DACL, a lane write/delete ACE, a non-coordinator read ACE or mode on the anchor
  key, and a symlink all deny. It checks only the root's immediate parent, and
  only for an effective `FILE_DELETE_CHILD` grant: a NULL DACL on that parent
  denies, while an inherit-only ACE (which applies to children, not to the
  parent itself) or an audit/alarm ACE (which grants no access) is not a grant.
  `C:\`, `C:\ProgramData`, `/etc` and `/var/lib` are OS-owned deployment
  anchors and are **not** required to be coordinator-owned. **Residual parent-write risk:** a principal that can write
  the root's parent can create new entries there, or race provisioning before
  the root has its explicit owner and DACL; it cannot delete or rename a
  properly provisioned root unless that parent's DACL grants it
  `FILE_DELETE_CHILD`, which the guard checks. Run the guard as the elevated
  coordinator account; a principal that can rewrite the root's own owner or DACL
  is the coordinator and is outside the enforced threat model. The anchor is
  initialized once by `migrate-ledger`; implicit genesis creation is disabled,
  so deleting both the ledger and its anchor denies instead of resetting one-use
  history. The guard process must be able to read the key and write the anchor
  directory without making either lane-readable; provision the paths with the
  commands below and run the guard under the coordinator account. The project
  cleanup ledger, the external evidence ledger and the closeout review remain the
  independent records. The claim is appended under an `O_CREAT|O_EXCL` lock
  before execution, so a crash after the claim burns the permit rather than
  allowing a retry. A stale lock denies until a human removes it; that is a
  deliberate fail-closed availability cost, not a silent lock steal. Two
  checkouts addressing the same resources share the ledger and lock, so exactly
  one reservation succeeds.

  **Provisioning commands (run as an elevated/SYSTEM coordinator, not a lane).**
  Windows PowerShell (`$root` is the fixed coordinator root):

  ```powershell
  $root = 'C:\ProgramData\Aegis'
  New-Item -ItemType Directory -Force "$root\cleanup-state", "$root\cleanup-anchors"
  icacls $root /inheritance:r /grant:r "BUILTIN\Administrators:(OI)(CI)F" "NT AUTHORITY\SYSTEM:(OI)(CI)F"
  icacls "$root\cleanup-state" /inheritance:r /grant:r "BUILTIN\Administrators:(OI)(CI)F" "NT AUTHORITY\SYSTEM:(OI)(CI)F"
  icacls "$root\cleanup-anchors" /inheritance:r /grant:r "BUILTIN\Administrators:(OI)(CI)F" "NT AUTHORITY\SYSTEM:(OI)(CI)F"
  icacls $root /setowner "BUILTIN\Administrators"
  icacls "$root\cleanup-state" /setowner "BUILTIN\Administrators"
  icacls "$root\cleanup-anchors" /setowner "BUILTIN\Administrators"
  python tools/resource_audit/cleanup_signing.py generate --seed-file "$root\coordinator-seed.json" --trust-store "$root\coordinator-keys.json"
  icacls "$root\coordinator-seed.json" /inheritance:r /grant:r "BUILTIN\Administrators:F" "NT AUTHORITY\SYSTEM:F"
  icacls "$root\coordinator-keys.json" /inheritance:r /grant:r "BUILTIN\Administrators:F" "NT AUTHORITY\SYSTEM:F"
  icacls "$root\coordinator-seed.json" /setowner "BUILTIN\Administrators"
  icacls "$root\coordinator-keys.json" /setowner "BUILTIN\Administrators"
  python -c "import os; open(r'$root\cleanup-ledger-anchor.key', 'w').write(os.urandom(32).hex())"
  icacls "$root\cleanup-ledger-anchor.key" /inheritance:r /grant:r "BUILTIN\Administrators:F" "NT AUTHORITY\SYSTEM:F"
  icacls "$root\cleanup-ledger-anchor.key" /setowner "BUILTIN\Administrators"
  ```

  POSIX:

  ```sh
  sudo install -d -o root -g root -m 0755 /var/lib/aegis
  sudo install -d -o root -g root -m 0700 /etc/aegis /etc/aegis/cleanup-anchors /var/lib/aegis/cleanup-state
  sudo sh -c 'umask 077; od -An -N32 -tx1 /dev/urandom | tr -d " \n" > /etc/aegis/cleanup-ledger-anchor.key'
  sudo chown root:root /etc/aegis/cleanup-ledger-anchor.key
  sudo chmod 600 /etc/aegis/cleanup-ledger-anchor.key
  sudo python3 tools/resource_audit/cleanup_signing.py generate --seed-file /etc/aegis/coordinator-seed.json --trust-store /etc/aegis/coordinator-keys.json
  ```

  On Windows, the owner must be Administrators or SYSTEM. A normal
  administrator's own file is owned by that user's SID, which the guard refuses;
  `icacls /setowner` needs an elevated token with SeRestorePrivilege (a filtered
  administrator receives "This security ID may not be assigned as the owner of
  this object"). This host's filtered agent token cannot set that owner, so the
  suite's real-path positive test supplies the test account's SID as the
  coordinator identity while still exercising a real temporary root, a real
  DACL, the real descriptor parser and the real bounded check; the production
  owner policy is proved by the pure `coordinator_acl_errors` test plus a
  real-path lane-owned negative. It is not a claim of a live owner change on
  this host.
- **R3 retention is a checked record, not deletion authority.** A label-only
  exception is always `UNKNOWN` and retained; a missing review date is an
  explicit retention reason, and an absent or malformed external-evidence
  pointer is recorded as unverified. `closeout_review.py` checks a JSON excerpt;
  it does not parse `docs/project-state.md`, read the external ledger or verify
  its digest against the file. The result records
  `verification: "form-only"` and `content_verified: false`, so "supplied" never
  means the digest or content was checked (M2-2 documented residual). A UNC or
  network alias, a Windows device path, an 8.3 short-name component, an absolute
  pointer inside the checkout, and a missing or non-directory
  `--repository-root` are all `unverified`. `ok` is false when any review date is
  missing **or due**, so it means "record complete and review current", not
  "deletion permitted". The evidence custodian still supplies the real pointer
  and the closeout still performs the human audit.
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
