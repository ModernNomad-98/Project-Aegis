"""Line-file projection of the Aegis Guard policy: generator, parser, oracle.

WS3 Stage C, phase C2. This module is the single standard-library-only home of
the line grammar in both directions, plus the reference decision procedure the
ports are compared against:

* ``render``  - the generator. It projects the version line, the three fixed
  ``protect-path`` lines and one ``allow-bash`` line per allow-list entry. It is
  total inside the G11 domain and raises ``ProjectionError`` outside it, naming
  the offending entry index and code point, before any bytes exist.
* ``parse``   - the reference parser. It enforces G1-G11 and raises
  ``LinePolicyError`` naming the rule and the 1-based line.
* ``digest``  - SHA-256 over the exact line-file bytes, never over the JSON.
* ``decide``  - the reference implementation of the three 2.1 rules over a
  parsed line file. It exists only to be the conformance oracle: no production
  module imports it (a static test asserts that), and this module performs no
  file I/O, starts no shell and opens no socket.

The grammar is fixed by the plan (WS3-STAGE-A-PLAN.md 5.1-5.6 and 8.1) and by
the entry delta's C-1 correction. Concretely: UTF-8 with no BOM (G1); LF only,
CR rejected anywhere (G2); a final LF is required (G3); comments are column-one
only (G4); a directive is a name, exactly one space and a verbatim value (G5);
an empty ``allow-bash`` value is an error (G6); duplicate singletons are errors
while duplicate ``allow-bash`` entries are kept in order (G7); unknown
directives, blank lines, empty and comment-only files are errors (G8); there is
no length cap (G9); NUL is rejected anywhere (G10); and control characters are
rejected in values (G11). Comments are not values, so a TAB in a column-one
comment parses while a TAB in a value is G11.

The C-4 correction is implemented in ``decide``: ``protect-path .env`` means
the guard's recorded four-pattern subset (``**/.env``, ``**/.env.*``,
``**/.envrc``, ``**/.envrc.*``) matched on the final path component, not a
blanket ``.env*`` prefix. The wider family rule is proposal C-4-A and is not
implemented here. The fixed rules are reproduced as the port must state them:
``git push`` and ``git merge`` are denied even when the exact command text is
allow-listed (the F-1 divergence: the guard's GIT_SUBCOMMANDS omits merge).

The B1 correction is implemented in ``_target_parts``: before matching, each
path component is Windows-folded (trailing U+0020 and U+002E removed) and the
final component loses any NTFS alternate data stream, then the result is
case-folded. The B2 correction is also implemented there: ``..`` is collapsed
lexically, by popping the preceding component, before matching, so
``.claude/agents/../settings.local.json`` is the protected
``.claude/settings.local.json``; a ``..`` with nothing left to pop is dropped
rather than kept as a component. That is what the guard's ``relpath`` does after
resolution, without performing the I/O. The B3 correction makes the collapse
exact: only a component that is exactly ``..`` is parent navigation. A component
whose Windows fold is empty or ``..`` while its raw text is not exactly ``..``
names no safe comparison target, so ``_target_parts`` rejects it with
``PathArgumentError`` and ``decide`` denies, instead of dropping or collapsing
it; dropping it would let a following ``..`` pop a component still in the path
(``.claude/..../../settings.json``). The accepted consequence is that a
dot-only component with no ``..`` over-denies, which is fail-closed. The
resolution is deliberately string-only: an 8.3 short name or a
symlink/junction still matches nothing, because seeing through them needs I/O.
That residue is a DECLARED divergence (the delta doc; the ports must
realpath/stat themselves), not a resolution this oracle invents. A C0 control
(NUL included) in a path value raises the typed ``PathArgumentError``, mirroring
the guard's refusal at ``cli.py:697-698``.
"""

from __future__ import annotations

import hashlib
import shlex
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

VERSION_TOKEN = "aegis-policy-line/1"
PROTECTED_PATHS = (".aegis/", ".claude/settings*.json", ".env")

#: Path argument keys the guard evaluates (cli.py:96), mirrored so that rule 1
#: sees the same targets it does.
PATH_ARG_KEYS = ("path", "file_path", "notebook_path")

