# Contributing

**Reading key for this guide:** AI means *artificial intelligence*; a PR is a
*pull request*, the proposed change reviewed before merge; and CI means
*continuous integration*, the automated checks run for that change.
`AEGIS-APR-002` is approval entry 002 in the
[owner approval register](docs/approvals/APPROVAL_REGISTER.md). Codes such as
`D34` identify dated decisions in the
[reconciliation record](docs/reconciliation/step-0-reconciliation-v4.md).
Later, DCO means *Developer Certificate of Origin* (the commit sign-off
requirement), CLA means *Contributor License Agreement*, and YAML is the
structured text format used for skill metadata.

Contributing to this project follows **[Zero Trust AI Engineering Discipline](docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md)**
(Zet-AI Engineering for short) —
*"Never trust, always verify — every step of the lifecycle. Assume drift. Demand evidence.
Track everything."* This project teaches that discipline as a skill library; it also
practices it on itself. Whether you are a human contributor or an AI assistant, the rules
below are how work gets done here: nothing is trusted from memory, assertion, or a closeout
summary — every claim is verified against the real repository, the real validator run, and
the real approval record before it is trusted or merged.

## Operating rules

Each rule is enforceable, and each carries the reason it exists — drawn from this project's
own proven practice, including failures it absorbed during its own construction.

1. **One coordinated writer per checkout.** Use isolated worktrees for separate changes;
   read-only review agents may work in parallel under the owner's standing grant.
   *Why:* concurrent sessions share one checkout and collide — branch squatting and
   stale-memory re-merges — a proven failure mode here.

2. **Evidence before merge.** Every change is independently verified — validator green, and
   claims checked against the actual repo state (git, PRs, files) — before it merges. The
   stage order and the exact-head rule are the
   [delivery workflow](docs/delivery-workflow.md).
   *Why:* a closeout is a claim, not proof; trusting it instead of checking is exactly how
   rot sets in.

