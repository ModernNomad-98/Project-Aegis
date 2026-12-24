# Aegis Claude adapter v1

The Aegis Claude adapter installs two repository-local Claude Code hooks.
Every supported <code>PreToolUse</code> call first evaluates the repository's
Aegis session prerequisites and then calls
[Aegis Guard](../aegis_guard/README.md)'s per-tool check;
<code>SessionStart</code> evaluates the same session prerequisites. It is a
standard-library Python package.

**Status: L2 tool gate only. The L1 session gate is UNRUN and not achieved
on Claude Code 2.1.311.** On that host, a <code>SessionStart</code> hook exiting
<code>2</code> did not block the session; the session continued without
<code>.aegis/project.json</code>. Only the <code>PreToolUse</code> L2 tool gate
is effective. Do not claim <code>SessionStart</code> enforcement.

This is L2 only: a local policy check, not an operating-system sandbox and not
containment. The adapter makes no network call, installs no plugin or
extension, and edits only the repository-local
<code>.claude/settings.json</code> named by <code>--repo</code>. It never reads
or writes a user-level or global Claude Code settings file.

## Status matrix

| Surface | L2 tool gate (<code>PreToolUse</code>) | L1 session gate (<code>SessionStart</code>) |
| --- | --- | --- |
| Claude CLI 2.1.311 | L2 (tool gate) | UNRUN (not achieved: exit 2 did not block) |
| Claude VS Code extension | unqualified | unqualified |

<code>L2</code> is the per-tool policy gate. <code>L1</code> is the session
gate that would block a session before any tool runs. The observed 2.1.311
session continued after the <code>SessionStart</code> hook exited
<code>2</code>, so L1 is UNRUN. The VS Code extension is unqualified in both
layers: it is not covered by this adapter and has no interception evidence.

## Commands

Run from the Aegis checkout root, or put the checkout on
<code>PYTHONPATH</code>:

~~~bash
python -m tools.aegis_claude install --repo R --aegis-path A --policy P [--force]
python -m tools.aegis_claude uninstall --repo R
python -m tools.aegis_claude doctor --repo R
python -m tools.aegis_claude --version
~~~

- <code>R</code> is the repository to protect. It must already exist.
- <code>A</code> is an Aegis checkout containing
  <code>tools/aegis_guard/__main__.py</code>. It must be outside <code>R</code>.
  <code>install</code> rejects an Aegis checkout inside the repository, using
  resolved and case-folded path comparison.
- <code>P</code> is the policy path. <code>install</code> creates a default
  policy there when the file is absent; an existing policy is never rewritten.
  A policy path ending in <code>.lines</code> (case-insensitively) is not
  supported: the generated line file would be that same path, so
  <code>install</code> refuses it as a usage error (exit <code>2</code>) and
  writes nothing. Use a JSON name such as <code>.aegis/policy.json</code>.
- <code>--force</code> replaces an existing Aegis Claude hook with the freshly
  rendered command. It never removes or rewrites a foreign hook.

<code>install</code>, <code>uninstall</code> and <code>doctor</code> exit
<code>0</code> on success, <code>1</code> on a validation or filesystem
failure, and <code>2</code> on a command-line usage error.
<code>doctor</code> exits <code>0</code> only when the configuration is valid
and the session prerequisites are satisfied. A valid configuration with a
missing or invalid session prerequisite, or one that cannot be evaluated,
exits <code>1</code>; doctor never prints a passed or ready label.

## Default policy

When <code>P</code> is absent, <code>install</code> writes this
<code>aegis.policy/1</code> object:

