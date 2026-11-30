# Context-Map Foundation — plan v2 (revised after Stage 3 audit)

**Status:** Stage 2 revision, round 2. **Authority:** owner execution directive of
2026-11-29 (session record). **Program registration:** the Aegis Maturity Package
canonical list (`docs/roadmaps/aegis-maturity-package.md` S3) fixes **11** named items
and forbids a second maintained list (S2 rule 6). This work therefore carries **no
item number**; registering a 12th item is a governance change escalated to the owner,
not assumed here.

**Freeze references:** base `12c48ec6` (origin/main), plan commit `f4f88518` (v1),
this revision's commit is recorded in the PR.

## 1. Evidence (each row: command and observed output)

| Fact | Observed | Command |
| --- | --- | --- |
| `docs/context/` absent | `False` | `Test-Path docs/context` (clone @ `12c48ec6`) |
| No wired context gate | 5 workflow files, none references a context check | `Select-String .github/workflows/*.yml -Pattern 'context'` → 0 |
| Existing gate skill defines deliverables, not a distinction | "Deliverables: important-paths list, co-update rule with a declared (never silent) no-change-needed escape hatch, check logic + failure message, protocol doc" | `.claude/skills/context-co-update-ci-gate/SKILL.md`, description block |
| The words "structural"/"generated"/"semantic" occur in that skill | `structural` **0** hits; `semantic` only "Skip semantics" (L155) | `Select-String` |
| Test runner used by this repo | `unittest` — 30 hits in `validate-skills.yml`; `pytest` 0 hits in workflows and absent from both requirements files | `Select-String`; `requirements*.txt` |
| Pre-existing checkout state | `370bc8db`; **1,801** behind origin/main; **488** dirty; **614** worktrees | `git -C "C:/src/Project Aegis/Project-Aegis" rev-list --count HEAD..origin/main`, `status --porcelain`, `worktree list` |

**Not measured, and not claimed:** the navigation cost of the missing map. v1 said
"every agent rediscovers the repository"; that is withdrawn. What is demonstrated is
absence of the artifact and of any wired gate — not the cost of that absence.

## 2. Objective

(a) One canonical, **authored** context map for Project Aegis, committed, with a
header naming its date and the commit it was scanned at.
(b) A deterministic validator that fails when the map is structurally broken or names
a path that does not resolve at the recorded commit.
(c) The gate specification the existing skill requires (important-paths list, declared
no-op escape hatch, failure message, update protocol), committed as a spec.

**Explicitly not delivered:** the gate is **not wired**, and no agent is routed to the
map. The only existing pointer is `AGENTS.md` line 45 ("use the repository's context
map or index if it has one"), which `docs/roadmaps/aegis-maturity-package.md` lists as
a **protected surface**. Discoverability therefore requires a later, separately
authorized change to a protected entry point. This increment ships an unreferenced
artifact and says so.

## 3. Scope

In: `docs/context/INDEX.md`; `docs/context/map/<domain>.md` (≥5 domains);
`docs/context/GATE-SPEC.md`; `tools/context_map/check.py`; `tools/context_map/tests/`.

Out: CI wiring (tests will not run in CI — recorded as a limitation, not hidden); the
generator; evidence reuse; any change to `AGENTS.md`, workflows, protected paths.

**Why the generator is deferred.** v1 planned a generator with no measurement that a
generated inventory beats `git ls-files`/`grep`. The reused skill's own order is to
"offer the minimal map shape first" (`SKILL.md` L159–161). A generator is justified
only by a measurement this increment does not have; it moves to a later item gated on
that measurement.

## 4. What the reused skill requires (line-cited, not paraphrased)

- Deliverables: important-paths list; co-update rule with a **declared** no-change
  escape hatch; check logic **and failure message**; protocol doc — `SKILL.md` L69–119.
- Every update stamps **date + commit SHA scanned** — `SKILL.md` L87–88, L128.
- Amend **surgically; no wholesale rewrites** — `SKILL.md` L93–94.
- Offer the minimal shape first when no artifact exists — `SKILL.md` L159–161.

Where this plan departs from the skill (no CI gate; no automatic co-update), the
departure is stated above rather than attributed to the skill.

## 5. Design

**Map.** `INDEX.md` is a short entry point: purpose, domain table (domain, owner,
path globs, entry points), important paths, known unknowns. Each `map/<domain>.md`
lists that domain's source roots, entry points, and what depends on it. Authored, not
generated; every listed path must resolve.

**Validator.** `check.py` parses the header (`scanned-commit`, `date`), then checks:
every backticked repo path in the map exists via `git cat-file -e <sha>:<path>`;
every domain section has an owner and ≥1 path; every required section is non-empty;
the scanned commit exists. It exits non-zero naming the first violation. It does **not**
claim semantic correctness.

**Freshness in this increment:** the validator binds content to a commit. Detecting
that the map has *drifted* from a later commit is a gate-time concern, deferred with
the gate.

## 6. Acceptance criteria (each falsifiable; a marker-only map must fail)

1. `python tools/context_map/check.py --repo .` exits 0 on the committed map.
2. A fixture whose map body is empty except the header fails AC1 (content is required).
3. A fixture listing `docs/does-not-exist.md` fails, naming that path.
4. A fixture with a domain section lacking an owner fails, naming the domain.
5. A fixture whose header lacks `scanned-commit` fails.
6. The real map contains ≥5 domains, each with owner + ≥1 existing path (asserted by test).
7. `python -m unittest discover -s tools/context_map/tests -p "test_*.py" -v` passes.
8. `git diff --stat 12c48ec6..HEAD` touches only `docs/context/**`,
   `tools/context_map/**`, and the plan file.

## 7. Validation strategy

AC 7 runs locally; the same command CI uses for other tools
(`validate-skills.yml` L566) is used so the wiring, when authorized, is a one-line
addition. AC 2–5 are negative tests over checked-in fixtures.

## 8. Rollback

Additive commit; `git revert` restores the tree. No existing file is deleted or
edited, so rollback has no data-loss surface.

## 9. Risks and limits

- Structural validity is not semantic correctness; the map can be accurate in shape and
  wrong in emphasis. `INDEX.md` carries the judgement; the validator does not.
- No drift detection and no CI enforcement in this increment.
- No agent is routed here until a protected entry point changes (escalated).
- Independent audit is a separate agent context, **not** a different model (one provider).
- Only tracked paths are checked; untracked working-tree divergence is not detected.

## 10. Cost

Estimate: **60 minutes** wall from Stage 2 revision to Stage 5 (implement 30, audit and
validation 20, final review 10). Rounds at Stage 3: v1 REVISE (round 1), this revision
(round 2). Candidate heads: 1 (`f4f88518`) so far.