3. **Merge under human authority; do not arm auto-merge.** For this source repository,
   read the [owner approval register](docs/approvals/APPROVAL_REGISTER.md) before
   requesting consent already granted. AEGIS-APR-002 permits administrator merges
   of authorized work without repeated case-by-case approval. Verify the reviewed
   revision and CI results before merging. The current default is that all
   GitHub Actions checks pass. `gate-guard` is the CI check that fails when a PR
   changes a protected file. If it fails for that reason alone, an independent
   review and an owner exception are required before an administrator merge;
   AEGIS-APR-002 alone does not waive the newer all-green instruction. The
   exception is normally separate and PR-specific: entries
   [AEGIS-APR-005](docs/approvals/APPROVAL_REGISTER.md#aegis-apr-005-pr-104-protected-file-guard-exception)
   and [AEGIS-APR-010](docs/approvals/APPROVAL_REGISTER.md#aegis-apr-010-pr-119-protected-file-guard-exception)
   show exceptions limited to those PRs. The one standing exception,
   [AEGIS-APR-047](docs/approvals/APPROVAL_REGISTER.md#aegis-apr-047-standing-gate-guard-exception-for-four-ber-files),
   covers only PRs whose changed protected paths are all among four named
   Behavioral Eval Runner (BER) files and applies only when all its conditions
   are met. Never weaken the guard to make it green.
   *Why:* the owner controls merge authority, including standing delegation. This
   source-specific grant overrides generic skill defaults here and does not transfer
   with copied skills. See the [merge policy](docs/reconciliation/auto-merge-policy.md).

4. **Track every decision.** Material decisions are recorded in
   [`docs/reconciliation/step-0-reconciliation-v4.md`](docs/reconciliation/step-0-reconciliation-v4.md)
   §5 as dated `D`-entries. Decisions are immutable once recorded: correct forward with a new
   entry, never rewrite history.
   *Why:* if the decision record can be silently edited, no one can trust what was decided —
   and decisions get re-litigated (drift).

5. **Verify state before acting.** Reconcile memory and assumptions against live git/PR
   reality before making any change; never act on remembered state alone.
   *Why:* sessions acting on stale memory is a documented incident here — a path that exists
   is not proof it is the right repo, and a remembered commit hash is not the current one.

6. **Full closeouts with honest gaps.** Every task ends with what was done **and** an
   explicit *"intentionally not done"* section (write "None" when empty). An unqualified
   "complete" is allowed **only** once every gap is closed with evidence.
   *Why:* a silent scope reduction reported as "done" is the most expensive kind of drift —
   it is discovered only when the missing work is needed.

7. **Small, reviewable diffs; exact-file staging; branch identity verified before every
   commit, push, and PR.** Stage the specific files you changed — never `git add -A` on a
   shared checkout — and run `git branch --show-current` before each commit/push/PR.
   *Why:* small diffs get real review; exact staging and a branch check prevent committing a
   neighbor session's work or pushing to the wrong branch.

8. **The validator is the structural gate.** `python scripts/validate-skills.py` must pass
   (**exit 0**) before any PR. One-time local setup: `python -m pip install -r requirements.txt` — the
   strict frontmatter parse (D50) requires it, and the validator fails closed without it
   (CI installs it automatically). Skills that do not register in the
   catalog and README fail validation.
   For full offline coverage, install `requirements-ci.txt` and follow the
   [CI reproduction guide](docs/offline-ci.md).
   *Why:* the validator checks that the library's structure is intact; a
   red validator means the change is not shippable, full stop.

9. **Follow the delivery workflow.** Every change moves through the seven stages
   in [`docs/delivery-workflow.md`](docs/delivery-workflow.md): plan, independent
   plan audit, implement, independent implementation audit, validate, final
   independent pull-request review, then merge. A plan is always required but its
   size is proportional to the change. A moved head **voids** the verdicts bound
   to the old head, and no merge happens before the final review is posted,
   accepted and verified against the exact candidate head. That page is
   canonical; this rule is a reference to it, not a copy of it.
   *Why:* the stages separate the agent that proposes work from the agent that
   checks it, and a rule that lives only in a session's memory is not a rule —
   it is a habit nobody can audit.

10. **Apply Aegis skills and record review evidence.** Before working, find and read the matching Aegis skill; before merge, the pull request carries the owner-mandated "Aegis skills applied" section and the review-feedback dispositions. The rule is stated once in [docs/role-a-source-library-rules.md](docs/role-a-source-library-rules.md); this rule is a short non-normative pointer and that page governs.
   *Why:* skills and review evidence are what let a reviewer tell what was actually checked from what was merely claimed, and a session-only practice cannot be audited.

## Write documentation for a new reader

Every changed documentation page should make sense to a human developer or an
artificial intelligence agent arriving without this project's conversation
history. The reviewer must be able to explain the page's purpose, normal use
and current limits from the page itself.

1. Open with what the page or component is for and who should read it. Put the
   normal workflow before implementation history or decision codes.
2. Expand an abbreviation on first use and explain numbered project codes in
   plain words. For example, write “Behavioral Eval Runner (BER)” and explain
   that `CP-WP-003` means control-plane work package 003. A bare code is a
   reference, not an explanation.
3. Use descriptive headings and separate distinct functions into short
   paragraphs, lists or labeled tables. Explain what a command accepts,
   produces or changes, and include a concrete example when prose alone is
   hard to follow. Verify read-only or offline examples in a safe fixture.
   Check commands that install, delete, deploy, spend or contact a provider
   against their parser or source; run them only within the task's recorded
   authorization. Angle-bracket placeholders can be interpreted as redirection
   by a shell.
4. Distinguish shipped behavior from proposed, blocked or historical behavior.
   A passing synthetic check is not proof of a live host or model result.
5. Link to the authoritative design, backlog or evidence record for detailed
   contracts. Check relative links and referenced commands against the files
   and source revision being reviewed. Preserve immutable historical records;
   add a dated explanation instead of silently rewriting their claims.
6. In the pull request, name the pages reviewed and any pages still waiting
   for the repository-wide readability sweep. Ask an independent reviewer to
   describe the component's purpose and normal use from the documentation
   alone, then correct any gap they find.
7. Name the counting method of every published count, and take a change size
   from `git diff --numstat` or a genuine ancestor range — never a two-dot diff
   between unrelated tips, which reports unrelated files as deleted. A line
   count is a **newline count**: the number of `0x0A` bytes in the raw file, so
   `Measure-Object -Line` is forbidden for line counts, because it silently
   drops blank lines. Say whether a figure is a file's length (newline count) or
   a change size (added plus deleted); never place a non-blank count beside a
   line count; and check explicitly whether a trailing newline moved, because
   that changes a file's length by one.

The [documentation readability backlog](docs/roadmaps/aegis-documentation-readability-backlog.md)
tracks the full repository sweep and reviewed batches. These rules apply to
new pages and edits now; they do not imply every older page has passed review.

## How to add a skill

1. Copy the `_template` skill directory to `.claude/skills/<your-skill-name>/` and rename it
   so `name` matches the new directory.
2. Rewrite every section against
   [`docs/skill-generation-standard.md`](docs/skill-generation-standard.md) — required
   sections, description length, discriminating triggers, overlap avoidance, and evals.
   Description contract: strict-YAML-valid (single-quote it if it contains `: `), parsed
   value < 1024 chars, capability front-loaded; manual-only skills carry the
   `MANUAL-ONLY; never auto-invoke. ` sentinel first *(validator-enforced — see the
   Portability contract in the standard)*.
3. **Register the skill on every surface it must appear on.** "Register in the README" is not
   one table — it is all of the surfaces below. The validator mechanically enforces the
   deterministic parts (3a, 3b, 3d, and the family-count reconciliation); the judgment parts —
   3c's flagship choice, 3e's role decision, 3f's pillar link — are yours. The rule lists them
   all so "register the README" can't quietly mean "add to one table and forget the rest":
   - **3a. [`docs/skills-catalog.md`](docs/skills-catalog.md)** — add the skill to the
     appropriate section. *(validator-enforced: the name must appear.)*
   - **3b. [README](README.md) → the "Skills (shipped)" table** — add the skill's row.
     *(validator-enforced: the name must appear.)*
   - **3c. [README](README.md) → the roster family under "What's in the library"** (the numbered
     family list) — if the skill is a flagship example of its family, add it to that family's
     `*e.g.*` list, and **increment that family's count** in the `*(Phase/D, N)*` marker. If it
     starts a **new** family, add the family line **and** increment the marked
     `FAMILY-COUNT`. *(The flagship choice is judgment; the family-count total is
     validator-enforced — see 3d.)*
   - **3d. [README](README.md) → the count claims** — the current-total ("N skills") and the
     family count ("N discipline families") must match reality. The authoritative numbers are
     wrapped in `<!-- SKILL-COUNT -->…<!-- /SKILL-COUNT -->` and
     `<!-- FAMILY-COUNT -->…<!-- /FAMILY-COUNT -->` markers in the "What's in the library" intro;
     update the number inside the markers. *(validator-enforced: the marked skill-count must
     equal the real skills on disk, and the family counts must reconcile — see rule 8.)*
   - **3e. [README](README.md) → the "The roles Aegis can play" table** — add or update a row
     **only if** the skill represents a **new user-facing capability/role** not already covered.
     This is a judgment call: most skills extend an existing role and need **no** new row; a
     genuinely new capability does. Worked example — the D42 CONSTRAIN/CURATE design pack
     warranted a new row ("an AI agent operating-environment architect") because it added a design
     capability the roles table did not yet name. *(Judgment — the validator only checks that the
     section exists.)*
   - **3f. [`docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md`](docs/ZERO_TRUST_AI_ENGINEERING_DISCIPLINE.md)**
     — **only if** the skill enforces or is named under a doctrine pillar: update that pillar's
     skill references, and never leave a "(planned)" marker once the skill ships (the D41→D42
     honesty loop). *(Judgment — not validator-enforced.)*

   **The same list runs in reverse:** when renaming or retiring a skill, also grep
   `docs/paths/` and the README picker for the old name — `skill-deprecation-planner`'s
   reverse-link sweep, a full-text search of the repository for the skill's name,
   also reaches `docs/paths/`.
4. Run `python scripts/validate-skills.py` and confirm it reports the new count with exit 0
   before opening a PR (rule 8).

## How to bank a decision

Record material decisions as dated `D`-entries in §5 of
[`docs/reconciliation/step-0-reconciliation-v4.md`](docs/reconciliation/step-0-reconciliation-v4.md).
Number the entry after the last one, date it, and state what was decided and why. Never edit
a prior entry to change history — supersede it with a new, forward-correcting entry (rule 4).

## On self-auditing

Rules 2 and 8 are enforced by human review plus the validator — and now by the library's own
judgment layer. The shipped skill **`skill-quality-reviewer`** (built D18; see the
reconciliation doc, §3) automates that self-audit — checking a skill-adding change against the
generation standard and the validator gate so every addition gets the review the standard
demands.

README presentation-drift — a stale skill count, a renamed skill left un-updated in a table, a
family added without bumping its total — was caught **by hand** more than once during this
project's own construction. Per the discipline's own rule, *anything caught by hand twice
becomes a machine check* (Part C of the D43 decision): the validator now reconciles the README's
authoritative counts against reality — **`check_readme_counts`** (the marked `SKILL-COUNT` must
equal the skills discovered on disk) and **`check_readme_family_roster`** (the roster's per-family
counts, plus the one `project-orchestrator` front door, must sum to the real total, and the number
of family lines must equal the `FAMILY-COUNT` marker). These are hard errors; a roster that can't
be parsed at all degrades to a warning rather than blocking every PR. The map is now held to the
territory mechanically, not by memory. See the **D43** entry in
[`docs/reconciliation/step-0-reconciliation-v4.md`](docs/reconciliation/step-0-reconciliation-v4.md)
§5 for the decision.

## External contributions

Contributions are welcome from anyone. External contributions are reviewed by the
maintainer before merge; pull requests touching a security-relevant surface
receive an additional explicit security review. Outside contributions are never
self-merged.

Those **security-relevant surfaces** include `scripts/`, `.github/`, `AGENTS.md`,
agent definitions in any `.claude/agents/` directory (root or nested,
recursively), Claude Code and Git configuration at any depth
(`.claude/settings.json`, `.claude/settings.local.json`, `.mcp.json`,
`.claude/commands/`, `.claude/hooks/`, `.claude-plugin/` and `.gitattributes`),
every path the protected-file guard matches, the Behavioral Eval Runner and
approval/evidence tooling under
`tools/`, pinned dependency files, the
[owner approval register](docs/approvals/APPROVAL_REGISTER.md),
[`docs/skill-generation-standard.md`](docs/skill-generation-standard.md) §5, and
any skill's frontmatter invocation posture (`disable-model-invocation` or the
MANUAL-ONLY sentinel), its **Security Rules**, or its **Stop Conditions**.
The mechanically enforced [protected-file guard](docs/offline-ci.md) covers
validation and execution-control paths; its list is not the full security-review scope.

Every PR, from the maintainer or an outside contributor, must answer the
**Security-relevant surface?** question in the
[PR template](.github/pull_request_template.md): **No**, or **Yes** with the
surfaces from the list above that the PR touches. The rest of the template's
checklist is advisory. An outside contribution that touches any listed
surface gets the additional security review described above, whatever it answers.

Before opening a PR:

- The validator and self-tests must be green — `python scripts/validate-skills.py`
  and `python scripts/tests/test_validator.py`.
- Review the [offline CI checks](docs/offline-ci.md) for contract-audit, BER and
  acceptance coverage, local reproduction, and evidence retained on failures.
- Sign off every commit under the [Developer Certificate of
  Origin](https://developercertificate.org): `git commit -s` adds the
  `Signed-off-by:` line. There is **no CLA** — Apache-2.0 §5 already governs the
  license of inbound contributions. CI enforces DCO, except for two machine
  authors that cannot sign off — `dependabot[bot]` and `github-actions[bot]`
  (decision D60 in [the reconciliation
  record](docs/reconciliation/step-0-reconciliation-v4.md); the exemption is
  not an authentication boundary). Fix a missing sign-off with
  `git commit --amend -s` or `git rebase --signoff`.

Pull requests from forks run CI with read-only tokens by default.
