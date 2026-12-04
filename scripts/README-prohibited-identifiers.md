# Prohibited-identifier detection (CP-09)

`scripts/ci/check_prohibited_identifiers.py` is the repository-owned
prevention control for identifiers that must not become public. It scans the
metadata publication makes visible:

- every **non-merge commit** in a range: the full message (including trailers),
  author name/email and committer name/email;
- optional **pull-request metadata**: title, body, head ref and author login.

It is a **checker only**. It does not rewrite history, edit a commit message, or
scan file contents, and it does not rescan public history. CP-09 was a
historical FAIL; this control is prospective.

## The no-real-values rule

> **Never put a real prohibited identifier in this repository.**

The production config is owned **outside the checkout**. The checker refuses a
config inside the work tree unless `--self-test` is given; that flag exists
only for the synthetic self-test. Do not weaken this rule to make a local run
convenient.

The checker masks findings: it prints the **class**, **field** and **item**
only, never the matched value. The single exception is `--explain`, which
prints local debugging context to **stderr**; treat that output as local-only
and never paste it into a PR, issue, CI log or chat.

## Config

The config is JSON with one entry per class. `id` is the class reported in
output; `kind` selects the matcher.

```json
{
  "schema": "aegis.prohibited-identifiers/1",
  "entries": [
    {
      "id": "consumer-product",
      "kind": "literal",
      "values": ["SYNTHETIC-PRODUCT-OMEGA"]
    },
    {
      "id": "consumer-pr",
      "kind": "number",
      "values": ["99999"]
    },
    {
      "id": "personal-name",
      "kind": "name",
      "values": ["Synthetic Person Alpha"]
    },
    {
      "id": "private-contact",
      "kind": "literal",
      "values": ["SYNTHETIC.PERSON@example.invalid"]
    }
  ]
}
```

The values above are synthetic examples, not real identifiers. Keep the real
config in an owner-controlled directory outside this repository (for example
under the owner's home directory) and never commit it, paste it into a PR, or
include it in an artifact.

| Kind | Match rule |
| --- | --- |
| `literal` | Token-boundary match. Use it for products, emails, filesystem paths and account ids. A path literal ending in `/` or `\` also matches the same path without that trailing separator, so `/a/b/` catches `/a/b/file`. |
| `number` | Matches only beside a public-number context: `#`, `PR`, `pull/`, `pull request`, or a GitHub `/pull/N` URL. The number may touch the context (`PR99999`) or be separated from it. A bare number does not match. |
| `name` | Multi-token sequence; whitespace between tokens is flexible. |

All kinds normalize NFKC, remove invisible format characters, and casefold, so
fullwidth, mixed-case and zero-width variants of a configured value are still
detected. Token boundaries prevent a suffixed product, a plural name or a
different number from matching.

## Usage

```text
python -P scripts/ci/check_prohibited_identifiers.py \
  --repo PATH \
  --range REV..REV \
  --config PATH \
  [--pr-metadata PATH|-] \
  [--json] [--explain] [--self-test]
```

| Option | Meaning |
| --- | --- |
| `--repo PATH` | Repository path. Defaults to the current directory. |
| `--range REV..REV` | Required. Every non-merge commit in the range is scanned. `REV..REV` must be non-empty and resolvable. |
| `--config PATH` | Required. Owner-side config, outside the work tree. |
| `--pr-metadata PATH` | Optional PR JSON. `-` reads JSON from stdin. Accepts `head_ref`/`headRefName` and `author.login`/`author`/`author_login`. |
| `--json` | Machine-readable report, sorted keys, no values and no timestamps. |
| `--explain` | Local debugging context on stderr only. May show the matched value. |
| `--self-test` | Test-only: permits a config inside the work tree. |

## Pre-publish example (PowerShell)

The production config path is illustrative; keep the real file outside the
checkout.

```powershell
# 1. Capture the PR metadata that will be published.
gh pr view --json title,body,headRefName,author > "$env:TEMP\aegis-pr.json"

# 2. Scan the branch's commits and the captured PR metadata.
python -P scripts/ci/check_prohibited_identifiers.py `
  --repo . `
  --range "origin/main..HEAD" `
  --config "$env:USERPROFILE\aegis\prohibited-identifiers.json" `
  --pr-metadata "$env:TEMP\aegis-pr.json"

# 3. Run it again with --explain only when a finding needs local context.
```

The stdin form avoids writing a PR file at all:

```powershell
gh pr view --json title,body,headRefName,author |
  python -P scripts/ci/check_prohibited_identifiers.py `
    --repo . --range "origin/main..HEAD" `
    --config "$env:USERPROFILE\aegis\prohibited-identifiers.json" `
    --pr-metadata -
```

## Exit codes

| Exit | Meaning |
| ---: | --- |
| 0 | Clean. Output: `prohibited-identifiers: OK commits=<n> fields=<n> classes=<k>`. |
| 1 | Finding(s). One `FAIL class=<id> field=<field> item=<sha12|pr>` line each, then `FAILED: N finding(s) in M item(s)`. |
| 2 | Usage, config, empty/equal range, or an unresolvable range. Fail closed: a check that examined nothing never passes. |
| 3 | Environment failure (git or read). |

`fields` counts the commit and PR metadata values examined; `classes` counts
the configured classes.

A masked finding looks like this:

```text
FAIL class=consumer-product field=message item=0123456789ab
FAIL class=private-contact field=author_email item=0123456789ab
FAILED: 2 finding(s) in 1 item(s)
```

With `--json`:

```json
{
  "classes": 4,
  "commits": 1,
  "fields": 9,
  "findings": [
    {"class": "consumer-product", "field": "message", "item": "0123456789ab"}
  ],
  "items": 1,
  "status": "failed"
}
```

## Fixing a finding

Fix the metadata before publishing. The checker deliberately does not tell you
which value matched, because that message is itself publication. Re-run with
`--explain` locally to locate it, correct the commit message/identity or the
PR title/body/head ref/author, then re-run without `--explain`. If the finding
is in already-pushed history, rewriting that history is a separate action with
its own review and authority; this tool does not do it.

## Self-test

```text
python -P scripts/tests/test_check_prohibited_identifiers.py -v
```

The self-test uses synthetic fixtures only
(`scripts/tests/fixtures/prohibited-identifiers/`): every literal starts
`SYNTHETIC` and every address ends `example.invalid`.

## Scope

This control is **not wired into CI** in this change. Adding it to a workflow
would touch `.github/workflows/**`, which is a separate owner-approved
follow-up. Until then, run it before publishing a branch or PR. It scans
metadata only, not file contents, and it does not repair historical leaks.
