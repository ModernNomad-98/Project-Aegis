# Aegis hook ports: `aegis-policy-line/1`

`aegis_guard.ps1` and `aegis_guard.sh` are hook entry points for the generated
line policy. They implement the three shared rules only:

1. deny path-bearing calls that resolve to `.aegis/`,
   `.claude/settings*.json` or `.env`, or to the built-in credential floor
   (`tools/aegis_guard/default-denied-paths.txt`, shared with the JSON guard);
2. allow `Bash` only when the exact command text equals an `allow-bash` line;
3. deny `git push` and `git merge` regardless of the allow list.

The Python guard in [`tools/aegis_guard`](../aegis_guard/README.md) keeps the
full JSON policy. These ports are the narrower predicate described in that
README's generated-line-policy section.

The ports are opt-in. The adapter's `install` generates
`<repo>/.aegis/policy.lines` and registers **its own** `PreToolUse` command,
which names `tools.aegis_claude.hook`; it does **not** register either port, and
`uninstall` removes only commands naming that adapter module. Registering a port
is a separate manual settings edit, shown below. No host integration for the
ports is claimed by this package.

This is L2 only: a local policy check, not an operating-system sandbox and not
containment.

## Prerequisites

### Windows: PowerShell 7.3

PowerShell 7.3 or newer (`pwsh`) is required. Windows PowerShell 5.1 is what
ships with Windows. The `.ps1` port has no 5.1 code path. A missing `pwsh`
must fail with a named message, and the port must never silently fall back to
5.1. No test in this tree exercises an absent `pwsh` or a run under Windows
PowerShell 5.1; that behaviour is UNTESTED. Register the `pwsh` command shown
below; do not register `powershell.exe`.

PowerShell 7.0-7.2 are refused at startup with the JSON error contract and
exit 2: their `ConvertFrom-Json -AsHashtable` key lookup is case-insensitive,
so a key such as `FILE_PATH` can be read as `file_path` and a case-variant
duplicate can shadow the real value. PowerShell 7.3 made the lookup ordinal.
The script keeps `#Requires -Version 7.0` only so this refusal can use the
contract exit code; `#Requires -Version 7.3` would exit 1.