~~~json
{
  "schema": "aegis.policy/1",
  "allowed_tools": ["Read", "Write", "Edit"],
  "denied_tools": ["WebFetch", "WebSearch", "Task"],
  "allowed_roots": ["."],
  "denied_paths": [
    "**/.aegis/**",
    "**/.claude/settings.json",
    "**/.claude/settings.local.json",
    "**/.git/**",
    "**/.env*",
    "**/.envrc*",
    "**/.ssh/**",
    "**/.aws/**",
    "**/.gnupg/**",
    "**/.git-credentials",
    "**/id_rsa*",
    "**/*.pem",
    "**/*.key",
    "**/secrets/**",
    "**/credentials*"
  ],
  "deny_outside_repo": true,
  "network_commands": [],
  "required_session_files": [".aegis/project.json"],
  "bash_allowlist": []
}
~~~

The default L2 profile allows file read, write and edit inside the repository
and nothing else. <code>Grep</code>, <code>Glob</code> and <code>Bash</code>
are absent from <code>allowed_tools</code>, so the adapter provides no search
or command execution. Builds and other side-effecting runs require an external
OS or container sandbox. The guard's built-in secret and network rules still
apply in addition to this policy. The policy format is documented in
[Aegis Guard](../aegis_guard/README.md) and its
[JSON Schema](../aegis_guard/policy.schema.json).

