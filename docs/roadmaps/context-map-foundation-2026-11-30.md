# Aegis Maturity Package — item 12: Context-Map Foundation and Delivery-Efficiency Measurement

**Status:** Stage 2 plan, frozen. **Owner authority:** direct execution directive of
2026-11-29. **Item name (readable):** *Context-Map Foundation and Delivery-Efficiency
Measurement*. **Reference label:** AM-12 (tracking field only, never the name).

**Why this item exists, in one line:** Aegis ships the *design* of a context
co-update gate but has no context map for itself, so every agent rediscovers the
repository and the gate has nothing to enforce.

## 1. Evidence (measured in this initiative; commands and outputs in the preflight record)

| Observation | Value | How |
| --- | --- | --- |
| `docs/context/` exists | **No** | `Test-Path docs/context` |
| Clean base available | `12c48ec6` (main) | fresh HTTPS clone |
| Pre-existing checkout | `370bc8db`, 1801 commits behind, 488 dirty entries | `git rev-list --count HEAD..origin/main`; `git status --porcelain` |
| Registered worktrees in that checkout | **614** | `git worktree list` |
| Context-gate design already present | `.claude/skills/context-co-update-ci-gate/SKILL.md` (10,880 b) | direct read |
| Delivery control plane present | `tools/aegis_delivery_control/` (authority, contracts, adapters, ci_durations, evidence, dispatch) | directory listing |
| Model diversity available for independent audit | **None** — one provider `deepseek-account` | `list_subagent_models({})` |

## 2. Objective

Give Project Aegis a canonical, deterministically generated, verifiable context map,
so that (a) a new or resuming agent can navigate the repository without rediscovery,
and (b) the existing context co-update gate has a real artifact to govern.

## 3. Scope

In scope, this increment:
1. `tools/context_map/generate.py` — deterministic generator (stdlib only, offline).
2. `tools/context_map/check.py` — structural + freshness check for the generated map.
3. `docs/context/INDEX.md` — short, human-authored navigation index.
4. Generated `docs/context/code-index.md` and `docs/context/map/<domain>.md`.
5. Tests: determinism, structure, staleness detection.

**Explicit exclusions:** no CI wiring, no required-check changes, no protected-path
edits, no change to `docs/delivery-workflow.md`, no evidence-reuse implementation
(that is a later item), no consumer-package changes, no deletion of any existing file
or worktree.

## 4. Reuse (do not rebuild)

- `context-co-update-ci-gate` — its required artifact names, declared no-op rule and
  "structural vs generated vs semantic" distinction define what the check must and
  must not claim.
- `tools/aegis_delivery_control/ci_durations`, `evidence`, `contracts` — later items;
  not modified here.
- `tools/plan_preservation/lint.py` — pattern for a small stdlib validator with tests.

## 5. Design

**Generated vs authored, separated by file and by marker.** Generated files carry a
`<!-- generated: context_map v1 -->` header and are rewritten whole; `INDEX.md` is
authored and never overwritten. A generated file that lacks the marker is treated as
authored and is never replaced (fail closed).

**Domains are discovered, not invented.** A domain is a top-level directory that
contains tracked source or documentation (e.g. `tools`, `scripts`, `.github`,
`docs`, `.claude/skills`). Dependency edges are derived from imports where cheaply
extractable, and otherwise recorded as `unknown` — never guessed.

**Freshness is a content hash over the inputs the generator read**, stored in the
generated header (`source-set: <sha256>`). `check.py` recomputes it and fails on
difference. This is *generated-map consistency*; it is not a claim of semantic
correctness, and the check output says so.

## 6. Acceptance criteria (each observable)

1. `python tools/context_map/generate.py --repo . ` exits 0 and writes the map.
2. Running it twice on the same revision produces **byte-identical** output.
3. `python tools/context_map/check.py --repo .` exits 0 on a fresh generation.
4. It exits non-zero, with a named reason, when a mapped source file is added or
   removed without regeneration.
5. A file without the generated marker is never overwritten; a test proves it.
6. `python -m pytest tools/context_map/tests -q` passes.
7. No file outside `docs/context/` and `tools/context_map/` is modified.

## 7. Validation strategy

Determinism (2), structure (3), negative case (4), safety (5), unit tests (6),
scope diff (7). Hosted CI is not modified, so no required-check change is implied.

## 8. Rollback

Single commit; `git revert` restores the prior tree. Generated files are additive and
no existing file is deleted, so rollback has no data-loss surface.

## 9. Risks and limits

- Generated maps can be *structurally valid and semantically wrong*; the check will not
  claim otherwise, and `INDEX.md` remains the place for human judgement.
- Import extraction is language-specific; unknown edges are recorded as unknown.
- This increment does not yet enforce co-update in CI (deliberate: enforcement needs a
  proven generator first).
- Independent audit here is a separate agent context, **not** a different model; the
  verdict must state that limitation.

## 10. Estimated wall time

90 minutes for this work package (Stage 2 through Stage 5). Recorded per the review
economy rule; actual time will be reported.