#: The fixed rule-3 subcommands: the guard's git family narrowed to the rule
#: the version token asserts (git push) plus merge, whose omission from the
#: guard's GIT_SUBCOMMANDS is the recorded F-1 divergence.
FIXED_GIT_SUBCOMMANDS = frozenset({"push", "merge"})

#: Executable suffixes the guard strips when it takes a token's base name
#: (cli.py:59, :547-555); rule 3 reproduces that so "git.exe push" denies.
WINDOWS_SUFFIXES = (".exe", ".cmd", ".bat", ".com", ".ps1")

#: Control code points outside the C0 range that G11 also rejects.
_EXTRA_CONTROL_CODEPOINTS = frozenset({0x7F, 0x85, 0x2028, 0x2029})


class ProjectionError(ValueError):
    """An allow-list entry cannot be represented on one line (G6/G11 domain)."""

    def __init__(
        self, entry_index: int, codepoint: int | None = None, problem: str | None = None
    ) -> None:
        self.entry_index = entry_index
        self.codepoint = codepoint
        if problem is None and codepoint is None:
            problem = "is not representable on one line"
        elif problem is None:
            problem = f"contains the forbidden code point U+{codepoint:04X}"
        super().__init__(f"entry {entry_index} {problem}")


class PathArgumentError(ValueError):
    """A path argument has no safe comparison target without inventing I/O.

    The guard refuses NUL in a path argument outright (``cli.py:697-698``), and
    every other C0 control is equally unrepresentable in a line-file comparison.
    A component whose Windows fold is empty or ``..`` while its raw text is not
    exactly ``..`` names no safe comparison target either: dropping or collapsing
    it could change which file the path names (B3), so it is rejected rather than
    guessed. This is a typed error, never an allow.
    """

    def __init__(
        self,
        key: str,
        codepoint: int | None = None,
        *,
        component: str | None = None,
    ) -> None:
        self.key = key
        self.codepoint = codepoint
        self.component = component
        if component is not None:
            problem = f"has an ambiguous path component {component!r}"
        elif codepoint is not None:
            problem = f"contains the C0 control U+{codepoint:04X}"
        else:
            problem = "has no safe comparison target"
        super().__init__(f"argument {key!r} {problem}")


class LinePolicyError(ValueError):
    """A line file violates the projection grammar; rule names G1-G11."""

    def __init__(self, rule: str, message: str, line: int) -> None:
        self.rule = rule
        self.line = line
        super().__init__(f"{rule}: {message} (line {line})")


@dataclass(frozen=True)
class LinePolicy:
    """A parsed line file: the constants, the allow tuple and the digest."""

    version: str
    protected_paths: tuple[str, ...]
    allow_bash: tuple[str, ...]
    sha256: str


@dataclass(frozen=True)
class Decision:
    """One allow or deny decision, in the guard's decision-object shape."""

    decision: str
    reason: str
    policy_sha256: str


def _forbidden_codepoint(value: str) -> int | None:
    """Return the first G11 code point in value, or None when it is inside."""

    for character in value:
        codepoint = ord(character)
        if codepoint <= 0x1F or codepoint in _EXTRA_CONTROL_CODEPOINTS:
            return codepoint
    return None


def _c0_codepoint(value: str) -> int | None:
    """Return the first C0 control in value, or None when there is none."""

    for character in value:
        codepoint = ord(character)
        if codepoint <= 0x1F:
            return codepoint
    return None


def _line_number(data: bytes, offset: int) -> int:
    """The 1-based line holding a byte offset; LF cannot occur inside UTF-8."""

    return data.count(b"\n", 0, offset) + 1


def digest(line_bytes: bytes) -> str:
    """Return the SHA-256 of the exact line-file bytes, as lowercase hex."""

    return hashlib.sha256(line_bytes).hexdigest()