The first four denied patterns protect the adapter's own control surface:
<code>**/.aegis/**</code>, <code>**/.claude/settings.json</code>,
<code>**/.claude/settings.local.json</code> and <code>**/.git/**</code>. They
deny every tool path through Aegis Guard, including Read, Write and Edit, so a
tool call cannot rewrite the policy, the hooks, the session marker or Git
metadata to disarm itself. Independently of these patterns, Aegis Guard always
denies a Read, Write or Edit whose resolved path is exactly the loaded
<code>--policy</code> file, compared case-insensitively, or whose file identity
(<code>st_dev</code>, <code>st_ino</code>) matches it, which also denies a hard
link to the policy at another path, wherever that file lives. The
<code>SessionStart</code> hook and the PreToolUse session step load the policy
as configuration and read the marker directly; they do not treat either as a
tool path. The session prerequisite is separate: every
<code>required_session_files</code> entry must resolve inside the repository
and exist as a regular file. A user who needs to change the policy or settings
must edit the files outside the guarded tool call, with their own authority.

## What install writes

<code>install</code> merges two entries into
<code>R/.claude/settings.json</code>:

~~~json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "PYTHONPATH=A python -P -m tools.aegis_claude.hook --repo R --policy P"
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": ".*",
        "hooks": [
          {
            "type": "command",
            "command": "PYTHONPATH=A python -P -m tools.aegis_claude.hook --repo R --policy P"
          }
        ]
      }
    ]
  }
}
~~~

All other top-level keys, hook events, groups and commands are preserved. A
path containing whitespace is enclosed in double quotes in the generated
command. The command is otherwise the documented
<code>PYTHONPATH=&lt;A&gt; python -P -m tools.aegis_claude.hook --repo &lt;R&gt; --policy &lt;P&gt;</code>
shape.

Installation is idempotent: a second identical install makes no write and
creates no additional backup. With <code>--force</code>, only commands
containing <code>tools.aegis_claude.hook</code> are replaced; foreign hooks and
their ordering are left in place.

Line-policy handling is settled before the settings file is read. If an install
fails on settings or hook-command construction, it exits <code>1</code> with the
settings unchanged, but a policy or line file created or regenerated during
that failed attempt can remain on disk; a later install regenerates it. The
dangling-link doctor check is a POSIX symlink test on POSIX hosts and is skipped
where symlink creation is unavailable.

When an existing settings file must change, its exact previous bytes are
copied to:

~~~text
R/.aegis/backup/claude-settings.json.<UTC timestamp>
~~~

The backup is written before the merge. A failure to create it aborts the
settings write. Backups are deliberately retained after
<code>uninstall</code> so an operator can inspect or restore them manually;
<code>uninstall</code> does not overwrite current settings with a backup.

### Generated line policy

<code>install</code> is the only writer of the generated line file. It sits
beside the JSON policy with the suffix replaced by <code>.lines</code>
(<code>R/.aegis/policy.lines</code> for the default policy). On every run it
renders the file from <code>bash_allowlist</code>, writes it atomically, reads
it back, parses it and compares the projection with the JSON. Because the
suffix is replaced rather than appended, a policy path that itself ends in
<code>.lines</code> would name the line file; <code>install</code> refuses that
path with exit <code>2</code> instead of overwriting or unlinking the policy.
On Windows the final component is folded first, so trailing-dot and
trailing-space aliases such as <code>policy.lines.</code> and
<code>policy.lines </code> are refused the same way.

If the readable policy is invalid or its allow list cannot be projected,
<code>install</code> prints <code>line policy not emitted: &lt;reason&gt;</code>
to standard error, removes any stale line file, leaves the JSON and settings to
the same handling as before, and exits <code>0</code>. If that stale file
cannot be removed, <code>install</code> reports the removal detail and exits
<code>1</code> instead: a leftover line file would keep its old allow rules
active. If the line-policy module itself is unavailable, <code>install</code>
cannot render or validate the projection: it prints <code>line policy not
emitted: the line policy module is unavailable</code> and leaves any existing
line file in place rather than treating the missing generator as evidence that
the file is stale. A policy that fails the adapter's own validation is still
handled as above. A transitive import failure inside that module is not masked
this way: it stops <code>install</code> with the import error instead of
silently disabling line support. A failure while writing or validating the
generated file itself leaves the previous line file unchanged and exits
<code>1</code>: the write is validated in its temporary file before the atomic
replace, so a failed write cannot delete the last known good projection. The
line file is settled before <code>install</code> reads the settings file, so a
malformed settings file cannot leave a stale projection behind. After editing the
policy, run <code>install</code> to regenerate the pair; the hooks and
<code>uninstall</code> do not read it.

### Opt-in hook ports

The generated line file has a second consumer that this adapter does not
install: the hook ports in [`tools/aegis_hooks`](../aegis_hooks/README.md).
They evaluate the three shared rules - protected paths, the exact-command
allow list, and the unconditional `git push` / `git merge` denial - and nothing
else. <code>install</code> never registers them, and they are not part of the
<code>tools.aegis_claude.hook</code> entry this adapter writes; registering a
port is a separate manual settings edit described in that README.

Use a port only where the adapter's own hook cannot run - for example a shell
that is not Python - and treat it as a narrower predicate, not as a
replacement. The ports are L2 policy checks: not an operating-system sandbox,
and not containment.

## Hook behavior

The hook reads one JSON object from standard input. Malformed input, an
unsupported event, a missing <code>tool_name</code>, or a
<code>tool_input</code> that is not a JSON object exits <code>2</code>.

### SessionStart

The hook runs the same session evaluation as every supported
<code>PreToolUse</code>:

~~~text
python -P -m tools.aegis_guard session --policy P --repo R
~~~

with <code>PYTHONPATH=A</code>. Guard requires
<code>R/.aegis/project.json</code> to be a regular file inside <code>R</code>
containing a UTF-8 JSON object with schema <code>aegis.adopt/1</code>, and
every <code>required_session_files</code> policy entry to resolve inside
<code>R</code> and exist as a regular file. Exit <code>0</code> allows; any
other outcome, a timeout or a spawn failure prints one cause and one
<code>aegis_claude: recovery:</code> line to standard error and exits
<code>2</code>. It writes nothing to standard output.

The recovery line names one owner-run action performed outside the guarded
session. For a marker problem it prints both shell forms:
<code>PYTHONPATH=A python -P -m tools.aegis_adopt adopt --repo R --aegis-path A</code>
(POSIX) and
<code>$env:PYTHONPATH=A; python -P -m tools.aegis_adopt adopt --repo R --aegis-path A</code>
(PowerShell), either of which runs from any directory. For a missing required
file it says to restore the named file; for a policy problem it names policy
<code>P</code> and its <code>required_session_files</code> entries. The hook
never runs setup or repair.

**This hook is advisory on Claude Code 2.1.311.** A hook exit of <code>2</code>
did not stop that host from starting the session; the session continued without
<code>.aegis/project.json</code>. The adapter does not claim an L1 session
gate. Do not rely on <code>SessionStart</code> to prevent a tool call; the
<code>PreToolUse</code> L2 gate is the effective layer.

Cursor Agent sends the same hook events with camelCase names. The adapter
accepts <code>preToolUse</code> as an alias for <code>PreToolUse</code> and
<code>sessionStart</code> for <code>SessionStart</code>, so a Cursor-invoked
hook reaches the same policy check rather than being rejected as an
unsupported event. Cursor can omit <code>cwd</code> or may send an empty
string; in both cases the hook defaults to the repository root. A non-string,
non-null <code>cwd</code> (number, boolean, array or object) exits 2;
<code>null</code> is treated like an omitted <code>cwd</code>. The default is
the repository root, not the host's working directory; see the limits below.

Gemini CLI's <code>gemini hooks migrate --from-claude</code> emits a
<code>BeforeTool</code> event and Gemini-specific tool names. The adapter maps
<code>BeforeTool</code> to <code>PreToolUse</code> and maps
<code>run_shell_command</code>, <code>read_file</code>, <code>write_file</code>,
<code>replace</code>, <code>glob</code>, <code>search_file_content</code>,
<code>web_fetch</code> and <code>google_web_search</code> to the canonical Aegis
tool names before policy evaluation.

### PreToolUse

The hook first runs the session evaluation described above. Only when it
returns <code>0</code> does the hook run:

~~~text
python -P -m tools.aegis_guard check --policy P --repo R --tool tool_name \
  --args-json <tool_input as JSON> --cwd <event cwd>
~~~

with <code>PYTHONPATH=A</code>. The session evaluation is repeated on every
supported call and no result is cached. Its mapping is:

| Guard session exit | Hook exit | Meaning |
| --- | --- | --- |
| <code>0</code> | continue | Run the per-tool check. |
| <code>10</code> | <code>2</code> | Session prerequisite denied; one cause and one recovery line are printed. |
| <code>3</code> | <code>2</code> | Policy or environment error; one cause and one recovery line. |
| <code>2</code> | <code>2</code> | Guard usage error; one cause and one recovery line. |
| any other nonzero, timeout or spawn failure | <code>2</code> | Fail closed; no result becomes an allow. |

For a satisfied session the existing check mapping is unchanged:

| Aegis Guard check exit | Hook exit | Meaning |
| --- | --- | --- |
| <code>0</code> | <code>0</code> | Allow the tool call. |
| <code>10</code> | <code>2</code> | Deny. A reason is printed to standard error. |
| <code>3</code> | <code>2</code> | Policy or environment error. A reason is printed to standard error. |
| <code>2</code> | <code>2</code> | Guard usage error. A reason is printed to standard error. |
| any other nonzero | <code>2</code> | Fail closed. |

Only hook exit <code>0</code> is an allow. A session allow cannot override a
check deny. The hook never turns a guard error into an allow and never runs
the proposed tool itself.

The default policy does not allow <code>Grep</code> or <code>Glob</code>. If a
custom policy enables them, both require an explicit, non-empty
<code>path</code>. A missing <code>path</code> is denied; the guard does not
substitute the repository root. A supplied path must be inside an allowed root
and must not match a denied pattern. The guard checks that path argument only;
it does not enumerate the files a recursive search would reach from a parent
directory. See the limits below.

## Uninstall

<code>uninstall --repo R</code> loads <code>R/.claude/settings.json</code> and
removes every hook command whose text contains
<code>tools.aegis_claude.hook</code>, in any hook event. It drops a group that
becomes empty, keeps every foreign hook and top-level key, and leaves
<code>.aegis/backup/</code> untouched. A missing settings file or a repository
with no Aegis Claude hooks is a successful no-op. Malformed settings are
refused without a write.

## Doctor

<code>doctor --repo R</code> writes nothing. It checks:

- the repository and <code>.claude/settings.json</code> exist and parse;
- a <code>SessionStart</code> and a <code>PreToolUse</code> Aegis Claude hook
  are present;
- the <code>PreToolUse</code> group has matcher <code>.*</code>;
- each command names <code>tools.aegis_claude.hook</code>, passes
  <code>-P</code>, sets <code>PYTHONPATH</code>, and carries
  <code>--repo</code> and <code>--policy</code>;
- the command's repository matches <code>R</code>;
- the named Aegis checkout still has <code>tools/aegis_guard/__main__.py</code>
  and <code>tools/aegis_claude/hook.py</code>;
- the policy exists, parses, has schema <code>aegis.policy/1</code>, and
  carries the expected fields;
- when the generated line file exists, it parses and equals the projection of
  <code>bash_allowlist</code>. Pair drift is a distinct failure naming entries
  only in the line file (a removal the file still allows) and entries only in
  the JSON (an addition the file does not yet allow). An absent line file is
  information when <code>bash_allowlist</code> is empty, and a failure when it
  projects a non-empty list: the ports cannot apply a projection that is
  missing. A dangling symlink at that path is a failure, not an absent file;
  an unprojectable policy is information when no line file exists and a
  failure when one does (that file is stale).

After the configuration checks, doctor runs the same read-only Guard session
command as the hook, once, with the trusted running checkout and policy — only
when that checkout is the checkout doctor is running from and is not inside the
repository. It distinguishes three outcomes:

| State | Exit | Output |
| --- | --- | --- |
| configuration invalid | <code>1</code> | the existing <code>FAIL</code> lines and <code>configuration invalid; doctor found N problem(s)</code> |
| configuration valid; session prerequisite not satisfied or not evaluable | <code>1</code> | <code>FAIL session prerequisite...</code>, one <code>aegis_claude: recovery:</code> line and <code>configuration valid; session prerequisite not satisfied</code> |
| configuration valid; session prerequisites satisfied | <code>0</code> | <code>OK   session prerequisite: session requirements satisfied</code> and <code>configuration valid; session prerequisites satisfied</code> |

A session-runner timeout or spawn error is the not-evaluable state, never
success; doctor does not retry. It never prints <code>doctor passed</code> or
<code>ready</code>, stays read-only and never runs setup or repair. The
recovery line is the same owner-run action the hook prints, for example:

~~~text
aegis_claude: recovery: run "PYTHONPATH=A python -P -m tools.aegis_adopt adopt --repo R --aegis-path A" (POSIX) or "$env:PYTHONPATH=A; python -P -m tools.aegis_adopt adopt --repo R --aegis-path A" (PowerShell) from any directory; run it outside the guarded session (doctor never runs setup or repair)
~~~

Doctor also always prints a warning that <code>SessionStart</code> is advisory
and may be ignored, names the observed Claude Code 2.1.311 behavior, and states
that L1 is UNRUN.

Doctor evaluates every Aegis Claude hook in the settings file, for both events,
not only the first. It starts the session check only when every hook names the
checkout doctor is running from
(<code>Path(__file__).resolve().parents[2]</code>), that checkout is outside the
repository, no event has more than one Aegis hook, and every hook names the same
policy. If a hook names a repository-vendored or inside-repository checkout, an
event has several Aegis hooks, the hooks name different policies, or the running
checkout is itself inside the repository, doctor prints a
<code>FAIL session prerequisite could not be evaluated</code> line naming the
offending event and checkout (sanitized), one
<code>aegis_claude: recovery:</code> line, prints
<code>configuration valid; session prerequisite not satisfied</code> and exits
<code>1</code> without starting any session or guard process.

For any hook configuration that does not name the running checkout — mixed
external checkouts, a uniform set of hooks naming one different-but-trusted
checkout, several hooks in one event, or a policy mismatch — the recovery
installs from the trusted running checkout so every hook names it. Run it from A
and pin the interpreter to A:
<code>PYTHONPATH=A python -P -m tools.aegis_claude install --repo R --aegis-path A --policy P --force</code>
(A is the trusted checkout doctor is running from; <code>PYTHONPATH=A</code>
and <code>--aegis-path A</code> pin the install to it; <code>--force</code>
replaces the settings-named Aegis hooks), then re-run doctor. Doctor never advises
running doctor from a settings-named checkout: that would let the configuration
under test choose the validator that judges it, and moving between checkouts
would only move the mismatch back and forth. When the running checkout itself
is inside the repository, doctor never suggests installing from it (install
rejects an in-repository checkout): it directs the operator to an independently
trusted Aegis checkout outside the repository, runs the same install from that
external checkout, and re-runs doctor from it. This narrows the plan's SC-08
wording ("run the parsed checkout"): the trusted checkout is the independent
external one, never a checkout the repository can supply.

## Tests

~~~bash
python -B -m unittest discover -s tools/aegis_claude/tests -v
~~~

The suite uses temporary repositories and temporary settings files. It covers
settings merge and foreign-hook preservation, idempotence, backups, forced
replacement, the default policy, uninstall, the read-only doctor, SessionStart
presence and absence, PreToolUse allow and deny cases, including Bash, curl,
outside-repository paths, <code>.env</code>, <code>WebFetch</code>, protected
<code>.aegis</code>/<code>.claude</code>/<code>.git</code> paths, non-default
policy paths, default Grep/Glob denial, the custom-policy Grep/Glob
explicit-path rule, and hard-link identity denial, malformed and
invalid-UTF-8 stdin, missing tool fields, omitted, null, empty, relative and
non-string, non-null payload <code>cwd</code> (null is accepted as omitted),
duplicate <code>cwd</code> keys, and no <code>__pycache__</code> residue.

The session cases cover a missing, malformed and wrong-schema marker; a
missing required file; a traversal entry; a junction/symlink escape; a marker
removed between calls; an unparseable policy; a session-runner timeout and
spawn error; all three supported event aliases; positive Read/Write/Edit
controls; a fake-executor observer; and a bypass-once drill that removes the
session step in a temporary copy, observes the proposed Write run, restores the
step and observes the same call blocked. Doctor tests cover its three states,
the full session state, the runner timeout/spawn state, one cause and one
recovery line, and read-only behavior. Line-policy tests cover the install
write and read-back, regeneration, the unprojectable warning that removes a
stale file and still exits 0, the module-unavailable warning that keeps an
existing line file, stale removal and projection that still precede a
malformed-settings failure, the absent-file doctor information, the
dangling-symlink doctor failure, pair drift in both directions, byte-only
drift behind an identical parsed projection, a malformed line file, the hard
failure that keeps a stale file when unlink fails, refusal of valid, invalid,
case-variant and Win32 trailing-dot/space <code>*.lines</code> policy paths, and
the import boundary that degrades only for a genuinely absent module and fails
loudly for a broken one. The suite makes no network call.

## Limits

- **L2 only; L1 is UNRUN.** This adapter is a local policy check, not an OS
  sandbox, not process containment, and not an enforcement claim. On Claude
  Code 2.1.311, <code>SessionStart</code> exit <code>2</code> did not block the
  session. The adapter makes no L1 session-gate claim; only the
  <code>PreToolUse</code> L2 tool gate is effective. Use an external OS or
  container sandbox where containment is required.
- **A stale line file is fail-open on removals until install runs.** The ports
  read only the generated line file, not the JSON. After removing an entry from
  the policy, run <code>install</code> before relying on the ports;
  <code>doctor</code> reports the resulting pair drift and names the entry that
  is still allowed, but it does not regenerate the file.
- **SessionStart is host-dependent and advisory.** The hook returns the
  documented exit code, but a host may ignore it. The adapter's contract is the
  exit code; a host that ignores it is not constrained.
- **The session prerequisite is re-evaluated on every call; there is no
  cache.** Each supported <code>PreToolUse</code> therefore starts two bounded
  Guard processes. The R3 base capture measured a median 1,043.1 ms per
  <code>PreToolUse</code> on one loaded Windows host (samples 1,624.1, 948.7,
  1,043.1, 724.3 and 1,185.2 ms). Historical captures recorded 562.5 ms (R2) and
  452.1 ms (R1); verification re-runs under load ranged from 382.8 ms to over
  2.6 s. Latency is recorded, not promised, and no host result is claimed.
- **The session prerequisite is a time-of-check gate, not a lock.** A marker or
  required file changed between two calls is re-read on the next call. The
  check does not freeze the repository for the duration of a tool call.
- **No global settings.** The adapter edits only
  <code>R/.claude/settings.json</code>. User-level and enterprise-managed
  settings are out of scope.
- **Claude VS Code extension not covered.** This adapter targets the
  repository-local CLI hook surface. No VS Code extension integration,
  interception test or containment evidence is provided.
- **Native Windows limits.** The generated command uses a POSIX
  <code>PYTHONPATH=...</code> prefix. A native host shell that does not support
  that assignment may fail to start the hook; verify the host's shell before
  relying on it. A live Claude Code 2.1.311 run on Windows blocked a
  <code>Write</code> to <code>.aegis/policy.json</code> and a Bash call through
  this hook; the test suite itself still invokes the hook module directly.
  A repository, policy or Aegis path containing a double quote,
  dollar sign, backtick, percent sign or newline is rejected at install time
  rather than embedded in a shell command.
- **An absent, null or empty <code>cwd</code> is assumed to be the repository
  root.** The hook has no other way to learn the host's working directory. A
  host that resolves relative tool paths from a different directory could
  therefore have a path checked under a different base than the one it actually
  uses. The guard's repository and allowed-root containment still applies, but
  the checked path may not be the touched path. In the Cursor 3.31.15 payload
  captured for HOSTED-2A, both the top-level <code>cwd</code> and the
  <code>cwd</code> inside <code>tool_input</code> were the empty string.
- **Only top-level tool arguments are inspected** by Aegis Guard. A custom
  tool with a path nested inside another argument object is outside its check.
  The default <code>Read</code>, <code>Write</code> and <code>Edit</code> tools
  carry their path in the top-level <code>file_path</code>, so this does not
  apply to the default profile.
- **Grep and Glob are outside the default profile.** If a custom policy
  enables them, the guard checks one explicit <code>path</code>, not recursive
  results. An explicit path that is the repository root or a parent of a denied
  directory can still let the search traverse denied descendants; the guard
  does not enumerate results, inspect <code>pattern</code> or
  <code>glob</code> content, or model symlink traversal inside an allowed
  directory. Supplying an explicit denied directory such as
  <code>secrets</code> is denied. This residual parent-path traversal is
  reported rather than addressed by a heuristic.
- **Other control files use path patterns, not file identity.** The policy
  file is protected by resolved path and <code>st_dev</code>/<code>st_ino</code>
  identity, so a hard link to the policy is denied. The
  <code>.claude/settings.json</code>, <code>.claude/settings.local.json</code>
  and <code>.git/**</code> patterns are path-based; a pre-existing hard link to
  one of those files at an unlisted path is a residual. The default Read, Write
  and Edit tools cannot create hard links.
- **Backups are not automatic rollback.** <code>uninstall</code> removes only
  the Aegis Claude hooks. It does not restore a <code>.aegis/backup/</code>
  snapshot.

See the [user-facing guide](../../docs/aegis-claude/README.md) for the pilot
scope and status.
