# Aegis Guard v1

Aegis Guard is a local, fail-closed policy check for one proposed coding-agent
tool call, plus a session check for a repository's Aegis adoption files. It is
standard library only and runs on Python 3.14. It reads a JSON policy and a
repository path, writes one JSON decision to standard output, and never
executes the proposed tool call, starts a shell, opens a network connection, or
writes to the repository.

**No host hook is installed by this package, and no enforcement is claimed.**
Aegis Guard is a command. It constrains an agent only when a host adapter calls
it before acting and blocks on a non-zero exit code.

Bash is denied by default; only exact `bash_allowlist` entries pass. Builds
require an external sandbox. This is L2 only: a local policy check, not
containment.

The user guide, including the host status matrix, is
[`docs/aegis-enforcement/README.md`](../../docs/aegis-enforcement/README.md).

## Invocation

Run from the Aegis checkout root. The current directory is not used for path
containment; the explicit repository and policy arguments are.

```bash
python -m tools.aegis_guard --version
python -m tools.aegis_guard check --policy POLICY.json --repo REPO --tool TOOL --args-json JSON [--cwd CWD]
python -m tools.aegis_guard session --policy POLICY.json --repo REPO
```

`check` evaluates one proposed tool call. `session` requires
`.aegis/project.json` with schema `aegis.adopt/1` and every
`required_session_files` entry from the policy.

## Exit contract

| Exit | Meaning | Adapter action |
| --- | --- | --- |
| `0` | allow | Proceed only on this code. |
| `10` | deny | Block. |
| `2` | usage or argument error | Block and fix the invocation. |
| `3` | policy, environment or internal error | Block. Do not fall back to allow. |

Host adapters **must map 10 and 3 to block, never to allow**. Exit 2 is also not
an allow. Only exit 0 permits an action.

A deny or allow decision is printed as one JSON object with keys
`decision`, `reason` and `policy_sha256`; the
SHA-256 is over the exact policy bytes. Errors print one JSON object with an
`error` key to standard error and nothing to standard output.

```json
{"decision": "deny", "reason": "path denied by pattern '**/.env' for file_path: .env", "policy_sha256": "<64 lowercase hex characters>"}
```

## Policy: `aegis.policy/1`

Eight core fields are required; `bash_allowlist` is optional and
defaults to `[]`. Types are checked; unknown fields and invalid
`denied_paths` globs are errors (exit 3). The
[JSON Schema](policy.schema.json) mirrors the contract.

