# Context co-update gate — specification

**Status: design only. Not wired.** No workflow runs this check, and no agent is
routed to the context map by this document. Wiring requires a separate authorized
change to `.github/workflows/`, a protected surface.

## 1. Protected context artifacts

- `docs/context/INDEX.md` — the map's entry point and domain table.
- `docs/context/map/` — the per-domain detail pages.
- `docs/context/GATE-SPEC.md` — this specification.

## 2. Important paths (globs)

- `docs/context/**` — the map itself; a change here is a map change.
- `docs/delivery-workflow.md` — the canonical delivery rule.
- `.claude/skills/**` — the shipped skills; a skill change can invalidate domain claims.
- `tools/**` — the delivery control plane and validators.
- `.github/workflows/**` — the check surfaces.
- `AGENTS.md` — the binding startup rules.

## 3. Co-update rule

A pull request that changes at least one important path satisfies the gate when it
either (a) changes a protected context artifact in the same pull request, or (b)
carries a declared no-op with a reason, in the pull request body, in the exact form
`context-no-op: <reason>`. The marker is reviewable; it is never silent.

## 4. Escape hatch mechanics

The marker is a single line at the start of the pull request body. It must name why
the mapped information is unaffected (for example "rename of an untracked scratch
file"). A reviewer may reject the marker; a rejected marker fails the gate, and the
author must update the map instead.

## 5. Gate check logic

1. Compute the changed files from the base to the head.
2. If no changed file matches an important-path glob, pass.
3. If a protected context artifact changed, pass.
4. If a `context-no-op:` marker with a non-empty reason exists, pass and record it.
5. Otherwise fail, and fail closed on any error while computing the change set.

The check reads the glob list from this document so the list has one home.

## 6. Failure message (verbatim)

> This pull request changes an important path but does not update the context map
> (`docs/context/`). Either update the affected map or add a `context-no-op: <reason>`
> line to the pull request body explaining why the mapped information is unchanged.

## 7. Update protocol

Every map update carries a `date` and the `scanned-commit` it was verified at.
Status moves only on cited evidence. A risk note is never deleted without proof of
resolution. Amend surgically; do not rewrite the page wholesale.

## 8. Wiring handoff

To `ci-pipeline-architect` or the human, for installation as a required check. That
skill is **MANUAL-ONLY** and must be invoked by a human, never auto-routed. Wiring is
a job step in `.github/workflows/validate-skills.yml` plus a `record-check` name, not
a one-line addition. If the repository keeps one aggregate required check, this gate
feeds that aggregate rather than adding a separate required name.
