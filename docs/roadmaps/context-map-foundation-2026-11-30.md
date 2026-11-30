# Context-Map Foundation — plan v3 (revised after Stage 3 rounds 1–2)

**Status:** Stage 2 revision, round 3. **Authority:** owner execution directive of
2026-11-29 (session record). **Program registration:** the canonical list
(`docs/roadmaps/aegis-maturity-package.md` S3) fixes 11 items and forbids a second
list (S2 rule 6). This work carries **no item number**; registering a 12th item is a
governance change escalated to the owner.

**Freeze references:** base `12c48ec6` (origin/main); v1 `f4f88518`; v2 `fa99af33`;
this revision's commit is recorded in the PR.

## 1. Evidence (command → observed output, run at `12c48ec6`)

| Fact | Observed | Command |
| --- | --- | --- |
| `docs/context/` absent | `False` | `Test-Path docs/context` |
| No context-map gate in any workflow | **0** hits for the map-specific pattern; the generic word `context` returns **30** hits across 3 files (`aegis-verdict-gate.yml`, `eval-run.yml`, `validate-skills.yml`) and all 30 are unrelated (verdict-gate status *context*, eval-dispatch *context*) | `Select-String .github/workflows/*.yml -Pattern 'context.map\|co.updat\|REPO_CONTEXT'` → 0; `-Pattern 'context'` → 30 |
| Gate skill's required output fields | **8**, enumerated at `SKILL.md` L107–119 | direct read |
| Test runner used by the repo | `unittest`: 30 hits in `validate-skills.yml`; `pytest`: 0 in workflows, absent from both requirements files | `Select-String` |
| Pre-existing checkout | `370bc8db`; 1,801 behind origin/main; 488 dirty; 614 worktrees | `git -C "C:/src/Project Aegis/Project-Aegis" rev-list --count HEAD..origin/main`; `status --porcelain`; `worktree list` |

**Not measured, not claimed:** the navigation cost of the missing map. The v1
"every agent rediscovers the repository" sentence is withdrawn.

## 2. Objective

(a) One canonical, **authored** context map, committed, stamped with its date and the
commit it was scanned at.
(b) A deterministic validator that fails when the map is structurally broken or names
a path that does not exist at that commit.
(c) `docs/context/GATE-SPEC.md` carrying the gate skill's **eight** required output
fields (below), so a later authorized change can wire it without redesign.

The gate is **not wired**; no agent is routed to the map. The only existing pointer is
`AGENTS.md` L45, which `docs/roadmaps/aegis-maturity-package.md` lists as a protected
surface. Discoverability needs a separate authorized change, and this plan says so.

## 3. Scope

In: `docs/context/INDEX.md`; `docs/context/map/<domain>.md` (≥5 domains);
`docs/context/GATE-SPEC.md`; `tools/context_map/check.py`; `tools/context_map/tests/`.

Out: CI wiring (tests will not run in CI — recorded, not hidden); the generator;
evidence reuse; any edit to `AGENTS.md`, workflows, or protected paths.

**Generator deferred.** No measurement shows a generated inventory beats
`git ls-files`/`grep`; the reused skill's own order is "offer the minimal map shape
first" (`SKILL.md` L159–161). The generator waits for that measurement.

## 4. Line-cited summary of the reused skill (paraphrase; citations exact)

- Eight output fields: protected context artifacts; important-path globs; co-update
  rule; escape-hatch mechanics; gate check logic; verbatim failure message; update
  protocol; wiring handoff — `SKILL.md` L107–119.
- Hand the wiring to `ci-pipeline-architect` or the human; this skill does not edit
  pipeline files — `SKILL.md` L95–100.
- Date + scanned-SHA on every update; amend surgically — `SKILL.md` L87–88, L93–94, L128.
- Minimal shape first when no artifact exists — `SKILL.md` L159–161.

## 5. Design

**Map structure (authored).** `INDEX.md` holds the required sections, each non-empty:
*Purpose*, *Domains*, *Important paths*, *Known unknowns*. A domain entry is a heading
with an `owner:`, a `root:`, and a `paths:` list. Every `paths:` entry is
repo-relative and must sit under that domain's `root:`. Each domain also names ≥1
`entry_point:` and the map names ≥1 important path.

**Path recognition rule (explicit, so the validator never guesses).** The validator
checks **only** entries in `paths:` and `entry_point:` lists and the *Important paths*
section's list. A backticked token elsewhere (`git`, `INDEX.md`, `scanned-commit`) is
prose and is not validated — a fixture proves it.

**Header.** `date: YYYY-MM-DD` and `scanned-commit: <40-hex>`, both required. The
validator requires `scanned-commit` to be an **ancestor of HEAD** and reports its
distance, so a green result is not silent about age. It does not claim the map is
current, only that it was true at that commit.

**Out of scope by construction:** semantic correctness, drift after the scanned commit,
untracked files.

## 6. Acceptance criteria (each falsifiable; every negative case has a fixture)

1. `python tools/context_map/check.py --repo .` exits 0 on the committed map.
2. A fixture whose map body is marker-only fails.
3. A fixture whose `paths:` entry `docs/does-not-exist.md` fails, naming that path.
4. A fixture with a domain lacking `owner:` fails, naming the domain.
5. A fixture lacking `scanned-commit` fails; a separate fixture lacking `date` fails.
6. A fixture whose `scanned-commit` is not an ancestor of HEAD fails.
7. A fixture whose `paths:` entry sits outside its domain's `root:` fails.
8. A fixture containing the backticked non-path token `git` outside a `paths:` list
   still passes (proves prose is not treated as a path).
9. Over the real map, a test asserts: ≥5 domains; each has owner, root, ≥1 path under
   that root, and ≥1 entry point; the *Important paths* section is non-empty.
10. `docs/context/GATE-SPEC.md` contains all eight field headings from `SKILL.md`
    L107–119, and its wiring handoff names `ci-pipeline-architect`; a test asserts both.
11. `python -m unittest discover -s tools/context_map/tests -p "test_*.py" -v` passes.
12. `git diff --stat 12c48ec6..HEAD` touches only `docs/context/**`,
    `tools/context_map/**`, and the plan file.

## 7. Validation strategy

AC11 runs locally with the same command CI uses for other tools
(`validate-skills.yml` L566), so later wiring is a one-line addition. AC2–8 are
negative tests over checked-in fixtures, each asserting a named failure.

## 8. Rollback

Additive commit; `git revert` restores the tree. No existing file is deleted or
edited, so rollback has no data-loss surface.

## 9. Risks and limits

- Structural validity is not semantic correctness; the map can be well-formed and
  wrong in emphasis. `INDEX.md` carries judgement; the validator does not.
- No drift detection, no CI enforcement, no agent routing in this increment.
- Independent audit is a separate agent context, **not** a different model (one provider).
- Only tracked paths are checked.

## 10. Cost

Estimate: **60 minutes** wall from Stage 2 revision to Stage 5 (implement 30, audit and
validation 20, final review 10). Stage 3 rounds: v1 REVISE (round 1), v2 REVISE
(round 2). Candidate heads: **2** so far (`f4f88518`, `fa99af33`); this revision is
head 3. A third non-accepting verdict reaches the round limit and stops the stage.