```json
{
  "schema": "aegis.policy/1",
  "allowed_tools": ["Read", "Write", "Bash", "NotebookEdit"],
  "denied_tools": ["WebFetch"],
  "allowed_roots": ["."],
  "denied_paths": [],
  "deny_outside_repo": true,
  "network_commands": [],
  "required_session_files": [".aegis/SESSION.md"],
  "bash_allowlist": ["git status", "python -m unittest"]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `schema` | string | Exactly `aegis.policy/1`. |
| `allowed_tools` | string array | Exact, case-sensitive tool allow-list. An unlisted tool is denied. An empty list denies every tool. |
| `denied_tools` | string array | Exact, case-sensitive deny-list. A deny wins over the allow-list. |
| `allowed_roots` | string array | Path roots for `path`, `file_path` and `notebook_path` arguments. Relative entries resolve against the repository. An empty list denies every path argument. |
| `denied_paths` | string array | Additional glob deny patterns. A pattern without `/` matches any path component; a trailing `/**` also matches its directory. Matching is case-insensitive. Invalid globs exit 3. |
| `deny_outside_repo` | boolean | Boolean declaration. v1 always requires a path to be inside both an allowed root and the repository; `false` is accepted but does not disable containment. |
| `network_commands` | string array | Additional tokens or token phrases to reject. Built-in program basenames and subcommand rules are always enforced. |
| `required_session_files` | string array | Repository-relative files required by `session`, in addition to `.aegis/project.json`. Absolute paths and `..` are policy errors. |
| `bash_allowlist` | string array | Optional exact Bash command allow-list, default `[]`. Bash is denied unless the command token list exactly equals an entry; no prefix or fnmatch matching. |

Built-in secret patterns are always enforced in addition to
`denied_paths`: `.env`, `.env.*`, `.envrc`, `.envrc.*`,
`.ssh/**`, `.aws/**`, `.gnupg/**`, `.git-credentials`,
`id_rsa*`, `*.pem`, `*.key`,
`secrets/**` and `credentials*`. They are one list,
`tools/aegis_guard/default-denied-paths.txt`; the JSON guard and both hook
ports read that same file, and the current 13 entries are exercised by the
floor tests. A new entry is not universally proven: the JSON guard accepts
whitespace-free patterns that the ports refuse, while an unsupported floor
entry is a named error in the ports (never a silent non-match). No test adds
one entry and verifies all three layers (UNTESTED). Built-in
network rules are always enforced in addition to `network_commands`: the
program basenames
`curl`, `wget`, `Invoke-WebRequest`, `Invoke-RestMethod`, `ssh`,
`scp` and `sftp`; and the subcommand patterns `git push`, `git fetch`,
`git clone`, `npm publish`, `npx publish`, `pip install`, `pip3 install`
and `uv pip install`.
The floor is deliberately **secrets-only**. It does not contain `.aegis/` or
either `.claude` settings file: those are supplied by policy, not by the floor.
The adapter default policy (`DEFAULT_POLICY` in `tools/aegis_claude/cli.py`;
see the [adapter README](../aegis_claude/README.md)) lists
`**/.aegis/**`, `**/.claude/settings.json` and
`**/.claude/settings.local.json` in `denied_paths`. **A custom policy must
preserve those three protections; the adapter default does that with the three
`denied_paths` entries above.** `install` keeps an existing policy unchanged
and never merges the default into it, so a hand-written policy that omits those
protections leaves those paths unprotected on the JSON-guard path.
The adapter default covers those two exact settings filenames; it does not
cover every `settings*.json` name.

The table separates the mechanisms. `Yes` means the mechanism protects the
path; `No` means it does not. The `ps1` and `sh` rows describe each port
after an operator registers it; the adapter's `install` registers neither.

| Mechanism | `.aegis/**` | `.claude/settings.json` | `.claude/settings.local.json` | Other `settings*.json` | Where protection comes from |
| --- | --- | --- | --- | --- | --- |
| installed policy (adapter default) | Yes | Yes | Yes | No | `DEFAULT_POLICY` in the adapter CLI (`denied_paths`); `install` writes it only when no policy exists. |
| custom policy | Only if preserved | Only if preserved | Only if preserved | Only if a matching pattern is added | The policy's own `denied_paths`; `install` keeps an existing policy unchanged. |
| guard floor (JSON guard) | No | No | No | No | Built-in `DEFAULT_DENIED_PATHS`, always enforced; secrets-only. |
| ps1 port | Yes | Yes | Yes | Yes | Fixed `protect-path` constants in the generated line file (normally `.aegis/policy.lines`) plus the shared built-in floor, when the port is registered. |
| sh port | Yes | Yes | Yes | Yes | The same fixed constants, generated line file and shared built-in floor as the `ps1` port. |

The `ps1` and `sh` ports cover more than the JSON-guard path: their fixed
constants protect all four columns, including when a custom policy omits the
control-plane entries, and they cover every `settings*.json` name. That is a
parity gap with the JSON guard, open as item 68 (the ports' wildcard versus the
JSON guard's policy-supplied exact names). The built-in credential floor is no
longer a parity gap: all three layers read the same list (see the next
section).

Independently of the rows above, `check` always denies a path argument that
resolves to the loaded policy file itself, by path or file identity (step 4 of
`check` behavior). That protects the policy file, normally
`.aegis/policy.json`, not the rest of `.aegis/**`.

## The generated line policy: `aegis-policy-line/1`

The JSON policy above is canonical. The hook ports in
[`tools/aegis_hooks`](../aegis_hooks/README.md) do not read JSON; they read a
generated line file that carries only the three shared rules. It is a
projection, not a second source of truth, and it is never hand-edited. Only
`bash_allowlist` is projected from the JSON, plus the fixed constants; the
other policy fields are deliberately not in the line file.
`tools/aegis_guard/line_policy.py` is the only generator and parser, and the
adapter's `install` (see the [adapter README](../aegis_claude/README.md)) is
the only writer.

```text
aegis-policy-line/1
protect-path .aegis/
protect-path .claude/settings*.json
protect-path .env
allow-bash git status
allow-bash python -m unittest
```

The generated file is exactly the version line, the three fixed `protect-path`
lines in that order, and one `allow-bash` line for each `bash_allowlist` entry
in JSON order. The version line is the line grammar's own
`aegis-policy-line/1` token, not a copy of the JSON `schema` field. The three
`protect-path` values are the only accepted values; all three are required
exactly once, and a missing, duplicate or different value is an error.

`allow-bash` keeps the command text verbatim after the single delimiter space:
no trimming, unquoting, case folding or shell tokenisation. `#` in column one
starts a comment; a `#` in a value is literal text. The file is UTF-8
without BOM, LF only, ends with LF, has no blank lines and no unknown
directives, and has no control characters in a value. An empty `allow-bash`
value is an error. Duplicate `allow-bash` entries are kept in order.

The generated line file does not carry the built-in credential floor. The
floor is `tools/aegis_guard/default-denied-paths.txt`: one glob per line,
LF only, read by the JSON guard (as `DEFAULT_DENIED_PATHS`) and by both ports.
The ports implement `**/<name>` as the final component, `**/<name>/**` as any
path component, and a bare `<name>` as any component; a line in any other form
is a named error, never a silent non-match. The current 13-entry floor has no
bare `<name>` entry, and no test constructs one, so the bare form is UNTESTED.
The only malformed floor form tested is `**/a/b/c`
(`test_unsupported_floor_entry_blocks`); `test_missing_floor_file_blocks`
covers the missing file. Empty, uppercase, interior-CR, unreadable-floor and
other malformed forms are UNTESTED.

`line_policy.render` refuses an entry it cannot represent (empty, non-string,
control character, or not encodable as UTF-8) with a `ProjectionError` naming
the entry index, and the code point when there is one; no line file is written.
`line_policy.parse` enforces the same grammar, and `line_policy.digest` is the
SHA-256 over the exact line-file bytes that the ports report as `policy_sha256`.
The module also holds the reference `decide` oracle used by the port tests.
The Python guard stays JSON-only: `tools/aegis_guard/cli.py` does not import
`line_policy`, and a static test asserts that.

To change the line file, edit `bash_allowlist` in the JSON policy and re-run
the adapter's `install`; an edit to the generated file is overwritten and
does not change the policy.

## `check` behavior

1. Load and validate the policy; missing or malformed policy exits 3.
2. Deny a tool in `denied_tools` or not in `allowed_tools`.
3. For `path`, `file_path` and `notebook_path`,
   reject traversal and UNC/device/drive-relative paths, resolve against
   `--cwd` (default: the repository), then require the result inside
   both the repository and an allowed root. Symlinks and junctions are resolved
   before containment, so an escape is denied. Case is folded for Windows
   containment. `Grep` and `Glob` must carry an explicit, non-empty
   `path`; a missing or empty path is denied, and no repository-root default
   is applied. The default Claude adapter allow-list does not include either
   tool; the rule applies when a custom policy enables them.
4. Always deny a path argument that resolves exactly to the loaded policy
   file, compared case-insensitively, or whose file identity
   (`st_dev`, `st_ino`) equals the policy file's identity. The identity check
   denies a hard link to the policy at another path. This runs before
   repository and allowed-root containment, so the policy file is protected
   regardless of where it lives and regardless of `allowed_tools`,
   `allowed_roots` or `denied_paths`.
5. Reject a built-in secret path or a `denied_paths` match. For `Write`,
   `Edit`, `MultiEdit` and `NotebookEdit`, also deny a target whose regular
   file, or whose Windows alternate-data-stream base, has a link count greater
   than one: a hard link is not a reparse point, so path containment cannot
   see that a write through it also changes the file outside the repository.
   The stream spelling is folded to its base first, so `name:newstream` and
   `name::$DATA` are refused on a hard-linked base even when the stream does
   not exist yet. This is deliberately fail-closed; a legitimate in-repo hard
   link must be replaced with a regular file before it can be written.
6. For a `command` argument, first deny shell syntax: `;`,
   `&`, `|`, `<`, `>`, `(`,
   `)`, `$(`, backtick or newline. Then deny backslash,
   single quote, double quote or dollar sign. This blocks `g\it`,
   `'pu'sh`, `$'...'` and ${IFS}. Bash commands with
   Windows backslash paths or quoted arguments are denied; use
   `Read`/`Write` path arguments for paths. Commands that
   pass are tokenized with `shlex.split(posix=False)`.
7. For Bash, the allowlist is the primary gate: allow only when the command
   token list exactly equals an entry in `bash_allowlist`. A missing
   or empty allowlist denies every Bash command; no prefix or fnmatch matching
   is used. Shell/network heuristics remain defense-in-depth and can deny an
   allowlisted command.

Bash is denied by default. A build or other side-effecting run requires an
external OS or container sandbox. This is **L2 only**: a local policy check,
not containment.

Only top-level argument keys are inspected. A tool that carries a path or
command in a nested structure is not path-checked by this version. For
`Grep` and `Glob`, the named `path` is checked, not the files a recursive
search would reach: an explicit path that is the repository root or an ancestor
of a denied directory can still traverse denied descendants. The guard does not
enumerate results or inspect `pattern`/`glob` content. This residual
parent-path traversal is reported, not addressed by a heuristic.

## Tests

```bash
python -m unittest discover -s tools/aegis_guard/tests -v
```

The suite is standard library only and makes no network call. It covers Bash
default-deny and exact allowlist matching, shell syntax and wrapper denial,
backslash/quote/dollar escapes and concatenation, redirects and parentheses,
non-adjacent subcommands, every built-in secret pattern including `.envrc`,
invalid `denied_paths` globs, and the path/session rules. The Claude
adapter suite additionally covers the explicit-path requirement for `Grep` and
`Glob`. One Windows-only fixture
creates a junction with `cmd /c mklink /J` to prove the escape is denied. The
guard itself imports no `subprocess`, `socket` or HTTP client. This README
does not claim a green run of every test on every host at this repair head;
measured per-revision results and their limits are in the
[WS3 Stage C design note §11.6](../../docs/design/ws3-stage-c-entry-delta-v1.md).

## Limits

Aegis Guard does not provide an OS sandbox, process containment, host
interception, secret detection inside file contents, or a guarantee that a host
honours its exit code. Bash is denied by default and only exact allowlist
entries pass. The allowlist binds command text, not executable identity, PATH,
environment, shell functions, or program behavior: an allowlisted `npm test`
or `python script.py` can still run arbitrary or network code, and an
allowlisted name can resolve to a different binary. Builds require an external
OS or container sandbox. This is L2 only: a local policy check, not
containment. It is one policy layer, useful only when an adapter invokes it and
blocks on 10, 3, 2 and every other non-zero result. Policy-file protection uses
the resolved case-folded path and the file's st_dev/st_ino identity; a
pre-existing hard link at a different path is denied. Write, Edit, MultiEdit
and NotebookEdit also refuse a write target with more than one hard link,
including a Windows stream spelling whose folded base is hard-linked, so an
in-repo hard link cannot carry a write to an outside inode. A
legitimate hard-linked file inside the repository is therefore refused for
writes and must be replaced with a regular file. Residual short-name/path
alias risks require the external sandbox. Host status and evidence
are in the [user guide](../../docs/aegis-enforcement/README.md).
