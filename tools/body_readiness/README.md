# Body readiness check (narrow)

Two questions only, asked before the Stage F brief is sent:

1. Is every Row source record attached to a real skills table? A record the
   repository checker would silently ignore is reported with its 1-based body line.
2. Does every source= value contain a recognised, retrievable form? A value the
   reviewer cannot retrieve is reported with Python `repr()` quoting, so quotes,
   backslashes and control/ANSI characters are escaped.

The skills bound field is a **precondition**, not an assumption. A body with no
whole-line `<!-- bound-field: skills -->` marker, or with no terminating
`<!-- bound-field: end -->` after it, is a finding. Records outside the field are
reported too, because the documented home of a Row source record is the skills field
payload: a record elsewhere is one the repository checker silently ignores.

Deliberately absent: any coverage count, any rule about row= ordinals or spans, any
locator-name pattern, any path or URL token. The repository checker owns those semantics;
this tool must not reinterpret them.

## Usage

    python tools/body_readiness/check.py --body FILE [--repo PATH] [--comments-file FILE] [--checker PATH]

- `--body` is the markdown file to inspect (required).
- `--repo` defaults to `.` and is used **only** for git object resolution
  (`git -C <repo> rev-parse --verify <token>^{commit}`). No code is loaded from it.
- `--comments-file` is a JSON object of supplied issue comment ids; keys may be numeric
  (`"123"`) or prefixed (`"issuecomment-123"`). Values are not inspected.
- `--checker` overrides the checker module; the default is this checkout's
  `scripts/ci/check_pr_body_skills.py`. The default is the checkout containing
  `check.py`, so run it from a trusted revision (this change's base is the merge
  commit of PR #1246).

Exit 0 prints `BODY READINESS: OK`. Exit 1 lists findings, each naming the 1-based body
line, then `BODY READINESS: FAIL (n finding(s))`. Exit 2 is the controlled error path,
with one plain error line and no traceback: usage errors; an unreadable body or comments
file; comments JSON that is not an object or is too deeply nested; a checker that is
missing, unloadable, or missing the required API; a trust-boundary path that cannot be
resolved; a valid skills field whose markers cannot be located; and any unexpected
checker failure.

## Trust boundary

The trust root is the checkout that contains `check.py`: its `scripts/ci` checker is
the module this tool executes. `--repo` is candidate data, never a code source. Passing
`--checker` is an explicit trust decision: the named file must be trusted as executable
Python. A checker path inside the repository that `--repo` belongs to is refused
with exit 2 (the enclosing root is resolved with `git -C <repo> rev-parse --show-toplevel`),
so a candidate repository cannot supply the code that judges it, even when `--repo`
names a subdirectory. If either the checker or the
repository path cannot be resolved, the tool refuses with exit 2 instead of assuming the
checker is outside; the comparison uses filesystem identity, not a string prefix, so a
case-varied path on a case-insensitive filesystem is still the same candidate. Copy the
checker to a trusted location instead. A compromised trusted checkout defeats any loader; this is a trust
boundary, not a sandbox.

## Recognised source forms

| Form | Recognition |
| --- | --- |
| issuecomment-<digits> | exists in the comments file, under key `<digits>` or `issuecomment-<digits>` |
| at <7-40 hex> | resolved with `git rev-parse --verify <token>^{commit}`; trees and blobs fail |
| SD-[A-G] | a stage reference; named, not resolved |
| sha256:<64 hex> locator <token> | a retained capture; digest and locator together, content not checked |

A source passes when any recognised form resolves. For issuecomment, **any** supplied id
resolves the record: a source naming two ids passes when one of them is in the comments
file. If none is supplied, one finding names all the missing ids. The cheap forms are
checked first, so a resolved `SD-` reference or capture never runs git. At tokens are
deduplicated and capped at 8 distinct tokens **when at tokens are evaluated** (after the
cheap-form early returns); a record that reaches that point with more than 8 is a
finding. Git runs with repository-override variables (such as `GIT_DIR`) stripped,
`GIT_TERMINAL_PROMPT=0`, and a 10-second timeout; a missing git executable or a timeout
makes its at tokens unresolvable rather than a traceback.

## The skills bound field

- Missing start marker: `skills bound field not found`.
- Start marker without a valid end marker: `skills bound field not terminated`.
- An empty but valid field (markers adjacent) passes: the repository checker owns the
  "field is empty" and coverage rules, and this tool does not duplicate them.
- Only in-field tables attach records. Field HTML comments are stripped before attachment
  (in multiline state, mirroring the checker), so an unrelated single- or multi-line comment
  does not break the association. Blank lines and the skills-field A/B owed-note line are
  also tolerated between a table and its records; any other non-record content stops the
  association. A table with no data rows attaches nothing.
- A record outside the field is reported as outside; its source= form is still checked.

## No rule on row=

The tool reads row= only through the repository checker's field parser and assigns it no
meaning. Compatibility examples that must keep passing include `row 42`, `span 1..3` and
`row=..`; no coverage, ordinal, span or locator rule is applied here.

## Tests

    python -P -m unittest discover -s tools/body_readiness/tests -v

The suite is hermetic: every at-resolution test builds a one-commit repository inside the
test, fixture sources use a stage reference or a retained capture, and no test reads this
checkout's history. It is **not wired into CI**: no workflow enumerates the suite, so each
stage runs it and cites its own output.

## Limits

- No coverage count and no ordinal, span or locator rule: the repository checker owns them.
- No rule applied to row=.
- No content judgement: the tool checks that a source exists, not that it supports its row.
- No network access and no pull-request fetch; supply a comments file.
- No CI wiring.
- Accepted design risk (P3): the tool reuses the repository checker's private helpers
  (`_field_pairs_ok`, `_strip_field_comments`, `_strip_html_comments`, `_tables`,
  marker constants). `validate_checker()` checks only that they exist, not their
  signatures or semantics, so a checker refactor can change attachment; the
  checker-contract test is the drift alarm. Changing `scripts/ci/check_pr_body_skills.py`
  is out of scope, and the checker is loaded from a trusted checkout.

## The handoff

Run the tool on the **exact** body before sending the Stage F brief. Post a PR comment
whose first line is `BODY READINESS`, containing the exact head, the sha256 of the exact
body bytes (the same digest `scripts/build-review-packet.py` records as
`body.sha256`), the command and the output. Link that comment in the Stage F brief, and
refresh it after any body edit: a comment bound to an earlier body is stale.
