# Verifying a dependency-search claim

**Advisory procedure. Not a CI gate.** It changes no stage, no check and no merge condition. Use it
before relying on a statement of the form:

> At commit X, literal Y has zero matches among tracked text paths Z.

## Why this exists

An agent reported that the evidence-reuse validator had no consumers. At
0311b473b039105f13ff07b2bc56e7da66cd71f6, tools/aegis_preflight/checks.py:913 invokes it through a
subprocess, and models.py:64 names it in SUBPROCESS_MODULES. A search that stopped at the package,
or that read only imports, produced a false absence that set scope for a later change.

## Procedure

1. **Pin the commit.** The claim must name a full 40-hex commit, not an abbreviation.

```bash
git rev-parse --verify 0311b473b039105f13ff07b2bc56e7da66cd71f6^{commit}
```

2. **Record the claim before searching.** Literal (exact, no regex), scope, and why that scope is
   the right one for the decision the claim informs. A scope chosen to exclude a known caller is
   the failure mode this procedure exists to expose.

3. **Search inside the scope.**

```bash
git grep -F -n -I -e '<literal>' <full-commit> -- <scope...>
```

4. **Search the whole tracked tree.** This is what makes a narrow scope visible.

```bash
git grep -F -n -I -e '<literal>' <full-commit>
```

5. **Classify and count.** For each match record commit, path and line. Count match lines and
   distinct paths. Compare the two lists: every whole-tree match not in the scope list is an
   out-of-scope reference.

## Outcome

| Result | Reading |
| --- | --- |
| matches inside the scope | **CONTRADICTED.** The zero claim is false. Self-references count |
| no match in scope, none anywhere | **SUPPORTED ZERO** for this literal |
| no match in scope, matches outside | The literal claim is true **as scoped**, and the scope is suspect. List the outside matches and say so |

**A match is a lead, not a consumer.** Read the call site before calling it a dependency. A
subprocess module string, an import, a test and a README sentence are four different kinds of
reference; the procedure reports them and the reviewer judges.

## Record template

```json
{
  "commit": "<full 40-hex>",
  "literal": "<exact string>",
  "scope": ["<path>"],
  "scope_basis": "<why this scope decides the question>",
  "in_scope": {"matches": 0, "paths": 0, "refs": ["path:line"]},
  "out_of_scope": {"matches": 0, "paths": 0, "refs": ["path:line"]},
  "outcome": "CONTRADICTED | SUPPORTED_ZERO | SCOPED_ZERO_SCOPE_SUSPECT",
  "reviewer": "<who read the call sites>",
  "body_sha256": "<body.sha256 from scripts/build-review-packet.py, when the claim is quoted in a PR body>"
}
```

The Stage F digest covers witness, skills and security only. It does **not** cover a claims
section, so bind a quoted claim to the full body bytes with `body.sha256` from
`scripts/build-review-packet.py` and recheck it before relying on the result.

The packet is now schema `aegis.review-packet/2`. Its `body.sha256` is unchanged and remains
the full-body digest used above. The added `check_evidence` record identifies the checks input
and envelope by byte hash and records candidate-binding provenance; it is byte identity only,
not authentication, and it is not a substitute for the body digest.

## Worked example A — the historical claim

```bash
git grep -F -n -I -e aegis_evidence_reuse 0311b473b039105f13ff07b2bc56e7da66cd71f6
```

Measured at that commit: **36 match lines in 13 paths**. Claiming zero is **CONTRADICTED**. Among
the matches, two are the dependency a reader needs:

- tools/aegis_preflight/checks.py:913 — the module name in the subprocess command list
- tools/aegis_preflight/models.py:64 — the SUBPROCESS_MODULES constant

Scoped to tools/, the same literal gives 14 lines in 7 paths; the other 22 lines in 6 paths are
documentation. The package itself contains 10 self-references, so a package-scoped search cannot
establish "no consumers" in either direction.

## Worked example B — a scope that hides the caller

```bash
git grep -F -n -I -e SUBPROCESS_MODULES 0311b473b039105f13ff07b2bc56e7da66cd71f6 -- tools/aegis_evidence_reuse
git grep -F -n -I -e SUBPROCESS_MODULES 0311b473b039105f13ff07b2bc56e7da66cd71f6
```

Measured: **0** inside the package, **2** outside — tools/aegis_preflight/models.py:64 and
checks.py:1064. The zero is true as scoped and the scope is suspect. That is exactly the shape of
the original false absence.

## Limits

- git grep -I skips binary blobs; gitlinks and symlinks are not searched. The claim covers tracked
  text blobs only.
- No match cap: a common literal produces a long list, and counting it is the reviewer's job.
- The procedure does not prove the literal is the right one. A search for the wrong word finds
  nothing and proves nothing.
- It says nothing about counts, CI state, "fixed" claims or attributions.

Written by: **DeepSeek** (DeepSeek Harness; configured route deepseek-flash; the serving model is
not observable from this session).