def render(bash_allowlist) -> bytes:
    """Project an allow list onto the exact line-file bytes.

    The projection is the version line, the three fixed protect-path lines and
    one allow-bash line per entry, in order. It is total inside the G6/G11
    domain and partial outside it: an entry that is empty, is not a string, or
    contains a control character raises ProjectionError naming the entry index
    (and the code point where one exists), and no bytes are produced. The G11
    control check runs first, so a string holding both a control and a
    surrogate reports the control. An entry that survives that check but is not
    encodable as UTF-8 raises ProjectionError naming the entry index and the
    offending code point as *not UTF-8 encodable*, because G1 fixes the
    encoding; that is an encoding refusal, not a forbidden-code-point (G11)
    refusal.
    """

    entries = tuple(bash_allowlist)
    lines = [VERSION_TOKEN]
    lines.extend(f"protect-path {value}" for value in PROTECTED_PATHS)
    for index, entry in enumerate(entries):
        if not isinstance(entry, str):
            raise ProjectionError(index, None, "is not a string")
        if entry == "":
            raise ProjectionError(index, None, "is empty")
        codepoint = _forbidden_codepoint(entry)
        if codepoint is not None:
            raise ProjectionError(index, codepoint)
        try:
            entry.encode("utf-8")
        except UnicodeEncodeError as error:
            # G11 already passed, so no control was rejected: G1 cannot encode
            # this entry. Name the encoding failure, not the G11 remedy.
            codepoint = ord(entry[error.start])
            if 0xD800 <= codepoint <= 0xDFFF:
                problem = (
                    f"contains a lone surrogate U+{codepoint:04X}, "
                    "which is not UTF-8 encodable"
                )
            else:
                problem = (
                    f"contains U+{codepoint:04X}, which is not UTF-8 encodable"
                )
            raise ProjectionError(index, codepoint, problem) from None
        lines.append(f"allow-bash {entry}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def parse(data: bytes) -> LinePolicy:
    """Parse line-file bytes into a LinePolicy, enforcing G1-G11."""

    if not isinstance(data, bytes):
        raise TypeError("parse requires the exact bytes of a line file")
    if data.startswith(b"\xef\xbb\xbf"):
        raise LinePolicyError("G1", "a UTF-8 BOM is not allowed", 1)
    if not data:
        raise LinePolicyError("G8", "empty file", 1)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise LinePolicyError(
            "G1", "line file is not valid UTF-8", _line_number(data, error.start)
        ) from None
    nul = data.find(b"\x00")
    if nul != -1:
        raise LinePolicyError(
            "G10", "NUL is not allowed in a line file", _line_number(data, nul)
        )
    carriage_return = data.find(b"\r")
    if carriage_return != -1:
        raise LinePolicyError(
            "G2",
            "CR is not allowed in a line file",
            _line_number(data, carriage_return),
        )
    if not data.endswith(b"\n"):
        raise LinePolicyError(
            "G3",
            "line file must end with LF",
            _line_number(data, len(data)),
        )

    lines = text.split("\n")[:-1]
    version: str | None = None
    protected_paths: list[str] = []
    allow_bash: list[str] = []
    for number, line in enumerate(lines, start=1):
        if number == 1:
            if line != VERSION_TOKEN:
                raise LinePolicyError(
                    "G8", "the first line must be the version token", 1
                )
            version = line
            continue
        if line == "":
            raise LinePolicyError("G8", "blank line is not a directive", number)
        if line.startswith("#"):
            continue
        if line == VERSION_TOKEN:
            raise LinePolicyError("G7", "duplicate version line", number)
        name, separator, value = line.partition(" ")
        if not separator:
            raise LinePolicyError("G8", "directive without a value", number)
        if name not in ("protect-path", "allow-bash"):
            raise LinePolicyError("G8", f"unknown directive: {name!r}", number)
        codepoint = _forbidden_codepoint(value)
        if codepoint is not None:
            raise LinePolicyError(
                "G11", f"control character U+{codepoint:04X} in a value", number
            )
        if name == "protect-path":
            if value not in PROTECTED_PATHS:
                raise LinePolicyError(
                    "G8", f"unknown protect-path value: {value!r}", number
                )
            if value in protected_paths:
                raise LinePolicyError(
                    "G7", f"duplicate protect-path value: {value!r}", number
                )
            protected_paths.append(value)
        elif value == "":
            raise LinePolicyError("G6", "allow-bash with an empty value", number)
        else:
            allow_bash.append(value)

    if version is None:
        raise LinePolicyError("G8", "missing version line", 1)
    for value in PROTECTED_PATHS:
        if value not in protected_paths:
            raise LinePolicyError(
                "G8",
                f"missing protect-path line: {value!r}",
                max(1, len(lines)),
            )
    return LinePolicy(
        version=version,
        protected_paths=PROTECTED_PATHS,
        allow_bash=tuple(allow_bash),
        sha256=digest(data),
    )


def _strip_alternate_data_stream(part: str) -> str:
    """Return the name before an NTFS alternate data stream, if any.

    A stream is a second data attribute of the same file, so ``file.txt:stream``
    is the protected target ``file.txt``. The first colon that is not a drive
    letter (``C:``) starts the stream name.
    """

    for index, character in enumerate(part):
        if character != ":":
            continue
        if index == 1 and part[0].isascii() and part[0].isalpha():
            continue
        return part[:index]
    return part


def _target_parts(raw: str, cwd, repo, key: str = "path") -> list[str]:
    """Case-folded, Windows-folded components of raw, relative to repo.

    Windows ignores trailing U+0020 and U+002E in a name and treats ``name:stream``
    as the file ``name``. Matching the raw string therefore allows a target the
    guard resolves and denies, so every component is Windows-folded before
    matching. Only a component that is exactly ``..`` is collapsed, by popping the
    preceding component; one that would escape the root is dropped (B2). Any
    other component whose Windows fold is empty or ``..`` names no safe
    comparison target, so it is rejected with ``PathArgumentError`` rather than
    dropped or collapsed (B3): dropping it would let a following ``..`` pop a
    component that is still in the path.

    The stream strip runs **after** that collapse, on the component the collapse
    leaves last -- which is not the raw final component when the path ends in
    ``..``: ``.env::$DATA/x/..`` names ``.env``. Stripping before the collapse
    left ``.env::$data`` as the comparison target and allowed it. The exposed
    base is then re-folded (trailing U+0020/U+002E) and re-validated, so
    ``.env.::$DATA/x/..`` is the protected ``.env`` and ``::$DATA`` is still a
    typed refusal; only then is the base case-folded. No I/O is performed: an
    8.3 short name or a symlink/junction is still not resolved, and that residue
    is a declared divergence in the delta doc.
    """

    target = Path(raw)
    if not target.is_absolute():
        target = Path(cwd) / target
    try:
        relative = target.relative_to(Path(repo))
    except ValueError:
        relative = target
    text = relative.as_posix().replace("\\", "/")
    raw_parts = [part for part in text.split("/") if part not in ("", ".")]
    # (raw spelling, folded form) per surviving component, so the final target is
    # the one the collapse leaves last and its raw text is still available.
    survivors: list[tuple[str, str]] = []
    for part in raw_parts:
        # B2/B3: only an exact '..' is parent navigation, as the guard's relpath
        # produces after resolution. A '..' that would escape the root is
        # dropped, not kept as a component that could defeat a parent test.
        if part == "..":
            if survivors:
                survivors.pop()
            continue
        folded = part.rstrip(" .")
        # B3: a component that folds to nothing or to '..' but is not exactly
        # '..' is ambiguous, not harmless. Dropping it would let the next '..'
        # pop a component still in the path, and collapsing it would treat a
        # literal name as navigation. Fail closed instead.
        if folded == "" or folded == "..":
            raise PathArgumentError(key, component=part)
        survivors.append((part, folded))
    if not survivors:
        return []
    raw_final = survivors[-1][0]
    base = _strip_alternate_data_stream(raw_final).rstrip(" .")
    if base == "" or base == "..":
        raise PathArgumentError(key, component=raw_final)
    parts = [folded.casefold() for _, folded in survivors[:-1]]
    parts.append(base.casefold())
    return parts


def _protected_pattern(parts: list[str], protected_paths) -> str | None:
    """Return the protect-path constant that denies these components."""

    if not parts:
        return None
    final = parts[-1]
    for pattern in protected_paths:
        if pattern == ".aegis/":
            if ".aegis" in parts:
                return pattern
        elif pattern == ".claude/settings*.json":
            if (
                len(parts) > 1
                and parts[-2] == ".claude"
                and fnmatchcase(final, "settings*.json")
            ):
                return pattern
        elif pattern == ".env":
            if (
                final == ".env"
                or final.startswith(".env.")
                or final == ".envrc"
                or final.startswith(".envrc.")
            ):
                return pattern
    return None


def _strip_surrounding_quotes(token: str) -> str:
    value = token.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def _command_tokens(text: str) -> list[str] | None:
    """Tokenise like the guard (cli.py:527-532); None means unsafe."""

    try:
        raw = shlex.split(text, posix=False)
    except ValueError:
        return None
    return [_strip_surrounding_quotes(token) for token in raw]


def _token_basename(token: str) -> str:
    """The guard's base-name projection (cli.py:547-555), case-folded."""

    normalized = token.replace("\\", "/").strip()
    base = normalized.rsplit("/", 1)[-1].strip("'\"")
    base = base.lstrip("({&!")
    lower = base.casefold()
    for suffix in WINDOWS_SUFFIXES:
        if lower.endswith(suffix):
            return lower[: -len(suffix)]
    return lower


def _fixed_git_subcommand(command: str) -> str | None:
    """Return the denied git subcommand in command, if any (rule 3)."""

    tokens = _command_tokens(command)
    if tokens is None:
        return None
    names = [_token_basename(token) for token in tokens]
    for index, name in enumerate(names):
        if name != "git":
            continue
        for following in names[index + 1:]:
            if following in FIXED_GIT_SUBCOMMANDS:
                return following
    return None


def decide(policy: LinePolicy, tool, tool_input, cwd, repo) -> Decision:
    """Evaluate the three 2.1 rules over a parsed line file (the oracle).

    The arguments are the parsed LinePolicy, the proposed tool name, the hook's
    tool_input object, the working directory and the repository root. The
    answer is the guard's decision-object shape, with policy_sha256 over the
    line-file bytes. Rule 1 is evaluated before the command rules, and rule 3
    before rule 2, so rule 3 is not overridable by the allow list. A path value
    containing a C0 control raises PathArgumentError instead of being allowed; a
    path component whose Windows fold is empty or ``..`` while its raw text is not
    exactly ``..`` is denied, never dropped or collapsed (B3).
    """

    if type(tool) is not str or not tool.strip():
        return Decision(
            "deny", "tool name must be a non-empty string", policy.sha256
        )
    if type(tool_input) is not dict:
        return Decision("deny", "tool input must be a JSON object", policy.sha256)

    for key in PATH_ARG_KEYS:
        if key not in tool_input:
            continue
        raw = tool_input[key]
        if type(raw) is not str or raw == "":
            return Decision(
                "deny",
                f"argument {key!r} must be a non-empty string",
                policy.sha256,
            )
        codepoint = _c0_codepoint(raw)
        if codepoint is not None:
            raise PathArgumentError(key, codepoint)
        try:
            parts = _target_parts(raw, cwd, repo, key)
        except PathArgumentError as error:
            # B3: an ambiguous component has no safe comparison target. The
            # guard denies such a path, so fail closed with a deny, never allow.
            return Decision("deny", str(error), policy.sha256)
        pattern = _protected_pattern(parts, policy.protected_paths)
        if pattern is not None:
            return Decision(
                "deny",
                f"protected path {pattern!r} for {key}: {raw}",
                policy.sha256,
            )

    if tool == "Bash":
        command = tool_input.get("command")
        if command is None:
            return Decision(
                "deny",
                "Bash requires a command in the line-file allow list",
                policy.sha256,
            )
        if type(command) is not str:
            return Decision("deny", "Bash command must be a string", policy.sha256)
        subcommand = _fixed_git_subcommand(command)
        if subcommand is not None:
            return Decision(
                "deny", f"fixed rule rejected: git {subcommand}", policy.sha256
            )
        if command not in policy.allow_bash:
            return Decision(
                "deny",
                "Bash command is not on the line-file allow list",
                policy.sha256,
            )

    return Decision("allow", "allowed by the line policy", policy.sha256)