The port uses `fsutil file queryfileid` to identify an existing file. It runs
after the hook payload is read, because `fsutil` consumes a redirected standard
input handle. If identity cannot be established, the port refuses path-bearing
requests; see [Limits](#limits).

### POSIX: `sh`

Run the `.sh` port with `/bin/sh`; it uses POSIX shell syntax plus text tools
(`awk`, `sed`, `od`, `mktemp`, `head`, `tail`, `wc`, `tr`). GNU coreutils
supplies the preferred `stat -c '%d:%i'` and `sha256sum`. No test in the tree
invokes `dash` by name and no result is claimed for `dash`; the suite's `.sh`
runs use whatever `sh` is on the host's PATH.

BSD/macOS spellings are present in the code as fallbacks: `stat -f '%d:%i'`;
`shasum -a 256` or `openssl dgst -sha256` when `sha256sum` is absent; and
`realpath` with GNU `-e`/`-m` when available, otherwise plain `realpath` and
`cd` plus `pwd -P`. There is no macOS CI lane. No test selects the non-GNU
`REALPATH_GNU=0` branch: the fake `realpath` wrappers satisfy the GNU `-e`/`-m`
probes. The BSD/macOS fallbacks are therefore UNTESTED. This README does not
claim macOS support. UTF-8 validation is a strict byte state machine over
`od`, so it neither requires `iconv` nor inherits a conversion library's
acceptance of obsolete five-byte, overlong or surrogate forms.

## Registration

The host sends one `PreToolUse` JSON object on standard input. The object is
`hook_event_name`, `tool_name`, `tool_input` and optional `cwd`; it is read
once, capped at 8 MiB. Empty input, malformed JSON, a non-object root, NUL
(raw or a decoded U+0000 in any key or string value), invalid UTF-8 or an
oversized body exits 2 with an error object. Both ports reject invalid UTF-8
unconditionally; the `.sh` validator does not use `iconv`.

The port needs both of these arguments:

- `--lines <path>`: the generated line file, normally
  `<repo>/.aegis/policy.lines`;
- `--repo <path>`: the repository root.

Both are required, and an unknown argument exits 2. `cwd` is optional; when it
is absent, null or empty it defaults to `--repo`, and a relative value is
resolved against the repository. A relative `cwd` is exercised by
`test_backslash_cwd_components_are_normalized`; no test omits `cwd` or passes
null/empty, so that default is UNTESTED. The event must be `PreToolUse`,
`preToolUse` or `BeforeTool`; any other event, including `SessionStart`, exits 2
because the ports do not implement the session marker.

Generate the line file with the adapter's `install` first (see the
[adapter README](../aegis_claude/README.md)), then add a `PreToolUse` group with
matcher `.*` to `<repo>/.claude/settings.json`. Windows:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": ".*",
        "hooks": [
          {
            "type": "command",
            "command": "pwsh -NoProfile -NonInteractive -File \"<aegis>/tools/aegis_hooks/aegis_guard.ps1\" --lines \"<repo>/.aegis/policy.lines\" --repo \"<repo>\""
          }
        ]
      }
    ]
  }
}
```

POSIX uses the same group with this command:

```text
sh "<aegis>/tools/aegis_hooks/aegis_guard.sh" --lines "<repo>/.aegis/policy.lines" --repo "<repo>"
```

`install` does not write either hook. The snippet is the registration contract:
the port is not invoked until an operator adds it. A registration that cannot
find `pwsh` or `sh` fails with a named command-not-found error; it does not fall
back to another interpreter. This is host-launcher behaviour and no test in
this tree exercises it (UNTESTED).

## Exit codes and JSON

| Exit | Meaning |
| --- | --- |
| `0` | allow; exactly one decision object on stdout and one LF, nothing on stderr |
| `2` | block; a deny decision object on stdout, or an error object on stderr |

On a supported interpreter, no other exit code is emitted. A host must block on
every non-zero result; only exit 0 permits the tool call. The ports use 0/2
rather than the Python guard's 10/3 because a host may treat 10 or 3 as a
non-blocking error, and the richer answer is in the decision object.

A decision is exactly one JSON object and one LF on stdout:

```json
{"decision":"allow","reason":"allowed by the line policy","policy_sha256":"<64 lowercase hex>"}
```

```json
{"decision":"deny","reason":"protected path '.env' for file_path: .env","policy_sha256":"<64 lowercase hex>"}
```

An error is exactly one JSON object and one LF on stderr, with nothing on
stdout:

```json
{"error":"aegis_guard: line policy not found: <path>"}
```

`policy_sha256` is SHA-256 over the exact bytes of the line file, not over the
JSON policy.

## Behavior

For a path argument (`path`, `file_path` or `notebook_path`) the port resolves
the target before matching: the `.ps1` port uses `GetFullPath` and follows
reparse points with `ResolveLinkTarget`, and the `.sh` port uses `realpath`.
The protected constants are exactly `.aegis/`, `.claude/settings*.json` and
`.env`; `.env` covers the recorded four-pattern
subset (`**/.env`, `**/.env.*`, `**/.envrc`, `**/.envrc.*`) on the final
component. Rule 1 also applies the built-in credential floor from
`tools/aegis_guard/default-denied-paths.txt`, the same list the JSON guard
loads: `.ssh/**`, `.aws/**`, `.gnupg/**`, `.git-credentials`, `id_rsa*`,
`*.pem`, `*.key`, `secrets/**` and `credentials*`. The active line file is also
protected by resolved path and, when available, by host file identity, so a
hard link or an alias cannot rewrite it through the guard.

For `Bash`, the allow-list comparison is exact text: the command must equal an
`allow-bash` value, and that comparison does not tokenize, trim, unquote or
glob. Separately, rule 3 tokenizes the command like `shlex.split(posix=False)`
to find `git push` or `git merge`; those are denied before the allow list is
consulted, even when the exact command is listed.

The ports perform no network, commit, merge or installer action. They read
standard input, the line file and the shared protected-path floor, write only
the JSON objects above to stdout or stderr, and on POSIX spool into a private
temporary directory removed on exit. On Windows, the `.ps1` port may invoke `fsutil` for file identity.

## Limits

- **Only three rules are ported.** The ports do not implement the JSON guard's
  network, shell-metacharacter, wrapper, policy-supplied glob, session-marker or
  allowed-root checks. Rule 1 does enforce the built-in secret-path floor from
  the shared list, but a custom policy's `denied_paths` additions are not in the
  line file and are not ported. The ports read no JSON; this is source-confirmed,
  and no port test loads a custom JSON policy (UNTESTED). The Python guard can
  deny where a port allows; that asymmetry is deliberate.
- **Unreadable line-policy cases are host-conditional UNRUN.** The
  ACL-generated `d03-unreadable` case is skipped on Windows and is owned by the
  POSIX lane. On a POSIX filesystem where `chmod 000` does not deny read (for
  example 9p DrvFs without the metadata mount option), a probe marks the two
  unreadable-line-policy tests UNRUN with that filesystem reason. An ineffective
  chmod is not a pass: where the filesystem does deny the read, the tests still
  run and assert the same named `line policy unreadable` error.
- **Native per-port write denials are due at re-pin two.** The ports decide a
  proposed call; they are not the host's filesystem enforcement. This delivery
  does not contain native per-port write-denial evidence (UNTESTED).
- **macOS is not tested.** The BSD/macOS fallbacks are in the code but have
  no CI lane. No test selects the non-GNU `realpath` branch, so the BSD/macOS
  fallbacks are UNTESTED; no macOS result is claimed.
- **WSL/NTFS is not claimed.** The `.sh` port classifies a WSL host as POSIX
  unless an MSYS marker or `cygpath` is present, so it does not take the
  Windows long-name path. The independent WSL validator (comment 7703573456)
  measured 10 of 12 protected 8.3 alias spellings allowed by the `.sh` port on
  DrvFs at 28fa649d and 045fa809. WSL support is not claimed.
- **No 5.1 fallback.** Running the `.ps1` port under Windows PowerShell 5.1 is
  unsupported; it fails rather than returning a decision. There is no code path
  that falls back to 5.1. No test runs the port under Windows PowerShell 5.1
  (UNTESTED).
- **File identity refusal (both ports).** If the port cannot establish the
  identity of the active line file (`fsutil` for the `.ps1` port on Windows,
  `stat` otherwise), it refuses any request that carries `path`,
  `file_path` or `notebook_path` with this typed error object:

  ```json
  {"error":"aegis_guard: cannot establish line-policy file identity: <lines path>"}
  ```

  and exit 2. It does not decide, does not use an unresolved spelling, and does
  not fall back to a less strict check. A pathless `Bash` request is still
  decided, because a command carries no path to compare.
- **Resolution failures are errors.** A component whose resolution fails for a
  reason other than "does not exist", or a reparse point that cannot be
  followed, produces a named error and exit 2 rather than a decision about the
  unresolved spelling.
- **The line file is a snapshot.** Editing the JSON policy does not update it;
  the ports read the generated file until `install` regenerates it. A stale line
  file can keep allowing a command that was removed from the JSON. Re-run
  `install` after policy edits. No test edits the JSON policy or leaves a stale
  line file (UNTESTED).
- **This is not containment.** A port constrains a tool call only when a host
  invokes it and blocks on non-zero exit. It does not provide an OS sandbox or
  process isolation.
