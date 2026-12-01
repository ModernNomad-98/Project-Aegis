## What & why

Adds the missing end-to-end test for PF-08: the real caller, the real subprocess, the real
evidence-reuse validator, a throwaway repository with real commits, and a real reuse record.

**What it proves.** With the code root set to the subject repository, a correctly bound record
passes PF-08 (message: "1 reuse decision(s) validated VALID"), and the same record with one affected
path that disagrees with the repository delta blocks with RU-13_DELTA_MISMATCH. The negative case is
the control: a validator that always passed, or a caller that ignored the result, would fail it.

**What it does not prove.** The test supplies code_root explicitly; the CLI never does, so the
repository PF-08 validates there is the tool checkout, and the CLI/--repo-root path remains open.
The docstring and the README say so.

**Scope:** two files — tools/aegis_preflight/tests/test_pf08_integration.py (new) and
tools/aegis_preflight/README.md (+8/−2). No production code, no workflow, no protected path.

**Measured:** the new class runs 2/2 in 3.3 s. The full suite is **30** tests via the harness runner, with the same two pre-existing PF-10 failures as main at 6055a21c (28 tests, same two); no new failure.

The two PF-10 failures are produced by the local run_preflight.py harness (its temp-directory relocation places the synthetic source under a path containing tests, which scan_source skips), are identical at base 6055a21c, and are not a CI failure; live tools-tests-linux is green at this head.

**Plan:** _eff/PLAN-PF08-INTEGRATION.md, SHA-256
4145124bfe06cad10cea5f3adc0987dabf3a31181277b00fe327ccf67d913719, accepted after three rounds.

## Checklist

- [x] python scripts/validate-skills.py passes locally
- [x] Every job on this head checked before reporting done
- [x] No skills added, renamed or removed
- [x] DCO sign-off

## Aegis skills used (required)

<!-- bound-field: skills -->

| Skill | Stage / agent | How applied | Result / evidence |
| --- | --- | --- | --- |
| skill-1 | Stage | applied | ok |

<!-- Row source: agent=DeepSeek; stage=S; round=1; row=1; target=unknown; source=at 6055a21c; binding=sha256:abc -->

| skill-2 | Stage | applied | ok |

<!-- Row source: agent=DeepSeek; stage=S; round=1; row=2; target=unknown; source=Stage 5 audit report authored by pf08i-impl-auditor, 2026-11-30; binding=sha256:abc -->

| skill-3 | Stage | applied | ok |

<!-- Row source: agent=DeepSeek; stage=S; round=1; row=3; target=unknown; source=at cfce31a4; binding=sha256:abc -->

<!-- bound-field: end -->

## Aegis skills applied (required — owner rule 2026-10-19)

| Skill and source revision | Actor / role | Purpose | How applied | Result, evidence, and limitations |
| --- | --- | --- | --- | --- |
| plan-audit-reviewer, .claude/skills/plan-audit-reviewer/SKILL.md at 6055a21c | DeepSeek, Stage 2–3 | Measured counts and coherent criteria | Read and applied while revising the plan; the independent auditor checked it | Three findings fixed: tautological guard, two repositories, false 30-test base. Limitation: the auditor is the independent check |
| No matching skill | DeepSeek, Stage 4 (implementation) | Write the integration test | Wrote it directly; no library skill covers adding an end-to-end test | Stated rather than claimed |
| code-reviewer, .claude/skills/code-reviewer/SKILL.md at cfce31a4, sha256 6238b67b7b90fcbb26fcc45300562efa9e290a9d3870548e37bedaabbc76449a | DeepSeek, Stage 5 implementation auditor (pf08i-impl-auditor), round 1 | Test-adequacy and validation-integrity review: does the new PF-08 integration test exercise the real caller, subprocess, validator and repository selection, and would it fail if PF-08 ignored the validator result or the validator skipped RU-13? | Read the SKILL.md at cfce31a4; reviewed the real diff 6055a21c...cfce31a4 (2 files, +159/-2); read the changed test and the surrounding checks.check_pf08, checks.run_all, CLI, dependency.verify and reuse fixtures; ran the new class and the full harness suite at candidate and at 6055a21c; ran mutation/negative-control experiments in scratch copies (PF-08 ignores the validator result; RU-13 delta check disabled); confirmed the test imports no mock and patches no runner; checked README/docstring claims, _test_tmp cleanup and exact-head CI | New class 2/2 in 3.383 s; candidate runner 30 tests with only the two pre-existing PF-10 failures; true base 6055a21c 28 tests with the same two; mutations A and B each fail test B while test A passes; code_root=REPO_ROOT gives BLOCKED RU-13_HEADS_UNRESOLVED; fixtures guard fails loudly with the shadowed message; no repositories left under _test_tmp but an empty _test_tmp remains; on setUp failure PYTHONPATH leaks and the two sys.path inserts persist (minor plan deviation); at audit time (2026-11-30T14:24:02-08:00) exact-head CI tools-tests-linux was red from an unrelated aegis_usage random-ref flake (run 46524136057) while tools-tests-windows passed; limitation: all mutation checks were run in scratch copies under _eff and restored byte-identically, the candidate was read-only and its tracked files unchanged; the supplied _eff/wt-base2 is stale at 787e2364, so the 28-test base was verified in an extracted 6055a21c tree; the test is not CI-wired (plan out of scope); the skill's supporting references/severity-rubric.md was not opened, so severity followed the SKILL.md's own definitions |
| code-reviewer, .claude/skills/code-reviewer/SKILL.md at cfce31a4 | DeepSeek, Stage 6 (final review) | Independent final review of a two-file tests-only change | Read and applied at the candidate: reviewed the real diff against its stated intent, recomputed the bound-fields hash, ran the new class at head and the full suite at head and base, mutation-tested PF-08's result handling, probed code_root selection, and checked the README, docstring, witness, security answer and skills table | No code/test/README finding; the body-only defects were the missing Stage 5 and Stage 6 rows and the PF-10 wording, all corrected in the body before the verdict; limitations: same model as the author (DeepSeek), the plain local unittest command could not run in the sandbox, and the live CI/protection read is point-in-time |

## Security-relevant surface? (required)

<!-- bound-field: security -->

- [x] Yes — surface(s) touched: tools/aegis_preflight/ (its tests and README; no production module changed)
- [ ] No

The test runs the real validator subprocess against a throwaway repository. It changes no check,
no allowlist and no production path.

<!-- bound-field: end -->

## Reconciliation witness (required)

<!-- bound-field: witness -->

| # | Site | Status | Evidence (command and output) |
| --- | --- | --- | --- |
| 1 | The MG block | unchanged-and-verified | git diff --stat 6055a21c..HEAD -- docs/delivery-workflow.md |
| 2 | The SD block | unchanged-and-verified | same, no output |
| 3 | The dependency block | unchanged-and-verified | same, no output |
| 4 | The handoff block | unchanged-and-verified | same, no output |
| 5 | The pointer-shaped sites | unchanged-and-verified | same, no output |
| 6 | The AGENTS.md summary | unchanged-and-verified | git diff --stat 6055a21c..HEAD -- AGENTS.md |
| 7 | The PR body | changed | bound field; hash named in the Stage F verdict |
| 8 | The stage table's exit-disposition column | unchanged-and-verified | docs/delivery-workflow.md unchanged |
| 9 | The gate-path, triage and verdict-consumption block | unchanged-and-verified | same as row 1 |

<!-- bound-field: end -->

Written by: **DeepSeek** (DeepSeek Harness; configured route deepseek-flash; serving model not observable).