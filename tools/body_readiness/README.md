# Body readiness check (narrow)

Two questions only, asked before the Stage F brief is sent:

1. Is every Row source record attached to a table in the skills field? A record the
   repository checker would silently ignore is reported with its body line.
2. Does every source= value contain a recognised, retrievable form? A value the reviewer
   cannot retrieve is reported and quoted.

Deliberately absent: any coverage count, any rule about row= ordinals or spans, any
locator-name pattern, any path or URL token. The repository checker owns those semantics;
this tool must not reinterpret them.

## Usage

    python tools/body_readiness/check.py --body FILE --repo PATH [--comments-file FILE]

Exit 0 prints BODY READINESS: OK. Exit 1 lists findings, each naming the 1-based body line.

## Recognised source forms

| Form | Meaning |
| --- | --- |
| issuecomment-<digits> | must exist in the comments file (JSON keyed by the numeric id) |
| at <7-40 hex> | resolved with git rev-parse --verify <token>^{commit}; trees and blobs fail |
| SD-[A-G] | a stage reference; named, not resolved |
| sha256:<64 hex> locator <token> | a retained capture; digest and locator together, content not checked |

A source passes when any recognised form resolves; a run prints findings only, ending with
BODY READINESS: OK or BODY READINESS: FAIL (n finding(s)). The tool never prints "verified": only
the Stage F reviewer judges whether a source supports the claim.

## The handoff

The coordinator runs this on the exact body before sending the Stage F brief, then posts a
PR comment whose first line is BODY READINESS containing the head, the sha256 of the exact
body bytes (the same digest build-review-packet.py records as body.sha256), the command and
the output. Edit the body and the comment must be refreshed.

## Limits

- Not wired into CI. CI does not enumerate this suite; D and E each run it themselves and
  cite their own output.
- The tool checks that a source exists, not that its content supports the claim.
- The --pr network fetch is not implemented here; supply a comments file.
