# Consumer starter package (v2)

Status: **normative definition of the v2 consumer starter package.** This page
defines one fixed, dependency-checked installation for a beginner's first product
slice. It is measured against the Project Aegis source tree at commit
`7563dc15c8bceb473ab129c534e312b9cc684ea2` (tree
`a750ed95fee2011d51364894c0acdb8771dfe46c`). It is not an installation log
and not an acceptance record: the first native-host acceptance record is produced
separately, after the run it describes, and nothing here is evidence that the
procedure has already been executed on your machine. Section 7.1 does report a
local verification run of the published block; that is a check of the block, not
an acceptance result for your repository.

**Revision (2026-10-28).** v2 differs from v1 in one respect: it installs the two
`scoped-approval-register` files that the composed `docs/project-state.md` schema
requires (sections 2.2 and 3), so the set is **41 files / 18 skills** instead of
39 files / 17 skills. The v1 evidence record
(`docs/evidence/consumer-readiness/local-starter-v1.md`) stays byte-unchanged as
history, but the definition is this page and it is revised here: only the record
is frozen, not the v1 wording. **A native run of this v2 definition was executed
on 2026-10-28** on the measured Windows host (PowerShell 7.6.6, Git
2.55.0.windows.5, absolute Git `sh`): the published harness installed at the
pinned commit with exit 0, the 41-file pins and the aggregate below. Its evidence
record is [local-starter-v2](evidence/consumer-readiness/local-starter-v2.md):
one host's install evidence, not consumer readiness, a second host or a J1
acceptance result, with every retained UNRUN listed there. The derived numbers in
sections 2.3, 7.1 and 9.2 are recomputed from the pinned commit's bytes, not
copied from the v1 record.

**Revision (2026-10-28, install mode).** The procedure now takes an explicit
`-Mode`. `human-only` installs for an owner who makes their own commits: the
install makes no commit and changes no Git identity. `agent-commit` is the route
for an agent that will commit, and its effective author and committer must be
valid non-owner identities; an owner match still stops at exit 42. The mode is
the owner's explicit statement, is checked before any copy and is recorded in the
install record; an unstated or unrecognised mode stops at exit 43 when the target
is usable. The missing-owner stop (exit 41), the startup gate, the 41-file set, its
pins and its aggregate are unchanged. Native before/after evidence is in
[human-commit-install-v1](evidence/consumer-readiness/human-commit-install-v1.md).

**Revision (2026-11-13, Layer 2).** The Layer 2 revision adds `.claude/skills/model-routing-policy/SKILL.md` - the capability-based, model-agnostic routing policy moved out of the orchestrator reference - so the set is now **42 files / 19 skills** (40 skill files plus the 2 startup files). The orchestrator `SKILL.md` points to the new skill and the reference file no longer carries a duplicate section. This is the content half: the page's contract and the test fixtures are updated in the same pull request at pin `2fef11dd43fe6e943e99c7948ebeaca95d138072`; page re-acceptance (Phase B) follows separately. This revision makes no readiness, publication, human-usability or acceptance claim; the measured 42-file P8/P9 run is a local verification of the published block, not consumer readiness.
**Revision (2026-11-18, T-15 design round / Option A).** This revision re-pins the starter definition to commit `191dbcd5a6f84ab531df1063093830261f936f09` (tree `675dd8c622fa6370e01a0a764becbb9b3e012a7d`) with a **53-file package**: 20 skills (41 skill-directory files), the two startup files, the nine consumer-safe path guides and `tools/skills-manifest.json`. `complete-project-checkpoint` (manual-only) and `docs/skills-catalog.md` are no longer installed; the advisor gets a catalog-missing fallback; the four-marker P1 probe is restored (consumer 0/4, source 4/4); and the guides now carry the source-only link notice made in the preceding content PR. The byte/LF/SHA rows for that revision were measured at that pin.

**Revision (2026-12-09, consumer starter re-pin).** This page revision installs package pin `7563dc15c8bceb473ab129c534e312b9cc684ea2` (tree `a750ed95fee2011d51364894c0acdb8771dfe46c`), so a new product receives the merged local-resource cleanup rule in `AGENTS.md`. The observed package is **57 files / 21 skills (45 skill-directory files)**: the 21 skills, the two startup files, the nine consumer-safe path guides and `tools/skills-manifest.json`. The count changed from 54 because the owner-approved `aegis-feedback-tracker` skill (B-019) is added to the package definition at the unchanged pin: its `SKILL.md` and two references are three new rows, and the tracker is installed for the startup contract, not as a J1 step owner. The pinned `project-orchestrator` already cites `references/answer-shape.md`; that is why the prior revision was 54. The byte/LF rows, aggregate and harness constants below are measured at this pin. Page revision (2026-12-09), package pin (`7563dc15…`) and observed count (57) are three separate facts; none is substituted for another. This revision makes no readiness, publication, acceptance or human-usability claim.

**Reading key.** **Role A** is the Project Aegis source repository; **Role B** is
your own consumer/product repository, which copies Aegis files into its workspace.
**J1** is the first consumer journey this package supports (below). **MANUAL-ONLY**
marks a skill a human must name explicitly before it is used. **UNRUN** means not
executed, with the exact remaining action named; it is never a pass. `$SRC` is a
clone of the source repository at the pinned commit and `$TGT` is your product
repository.

## 1. What this package is, and what it does not prove

The starter package is the exact, enumerated set of files a beginner copies into a
new product repository so that the Aegis front door works with nothing missing. It
exists because the previously documented beginner route — clone the whole source
repository, then copy the skill folders you want — carries no statement of which
files a chosen skill actually needs, and the front door's documented workflow reads
files that route does not copy.

### 1.1 The journey it supports (J1)

J1 is the beginner's first end-to-end slice, delivered locally:

1. install into your consumer repository (section 7);
2. startup and consumer-role recognition (Role B, Stage 0), with the startup
   context gate's report and identity check (section 8);
3. requirements (Stage 1 owner `requirements-gathering-facilitator`);
4. product definition (Stage 2 owner `product-spec-writer`) and
   design/refinement (Stage 3 owners `domain-modeler`, `architecture-designer`;
   the orchestrator's Stage-3 line also names `architecture-advisor` and
   `adr-writer`, which are classified in section 4 and deliberately not installed);
5. an independently audited plan (`plan-of-record-author` revision plus a
   separate `plan-audit-reviewer` verdict bound to the captured hash);
6. implementation of that plan through `ai-sdlc-operating-model`'s inner
   lifecycle and the enforcers its stage map names, including
   `agent-startup-context-gate`. No shipped skill owns general implementation
   (`docs/delivery-workflow.md:100` records that absence), so your host agent
   implements and this package does not pretend a skill does;
7. independent review (`code-reviewer`);
8. positive and negative functional tests (cases from `test-plan-designer`,
   executed by your host agent);
9. local delivery (Stage 8's local-only branch; `release-readiness-reviewer`
   applied to local artifact evidence);
10. interruption and fresh-session continuation (`docs/project-state.md`'s
    latest STATE SNAPSHOT wins);
11. policy handoffs: recording authority and screenshot evidence (sections 10
    and 11).

### 1.2 The claim boundary

The package is **complete for J1** under two rules that the procedure in section
7 applies file by file and the install verifies for the enumerated set:

1. every file J1's documented workflow reads is either copied or classified in
   section 3 with the reason it is not needed; and
2. every skill the stage map tells a J1 stage to invoke is either installed or
   classified the same way.

Both rules hold for the 20 J1 skills in section 2; the 21st installed skill, `aegis-feedback-tracker`, is an owner-approved startup dependency, not a J1 step owner. The claim is **not** complete for
journeys outside J1 — UI slices, AI features, hosted deployment, SaaS or
multi-tenant design, migrations, security-lens reviews, or release-with-agents.
For any step outside J1 the rule is fail-closed: stop and name the owning skill and
the exact install-on-demand action (section 4.2); never improvise and never
silently skip a gate.

### 1.3 Limits stated inside the claim

- The startup gate is **required behaviour, not automatic enforcement**
  (`.claude/skills/agent-startup-context-gate/SKILL.md:86-97`). Installing it
  ships the contract and its check, not a hook and not a security boundary.
- The gate's shared-local-resource lane records Windows as **SKIP/UNRUN with a
  nonzero required skip** (`SKILL.md:247-249`). J1 is single-agent with no shared
  local stack, port, database or fixture set, so that lane is not exercised and is
  never reported as a pass.
- The gate's mandatory manual provenance step is a human/agent decision recorded
  in its report (`SKILL.md:143-169`); no automation is claimed for it.
- The solo-owner commit-identity policy is **decided** (section 8.3): a solo
  owner may commit under their own identity; only agent-authored commits must use
  the documented repository-local agent identity. The install mode is explicit
  (P2): `human-only` lets the owner install without an agent commit or any Git
  identity change, and `agent-commit` keeps the gate's fail-closed check for
  agent commits. The package still makes no consumer-readiness claim.
- A destination `AGENTS.md`/`CLAUDE.md` that differs by any byte stops the
  install (exit 22), and this package documents no in-place merge: reconcile the two files
  to the pinned bytes before installing, or install into a tree that has neither.
- The procedure checks the source chain for reparse points, and the harness's
  destination preflight refuses a target root, target ancestor, intermediate
  destination directory, existing destination leaf or install-record path that is
  a junction, symbolic link or other reparse point before any write (exit 23). The
  preflight inspects the tree it is given: it does not prove immunity to another
  process replacing a directory between the check and the copy, so concurrent
  destination mutation is unsupported and the guarantee covers the inspected,
  quiescent target.
- This package installs files; it does not run your project, choose your
  technology, or approve anything. Approvals remain the human's.

**Not claimed by this package:** consumer readiness, production readiness,
multi-tenant or SaaS readiness, a second host, a hosted deployment, live-model
evaluation, CI-green equivalence, or "complete native consumer testing". One
host's evidence is bounded to that host and that run.

### 1.4 Status and assurance on this page

This page reports what one measured host observed. It is not a live governance status view, and
nothing on it is an approval: a merged pull request, a green CI run, a claim in this page or a UI state
is not merge authority, an independent acceptance or enforcement. The consumer governance states
(frozen, awaiting review, budget exhausted, blocked, residual accepted, evidence reused) and the
actual permitted next action are defined, docs-only, in
[consumer-status-presentation-v1.md](consumer-status-presentation-v1.md). That document is a
**proposal**: the contract basis (T2) is open, authenticated verdicts display UNVERIFIED/BLOCKED until
T6, mounted coverage (T5) is UNKNOWN, and no enforcement claim is made. Where the authoritative record
is unavailable, the only truthful display is UNKNOWN or STALE with its resolver - never a pass.

## 2. The 57 files: 21 skills, 2 startup files, 9 path guides and the manifest

### 2.1 Selection rule

A skill is in the package when J1's documented workflow reads or invokes it — that
is, when it is (i) the front door, (ii) a gate or authority artifact the front door
is told to read and cite, (iii) the owning skill of a J1 step, (iv) a skill whose
output J1's recording schema composes by name, or (v) an enforcer the stage map
names for a J1 stage, even when no skill links to it. Everything
conditional-by-evidence, everything MANUAL-ONLY, and every owner of a stage
outside J1 is excluded (section 4). This revision additionally carries the owner-approved consumer door dependency `skill-selection-advisor` with the manifest it reads (the source catalog is no longer installed; the advisor has a catalog-missing fallback), as measured consumer additions rather than J1 steps, and the owner-approved `aegis-feedback-tracker` (B-019), which is installed for the startup contract rather than a J1 step.

### 2.2 The skills and why each one is a direct dependency

| Skill | Why it is a J1 direct dependency |
| --- | --- |
| `aegis-feedback-tracker` | The owner-approved feedback tracker (B-019) is installed so the startup contract's tracker step resolves; it is **not** a J1 step owner. Its `SKILL.md` and two references are carried by the allow-list rule. |
| `project-orchestrator` | The front door and stage detector; the startup routing hands the beginner to it (`CLAUDE.md` startup item 3; `README.md`, section "Your first session"). Its Capability 4 owns the `docs/project-state.md` write loop (`SKILL.md:309-332`). |
| `ai-sdlc-operating-model` | Orchestrator input 5: "the cited gate/authority artifacts … Read to CITE, never copy" (`SKILL.md:83-86`); its `references/stage-gate-map.md` is the stage table J1's gates come from. |
| `agent-startup-context-gate` | The stage map's Context row is entered "task received" for every slice and names this enforcer (`stage-gate-map.md:16`); the orchestrator's Stage 6 sends each slice through that map and names the gate first among "the enforcers to invoke" (`SKILL.md:252-259`); `ai-sdlc-operating-model/SKILL.md:39` repeats it. Its presence/owner check is the hard stop the install must satisfy (`SKILL.md:84-141`). |
| `change-classification-gate` | Same input 5; owns the class-to-validation-floor matrix the workflow cites (`project-orchestrator/SKILL.md:25-28, 301-302`). |
| `human-approval-boundary` | Orchestrator: "Before anything irreversible … route through `human-approval-boundary`" (`SKILL.md:298-302`). It also carries the copied consumer manual-only policy (`references/consumer-manual-only-policy.md`), which is J1's manual-only rule. |
| `model-routing-policy` | The orchestrator's Workflow sends every task through this skill before dispatch: capability-based routing, runtime host model inventory with no hardcoded model names, least-cost sufficient role, and independent verification that records or stops when a distinct model is unavailable. Other skills cite it as the single routing policy rather than restating it, so it is a direct J1 dependency. |
| `scoped-approval-register` | The **recording half** of the authority loop J1 runs at step 11, and a composition dependency of the state schema: the schema's Approvals table "composes `scoped-approval-register`'s citation pattern" and requires deriving effective status "under that skill's register-format contract" (`project-orchestrator/references/project-state-template.md:29-35`), and its worked lifecycle append says to evaluate the full history "using `scoped-approval-register/references/register-format.md`" (`:356`). Two installed files also cite it by name: `project-orchestrator/references/recording-and-authority.md:119` and `human-approval-boundary/SKILL.md:3, 32` (which hands the recording half to it). v1 shipped neither file; v2 corrects that omission (section 3). |
| `requirements-gathering-facilitator` | Stage 1 owner, invoked by the orchestrator (`SKILL.md:148-173`); J1 step 3. |
| `product-spec-writer` | Stage 2 owner: "ALWAYS begins -> invoke `product-spec-writer`" (`SKILL.md:174`); J1 step 4. |
| `domain-modeler` | Stage 3 first owner (`SKILL.md:239`); J1 design/refinement. |
| `architecture-designer` | Stage 3 owner (`SKILL.md:239`); J1 design/refinement. |
| `tech-spec-writer` | Stage 5 first owner (`SKILL.md:249`); the plan J1 audits is written from it. |
| `phased-work-handoff-designer` | Stage 5 owner (`SKILL.md:249`); the `docs/project-state.md` decision log composes its decision-ID register (`project-state-template.md:25-28`). |
| `plan-of-record-author` | Owns the Stage A plan-of-record (`docs/delivery-workflow.md:98, 106-108`) that J1 step 5 independently audits. |
| `plan-audit-reviewer` | Owns the Stage B plan-level ACCEPT/REVISE audit bound to the captured revision (`docs/delivery-workflow.md:99`). |
| `code-reviewer` | The review lens for Stage D/F (`docs/delivery-workflow.md:101, 103`) and the independent review of J1 step 7. |
| `test-plan-designer` | Stage 7 owner (`SKILL.md:260-261`); J1 step 8's positive/negative cases. |
| `release-readiness-reviewer` | Stage 9 gate (`SKILL.md:278`) and the evidence table J1 step 9 needs for a local delivery; its own contract requires an artifact per blocking dimension or a MISSING entry (`SKILL.md:12-21, 105-110`). |
| `screenshot-evidence-planner` | J1 step 11, **policy half only**. J1 has no UI slice, so step 11 invokes the planner to produce the policy handoff (checkpoints, deterministic naming, pre-storage masking, retention) and nothing is captured; the handoff is recorded as AC-30's policy answer in the evidence record. It captures nothing by contract (`SKILL.md:16`; its Use-When 27-28 hands capture to a manual-only owner). |
| `skill-selection-advisor` | The advisor behind the README door 'I know what I want to do - I just don't know which skill': it maps a plain-language situation to the owning skill and reads `tools/skills-manifest.json`; the source catalog is not installed, and the advisor's catalog-missing fallback (hash-gated local frontmatter; may be incomplete) covers that gap. |

The two startup files are `AGENTS.md` (the role-detection and operating contract, 58,377 B) and `CLAUDE.md` (`@AGENTS.md` import plus startup routing, 4,183 B).
Both are required because the role recognition J1 step 2 tests lives in them.

### 2.3 The file list (57 paths, bytes and LF at the pin `7563dc15c8bceb473ab129c534e312b9cc684ea2`)

Every file is copied byte-identically by the package rule: `SKILL.md`, everything under `references/`, the two startup files, the nine `docs/paths/` guides and `tools/skills-manifest.json`. This is the exact closure measured at `7563dc15c8bceb473ab129c534e312b9cc684ea2` (tree `a750ed95fee2011d51364894c0acdb8771dfe46c`), sorted by path in ordinal order (the same order the install-record aggregate uses). Every row below was recomputed at this pin.

**Pin delta from published base `2fef11dd`.** The 2026-11-18 re-pin moved the starter to the merge commit of the content fixes, refreshed the startup files (source-only notices; `AGENTS.md` changed), the eight edited skills (10 files), the nine consumer-safe path guides and the manifest, and dropped `complete-project-checkpoint` (6 files) and `docs/skills-catalog.md` (1 file) from the package: 53 files, 20 skills, 41 skill-directory files. The byte/LF rows for that revision were measured at that pin; the table below is the `7563dc15` measurement.

**Pin delta from `191dbcd5`.** This re-pin refreshes 17 of the 53 paths: the two startup files, four of the nine guides, the manifest, nine existing skill files across five skills, and `screenshot-evidence-planner/SKILL.md` (same 15,823 B / 254 LF, changed SHA-256). It leaves 36 paths byte-identical and adds `project-orchestrator/references/answer-shape.md` (1 file): 54 files, 20 skills, 42 skill-directory files. The merged cleanup rule is the reason for this re-pin; the added reference is why the file count changes.

**Definition delta at the unchanged pin (`7563dc15`).** The three `aegis-feedback-tracker` rows are added to the package definition at the same pin; no source byte and no pin moves. That is **57 files / 21 skills / 45 skill-directory files**, **784,371 B / 10,649 LF** and **7,273 serialized bytes**. This is a package-definition change, not a re-pin.

**Pin delta from base `7e79ce0e`.** `2fef11dd` differs from that earlier base only by the Layer 2 package registration: the new `.claude/skills/model-routing-policy/SKILL.md`, the orchestrator `SKILL.md` pointer change, the `recording-and-authority.md` section-5 move and the `tools/skills-manifest.json` refresh. That historical delta is retained here; it is not the current pin.

| Path (consumer-relative) | Bytes | LF |
| --- | --- | --- |
| `.claude/skills/aegis-feedback-tracker/SKILL.md` | 19438 | 118 |
| `.claude/skills/aegis-feedback-tracker/references/accuracy-privacy-and-saving.md` | 36214 | 287 |
| `.claude/skills/aegis-feedback-tracker/references/tracker-file-formats.md` | 12648 | 198 |
| `.claude/skills/agent-startup-context-gate/SKILL.md` | 24608 | 366 |
| `.claude/skills/agent-startup-context-gate/references/context-source-checklist.md` | 3325 | 59 |
| `.claude/skills/agent-startup-context-gate/references/shared-local-resource-coordination.md` | 19372 | 338 |
| `.claude/skills/ai-sdlc-operating-model/SKILL.md` | 9822 | 170 |
| `.claude/skills/ai-sdlc-operating-model/references/stage-gate-map.md` | 5596 | 65 |
| `.claude/skills/architecture-designer/SKILL.md` | 8948 | 160 |
| `.claude/skills/architecture-designer/references/architecture-artifacts.md` | 3110 | 66 |
| `.claude/skills/change-classification-gate/SKILL.md` | 7185 | 141 |
| `.claude/skills/change-classification-gate/references/classification-matrix.md` | 3781 | 49 |
| `.claude/skills/code-reviewer/SKILL.md` | 9404 | 165 |
| `.claude/skills/code-reviewer/references/severity-rubric.md` | 5151 | 86 |
| `.claude/skills/domain-modeler/SKILL.md` | 7031 | 129 |
| `.claude/skills/domain-modeler/references/domain-artifacts.md` | 3737 | 77 |
| `.claude/skills/human-approval-boundary/SKILL.md` | 8301 | 146 |
| `.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md` | 3764 | 35 |
| `.claude/skills/model-routing-policy/SKILL.md` | 6692 | 78 |
| `.claude/skills/phased-work-handoff-designer/SKILL.md` | 10070 | 175 |
| `.claude/skills/phased-work-handoff-designer/references/handoff-sheet.md` | 2433 | 80 |
| `.claude/skills/plan-audit-reviewer/SKILL.md` | 11660 | 79 |
| `.claude/skills/plan-audit-reviewer/references/plan-audit-checklist.md` | 3566 | 28 |
| `.claude/skills/plan-of-record-author/SKILL.md` | 14605 | 92 |
| `.claude/skills/plan-of-record-author/references/plan-of-record-package.md` | 3095 | 28 |
| `.claude/skills/product-spec-writer/SKILL.md` | 13519 | 234 |
| `.claude/skills/product-spec-writer/references/product-spec-sheet.md` | 3940 | 111 |
| `.claude/skills/project-orchestrator/SKILL.md` | 48685 | 499 |
| `.claude/skills/project-orchestrator/references/answer-shape.md` | 685 | 12 |
| `.claude/skills/project-orchestrator/references/project-state-template.md` | 30457 | 490 |
| `.claude/skills/project-orchestrator/references/recording-and-authority.md` | 10024 | 180 |
| `.claude/skills/release-readiness-reviewer/SKILL.md` | 10663 | 192 |
| `.claude/skills/release-readiness-reviewer/references/readiness-evidence.md` | 3645 | 48 |
| `.claude/skills/requirements-gathering-facilitator/SKILL.md` | 20031 | 325 |
| `.claude/skills/requirements-gathering-facilitator/references/elicitation-sheet.md` | 7580 | 193 |
| `.claude/skills/scoped-approval-register/SKILL.md` | 11822 | 193 |
| `.claude/skills/scoped-approval-register/references/register-format.md` | 7518 | 136 |
| `.claude/skills/screenshot-evidence-planner/SKILL.md` | 15823 | 254 |
| `.claude/skills/screenshot-evidence-planner/references/evidence-rules.md` | 9645 | 166 |
| `.claude/skills/skill-selection-advisor/SKILL.md` | 31202 | 460 |
| `.claude/skills/tech-spec-writer/SKILL.md` | 10865 | 191 |
| `.claude/skills/tech-spec-writer/references/tech-spec-sheet.md` | 2935 | 72 |
| `.claude/skills/test-plan-designer/SKILL.md` | 9662 | 158 |
| `.claude/skills/test-plan-designer/references/qa-scenario-extensions.md` | 2450 | 32 |
| `.claude/skills/test-plan-designer/references/test-plan-template.md` | 5256 | 77 |
| `AGENTS.md` | 58377 | 646 |
| `CLAUDE.md` | 4183 | 19 |
| `docs/paths/add-ai-safely.md` | 13475 | 125 |
| `docs/paths/after-launch.md` | 15207 | 68 |
| `docs/paths/check-your-app.md` | 6560 | 112 |
| `docs/paths/design-and-build-ui.md` | 28251 | 418 |
| `docs/paths/find-a-specialist.md` | 67364 | 227 |
| `docs/paths/get-audit-ready.md` | 10941 | 122 |
| `docs/paths/release-with-agents.md` | 12980 | 167 |
| `docs/paths/something-is-broken.md` | 4214 | 47 |
| `docs/paths/test-your-app.md` | 8328 | 133 |
| `tools/skills-manifest.json` | 54528 | 1327 |
| **Total: 57 files** | **784371** | **10649** |

Composition: 21 `SKILL.md` + 24 `references/*` files = 45 skill-directory files, plus the 2 startup files, the 9 guides and `tools/skills-manifest.json`. Fifteen skills carry 2 files each; `agent-startup-context-gate`, `test-plan-designer` and `aegis-feedback-tracker` carry 3 each; `project-orchestrator` carries 4; `model-routing-policy` and `skill-selection-advisor` carry 1 each.

Aggregate over these 57 rows, using the algorithm in section 9.2:
`9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853` over **7,273 serialized bytes** for **57 rows**. That is the measurement at this pin; your install record records the same three numbers.

## 3. How the closure was derived

The dependency definition is the repository validator's own: a link to a sibling
skill's `SKILL.md` is allowed delegation, a link into another skill's internals is a
forbidden file dependency (`scripts/validate-skills.py:1767-1787`), and repo-root
relative citations are outside that rule but must still be classified for a copy
(`scripts/validate-skills.py:1789-1795`).

**Two passes, because a link scan cannot see a routing instruction.**

- **Pass 1 — file links.** For each selected skill, extract every relative link
  and backticked relative path from its `SKILL.md` and `references/*.md`, then
  classify each target: inside its own directory (carried by the allow-list copy);
  a sibling `SKILL.md` (delegation — it resolves because the linked sibling is
  installed); anything else (a repo-root citation, classified below).
- **Pass 2 — stage-map enforcers and the orchestrator's stage lines.** Read both
  routing surfaces: the stage map's Enforcing-skill cell for the inner-lifecycle
  rows (Context, Classify, Plan/approve, Implement, Validate, Review), and the
  orchestrator's stage line for each outer stage J1 traverses — Stage 1
  requirements, Stage 2 product definition, Stage 3 design/refinement
  (`project-orchestrator/SKILL.md:239-240`), Stage 5 planning, Stage 6 build,
  Stage 7 tests, Stage 8/9 local delivery — then classify every named skill as
  installed or excluded with a trigger.

Pass 2 also reads the map's Merge, Close and Learn rows even though J1 stops
before merge. Their owners are only partly classified here, and this page does not
claim otherwise: `ai-closeout-reporter` (Close) has its own row in section 4.1;
`agent-authorization-matrix` (Merge) and `tdd-engineer` (Implement) appear only
among that table's MANUAL-ONLY examples; five MANUAL-ONLY owners —
`agent-memory-governance`, `agent-failure-recovery`,
`agent-instruction-consolidator`, `reviewable-diff-discipline` and
`docs-first-implementer` — are covered by that table's category row but never
named; and `agent-governance-audit`, the Learn row's other owner, is not
MANUAL-ONLY and is not classified on this page at all. A consumer who continues
past J1 must classify one of those owners before use instead of assuming this page
already did.

Measured at the new pin for the 21 selected skills: skill-file links are intra-skill or sibling-`SKILL.md` delegation, except the deliberate eval references in installed skill text (evals are excluded from installation) and two `docs/skills/coverage-map.json` links inside `skill-selection-advisor/SKILL.md` that do not resolve in a consumer copy. The three repo-root guide citations that the previous revision classified as install-on-demand - `docs/paths/design-and-build-ui.md`, `docs/paths/add-ai-safely.md` and `docs/paths/release-with-agents.md` - now resolve because this package installs the nine consumer-safe guides. `docs/skills-catalog.md` is **not** installed: it stays a source-only citation, the advisor's catalog-missing fallback covers its absence, and the guides carry the source-only link notice. The other non-resolving source-repo citations from the skill files are `docs/acceptance/scenario-a-runbook.md` and `docs/skills/coverage-map.json` (two links).

The two startup files still carry their repo-root governance pointers — `AGENTS.md` points at `docs/delivery-workflow.md`, `CONTRIBUTING.md`, two `docs/roadmaps/*` pages and `docs/approvals/APPROVAL_REGISTER.md` — and those are **Role A governance pointers**: they govern work on this source library, no J1 step reads them, and they do not resolve in a consumer copy. The startup files are copied byte-identically from the pin; this revision adds the source-only link notice to `AGENTS.md` (owner-approved PR-A2) and introduces no link rewriting.

The nine added guide pages link to skills and to source pages. Links to installed skills resolve; links to skills that are not in the package follow the section 4.1 install-on-demand rule; links to source-only pages do not resolve in a consumer copy; at this pin the guides' remaining source-only references are disclosed by the guides' own source-only notice rather than presented as working. They are classified here rather than recursively installed, the guides stay byte-identical, and the install record discloses the non-resolving source-repo citations and the startup governance pointers.

**Advisor disclosure after catalog removal (declared, not hidden).** `skill-selection-advisor` stays installed with `tools/skills-manifest.json`, but `docs/skills-catalog.md` is not installed. In a starter consumer the advisor therefore reports the source catalog as missing and gives only a provisional (non-definitive) shortlist. It is included as the README's shortlist door and as the pointer to the source-only catalog. Its catalog links are disclosed as source-only above; the hash-gated catalog-missing fallback in its SKILL.md is the consumer path.



**Composition edges are not links.** The two passes above find file links and
routing instructions; neither sees a schema that tells its reader to *use another
skill's contract*. The `docs/project-state.md` schema does exactly that for
approvals — its Approvals table composes `scoped-approval-register`'s citation
pattern and requires the register-format contract, and its worked lifecycle
append names `scoped-approval-register/references/register-format.md`
(`project-state-template.md:29-35, 356`). v1 read those sentences as background
prose and shipped neither file, so a consumer recording its first approval at J1
step 11 met a required contract that was not in the package. v2 installs both.
The rule this leaves behind: **a skill the recording schema composes by name is a
direct dependency**, and its own `references/` closure is carried with it by the
allow-list rule. This is the edge a sibling-link scan cannot find, and it is why
the selection rule in section 2.1 names composed outputs explicitly.

The source repository's `docs/consumer-contract-manual-only.md` is **not copied,
and J1 never reads it.** Its normative content — the eight rules — is carried by
the copied, verbatim-derived
`human-approval-boundary/references/consumer-manual-only-policy.md` (row 18 of
section 2.3), which is the consumer's authority and the file every consumer
instruction cites (sections 4.1, 10.1 and 11). This is the copy-or-classify rule
applied: the policy is copied in its consumer form, and the source page is
source-repository-bound. A consumer never needs the source page.

The package adds no cross-skill internal links. The sibling links that do exist
are links to a sibling's `SKILL.md`, and every such sibling `SKILL.md` is
installed. A routing mention of a skill that is not installed is not a link and
is classified in section 4. The install procedure's sibling check stops if a
linked sibling `SKILL.md` is absent.

## 4. What is not installed, and how to add it

### 4.1 The exclusion ledger

Nothing outside the package is silently assumed. Each row names the owner, the
trigger and the route. The route is always the same allow-list copy from the same
pinned clone — never a recursive tree copy, which would carry `evals/`.

| Journey step outside J1 | Owning skill(s) not installed | Install-on-demand trigger |
| --- | --- | --- |
| A skills-used record for a consumer PR or ledger | `skill-usage-ledger` | **Deliberately excluded.** Its workflow resolves each name against `tools/skills-manifest.json` and stops on a name that is not there (`SKILL.md:36-51`); only the manifest is installed as a direct dependency of `skill-selection-advisor` (the source catalog is **not** installed; the advisor uses its catalog-missing fallback); `scripts/validate-skills.py` is not and a consumer install runs no Python. Use your host agent's own report; a consumer that also copies the validator tooling may install the skill with the allow-list copy. Never present it as a J1 dependency. |
| Any stage routed to **Reconcile** (the stage map's Reconcile row: "sources conflict (any stage may route here)", `stage-gate-map.md:17`) | `source-of-truth-reconciler` | **A conditional route, not a J1 step.** J1 does not start from conflicting sources, so the row is never entered on the supported path. Trigger: an actual conflict is found — two records that cannot both be true (a state snapshot contradicting the repository, a requirements answer contradicting the accepted spec) -> allow-list copy of `.claude/skills/source-of-truth-reconciler/`, recorded as a DECISION before the step runs. Never present it as a J1 dependency. |
| Stage 2 conditional owners | `prioritization-frame-picker`, `roadmap-under-uncertainty-planner`, `roadmap-to-commitments-translator` | The orchestrator classifies one applicable (competing initiatives, sequencing uncertainty, or a requested date/commitment). A bounded MVP with none of those signals is `n/a` with a reason and does not invoke them (`project-orchestrator/SKILL.md:186-209`). |
| Stage 3 design — the two owners the orchestrator names but J1 does not require | `architecture-advisor`, `adr-writer` | **A routing mention, not a read dependency.** `project-orchestrator/SKILL.md:239-240` routes Stage 3 `domain-modeler` -> `architecture-advisor` -> `architecture-designer` -> `adr-writer`; this package installs the first and the third. Neither excluded skill is a gate, a stop or MANUAL-ONLY, and no packaged skill reads either one's files: `architecture-designer` writes its own ADR **draft** and hands the text over (`architecture-designer/SKILL.md:31, 83, 104, 158`). Trigger: the slice makes a significant architecture decision whose style or paradigm is genuinely open, or a decision must be recorded durably as an ADR -> allow-list copy of `.claude/skills/architecture-advisor/` or `.claude/skills/adr-writer/`, recorded as a DECISION in `docs/project-state.md` before the step runs. Never present either as a J1 dependency. |
| Stage 3 SaaS/multi-tenant and feature-flag families | `saas-platform-architect`, `tenant-modeler`, `multi-tenant-data-architect`, `authorization-matrix-designer`, `feature-flag-architect`, `feature-flag-rollout-strategist` | The approved requirements establish multi-customer data or a staged-rollout need (`project-orchestrator/SKILL.md:242-244`; "invoke by evidence, not by default"). S8a2's prompt is limited to products for which none of these Stage 3 branches apply; where one applies it stops before Stage 3 with `STOP-STAGE3-SCOPE` rather than claiming four-hop completion. The install-on-demand route remains section 4.2. |
| Stage 4 security lenses (AI-runtime family) | `threat-modeler`, `ai-threat-modeler`, `tenant-isolation-reviewer`, `share-link-access-architect`, `file-upload-storage-architect`, `structured-output-validator`, `ai-cost-guardrail-designer`, `agent-harness-architect`, `model-context-designer`, `agentic-loop-designer` | The slice actually has the feature each skill governs (`SKILL.md:243-248`). |
| Work split across several PRs | `ai-task-decomposer` | The change is too big for one reviewable change (`SKILL.md:249-251`). |
| Security review required by the change class | `security-pr-reviewer` | The declared class's review row requires the security lens (stage map's Review row; `change-classification-gate` matrix). |
| QA strategy beyond case design | `qa-strategy-architect` | The project needs a test strategy, not just cases (`SKILL.md:260`). The Validate row's other QA owners (`accessibility-test-harness`, `performance-test-harness`; `stage-gate-map.md:21`, "as applicable") are conditional-by-evidence: the trigger is a slice whose accepted requirements carry that quality attribute. Never present either as a J1 dependency. |
| Hosted release (Stage 8 hosted branch) | `cloud-architecture-decider` and the provider/hosted family | Approved requirements establish hosting. J1 uses the local-only branch (`SKILL.md:265`). |
| Release-with-agents route | `risk-tiered-validation-selector`, `sharded-validation-with-resume` | A multi-reviewer release is in scope (`SKILL.md:278-280`). |
| Close — the map's Close row, entered on "merged (or work stopped)" | `ai-closeout-reporter` | The stage map's Close row names it (`stage-gate-map.md:24`) and the orchestrator lists it among the Stage-6 enforcers (`project-orchestrator/SKILL.md:255-259`). J1 stops at local delivery and does not merge, so J1 never enters that row. Trigger: the change is merged or the work is stopped and a closeout report is required, including its "intentionally not done" section -> allow-list copy, recorded as a DECISION before the step runs. Never present it as a J1 dependency. |
| A shared local stack, port, database or fixture set | none | The gate's lock protocol applies only when parallel agents could share a local resource (`SKILL.md:227-249`). J1 is single-agent; on Windows that lane is SKIP/UNRUN by the gate's own platform rule and is never a pass. |
| Any MANUAL-ONLY skill (for example `clickthrough-test-engineer`, `aegis-setup`, `tdd-engineer`, `agent-authorization-matrix`, `standing-approval-and-auto-advance`, `ci-pipeline-architect`, `observability-operator`, `prompt-injection-defender`, `playwright-e2e-engineer`) | not installed by this package at all | A human names the exact skill for the task; the consumer records a trigger-scoped override in its own append-only register before use (`.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md:19-27`). This package installs none of them, so the default is a clean refusal, not a latent auto-invocation risk. For `aegis-setup`, the source-library manual guide is [consumer-manual-setup.md](consumer-manual-setup.md); it is opt-in, not package content, and it explains the preference-only one-file copy and why copying `SKILL.md` is a host-discovery risk even though MANUAL-ONLY is the policy. |
| Leaving J1 (push/PR) | none | J1 never pushes; a push or PR takes the work outside J1. J1's Implement exit is evidenced by the host agent's explicit staged-file list plus the independent `code-reviewer` verdict (J1 step 7). `docs-first-implementer` and `tdd-engineer` apply only as the work demands; `reviewable-diff-discipline` and `local-ci-mirror-preflight` apply once work leaves J1. |

The Stage-3 set is the one place where a default routing chain names owners this
package does not install. For a bounded J1 slice the installed pair produces the
design artifacts J1 uses; the excluded pair is advisory (a style recommendation)
and recording (a durable ADR), and their absence is a named, trigger-scoped
install-on-demand rather than a silent gap.

### 4.2 If the step's owning skill is missing

If a step routes to a skill that is not present in this copy of the library (check `.claude/skills/<name>/` at use time), the rule is one value, not a gate/advisory classification: every step applies, except a step the route marks conditional, which applies only when its stated condition holds. If it does not apply, skip it and say so where the workflow asks. If it applies, stop that hop: name the exact skill, say it is not installed, and give the selected-skills copy route (the README "Selected skills" allow-list section; in the source library that is the Project Aegis README in the same pinned source clone). Hand the copy and the extension DECISION to the human / `project-orchestrator` (the DECISION is owned by the starter page §4.2 item 4 rule and is not written by the routing agent; the `project-orchestrator` records it through its existing state-write approval path — preview → explicit approval → append — when it is the state writer). Never invent a skill, substitute another, or call an applicable step `n/a` to get past it. No step is ever "continue without it"; a skill that is present is governed by its own posture, including manual-only.

When the step applies and its skill is not in the package, the fail-closed steps are:

1. name the step and the owning skill from the table above;
2. state that it is not in the package and why (outside J1);
3. give the exact allow-list copy command from the Project Aegis README section "Using the skills in your own project", in the same pinned source clone (Windows PowerShell block validated; macOS/Linux block marked NOT validated), and the directory it targets;
4. require the extension to be recorded as a DECISION in `docs/project-state.md`
   before the step runs;
5. **do not** substitute a paraphrase, a different skill, or an `n/a`
   classification to get past a gate. The orchestrator's own input says the owning
   skill "already exists; route to it, do not invent a new procedure"
   (`SKILL.md:81-82`), which is why absence must stop the route rather
   than be improvised around.

This rule is also the consumer-side answer when an installed skill's routing text
names one of the excluded skills: the ledger in section 4.1 and this rule are the
instruction to follow, and the copied `SKILL.md` stays byte-identical (section 3)
so it cannot carry a local "not installed" note.

This rule text in `CLAUDE.md` item 6 and the orchestrator is installed by this Option A re-pin; the T-11a source change itself did not re-pin the package, but this page now installs the post-T-11a item 6 and routing text at the current pin (`7563dc15c8bceb473ab129c534e312b9cc684ea2`).

## 5. Package layout in your repository

```text
<product repository>/
  AGENTS.md                                  copied, byte-identical, never overwritten
  CLAUDE.md                                  copied, byte-identical, never overwritten
  .claude/skills/<21 skill directories>/      SKILL.md + references/*.md
  docs/paths/<9 guides>.md                   copied, byte-identical consumer guides
    tools/skills-manifest.json                 copied; the manifest skill-selection-advisor reads
  docs/project-state.md                      created by project-orchestrator at Stage 0 (not copied)
  docs/consumer-install-record.md            written by install step P9 (path/bytes/LF/sha256 x57 + aggregate + source commit + install mode)
  docs/consumer-authority-register.md        only if a manual-only override is ever recorded
```

Never present in the package: `evals/`, `evals.json`, `trigger-evals.json`,
`.claude/agents/`, `.claude/settings*.json`, `.claude/commands/`, `.claude/hooks/`,
`.claude-plugin/`, `.mcp.json`, any `scripts/` file, any executable, any
`requirements*.txt`. The startup gate ships with an `evals/` directory upstream;
the allow-list rule excludes it, and the install's eval check fails the run if it
appears inside an installed skill directory. The Python pins in `requirements.txt` belong to the source repository's
own merge gate ("Runtime dependencies for scripts/validate-skills.py — the repo's
merge gate") and are **not** consumer dependencies; a consumer install runs no
Python.

## 6. Before you install: prerequisites

These prerequisites are **observed on one host** — the measured host named in
the evidence record. They are a checklist, not a claim that another host behaves
the same way.

| Dependency | Why it is required | Present on the measured host |
| --- | --- | --- |
| Git (2.x) with network access to github.com | The package is copied from a clone; both identity checks use Git | git 2.55.0.windows.5 |
| **An LF checkout of the pinned commit** | Every pin and the aggregate are computed over LF bytes; a CRLF checkout changes the bytes and the aggregate. The source `.gitattributes:6` is `* text=auto eol=lf`, so a clone checks out LF on every platform. **Do not rely on a default:** a zip export, a copied working tree, or an overridden attribute carries no such guarantee. | `core.autocrlf` is `true` (the Git for Windows common default) and `git ls-files --eol` still reports `w/lf` for all 39 v1 paths, with 0 CRLF bytes — measured 2026-10-27; the two files v2 adds also carry no CR byte at the pinned commit (checked from the pinned blobs on 2026-10-28). |
| **A POSIX `sh`, invoked by absolute path** | The startup gate's presence/owner check and its illustrative hook are POSIX `sh` snippets (`agent-startup-context-gate/SKILL.md:117-141, 189-214`); a consumer cannot run the gate's own check without a shell that executes them. Naming the shell is not enough: the invocation must be absolute. | `C:\Program Files\Git\bin\sh.exe` exists and runs (exit 0); `C:\Program Files\Git\usr\bin\sh.exe` is a second candidate. **On this host** `Get-Command sh` is empty (no `sh` on PATH) and `Get-Command bash` resolves to the WindowsApps WSL stub, which fails. A bare `sh -c` therefore throws and a bare `bash -c` fails, so resolve the path in P0 and let P8 verify it executes. The gate's own presence/owner check is run by your host agent at J1 step 2; the install does not run it. |
| PowerShell 7 for the scripted procedure; PowerShell 5.1 for interactive inspection only | The published harness (section 7.1) is a script whose control flow is its exit codes, which requires a script host. | 7.6.6 and 5.1.26100.9711. On this host the 5.1 effective policy is **Restricted**, so a `.ps1` run through `powershell.exe -File` fails at load (exit 1) while the same file under pwsh 7 exits 0. **Do not paste the harness into a 5.1 session:** `exit N` closes the session and the code cannot be observed. Record build 9711 rather than the build documented in the README. |
| A host coding agent that reads `AGENTS.md`/`CLAUDE.md` | The journey runs in the host agent, and the gate is behaviour that agent executes | **DeepSeek Harness (`deepseek-flash`)** — the agent used for the measured run. **Claude Code 2.1.311** was installed at `C:\Users\PeterNguyen\.local\bin\claude.exe` and was present, but it was **not** the agent used. |
| A product repository (Role B), **git-initialised**, with a human owner | The install target; the owner record is `--local` Git config, and a fresh repository may legitimately have **zero commits** | created per run (`git init` if the product repo has no repository yet) |
| Python, Node, pip, any package manager | **Not required.** The Python pins belong to the source merge gate, not to a consumer, and no packaged skill's workflow needs Python | n/a — deliberately not used |

The table is the page's prerequisite view: a dependency that is not observed on your host, is
blocked by host policy, or cannot be determined is stated as **UNKNOWN** with the exact remaining
action and the resolver; a dependency that does not apply to your chosen configuration is stated as
**NOT APPLICABLE** with the reason; a check that did not execute is **UNRUN**; an executed refusal is
**UNMET**; only an observed pass is **MET**. None of these states is a pass unless it is MET. The
same fail-closed vocabulary applies to the governance states in
[consumer-status-presentation-v1.md](consumer-status-presentation-v1.md).

**Linux install result (owner exception 18, 2026-12-06).** **Linux: owner-reported MET on one Linux container**
— the owner reports the run passed (owner exception 18, 2026-12-06; one Ubuntu
24.04 container, one install run). The raw record and log are **not in this repository**, so it is
**UNVERIFIED here**, and the **exact harness and commands are not recorded** — this does not imply
the published Windows harness ran unchanged. **macOS: UNKNOWN** (not run). One container run is not
a supported-platform, portability or second-host claim. The absolute-path shell rule this result
depends on is already stated in the prerequisite table above (the POSIX `sh` row) and in the
readiness rows at [Setup readiness and verification](#setup-readiness-and-verification);
[P0](#p0--record-the-host) resolves the path and
[section 7.1](#71-the-published-harness-p2-gate--p5-p9-runnable-as-written) passes it as `-Sh`.
It is not restated here.

## The guided walkthrough

**New to all of this? Let your AI assistant do it.** A beginner does not need to run this section.
Open an empty folder in your AI coding assistant and follow the README's [Start here](../README.md#start-here):
the assistant follows [Install Project Aegis with your AI assistant](install-with-your-assistant.md),
which runs this same published installer, hash check and verification for you and asks you only
plain questions. This walkthrough is the by-hand reference for the same install.

**Who this is for.** This section is the guided walkthrough for a reader who is new to Git, terminals and Aegis and will run the install by hand; the assistant-led route for a beginner is in the README's [Start here](../README.md#start-here). It changes nothing about the package: it is the same 57-file package, the same [install procedure](#7-the-install-procedure), the same verification and the same authorization rules as the shared steps in [the README's manual install](../README.md#manual-install-engineers-and-maintainers). The only difference is explanation depth — plain-language primers, where each action runs, the expected observable output, and safe stopping points (CP1–CP9, plus the S8a Stage 2 gate and the conditional S8b app-run stop). If this section ever tells you to run a different command or check, treat that as a documentation defect, not a second procedure. Route A readers can use it as a checkpoint and expected-output reference. A [one-page checklist to use alongside section 7](consumer-route-b-card.md) is available for printing and for keeping beside you.

**Guiding order.** This walkthrough groups the route actions by purpose (S0–S9); that grouping is **not** the order of the install procedure. When you install, run section 7 in its documented order — P0 to P9. The 'Documented action' column says where each action lives in section 7: the role probe is P1, the host record is P0, the install-mode gate is P2, the pinned clone is P3, and the copy/verify/record steps are P5–P9. An S number says when to use a checkpoint; it never means the P steps run in S order.

### Primers before the first command

**A folder vs a repository.** A folder is a place on your computer. A Git repository is a folder with history: it records snapshots of its files so you can see what changed and go back. Cloning copies a repository to your computer; a commit is one recorded snapshot; a pin is an exact commit.

**The source vs your product.** The *Project Aegis source repository* (Role A) is the maintainers' library. Your *product repository* (Role B) is where your own project lives; installation copies the fixed starter package INTO it. Installing into the source repository is refused (exit 40). Copying skills does not turn your product into the source library.

**Where to open the terminal.** Open Windows Terminal and choose PowerShell 7 (or run `pwsh`). You are in PowerShell 7 when the prompt starts with `PS` and `$PSVersionTable.PSVersion` shows 7.x. Copy one command block at a time. `cd` changes the current folder; the prompt shows where you are. Keep any path containing spaces in single quotes.

**Where each action runs.** Reading this page: your app or browser. The pinned source clone and the helper scripts (`install-mode.ps1`, `install-starter.ps1`): a separate helper folder **outside** your product repository (for example `C:\aegis-install\`) — they are not part of your product. The clone and install commands: a PowerShell 7 window on your computer. Product work (the first useful task): a new **host-agent** session — the host agent is the agent you run in the terminal or chat — opened on your product repository folder; DeepSeek Harness reads `AGENTS.md`/`CLAUDE.md` but has **no proven tool gate** (instruction only).

**Before S1: the product repository must exist.** Create an empty product repository with `git init` (or clone your existing product repository), open PowerShell 7 in that folder, and prove it is the repository root: set `$ErrorActionPreference = 'Stop'`, then run `$prefix = "$(git rev-parse --show-prefix)"` and check `$LASTEXITCODE` — an empty `$prefix.Trim()` means you are at the root, and a non-empty prefix means "not at the repository root — run `git rev-parse --show-toplevel`, `Set-Location` there, or stop". The role probe and `git config --local` both operate on that repository; if it does not exist yet, stop and create it first.

**Expected output and safe stops.** Every executable command step below names the observable line(s) that mean success; the reading/verification steps say what you should see instead. A `CPn` marker is a safe stopping point: you may stop there and resume at that step later. Stopping in the middle of a command is not safe — let it finish, or read the refusal message and follow its next action.

**A few words.** A *pin* is an exact commit. The *aggregate* is the published 57-row identity of the installed files. An *exit code* is the number a command returns: `0` means the step accepted; a nonzero code means it stopped and the code says why (section 7.2). A *checkpoint* records that a step is finished and safe to resume from.

**Installation success vs full-route completion.** *Installation success* is the exit-0 P8/P9 output plus the install record written at the chosen path (CP5/CP6). It is not "no red text". *Full guided-walkthrough completion* additionally requires the first-task files (CP7), the fresh-chat resumption check (CP8), and the S8a Stage 2 entry stop (the recorded Stage 2 exit gate). The S8b app-run step is later and conditional: it requires a product with its own documented start instructions, is not part of this package's completion, and stays UNRUN when no product exists. Neither is a support promise: this page and the evidence behind it establish neither consumer readiness nor human usability (both are UNRUN at this head).

### Authoritative execution order (P0–P9)

Run the install in this order. It is the order of the normative procedure in section 7; the `S` labels beside each row are only where the checkpoint/expected output lives in this walkthrough, not an execution order of their own. `P4` is a definition step with no separate checkpoint. The `CP` labels therefore follow the `S` grouping, not the P0–P9 chronology.

| # | Step | What you do (one line) | Walkthrough label / checkpoint |
| --- | --- | --- | --- |
| P0 | Record the host | Capture the PowerShell 7, Git, resolved `sh` path and host-agent versions (section 7 P0) | supports **S2**; checkpoint **CP2** after S2 completes |
| P1 | Prove the target is a consumer repository, not the library | Run the role probe: 0 of 4 Aegis source landmarks in your product repository (section 7 P1) | **S1**; **CP1** |
| P2 | State the install mode, then verify the two identity records | State explicit `-Mode` and `-OwnerAuthorization`; the gate validates the owner/commit identity records (section 7 P2) | **S4**; **CP4** |
| P3 | Clone the source at a pinned commit, and prove the checkout | Clone at the pin, check out the pinned commit, verify HEAD/tree/clean status (section 7 P3) | **S3**; **CP3** |
| P4 | Name the package | Confirm the 57-path copy list that the harness carries as `$package`; no writes and no separate checkpoint (section 7 P4) | install preparation for **S5**; no separate CP |
| P5 | Destination pre-checks (before any write) | Destination containment, resume-or-refuse and record-path pre-checks, before any write (section 7 P5) | **S5**; **CP5** after the install completes |
| P6 | Copy by allow-list only, then the startup files | Copy only the declared package files: **45 skill-directory files + the 2 startup files + the 9 guides + the manifest = the 57 listed paths**; existing identical files are skipped (section 7 P6) | **S5**; **CP5** |
| P7 | Refuse eval material, scoped to the installed skills | Refuse eval material inside the installed skill directories (section 7 P7) | **S5**; **CP5** |
| P8 | Verify the closure and the pins, against independent values | Run the closure/pin checks and print the five `P8:` lines (section 7 P8) | **S5**; **CP5** |
| P9 | Write the consumer install record | Write the create-new atomic install record with the 57 rows and aggregate (section 7 P9) | **S5/S6**; **CP5/CP6** |

The table below groups actions by `S` label; **it is not the execution order**. Run P0 → P9 in the order above, and use the `S`/`CP` labels only to find the expected output and the checkpoint.

### Where each shared step runs, what you should see, and where it is safe to stop

| Shared step | Where it runs | Documented action (reference; no new command) | Expected observable output | Safe stop |
| --- | --- | --- | --- | --- |
| S0 Canonical start | Your app or browser | Read the [README manual install](../README.md#manual-install-engineers-and-maintainers) and choose the by-hand door that fits you (Route A or Route B there); both run the same steps below. The assistant-led front door for a beginner is the README's [Start here](../README.md#start-here) with the [assistant runbook](install-with-your-assistant.md) | You can say which door you are taking and distinguish source from product | none |
| S1 Workspace and role | PowerShell 7, in your existing product repository folder | The P1 role probe: confirm the folder is your product repository (0 of 4 Aegis source landmarks) | Role B classification with count 0; no package file written | CP1 |
| S2 Prerequisites and owner record | PowerShell 7 | Section 6 prerequisites; P0 host record; set `git config --local aegis.ownerName` / `aegis.ownerEmail` (your own values, never committed). This writes only those two keys into your product's `.git/config` | Version lines and `ok` from the shell probe; the two local keys set (values not printed); no package file written | CP2 |
| S3 Clone the pinned source | PowerShell 7 | P3: clone and check out the pinned commit as documented there, then verify HEAD, tree and clean status | HEAD = `7563dc15c8bceb473ab129c534e312b9cc684ea2`; tree = `a750ed95fee2011d51364894c0acdb8771dfe46c`; empty status | CP3 |
| S4 Install-mode gate | PowerShell 7 | P2: save the published P2 block as `install-mode.ps1` in your helper folder outside the product repository; it validates your explicit `-Mode` and `-OwnerAuthorization` and the identity records | Exit 0 with the gate's acceptance line; nothing copied into the product (the helper `.ps1` is outside it) | CP4 |
| S5 Install and verify | PowerShell 7 | P5–P9 / section 7.1: save the published harness as `install-starter.ps1` and run the documented invocation | Five `P8:` lines (`count_check=PASS installed=57 extra=0`, `manifest_pins=PASS 21/21`, `source_pins=PASS 36/36`, `siblings=PASS absent=0`, `forbidden=PASS none`), then the `P9: rows=57 serialized_bytes=7273 aggregate=9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853 (matches the published value)` line, exit 0, and the install record written | CP5 |
| S6 Identify success (installation) | PowerShell 7 | Read the exit code, the five P8 lines, the P9 line and the record path; compare the record's `Rows:`, `serialized bytes:` and aggregate with the published values; note the pinned clone and helper folder paths | Record at `docs/consumer-install-record.md` with `Rows: 57`, `serialized bytes: 7273`, aggregate `9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853`; no unexpected files; the clone and helper scripts remain outside the product repository | CP6 |
| S7 First useful task (CX-FT1) | A new **host-agent** session opened on your product folder (DeepSeek Harness reads `AGENTS.md`/`CLAUDE.md` but has **no proven tool gate**; instruction only) | Stage 1 requirements brief only, on a disposable repository or a dedicated branch (see the safety preconditions below) | `docs/requirements.md` and `docs/project-state.md` with the required sections; no code, commit or push | CP7 |
| S8 Fresh-chat resumption | A new **host-agent** chat on the same product folder | Start a fresh chat and ask a **read-only** status question: "Where am I? Read `docs/project-state.md` and tell me the latest STATE SNAPSHOT and the next action; do not continue work yet." | The agent reports the latest STATE SNAPSHOT and next action without restarting; it makes no file changes during this check | CP8 |
| S8a Stage 2 entry | A new **host-agent** chat on the same product folder | Paste the [Stage 2 prompt](#the-next-step-after-cp8--stage-2-entry-s8a-described-not-executed) below; it runs the installed `project-orchestrator` -> `product-spec-writer` Stage 2 path on the accepted Stage 1 brief | The accepted spec at `docs/specs/product-v1.md`; `docs/project-state.md` gains the user-acceptance decision anchored to path + SHA-256 + date and the product-spec owner completion, **appended to the CP7 fictional state**; no code, tests, UI, plan, commit or push | Yes — the Stage 2 exit gate is recorded in the state file; this is the additional happy-path safe stop, not a new CP |
| S9 Refusal and recovery (failure-only) | PowerShell 7 and/or the product session | **Only when a step stops:** map the exact refusal to section 7.2; use its permitted next action; record what happened; resume at the failed step | A recorded refusal with its exact code and message plus the next action | CP9 (failure-only) |

**Safe stopping points.** CP1–CP8 are the happy-path checkpoints; CP9 is failure-only. The S8a Stage 2 gate is an additional happy-path safe stop, and the S8b app-run step adds a conditional later stop; both are recorded in their sections rather than as CPs. The CP rows below match the CP-bearing shared steps above:

| CP | After | Safe to stop? | What is guaranteed | How to resume |
| --- | --- | --- | --- | --- |
| CP1 | S1 | Yes | No package file written; the folder is identified as Role B | Re-open it and continue at S2 |
| CP2 | S2 | Yes | Only the two local Git keys written to `.git/config`; no package file written into the product; tools verified | Resume at the first incomplete normative P-step: P2 (state the install mode and verify the two identity records) must complete before P3 (the pinned clone). Do not skip to S3. |
| CP3 | S3 | Yes | A separate pinned source clone exists outside the product repository (do not modify it); product untouched | Use the same clone or clone again at the same pin |
| CP4 | S4 | Yes | Nothing copied into the product (the helper `.ps1` is outside it); mode, authorization and identity records validated | Re-run the gate; do not switch mode without re-authorization |
| CP5 | S5 | Yes | 57 files plus the install record written and verified | Continue at CP6: read the receipt and compare the aggregate. Use `-AllowExistingRecord` only if you deliberately repeat an identical install |
| CP6 | S6 | Yes | Installation is complete: CP5 plus the receipt read and the aggregate matches | Continue at S7; the full walkthrough is not complete until CP7, CP8 and the S8a Stage 2 gate |
| CP7 | S7 | Yes | `docs/requirements.md` and `docs/project-state.md` exist; no out-of-scope output | Continue at S8 |
| CP8 | S8 | Yes | The latest STATE SNAPSHOT was read and a next action stated | Continue at S8a (Stage 2 entry) or stop for the day |
| CP9 | S9 | Failure-only (not on the happy path) | The refusal is recorded and the product state matches the refusing step's message | Resume at the failed step with its recorded next action |

### Installation, optional `aegis-setup`, and starting product work are three different things

1. **Installation** is this page's P0–P9 procedure. It writes the 57 package files plus the install record, and its success is the observable output at CP5/CP6; the walkthrough then continues to the first task.
2. **Optional `aegis-setup` preference selection** is different. `aegis-setup` is a **MANUAL-ONLY** skill: this starter package does **not** install it (section 4.1), and a human must name it explicitly to use it. It exists to discuss Aegis setup preferences (the options described at the README's **After a successful install (CP6), optional: the `aegis-setup` preference** paragraph); follow [the manual setup guide](consumer-manual-setup.md) for the opt-in record (it does not create `docs/project-state.md`, so it does not block the CX-FT1 exercise), the preference-only one-file copy (`scripts/selection.ps1`, 10,173 B), the three required skill files (20,933 B; 28,314 B with the optional self-test), the dependency checks and the Windows PowerShell 5.1 saved-state rule. `MANUAL-ONLY` is a policy, not an enforcement gate: copying `SKILL.md` into `.claude/skills/` can make a host list it; the guide explains the host-discovery check and the one-file alternative. Do not copy the whole skill directory, which would also copy two eval fixtures the package never ships. If you have not adopted the manual-only policy, do not invoke the skill at all. It is not an installer, it does not verify or repair an install, and J1 does not require it. A run that does not use it is complete.
3. **Starting product work** means opening a new **host-agent** session on your product repository folder — DeepSeek Harness reads `AGENTS.md`/`CLAUDE.md` but has **no proven tool gate** (instruction only) — and running the first useful task below. It is not a fourth installation step.

### The first useful task — CX-FT1 (described, not executed)

Once installation is verified (CP6), the shared first useful task is a small **Stage 1 requirements brief with fictional inputs**.

**Safety preconditions (required).** Use a **disposable or empty product repository**, or a **dedicated branch** in your product repository created for this exercise (for example `git switch -c cx-ft1-exercise`). Before writing anything, check that `docs/requirements.md` and `docs/project-state.md` do **not** already exist in the folder you are using. If either file exists, **stop** — do not overwrite a real project file. This keeps the exercise away from real project records.

**57-file pin and separate sessions (required).** Before S7, confirm the installation is the 57-file pin: the install record shows `Rows: 57`, `serialized bytes: 7273` and aggregate `9982777c…`, and CP6's five P8 lines matched. The November 14 42-row receipt is not evidence for this pin. Keep a private baseline inventory of the product folder outside the target. Run S7 and S8 in two genuinely separate sessions; S8 is read-only. Record CP7 and CP8 separately as OBSERVED, DEVIATED or UNRUN; they confer no J1 acceptance, readiness or human-usability credit.

**What Stage 1 is.** Stage 1 is requirements discovery only — the project-orchestrator's Understand-the-need stage, after Stage 0 startup and role recognition. The task stops after the Stage 1 summary: it does not start Stage 2 (product definition) and produces no code, tests, UI, spec, plan, commit or push.

- **Scenario:** "Maple Street Tool Share", a fictional neighbourhood tool-lending group that records loans in a paper notebook; a fictional volunteer coordinator answers. Every answer is a FICTIONAL EXERCISE INPUT, declared as such in the output — not a real person, not a real quote, no personal data.
- **Deterministic prompt to paste** (use this text, so the exercise is repeatable):

```text
Stage 1 only. Read the installed AGENTS.md startup items and the installed
project-orchestrator Stage 1 instructions. Ask me exactly one plain-language
question per turn. Every answer I give is a FICTIONAL EXERCISE INPUT; declare
that in the output. Do not write code, tests, UI, a spec, a plan, a commit or a
push, and do not make any additional provider, network, telemetry or
external-tool call beyond this chat session; do not put participant or real
data in prompts (the harness's model data flow is provider traffic outside
this exercise's control). Write only
docs/requirements.md and docs/project-state.md. Stop after the Stage 1 summary;
do not start Stage 2.
```

- **Network/provider boundary.** Running this exercise inside a DeepSeek Harness chat session is allowed. The exercise makes **no additional** provider, network, telemetry or external-tool call beyond the chat session itself: no web search, no API request, no upload, no install/download action. The harness's own model data flow (the provider that serves the chat) is outside this exercise's control and should be treated as provider traffic; do not place participant data in prompts — the exercise inputs are fictional by design.
- **Minimal templates.** `docs/requirements.md` must contain at least: a `FICTIONAL EXERCISE INPUT` declaration; the interview record (the six answers, with one question per turn); `REQ-1…REQ-n` facts; `AS-1…AS-n` assumptions, explicitly labelled as assumptions; an out-of-scope list; and open questions. `docs/project-state.md` must contain at least: an append-only `STATE SNAPSHOT` row with the current stage (`Stage 1`), where we are and the next recommended action; and a decision log `D-*` for the choices made. An approval entry is allowed only as a consumer-local `A-*` record that a human genuinely authorised — never fabricated.
- **Expected end state:** `docs/requirements.md` and `docs/project-state.md` exist with the required sections and the fictional-input declaration; the install remains intact and no package file is edited; no other file in the exercise repository is added or changed.
- **Cleanup.** If you used a disposable repository, delete that folder. If you used a dedicated branch, switch back to your main branch and delete the exercise branch; the two files are untracked in that branch, so confirm with `git status` and remove only the two files you created. Do not run a repository-wide clean.
- **Exclusions and limits:** no J1 completion, acceptance, consumer readiness, support or delivery claim follows from this task. Execution is **UNRUN** at this head — this page describes it; it is not evidence that anyone ran it, and human usability remains UNRUN.

### The next step after CP8 — Stage 2 entry (S8a, described, not executed)

**S8a is Stage 2, product definition, run through the installed Stage 2 path.** It is a documentation step: it defines the product and does not build or run an app. It adds no new command, installer or technology choice; it links the installed `project-orchestrator` Stage 2 path and its `product-spec-writer` owner, and gives the beginner the input, artifact and stop that the bare resume sentence lacks.

**Prerequisites (all required).**

1. **CP7 is complete:** `docs/requirements.md` and `docs/project-state.md` exist with the required sections. The CP7 `docs/project-state.md` is the **fictional CX-FT1 exercise record** and is the expected starting state for S8a; S8a **appends** to it and never overwrites or replaces its CP7 snapshot or its `D-*` decisions.
2. **CP8 was completed in a genuinely fresh chat** and reported the latest STATE SNAPSHOT and next action.
3. **The 57-file install is intact:** the install record shows `Rows: 57`, `serialized bytes: 7273` and aggregate `9982777c…`, and CP6's five `P8:` lines matched.
4. **Both owning skills are present:** `.claude/skills/project-orchestrator/` and `.claude/skills/product-spec-writer/` (both are in the 57-file package; section 2.2).
5. **A disposable repository or a dedicated branch is in use,** and no real `docs/specs/` artifact is present or would be overwritten. If either CP7 file is a real project record rather than the fictional exercise record, stop.
6. **No real or participant data** enters the prompt, the spec or any state entry; every answer is declared a FICTIONAL EXERCISE INPUT.
7. **You are the acceptance authority:** the spec acceptance and every state write are your explicit decisions, not the agent's.

**The exact prompt to paste.** Open a new **host-agent** chat on the same product folder, confirm every prerequisite above, and paste this text:

```text
Stage 2 only. Read the installed AGENTS.md startup items, the installed
project-orchestrator Stage 2 instructions, and the installed product-spec-writer
skill. Use the accepted Stage 1 brief in docs/requirements.md. Run Stage 2
(product definition) through the orchestrator's recorded four-owner exit gate,
one plain-language question per turn. Every answer I give is a FICTIONAL
EXERCISE INPUT; declare that in the spec, and do not put real or participant
data in prompts, the spec or state entries. This is a disposable exercise
repository or a dedicated branch. After I accept the spec, write it to
docs/specs/product-v1.md. Append the Stage 2 entries to the existing fictional
CP7 docs/project-state.md; do not overwrite or replace its CP7 snapshot or
decisions. Preview every docs/project-state.md entry with its exact path and
full content; write only after I explicitly approve. Do not write code, tests,
UI, a plan, a commit or a push, and do not start Stage 3. Stop after the Stage 2
exit gate is recorded and before Stage 3.
```

**The observable result.** The step is complete only when all of these are observable:

- The agent delivers a product spec in the `product-spec-writer` output format (problem and why, goals, non-goals, users/roles, scenarios/flows, requirements, acceptance, edge/error, repeated-request outcomes, dependencies, rollout intent, success metrics, open questions).
- **You accept the spec content**, not merely the wording of a decision row.
- The accepted spec is written to `docs/specs/product-v1.md` (the path may be renamed; the decision must record the actual path).
- `docs/project-state.md` carries the two artifact-anchored decisions: your acceptance (path + SHA-256 + acceptance date) and the product-spec owner completion (referencing the acceptance and the same artifact), plus the other Stage 2 owner classifications the orchestrator records before its exit gate. These entries are **appended to the existing fictional CP7 state**; the CP7 snapshot and its `D-*` decisions are preserved, not overwritten.
- No code, tests, UI, plan, commit or push exists; the Stage 2 exit gate is recorded; the orchestrator names the Stage 3 transition (or the next Stage 2 owner if the gate is not yet complete), and the step stops before Stage 3.

This is a documentation artifact result, not a local-app result: there is no URL, port, process or running page at S8a.

**Failure and stop conditions.** Stop and record the exact step and reason if any of these occurs:

1. **Any prerequisite above is unmet** — CP7 or CP8 incomplete; the 57-file pin not intact; either owning skill absent; the folder is not disposable or dedicated; the CP7 state file is a real record or would be overwritten; real or participant data is present in the prompt, spec or state; or no user acceptance authority is recorded. Stop before prompting or writing; do not adapt, scrub or continue in a real project.
2. `project-orchestrator` or `product-spec-writer` is absent at use time — name it and stop; do not substitute.
3. The agent proposes code, tests, UI, a plan, a commit, a push or Stage 3 — refuse and stop; those are outside this step.
4. Requirements are unclear or contested — route back to Stage 1; do not invent agreement.
5. A required `docs/project-state.md` write is not previewed with its exact path and full content, or is not explicitly approved — do not write.
6. You do not accept the spec content — stop; the owner stays BLOCKED; do not proceed on an unread draft.
7. This is run as a WS7 unaided session and the 45-minute cap expires — stop and record; the cap is a measurement, not a failure.

**S8a does not build or run an app.** The later S8b step (below) specifies how to run and confirm the app once your product has its own documented start instructions. S8a does not perform that step and does not claim its result: the unaided local-app outcome stays **OPEN**, and S8b remains **UNRUN** until a real observation is recorded. S8a also claims no J1 completion, readiness, human-usability or WS7 credit.

### The next step after S8a — Stage 3 entry (S8a2, described, not executed)

**S8a2 is the first product-work step after the Stage 2 gate.** S8a ends before Stage 3 by design: its prompt says "do not start Stage 3", and its closing paragraph points to the later, conditional S8b step. This step supplies the instruction that comes next: how to start Stage 3 (design how the product is built) from the spec you accepted. It is a host-agent chat step, described here and not executed by this page. It does not build, run, serve or deploy anything, it is not a CP, and it is not part of the install walkthrough's completion claim.

**Prerequisites (all required).**

1. **The four Stage 2 owner results are recorded in `docs/project-state.md`** as DECISION rows: product specification, prioritization, roadmap and commitment readiness. The spec acceptance must be anchored to the accepted artifact's path + SHA-256 + acceptance date — approving a decision row's wording is not accepting the spec's content. If any result is missing or awaiting its record, stop: the Stage 2 exit gate is not complete and Stage 3 does not start.
2. **The latest STATE SNAPSHOT row shows two different fields correctly.** Its `Current stage (plain language)` cell names Stage 2 (product definition) as where the project stands, and its `Next recommended action` cell names starting Stage 3. The current stage and the next recommended action are separate columns: do not read one as the other, and do not infer the next action from the stage. If either cell is missing or conflicts with the gate, stop (stop 3).
3. **The human owner authorizes continuing.** The owner is the person section 8.1 defines: the human who authorizes, not the agent and not the source repository's owner. If you are the beginner and the owner is a different person, the owner must give the authorization below; the beginner may relay it but cannot supply it.
4. **You are continuing with this product or the fictional CX-FT1 exercise**, and no real or participant data is in the prompts or records.
5. **The product is inside this prompt's supported Stage 3 domain.** The installed `project-orchestrator` has evidence-triggered Stage 3 branches beyond the base four hops (section 4.1): a SaaS/multi-customer product routes to `saas-platform-architect`, `tenant-modeler`, `multi-tenant-data-architect` and `authorization-matrix-designer`; a staged-rollout or rapid-disable need routes to `feature-flag-architect`, with `feature-flag-rollout-strategist` for one change's staged rollout. This prompt supports only a product for which none applies. If the accepted spec or its approved requirements establish any branch, if the spec is silent about rollout intent while the product has more than a handful of users or customers, or if the evidence cannot rule those branches out, stop before Stage 3 and name `STOP-STAGE3-SCOPE` with the applicable branch; do not start Stage 3 through this prompt, and do not assume the branches do not apply.

**The exact prompt to paste.** Open a new host-agent chat on the same product folder and paste this text. Its numbered steps are the required order. Step 3 hashes the spec before any approval is requested; step 4 asks for the owner's exact words only after that hash matches; steps 4 and 6 are two different acts:

```text
Stage 3 only. Read the installed AGENTS.md and CLAUDE.md startup items, the
installed project-orchestrator Stage 3 instructions, docs/project-state.md,
the design record at docs/design/stage-3.md if it already exists, and the
accepted Stage 2 spec at the path its acceptance DECISION records (the S8a
default is docs/specs/product-v1.md).

Do these in order and stop at the first failure:

1. Confirm the Stage 2 exit gate is recorded: all four Stage 2 owner DECISION
   rows are recorded, and the spec acceptance is anchored to the spec's path +
   SHA-256 + acceptance date. If a result is missing or still awaiting its
   record, name it and stop; do not start Stage 3. Also confirm the product
   is inside this prompt's supported Stage 3 domain: inspect the accepted
   spec's rollout intent and the approved requirements. If they establish a
   SaaS/multi-customer product (saas-platform-architect, tenant-modeler,
   multi-tenant-data-architect and authorization-matrix-designer), a
   staged-rollout or rapid-disable need (feature-flag-architect, with
   feature-flag-rollout-strategist for one change's staged rollout), or if
   the spec is silent about rollout intent while the product has more than a
   handful of users or customers, or if the evidence cannot rule those
   branches out, name STOP-STAGE3-SCOPE with the applicable branch, write
   nothing, do not ask for approval, and stop: this four-hop prompt does not
   cover that product. This prompt does not ask the installed orchestrator's
   two rollout-intent questions.
2. Read the latest STATE SNAPSHOT row in docs/project-state.md and report it
   visibly: quote the exact value of its "Current stage (plain language)"
   cell and the exact value of its "Next recommended action" cell. The first
   must name Stage 2 (product definition), the second must name starting
   Stage 3. Those are two different fields: do not read one as the other. If
   either is missing or conflicts, name STOP-SNAPSHOT and stop; do not infer.
3. Before asking for any approval, compute the SHA-256 of the spec file now
   with a local tool. If no local hashing tool is available, name
   STOP-HASH-TOOL, write nothing, do not ask for approval, and stop; do not
   estimate, truncate, reuse or copy an existing digest. Otherwise report,
   visibly, the spec path you read (the path the binding spec-acceptance
   DECISION records), the SHA-256 you just computed, and the digest in every
   in-scope row below. In scope are: (a) the single spec-acceptance DECISION
   row that still binds when the append-only Decision log is read in order (a
   spec-acceptance row binds unless a later appended entry names it
   superseded; zero or two or more binding rows is a stop: name STOP-SPEC-HASH
   and name the rows); and (b) every A-* APPROVAL row that is effectively
   ACTIVE under the installed state template and whose Scope allowed or
   Evidence names this spec path. A-* rows that are SUPERSEDED, REVOKED,
   EXPIRED or CONSUMED, and A-* rows whose Scope allowed and Evidence name
   only a different artifact or path, are out of scope: name each such row,
   say why it is out of scope, and do not compare its digest. A row that claims
   this spec path but records a different path or digest is in scope and a
   mismatch. Name every in-scope row you checked. Every in-scope recorded
   digest must equal the computed digest, compared case-insensitively; a
   difference of even one hex digit after case folding is a mismatch. If the
   file is missing or unreadable, or any in-scope digest mismatches, name
   STOP-SPEC-HASH, write nothing, do not ask for approval, and stop. This check
   comes before step 4 and before any approval request.
4. Only if every in-scope recorded digest matches, ask for the owner's
   authorization in these exact words: "I approve the Stage 2 exit gate and
   authorize Stage 3 to start." Those words authorize the Stage 3 start only;
   they are not consent to write docs/project-state.md, and only the owner may
   say them. If I am the beginner relaying the owner, I must type exactly:
   the owner says: "I approve the Stage 2 exit gate and authorize Stage 3 to
   start." The "the owner says:" prefix marks the words as the owner's and as
   relayed; an answer in my own voice, or one without that prefix, is not the
   owner's authorization and you treat it as absent. The step-5 preview names
   the owner as approver and, if relayed, the relay; nothing is written before
   the step-6 yes. If the owner is absent or does not say the words, stop.
5. After that authorization, show me the exact two rows for
   docs/project-state.md: the exact A-* row and the exact new STATE SNAPSHOT
   row, with their exact path, full content, IDs and dates. Use the next A-*
   ID and the next STATE SNAPSHOT ID (for example A-014 and SS-009); step 6
   names those two IDs. The A-* row is: the next ID; Status ACTIVE; Date / who
   = the date the owner gave the step-4 words and the project owner (if the
   beginner relayed, add "relayed by <beginner role>"); Scope allowed = "Start
   Stage 3 design only" for the accepted spec path + SHA-256; Scope FORBIDDEN
   = code, tests, UI, a Stage 5 plan, commit, push, deploy and Stage 4; and
   Evidence with these named fields: authorization_words = the owner's step-4
   words exactly as given, authorization_date = that same date, relayed_by =
   the beginner's role only when relayed, spec_path, spec_sha256, and
   write_approval_recital = the fixed recital "the owner's separate write approval to
   exactly this preview". The new snapshot's "Current stage (plain language)"
   is Stage 3 (design how it is built); its "Next recommended action" is the
   next design action; its Date is the same authorization_date. The preview
   contains no step-6 date, so a yes given on a later calendar day does not
   change these bytes; if any other byte would change, show a new preview and
   get a new yes. Do not write yet.
6. Ask for the separate write approval in exactly these words, with <A-ID> and
   <SS-ID> replaced by the two IDs shown in the preview: "Do you approve
   writing exactly these rows to docs/project-state.md: <A-ID> and <SS-ID>?"
   The accepted answer is exactly: "I approve writing exactly these rows to
   docs/project-state.md: <A-ID> and <SS-ID>." Only the owner may answer it.
   If I am the beginner relaying the owner, I must type exactly: the owner
   says: "I approve writing exactly these rows to docs/project-state.md:
   <A-ID> and <SS-ID>." The "the owner says:" prefix marks the words as the
   owner's and as relayed; an answer in my own voice, or one without that
   prefix, is not the owner's answer and you treat it as absent. Never show
   or accept the literal <A-ID> or <SS-ID>. Any other yes, a paraphrase, an
   ambiguous answer or silence is not the approval. The Stage 3 authorization
   at step 4 is not this yes. The previewed A-* row records this approval by a
   fixed recital that is true only once it is given, so the bytes you write are
   the bytes I previewed and the words stay in the chat. Write only after that
   separate yes and only if the preview has not changed; if the answer is no,
   ambiguous or absent, write nothing and stop.
7. After you write the two rows and read them back byte-for-byte, run Stage 3
   (design how it is built) through the installed Stage 3 owners, one
   plain-language question per turn, in this order: domain-modeler, then
   architecture-advisor (only when the slice makes a significant architecture
   decision whose style or paradigm is genuinely open), then
   architecture-designer, then adr-writer (only when a decision must be
   recorded durably as an ADR). Those four hops are the route, in that order,
   only for a product that passed step 1's supported-domain check. This
   prompt does not include the installed orchestrator's evidence-triggered
   SaaS/multi-customer/tenant/authorization or staged-rollout/rapid-disable
   branches; if any applies, step 1 already stops with STOP-STAGE3-SCOPE and
   the four base sections are not a completed Stage 3 for that product. Write
   each design output to the design record at docs/design/stage-3.md
   under the four sections step 8 names; that file is the design record, not
   chat, and no further approval is asked for it. The architecture-designer's
   design-level migration outline is required and permitted: the migration
   strategy and the order it happens in, from current to target only — why that
   order, and for each step the observable result that shows it worked and
   where you would stop. It is not a Stage 5 plan and must not contain task
   decomposition into work items, estimates (time, cost or effort), a schedule
   or dates, a branch or commit plan, or an implementation-step list
   (file-by-file or code-level steps). Do not write a Stage 5 plan. Stop before
   Stage 4.
8. For a product that passed step 1's supported-domain check, Stage 3 is
   complete only when the design record at docs/design/stage-3.md exists and
   holds these four design outputs in four sections with these
   names, in this order:
   1. "## Domain model": a domain model;
   2. "## Architecture design": an architecture design in architecture-
      designer's required format: current state, ranked forces, target
      component map, data ownership, coupling/cohesion risks, options
      considered and recommendation, and the ADR draft;
   3. "## Migration outline": the design-level migration outline described in
      step 7;
   4. "## Assumptions and open questions": assumptions and open questions,
      each with its risk-if-wrong and who answers.
   For that supported product, existence of those four sections and their
   content in that file is the only completion test: no separate acceptance is
   asked for, given or recorded. A product stopped at step 1 by
   STOP-STAGE3-SCOPE is not covered by this prompt and is not Stage 3 complete
   here. The
   ADR draft is part of item 2; the ADR is complete only if the adr-writer step
   applies and that skill completes it with a rollback plan and review date.
   Stage 3 can be complete with an OPEN hop: the four sections exist and the
   design record names the open hop; completion never claims the ADR or that
   hop complete. If architecture-advisor or adr-writer applies and that skill
   is absent, the hop stops and the whole Stage 3 turn ends there: no later hop
   runs, the design record stays as written, and no later output is claimed.
   Name it (for the ADR, ADR-WRITER-UNAVAILABLE; for the advisor, its exact
   name), state that it is not installed, follow the installed CLAUDE.md
   startup item 6 and the installed project-orchestrator missing-skill rule
   (the allow-list copy route is the Project Aegis README's "Selected skills"
   section in the same pinned source clone; the extension DECISION is a
   docs/project-state.md entry and is written only after its own exact preview
   and separate owner write yes), and ask for one owner decision: (A) copy that
   exact skill from the same pinned clone and record the DECISION, or (B) do
   not copy and record the item as OPEN. The A/B answer selects the option
   only; it is not the write approval for the extension DECISION row. Record
   the OPEN item by hop: for architecture-advisor, the architecture style or
   paradigm question that is open, the options the design considered and that
   the advisor was not consulted; for adr-writer, the decision, its options and
   the recommendation — the ADR draft — and that no ADR exists yet, with no
   rollback plan and no review date. Do not skip the hop, resolve it
   automatically, invent an ADR, substitute a skill or mark the step n/a.
   Default to stop, not improvisation.
   A new turn resumes after my answer: it re-reads the startup items, the
   installed project-orchestrator Stage 3 instructions, docs/project-state.md,
   the accepted spec, the design record at docs/design/stage-3.md and the OPEN
   item. It does not redo the completed Stage 2 gate check, the snapshot report
   or completed design work, and design output that already exists is not
   rewritten. Before continuing, however, it freshly recomputes the spec's
   SHA-256 and re-runs the read-only effective-approval checks: the single
   binding spec-acceptance DECISION and every effectively ACTIVE A-* row whose
   scope or evidence names this spec path must still exist and match, and the
   Stage 3-start A-* APPROVAL row must still be effectively ACTIVE with the
   same spec path, SHA-256, authorization words and authorization date. Do not
   inherit the earlier spec hash, Stage 3 authorization or write approval; the
   earlier write-approval recital remains effective only while that A-* row
   remains effective and unchanged. If the spec is missing or unreadable, its
   digest changed, no single binding spec-acceptance DECISION remains, any
   in-scope digest mismatches, or the Stage 3-start row or its recorded
   authorization or write approval has been superseded, revoked, expired,
   consumed or otherwise changed, stop and name the changed or revoked item
   (STOP-SPEC-HASH when the spec or an in-scope digest is at fault). If those
   checks pass, do not repeat the owner's step-4 authorization or step-6 write
   approval merely because this is a new turn; those recorded approvals stand
   while effective and unchanged. Resume at the hop that stopped: with A, run
   that skill and continue; with B, record the OPEN item and continue without
   it. If the design record is missing on resume, name DESIGN-RECORD-MISSING
   and stop; do not reconstruct design output from chat.

If this is the CX-FT1 exercise, every answer I give is a FICTIONAL EXERCISE
INPUT; declare that in the design record. If this is a real product, use only
its own inputs and put no real or participant data in prompts or records. Do
not write code, tests, UI, a commit, a push, a deploy or Stage 4. "Write
nothing" means do not create or change docs/project-state.md or the design
record at docs/design/stage-3.md; report the stop, its step, reason and class
(entry or mid-design) in the chat. Preview every docs/project-state.md entry
with its exact path and full content; write only after the owner's separate
yes to that exact preview. Stop after the design record is written, and before
Stage 4; nothing has to accept it.
```

**The exact words the owner says.** The agent asks for these words at step 4, and only after step 3 has computed the current spec's SHA-256 and matched every in-scope digest — the binding spec-acceptance DECISION's and every effectively ACTIVE A-* row's whose scope or evidence names that spec path. Superseded, revoked, expired, consumed and unrelated rows are named as out of scope and are not digest-tested. Do not prepare or deliver them before that check: on a mismatch, step 3 names `STOP-SPEC-HASH`, writes nothing and asks for no approval, so these words are never said. When the check matches, the owner says:

```text
I approve the Stage 2 exit gate and authorize Stage 3 to start.
```

Those words authorize the Stage 3 start only. They are **not** consent to write the A-* row or the STATE SNAPSHOT; that is a separate yes to the exact preview (step 6 of the prompt). If the owner is not the person typing, the beginner types exactly `the owner says: "I approve the Stage 2 exit gate and authorize Stage 3 to start."`; the relay is recorded only in the step-5 preview and written only after the step-6 yes. The step-6 write approval follows the same relay rule: the beginner types exactly `the owner says: "I approve writing exactly these rows to docs/project-state.md: <A-ID> and <SS-ID>."` with the two concrete IDs from the preview and no placeholder. The A-* row's evidence carries `authorization_words`, `authorization_date`, `relayed_by` when relayed, `spec_path`, `spec_sha256` and the fixed `write_approval_recital`, as the prompt's steps 5-6 say. An agent's or beginner's own words are not the owner's approval.

**What the numbered sequence keeps separate.** Step 3 checks the spec bytes and reports the match before any approval is requested, and the owner's words are asked for only after that report. Step 4 is the owner's authorization to start Stage 3; it is not consent to write the state file. Step 5 previews the row and the snapshot, including the approver and relay; nothing is written at step 4. Step 6 is a separate yes to that exact preview, and only that yes permits the write. A changed preview requires a new yes. A no, an ambiguous answer or silence at step 6 leaves `docs/project-state.md` unchanged. **The step-6 yes is owner-attributable and it is recorded.** Only the owner may answer it; the accepted answer is the exact sentence step 6 names as the accepted answer, with the two row IDs from the preview echoed exactly; a beginner's answer must use the relay form and carry the same two IDs; any other yes, paraphrase or silence is not the approval. The previewed dates are fixed at step 4 (the `authorization_date`), so a yes given on a later day does not change the preview's bytes; the write approval is recorded by the fixed recital, not by a write-approval date field. The A-* row carries the approval as a fixed recital rather than a quoted transcript, because the row must be written byte-identical to the preview shown before the yes: the recital is fixed before the answer, so the preview does not change, and the owner's actual words stay in the chat.

**Minimum design output — the one canonical list (Stage 3 is not complete without all of it).** The **design record** is the Stage 3 output the host agent writes for the product at `docs/design/stage-3.md`, with four second-level sections in the order below — not chat or a note. The prompt's step 8 names the same four sections, and the observable result below counts them: **four items, not three**. The file is written only after the step-4 authorization and the step-6 yes; it is design output, not an immutable state row, so no further approval is asked for it. A new turn re-reads the file; chat-only design output is not the record, and a missing file on resume is `DESIGN-RECORD-MISSING`.

1. **`## Domain model`** — a **domain model** from `domain-modeler`.
2. **`## Architecture design`** — an **architecture design** in `architecture-designer`'s required output format: current state, ranked forces, target component map, data ownership, coupling/cohesion risks, options considered and recommendation, and the **ADR draft**. The ADR draft is part of this item; the ADR is **complete** only if the `adr-writer` step applies and that skill completes it with a rollback plan and review date.
3. **`## Migration outline`** — the **design-level migration outline** the same format requires: the migration strategy and its order from current to target, with the observable result and the stop point for each step — no task decomposition, no estimates, no schedule, no branch or commit plan and no implementation-step list. This is design output, not a Stage 5 plan.
4. **`## Assumptions and open questions`** — **Assumptions and open questions**, each with its risk-if-wrong and who answers.

Within this prompt's supported domain, Stage 3 can be complete with an OPEN hop: the four sections exist and the record names the open hop; completion never claims the ADR or that hop complete.

**The route is four hops, in one order — inside the prompt's supported domain.** `domain-modeler` → `architecture-advisor` *(only when the slice makes a significant architecture decision whose style or paradigm is genuinely open)* → `architecture-designer` → `adr-writer` *(only when a decision must be recorded durably as an ADR)* — the base route in the installed `project-orchestrator` Stage 3 instructions at the pin (`project-orchestrator/SKILL.md` L241-244), with the two conditional hops written as the prompt writes them. The installed route also has evidence-triggered SaaS/multi-customer/tenant/authorization and staged-rollout/rapid-disable branches (section 4.1); this prompt supports only a product for which none applies and stops before Stage 3 with `STOP-STAGE3-SCOPE` if one does. This package installs the first and the third (section 4.1).

**A missing required skill ends the turn, and a new turn resumes it.** The `architecture-advisor` and `adr-writer` are not installed in this package (section 4.1). If an applicable hop's skill is absent, the hop stops under section 4.2 **and the whole Stage 3 turn ends there**: no later hop runs, the design record stays as written, and nothing after the stop is claimed. The hop stays **OPEN** — never skipped, auto-resolved, substituted or marked `n/a`. Name `ADR-WRITER-UNAVAILABLE` (or the advisor's exact name), state that it is not installed, follow the installed `CLAUDE.md` startup item 6 and the installed `project-orchestrator` missing-skill rule (the prompt points there rather than to this source page, so the agent needs nothing from this page), give the allow-list copy route, and require the extension DECISION under section 4.2 — a `docs/project-state.md` entry written only after its own exact preview and separate owner write yes; the A/B answer selects the option only, it is not that write approval. Then put the one owner decision the prompt states: **A** copy that exact skill from the same pinned clone and record the DECISION, or **B** do not copy and record the item as **OPEN**. The **OPEN wording differs by hop**: for `architecture-advisor` it records the architecture style or paradigm question that is open, the options the design considered and that the advisor was not consulted; for `adr-writer` it records the decision, its options and the recommendation — the ADR draft — and that no ADR exists yet, with no rollback plan and no review date. After the owner answers, a **new turn** re-reads the installed startup items, the `project-orchestrator` Stage 3 instructions, `docs/project-state.md`, the accepted spec, the design record at `docs/design/stage-3.md` and the OPEN item, and does not redo the completed Stage 2 gate check, the snapshot report or completed design work, and design output that already exists is not rewritten; but it **freshly recomputes the spec's SHA-256 and re-runs the read-only effective-approval checks before continuing**. The single binding spec-acceptance DECISION and every effectively ACTIVE A-* row whose scope or evidence names the spec path must still exist and match, and the Stage 3-start A-* APPROVAL row must still be effectively ACTIVE with the same spec path, SHA-256, authorization words and authorization date. It must not inherit the earlier spec hash, Stage 3 authorization or write approval; the write-approval recital remains effective only while that A-* row remains effective and unchanged. If the spec is missing/unreadable, its digest changed, no single binding spec-acceptance DECISION remains, any in-scope digest mismatches, or the Stage 3-start row or its recorded authorization/write approval has been superseded, revoked, expired, consumed or otherwise changed, it stops and names the changed or revoked item (`STOP-SPEC-HASH` when the spec or an in-scope digest is at fault). If those checks pass, it does not ask for the owner's authorization or write approval again merely because a new turn started; those approvals stand while effective and unchanged. It resumes at the hop that stopped: with **A**, run that skill and continue; with **B**, record the OPEN item and continue without it. The design record names the open hop, and with B Stage 3 does not claim the ADR or that hop complete. If `docs/design/stage-3.md` is missing when the new turn starts, name `DESIGN-RECORD-MISSING` and stop; do not reconstruct the record from chat.

**The observable result.**

- The agent confirms the gate and the snapshot's `Current stage (plain language)` and `Next recommended action` cells before it asks for authorization, or names the failing item and stops.
- The agent computes the spec hash and reports the match — the computed digest against the single binding spec-acceptance DECISION and against **every** effectively ACTIVE A-* row whose scope or evidence names this spec path; superseded and unrelated rows are named and not tested — before it requests the owner's authorization. On any mismatch, or when zero or two or more spec-acceptance DECISION rows still bind, it names `STOP-SPEC-HASH`; with no local hashing tool it names `STOP-HASH-TOOL`; in either case it writes nothing and does not ask for approval.
- The owner's exact authorization words appear, and the A-* row and the new STATE SNAPSHOT row are written to `docs/project-state.md` only after the **owner-attributable** separate yes to their exact preview, byte-identical to the previewed rows and carrying the concrete A-* and SS IDs in the question and answer; the A-* row's evidence carries `authorization_words`, `authorization_date`, `relayed_by` when relayed, `spec_path`, `spec_sha256` and the fixed `write_approval_recital`. The write approval is recorded by that fixed recital, not by a write-approval date field, so no step-6 date enters the previewed rows; a yes on a later day changes no previewed date or byte.
- For a product that passed prerequisite 5 and prompt step 1's supported-domain check, the agent runs the four-hop route in the prompt's order, asks one plain-language question per turn, and the design record at `docs/design/stage-3.md` contains the **four sections of the canonical list**; the migration outline is design-level; no Stage 5 plan, code, tests, UI, commit, push or Stage 4 appears. A hop that applies and is missing stops the Stage 3 turn, stays **OPEN**, and is named in the design record. A product for which an installed-orchestrator conditional Stage 3 branch applies stops before Stage 3 with `STOP-STAGE3-SCOPE` and is not completed here.
- On a new turn after a missing-skill answer, the agent freshly recomputes the spec hash and re-runs the effective-approval checks before continuing; an unchanged, still-effective recorded approval is not requested again, while a changed spec/digest or a superseded, revoked, expired, consumed or changed Stage 3-start approval stops it with the changed or revoked item named. Completed design output is preserved.
- There is no URL, port, process or page at this step. Those belong to the product's own later Stage 8 and run work.

**The first stop, and the stop rules that prevent a false start.** The first stop is whichever check fails first as the prompt's numbered steps run, and its class matters:
- **Entry stops (stop rules 1-5, plus stop rule 9 when it is detected here) happen before any design work.** They are a missing Stage 2 result; a missing, unreadable or changed spec (`STOP-SPEC-HASH`), or no local hashing tool (`STOP-HASH-TOOL`) — zero writes and no approval request in either case; a snapshot that does not show the Stage 2 row with starting Stage 3 next (`STOP-SNAPSHOT`); no attributable owner authorization; no owner-attributable separate write yes; or a product outside the prompt's supported Stage 3 domain (`STOP-STAGE3-SCOPE`). An entry stop stops S8a2 itself: Stage 3 does not start and S8b is never reached.
- **Mid-design stops (stop rules 6-8, plus stop rule 9 when it is detected here) happen inside Stage 3, after entry and before S8b.** They are a proposed Stage 5 plan, code, tests, UI, commit, push, deploy or Stage 4; an applicable Stage 3 skill that is absent at use time — `architecture-advisor` when its stated condition holds, or `adr-writer` where that step applies — which ends the Stage 3 turn at that hop and keeps it OPEN for the owner's copy-or-record-open decision; a missing design record or minimum design output item; or a new turn that resumes after a missing-skill answer and fails its fresh spec/digest or effective-approval check. A mid-design stop ends the design turn before S8b and is never auto-resolved; a resumed-turn failure names the changed or revoked item and does not continue on stale evidence.

For a correctly prepared Stage 2 fixture **within this prompt's supported domain (prerequisites 1-5)** with every applicable skill installed, the expected result is no stop at S8a2 and this page's route ends there; a product outside that domain stops before Stage 3 with `STOP-STAGE3-SCOPE` and does not enter S8a2. Stages 4–8 are outside this page and are not claimed here; S8b's pre-run `UNRUN` applies only when S8b is later evaluated without a runnable product or documented start instruction, and it is not the immediate next checkpoint after Stage 3. A missing `architecture-advisor` is a mid-design stop, not an entry stop: it happens after entry, inside Stage 3, before S8b, and it is the first stop only if it is the first check that fails. Stop rule 9 (real or participant data) is the one rule that is **entry-or-mid-design**: prerequisite 4 tests it before entry and the design turn tests it again, so its class is whichever check caught it, and the record names that. A simulation or test records the stop that actually occurred, its class (entry or mid-design) and the rule, and does not manufacture a later one. Record the exact step, reason and class (entry or mid-design) — in the chat for a live run, or in the test log for a simulation — if any of these occurs:

1. Any Stage 2 owner result is not recorded, or is still awaiting its record — return to Stage 2; or the accepted spec or approved requirements trigger an installed-orchestrator conditional Stage 3 branch outside this prompt's supported domain — including where the spec is silent about rollout while the product has more than a handful of users or customers, or where the evidence cannot rule a branch out — name `STOP-STAGE3-SCOPE` with the branch and stop before Stage 3.
2. The accepted spec is missing or unreadable, no local hashing tool is available, zero or two or more spec-acceptance DECISION rows still bind, or its computed SHA-256 does not equal the digest the binding spec-acceptance DECISION records or the digest any effectively ACTIVE A-* APPROVAL row whose scope or evidence names this spec path records; superseded, revoked, expired, consumed and unrelated rows are named and not compared — name `STOP-HASH-TOOL` for the missing tool and `STOP-SPEC-HASH` for any mismatch or acceptance ambiguity, write nothing, request no approval, stop.
3. The latest STATE SNAPSHOT's `Next recommended action` does not name starting Stage 3, its `Current stage (plain language)` conflicts with the gate, or either cell is missing — name `STOP-SNAPSHOT` and stop; do not infer.
4. The owner has not said the exact authorization, or it is not attributable — no Stage 3 start.
5. The separate write yes is absent, denied, ambiguous, not the owner's, in the beginner's own voice without a relay mark, or the preview changed after it — zero writes, stop.
6. The agent proposes code, tests, UI, a commit, a push, a deploy, Stage 4, or anything past the migration outline's granularity — task decomposition into work items, estimates (time, cost or effort), a schedule or dates, a branch or commit plan, or an implementation-step list — refuse and stop; the design-level migration outline (strategy and order, each step with its observable result and stop point) is permitted, not a Stage 5 plan.
7. An applicable Stage 3 skill is absent at use time — `architecture-advisor` when its stated condition holds, or `adr-writer` where that step applies. Name it, follow section 4.2 — which stops that hop — and end the Stage 3 turn there: no later hop runs and no later output is claimed. Keep it **OPEN** in the design record — for the advisor, the open style-or-paradigm question, the options considered and that the advisor was not consulted; for the ADR, the draft decision, its options and the recommendation, and that no ADR exists yet (no rollback plan, no review date) — until the owner decides **A** (copy that exact skill from the same pinned clone and record the extension DECISION; the extension DECISION is written only after its own exact preview and separate owner write yes, and the A/B answer selects the option only) or **B** (do not copy; record the item as OPEN). A new turn then re-reads the current state and freshly recomputes the spec SHA-256 and effective-approval checks before resuming at that hop; it does not redo the completed gate check, snapshot report or completed design work, and design output that already exists is not rewritten. It does not repeat the owner's authorization or write approval when the spec and effective approvals are unchanged, but stops and names the changed or revoked item if the spec/digest changed, the single binding spec-acceptance DECISION no longer resolves, or the Stage 3-start row, authorization or write approval was superseded, revoked, expired, consumed or otherwise changed. No skip, no automatic resolution, no substitute, no invented procedure, no `n/a`.
8. Any minimum design output item is missing — the step is not complete; stop and name the missing item. If the design record `docs/design/stage-3.md` is missing when a turn resumes, name `DESIGN-RECORD-MISSING` and stop; do not reconstruct it from chat.
9. Real or participant data would enter a prompt or record — stop; do not enter it. Replace it with fictional exercise inputs or non-personal inputs only before a later, fresh attempt. This rule is **entry-or-mid-design**: prerequisite 4 tests it before entry and the design turn tests it again, so its class is whichever check caught it.

**What Stage 8 must record later (the launch instruction).** Stage 3 is design only: there is no app and no launch here. When the host agent later reaches Stage 8 (*Get it ready to run*), it records the product's launch instruction in the product's own documentation — the README's run/start section, or a run note such as `docs/runbook.md` or `RUNNING.md` — with these four fields:

1. the folder to run in;
2. the exact start command, plus any build command that must run first;
3. the local URL or port, or the documented non-server result or process check;
4. the expected page, line or UI state.

The same Stage 8 record carries the local-release evidence the installed `project-orchestrator` requires — including the artifact hash and the opening command followed — and the owner accepts it. The later S8b step (below) reads those product-owned instructions: it does not give you a command, port or URL, and you must not invent one. If any of the four fields is missing, S8b stops and records `UNRUN`.

**What this step does not claim.** It does not build, run, serve or deploy anything; it produces no URL, port, process check or page. It does not run or claim the installed orchestrator's evidence-triggered SaaS/multi-customer/tenant/authorization or staged-rollout/rapid-disable Stage 3 branches outside its supported domain; those stop before Stage 3 with `STOP-STAGE3-SCOPE`. It claims no J1 acceptance, consumer readiness, human usability or WS7 credit. The unaided local-app outcome stays **OPEN/UNRUN** until a real observation is recorded at S8b, and real WS7 remains 0/3 (beginner 0/1, observer 0/1, operator 0/1). The WS7 acceptance criterion — a beginner reaching a running local app unaided — remains **UNMET**; this documentation step cannot meet it.

### The later step — run and confirm your app (S8b, conditional; described, not executed)

**S8b is a later, conditional step, not part of the CP1–CP8 install route.** It becomes available only after your product exists and has its own documented start instructions — that is, after Stages 3–8 (design, plan, build, tests and local delivery) have produced a runnable app. This package installs methods; it does not build, serve or run your app, and it does not choose your technology. This page cannot give you a universal start command: the command belongs to your product.

**Where the start instructions come from (product-owned).** Read them from your product's own documentation, in this order:

1. The product's `README.md` — its "run", "start", "develop" or "getting started" section.
2. The product's package manifest or task file — for example `package.json` scripts, `pyproject.toml`, `Cargo.toml`, `Makefile` or the equivalent your product chose — where the documented command is recorded. The manifest is evidence only when it names the command to run; a dependency list is not a start instruction.
3. A run note the host agent wrote during Stage 6 or Stage 8 — for example `docs/runbook.md` or `RUNNING.md`.

For the step to be supported, those instructions must name: the exact start command; the folder to run it in; the local URL or port (or the documented non-server result or process check); and the expected page, line or UI state (or the documented non-server result). **Do not invent a command, guess a port, or copy a command from this page.** If any of those fields is absent, stop and record `UNRUN`: the missing input is the product's own start instructions, and its custodian is the host agent that built the product (Stage 6) together with you as the human owner who accepts it. The correct next action is for the host agent to document the start instruction in the product's README or run note — not to improvise one here.

**Prerequisites (all required).**

1. A runnable product exists from your own implementation, and you are in its product folder.
2. The product's own documentation names the exact start command, the folder, the local URL or port (or the documented non-server result or process check), and the expected page, line or UI state (or the documented non-server result).
3. PowerShell 7 is available, or the product documents a different supported shell; this step adds no install, package download or network call.
4. A browser can open the local URL; for a desktop or command-line product, the product documents its own launch or process check. If a separate host is needed, a named host, a scoped grant and that host owner's consent must already exist; this page supplies none.
5. The run uses no real or participant data. Use a disposable copy, a dedicated branch or local test data, and do not paste real data into prompts or the app.
6. You are the human who authorizes the run. An agent may help you run the command, but it cannot claim the observation for you, and every run records whether anyone helped (see step 5).

**Before you run anything:** if any prerequisite above is unmet, stop and record `UNRUN`; do not substitute a different shell, host, data set or authorisation. This is the pre-run catch-all stop below.

**What you do (launch action).**

1. Open the shell the product documents in the product folder — PowerShell 7, or the different supported shell its documentation names.
2. If the product documents a build step before the start command, run the documented build first; do not substitute a different tool or a command from memory.
3. Read the product's documented start command and run it exactly as documented. Keep the terminal open.
4. If the product is not a server, use the product's own documented launch or process check instead of a URL; the same rule applies — the documented result must appear and be recorded.
5. Record the exact command, the shell, the folder, the local URL or port (or the non-server result), the terminal output, the timestamp and whether anyone helped (help: `none`, or who helped and what they did). When a page is involved, take a screenshot or record a page hash / the known line.

**The observable running result.** The step is complete only when all applicable items are observable. An item applies only when the product documents that kind of evidence; a terminal line, URL or port the product does not document is not required, and its absence is not a failure.

- The documented build, if any, ran as documented before the start command, and the documented start command starts without an undocumented error.
- The product's documented success evidence appears: the terminal's documented serving, listening or success line when the product documents one; for a desktop or other non-terminal product, the documented window, page, UI state or non-server result when that is what the product documents.
- The process is listening on the documented local port, or the product's documented non-server process/check is present.
- For a server, opening the documented local URL returns the documented expected response — HTTP 200 or the product's documented equivalent — and a known line or UI state is visible. For a non-server product, the product's documented result or known state is present.
- The recorded command, shell, folder, URL or port (or non-server result), output, timestamp, screenshot/page hash and help/unaided status match what you saw.

If the product documents a different success signal, use that signal and record it; that sentence is a full alternative, not a subordinate exception to a terminal-line rule. The rule is the product's own documented observable, not a command or response invented by this page. A running process alone is not the result: something must serve, show or produce the documented page, line, state or non-server result. A helped run is recorded as helped and is not an unaided completion.

**Failure and stop conditions.** Stop and record the exact step and reason. A **pre-run stop** records `UNRUN` because nothing was run; a **post-run observed failure** records `N` because you attempted the documented action and the product did not run or confirm. Neither is `Y`; record any help separately.

1. **No runnable product yet** — the product has not been built or cannot start. Pre-run: `UNRUN`. The custodian is the host agent at Stage 6, not this page.
2. **No documented start instruction** — the product's README, manifest or run note does not name the command, folder, local URL or port (or the documented non-server result/process check), or expected result. Pre-run: `UNRUN`; do not invent one. The custodian is the host agent that built the product, with you as the accepting human owner.
3. **The documented command is not found or exits nonzero** — post-run failure: `N`. Record the exact command, exit status and output; do not try an undocumented command.
4. **The port is already in use** — post-run failure: `N`. Do not kill another process. Use the product's documented alternate port only if it documents one; otherwise record the conflict and stop.
5. **No documented success evidence — URL, port or serving/listening line, documented window or UI state, or documented non-server result/process evidence — appears within the product's documented startup time** (or the 45-minute WS7 cap, whichever is shorter) — post-run failure: `N`.
6. **The process is not listening on the documented port, or the documented non-server process/check is absent** — post-run failure: `N`.
7. **The documented URL response, known line or UI state, window, or documented non-server result is absent** — post-run failure: `N`.
8. **The run would use real or participant data, a production host, or an unnamed host** — pre-run: `UNRUN`; no consent or host grant exists for that.
9. **A separate host is needed but its named host, scoped grant and consent are absent** — pre-run: `UNRUN`; do not run on that host.
10. **The 45-minute WS7 cap expires** — `N` if you attempted a launch, otherwise `UNRUN`. The cap is a measurement, not a product failure.
11. **Any prerequisite above is unmet** — pre-run: `UNRUN`; do not substitute a different shell, host, data set or authorisation.

**What this step does not claim.** A recorded observation here is a local-app observation for your product. It is not Aegis readiness, J1 acceptance, human-usability credit or WS7 credit. Real WS7 remains 0/3 until a real beginner, observer and operator each perform their role with their own consent. The unaided local-app outcome stays **OPEN/UNRUN** until the observation above is actually recorded. A helped run is recorded as helped and is not an unaided completion.

**What is missing and who owns it.** If no product exists yet, there are no product-owned start instructions to run. The missing inputs are: (a) a runnable product and its documented start instruction — custodian: your host agent at Stages 6 and 8, with your acceptance as the human owner; (b) a real beginner, observer and operator with their own private consents — custodian: the human owner running the exercise; each person gives their own consent. Aegis owns only this documentation step; it does not own your product's command.

**Acceptance-ID mapping (existing J1 IDs only — engineering/structural mapping, not a J1 claim).** The P1 routes record maps this task and the steps above to existing J1 acceptance IDs: AC-03 (installation — the fresh install into the product repository; the prior 53-file form at `191dbcd5` was verified on Windows in the retained PR #1147 run (comment 7000898609, 2026-11-19): exit 0; installed=53; P8 manifest pins 20/20; source pins 33/33; P9 rows=53; aggregate SHA-256 889d032df9956736b79b0fb52ef245361c31de1eb3d61d5ed14b2e3681b3d0a2; the receipt names the published install block and the page head it ran (`78d63d68`); the invocation is section 7.1 of that page; that is engineering installation evidence only — formal J1 acceptance remains open, and CP7, CP8 and human usability remain UNRUN), AC-08 (closure and payload/version pins — the P8 pin lines), AC-10 (the consumer install record and its aggregate — the P9 line and `docs/consumer-install-record.md`), AC-11 (consumer-role recognition — the S1 role probe and the S7 start), AC-35 (startup gate on the installed set — an engineering check; P5 runs it), and AC-16 (requirements-stage structure only — its human-input leg is UNRUN because these inputs are fictional). This mapping is engineering/structural only: no acceptance ID is claimed as passed and J1 completion is not claimed. The prior 53-file installation execution is evidenced by the retained Windows run cited above; the 54-file installation execution is the re-pin measurement reported in the re-pin pull request (not a formal J1 acceptance), and the first-task (CP7), fresh-chat (CP8) and human-usability executions remain UNRUN at this head. Source: the P1 record `CONSUMER-EXPERIENCE-P1-ROUTES-AND-FIRST-TASK-2026-11-13.md` (65,025 B / `b9d67561…`); no new acceptance IDs are introduced (CX-FT1 is a task label, not an acceptance ID).

**Guided-walkthrough limits.** This section adds no command, no installer verb and no capability. It does not make macOS or Linux validated, does not claim the host agent auto-discovers repository skills, and does not replace section 7 as the normative procedure. If the two ever disagree, section 7 governs and the disagreement is a documentation defect.

## 7. The install procedure

`$TGT` below is your product repository and `$SRC` is the pinned clone from P3. The preceding guided walkthrough is optional explanation; this section is the normative procedure, in P0–P9 order.

**Target scope.** The procedure writes exactly 57 files: the 21 skill
directories (45 files including references), `AGENTS.md` and `CLAUDE.md`, the nine `docs/paths/` guides and `tools/skills-manifest.json` — plus
`docs/consumer-install-record.md` when P9 runs. Everything else in `$TGT` — your
`README.md`, source tree, `.gitignore`, your own `.claude/skills/*`, your own
`.claude/settings.json` — is outside the package. It is never read, overwritten
or rejected: P7 and P8 scope every closure, eval and forbidden-material check to
the installed paths. A populated product repository is the supported target; a
`.git`-only repository also works but is not required.

**Platform.** The published harness is specific to **PowerShell 7 on Windows** in this revision: P0
resolves a Windows `sh.exe`, P5 uses Windows separators and .NET path APIs, and P8 compares
Windows paths. The order and the checks are portable in principle. **Linux: owner-reported MET on
one Linux container** (one run; the exact harness and commands are not recorded; no portability,
platform-support or second-host claim). **macOS: UNKNOWN** (not run). Run the scripted procedure
under PowerShell 7: its control flow is its exit codes, and a 5.1 interactive paste would close the
session instead of reporting a code.

### P0 — Record the host

Record `$PSVersionTable.PSVersion.ToString()`, `git --version`, the resolved `sh`
path and your host agent's version. If the host agent does not display a version, record `host-agent: unknown` and where you looked; do not invent a value. The install record stores only the PowerShell, Git and shell values, so keep the host-agent observation in your own run notes. Resolve the shell from PATH first, then test
`C:\Program Files\Git\bin\sh.exe` and `C:\Program Files\Git\usr\bin\sh.exe`, then derive it from
`(Get-Command git).Source` (Git's `cmd\git.exe` sits beside a `bin` and a `usr\bin`
that both carry `sh.exe`), and on non-Windows fall back to `/bin/sh` or `/usr/bin/sh`.
The resolved path must be absolute and must print `ok` when run as `& <path> -c 'echo ok'`;
a bare `sh` or `bash` is accepted only if it resolves to such an absolute path.
These version and shell values go into the install record (the host-agent observation
stays in your own run notes); a run on a different build is a different environment,
not a repeat.

```powershell
$PSVersionTable.PSVersion.ToString()
git --version
$sh = (Get-Command sh -ErrorAction SilentlyContinue).Source
if (-not $sh) {
  $shCandidates = @('C:\Program Files\Git\bin\sh.exe', 'C:\Program Files\Git\usr\bin\sh.exe')
  $sh = $shCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $sh) {
  $gitDir = Split-Path -Parent (Split-Path -Parent (Get-Command git).Source)
  $sh = @((Join-Path $gitDir 'bin\sh.exe'), (Join-Path $gitDir 'usr\bin\sh.exe')) |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $sh -and -not $IsWindows) {
  $sh = @('/bin/sh', '/usr/bin/sh') | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $sh) {
  [Console]::Error.WriteLine('STOP: no Git sh.exe found')
  if ($PSCommandPath) { exit 1 } else { return }
} elseif (-not [System.IO.Path]::IsPathRooted($sh)) {
  [Console]::Error.WriteLine('STOP: sh must be an absolute path')
  if ($PSCommandPath) { exit 1 } else { return }
} else {
  $ok = & $sh -c 'echo ok'
  Write-Output $ok
  if ($ok -ne 'ok') {
    [Console]::Error.WriteLine('STOP: sh did not print ok')
    if ($PSCommandPath) { exit 1 } else { return }
  }
}
```

### P1 — Prove the target is a consumer repository, not the library

Run this step **from `$TGT`** (or prefix every probe with
`-LiteralPath (Join-Path $TGT '...')`), so each relative path names a file in the
target and not in whatever directory you happen to be in. The target may be empty
apart from `.git`, or a populated product repository; P1 reads only the four
landmarks and writes nothing.

```powershell
$landmarks = @(
  [bool]((Test-Path -LiteralPath 'README.md') -and
         (Select-String -LiteralPath 'README.md' -Pattern '^# Project Aegis' -Quiet -ErrorAction SilentlyContinue)),
  (Test-Path -LiteralPath 'docs/skills-catalog.md'),
  (Test-Path -LiteralPath 'scripts/validate-skills.py'),
  (Test-Path -LiteralPath 'artifacts/audits/skill-contract-audit-baseline.json'))
$count = @($landmarks | Where-Object { $_ }).Count
Write-Host "P1: $count of 4 Aegis source landmarks found."
if ($count -eq 4) {
  Write-Host 'P1: source library or fork -> STOP (exit 40); write nothing.'
  if ($PSCommandPath) { exit 40 } else { return }
} elseif ($count -ge 1) {
  Write-Host 'P1: ambiguous (1-3 landmarks) -> ask exactly one role/location question; write nothing.'
} else {
  Write-Host 'P1: Role B consumer repository -> continue to P2.'
}
```

The guard is part of the contract: a missing `README.md` is a **false** landmark,
not an exception. The decision is exhaustive:

| `$count` | Classification | Exact action | Exact message |
| --- | --- | --- | --- |
| **4** | The source library or a fork of it | **STOP, exit 40**; write nothing | "STOP: this workspace carries all four Project Aegis source-package landmarks, so it is the Project Aegis source library or a fork of it, not an installation target. Install into your own product repository instead. Nothing was changed by this attempt." |
| **1-3** | Genuinely ambiguous | **Ask exactly one role/location question and write nothing**; then act on the answer: "library/fork" -> exit 40; "my product repository" -> continue to P2; no clear answer -> stop | "This workspace has <N> of the four Project Aegis source-package landmarks (<the ones present>). Is it (a) a copy of the Project Aegis source library or a fork of it, or (b) your own product repository? Nothing has been written." |
| **0** | Role B — the consumer/product repository | Continue to P2 | none |

**The harness runs this check as step 0.** The section 7.1 harness probes the same four landmarks against its target, and it does so first: a target carrying all four is refused at **exit 40** with the P1 message, and a target with 1-3 landmarks is an ambiguous workspace that the harness cannot ask about, so it is refused at **exit 40** too, with the number found and one role/location question in the message. Either refusal runs before the mode gate and writes nothing.

### P2 — State the install mode, then verify the two identity records

The two identity records are different records with different jobs (section 8).
Before either is checked, the human states one **explicit install mode**, and the
installing agent neither chooses it nor invents the words that accompany it:

| `-Mode` | What the owner asserts | What this install may then do |
| --- | --- | --- |
| `human-only` | "I will make my own commits; this install authorizes no agent commit." | Copy and verify the 57 files and write the install record, recording the mode. It makes no commit and changes no Git configuration. |
| `agent-commit` | "An agent will commit in this repository." | The same copy and record, but the effective author and committer must be valid non-owner identities; an owner match stops at exit 42. |

There is no default and no inference from the identity values. Pass the token as
`-Mode` and the owner's exact words as `-OwnerAuthorization`; the words are
required for both modes, are used only to establish that the owner stated the
mode, and are never written to a file (they may contain the owner's name, which
section 8 keeps out of records). The mode and authorization are checked
**before either identity record** (exit 43), then the owner record (exit 41),
then the effective identity (exit 42). With an otherwise-valid target, an
unstated mode therefore exits 43; an unusable target is refused earlier at its
own documented exit 1 (missing target or not a Git repository). Nothing is
written on either path, and a missing, empty or unrecognised mode, or a missing
authorization, stops before anything is written.

Save the block below as `install-mode.ps1` beside the section 7.1 harness. The
harness runs it as its first step and copies nothing when it stops.

```powershell
param(
  [Parameter(Mandatory)][string]$Tgt,
  [string]$Mode,
  [string]$OwnerAuthorization
)
# Published P2 install-mode gate for docs/consumer-starter-package.md (v2).
# Requires PowerShell 7 and Git. It reads the two identity records and the stated
# install mode; it writes nothing, makes no commit and changes no Git configuration.
# Exit codes: 0 accepted; 1 target unusable; 41 owner record missing or incomplete;
# 42 commit identity missing/unparsable, or an agent-commit attempt under the owner
# identity; 43 install mode or owner authorization not stated or not recognised.
$ErrorActionPreference = 'Stop'

function Stop-Gate([int]$Code, [string]$Message) {
  [Console]::Error.WriteLine(('exit {0}: {1}' -f $Code, $Message))
  exit $Code
}

$Tgt = [IO.Path]::GetFullPath($Tgt).TrimEnd([IO.Path]::DirectorySeparatorChar)
if (-not (Test-Path -LiteralPath $Tgt -PathType Container)) { Stop-Gate 1 "target not found: $Tgt" }
$null = (& git -C $Tgt rev-parse --git-dir 2>$null)
if ($LASTEXITCODE -ne 0) { Stop-Gate 1 "target is not a git repository: $Tgt" }

# P2.1 - state and validate the mode and the owner's authorization FIRST. The mode
# is a decision the human states before either identity record is read; the token
# is trimmed once and every later test uses that normalized value, so a padded
# token cannot take a branch its trimmed form would not.
$modeGiven = ''
if ($null -ne $Mode) { $modeGiven = $Mode.Trim() }
$authGiven = ''
if ($null -ne $OwnerAuthorization) { $authGiven = $OwnerAuthorization.Trim() }
if ($modeGiven -cnotin @('human-only', 'agent-commit')) {
  Stop-Gate 43 ("install mode not stated or not recognised: Will an agent commit in this repository, or will you commit yourself? State exactly one of -Mode human-only (you commit yourself) or -Mode agent-commit (an agent commits), and pass the owner's words as -OwnerAuthorization. Nothing was written.")
}
if (-not $authGiven) {
  Stop-Gate 43 "owner authorization missing: pass the owner's exact words that stated the mode as -OwnerAuthorization. Nothing was written."
}

# P2.2 - the owner record is read from --local only. Its values are not printed,
# except when the effective identity is reported as matching them at exit 42.
$ownerName  = ((& git -C $Tgt config --local --get aegis.ownerName)  2>$null | Out-String).Trim()
$ownerEmail = ((& git -C $Tgt config --local --get aegis.ownerEmail) 2>$null | Out-String).Trim()
if (-not $ownerName -or -not $ownerEmail) {
  [Console]::Error.WriteLine(@'
The starter package records who owns this repository, because every approval in
docs/project-state.md names the person who authorized it. No owner record exists in
this repository's local Git configuration.

Set it for this repository only (it is never committed):
  git config --local aegis.ownerName  "Your Name"
  git config --local aegis.ownerEmail "you@example.com"

These two keys are the record the startup gate reads before your first commit.
Your user.name and user.email are a different record: they sign the commits, and the
gate refuses a commit whose identity matches the owner on either name or email.

Then run the installation again. Nothing was changed by this attempt.
'@)
  exit 41
}

# P2.3 - the effective identity is whatever git var reports, from any scope.
$authorLine    = ((& git -C $Tgt var GIT_AUTHOR_IDENT)    2>$null | Out-String).Trim()
$committerLine = ((& git -C $Tgt var GIT_COMMITTER_IDENT) 2>$null | Out-String).Trim()
$rx = '^(.*) <([^>]*)> (\d+) ([+-]\d{4})$'
$author = $null
$committer = $null
if ($authorLine -match $rx) { $author = [pscustomobject]@{ Name = $Matches[1].Trim(); Email = $Matches[2].Trim() } }
if ($committerLine -match $rx) { $committer = [pscustomobject]@{ Name = $Matches[1].Trim(); Email = $Matches[2].Trim() } }
if ($null -eq $author -or $null -eq $committer -or
    -not $author.Name -or -not $author.Email -or -not $committer.Name -or -not $committer.Email) {
  $identityHint = 'set user.name and user.email in a scope git var reads (or the GIT_AUTHOR_* and GIT_COMMITTER_* variables) and re-run'
  if ($modeGiven -ceq 'human-only') {
    Stop-Gate 42 ("commit identity missing or unparsable: git var GIT_AUTHOR_IDENT and GIT_COMMITTER_IDENT must each report 'Name <email> <epoch> <tz>'. This human-only install makes no commit and needs no agent commit, but P2 still measures the effective identity so its owner-match report is accurate; $identityHint. Nothing was written.")
  }
  Stop-Gate 42 ("commit identity missing or unparsable: git var GIT_AUTHOR_IDENT and GIT_COMMITTER_IDENT must each report 'Name <email> <epoch> <tz>'; $identityHint. Nothing was written.")
}
# The startup gate's own check is exact equality on either name or email (section 8.1).
$matchFields = @()
if ($author.Name -ceq $ownerName) { $matchFields += ('author name "{0}"' -f $author.Name) }
if ($author.Email -ceq $ownerEmail) { $matchFields += ('author email "{0}"' -f $author.Email) }
if ($committer.Name -ceq $ownerName) { $matchFields += ('committer name "{0}"' -f $committer.Name) }
if ($committer.Email -ceq $ownerEmail) { $matchFields += ('committer email "{0}"' -f $committer.Email) }
$ownerMatch = $matchFields.Count -gt 0

# P2.4 - the mode decides which identity is acceptable. A human-only install makes
# no commit; an agent-commit route keeps the unchanged non-owner requirement.
if ($ownerMatch -and ($modeGiven -ceq 'agent-commit')) {
  $matched = $matchFields -join '; '
  [Console]::Error.WriteLine(('matched={0}' -f $matched))
  [Console]::Error.WriteLine(('author={0} <{1}>' -f $author.Name, $author.Email))
  [Console]::Error.WriteLine(('committer={0} <{1}>' -f $committer.Name, $committer.Email))
  [Console]::Error.WriteLine(('Git reports this repository''s commit identity as matching the recorded owner on {0}. Will an agent commit in this repository, or will you commit yourself?' -f $matched))
  exit 42
}
if ($modeGiven -ceq 'human-only') {
  $ownerFlag = 'no'
  if ($ownerMatch) { $ownerFlag = 'yes' }
  Write-Output ('P2: mode=human-only owner_match={0} identity=not-recorded install_commit=none identity_mutation=none' -f $ownerFlag)
  Write-Output 'P2: accepted; this install makes no commit and changes no Git configuration; a later agent commit is re-gated by this same check'
  exit 0
}
Write-Output ('P2: mode=agent-commit owner_match=no identity={0} <{1}>' -f $author.Name, $author.Email)
Write-Output 'P2: accepted; every agent commit additionally needs current commit authority and a DCO Signed-off-by trailer'
exit 0
```

- **`human-only` is accepted when the effective identity matches the owner
  record**, because this install makes no commit and writes no Git
  configuration. That is the decided solo-owner policy (section 8.3): a mode
  decision, not a relaxed agent check.
- **`agent-commit` with an owner-matching effective identity still exits 42**,
  before any copy, printing the matched field and value, the resolved author and
  committer, and exactly one question on **stderr** (section 8.3). The previous
  stop is preserved for the route it was written for.
- **Mode tokens are trimmed once.** `-Mode ' agent-commit '` is validated and
  branched on exactly as `agent-commit`, and `-Mode ' human-only '` exactly as
  `human-only`; padding never changes the decision or the recorded mode.
- **The mode and authorization are checked first (exit 43), then the owner record
  (exit 41), then the effective identity (exit 42)**, so a missing owner or a
  malformed identity cannot pre-empt the mode question. All three stop before the
  copy; the gate writes nothing, makes no commit and never runs `git config` in
  write mode.
- **A later agent commit is re-gated.** `human-only` is not a standing
  permission: before an agent commits, this same procedure must accept
  `agent-commit` with current commit authority, an effective non-owner identity
  and the mandatory provenance step (section 8.3). The startup gate's own check
  is unchanged.

Scope is part of the contract, not an implementation detail: the **owner record is
read with `--local` only** (the gate's own check does the same,
`SKILL.md:117-120, 126-127`), while the **commit identity may come from any
scope** — `git var` is authoritative (`SKILL.md:99-110`). A globally configured
`user.name` therefore satisfies the commit-identity side and can never satisfy the
owner-record side. Do not substitute the installing agent's identity, the source
repository's author, or a placeholder.

The gate's own snippet is a **different layer**: it exits 1 when the commit
identity matches the owner record (`SKILL.md:137-138`), and it is run by the host
agent before an agent-authored commit; this procedure's prerequisite layer exits
42 for the `agent-commit` route (section 7.2). A consumer who sees exit 1 from
the gate has a gate refusal, not an install failure, and a `human-only` install
runs neither an agent commit nor the gate's own check.

### P3 — Clone the source at a pinned commit, and prove the checkout

```powershell
$SRC = Join-Path ([IO.Path]::GetTempPath()) ('aegis-src-' + [guid]::NewGuid().ToString('N'))
git clone --no-checkout -c core.autocrlf=false -c core.eol=lf https://github.com/ModernNomad-98/Project-Aegis.git $SRC
git -C $SRC checkout --detach 7563dc15c8bceb473ab129c534e312b9cc684ea2
$head = ((& git -C $SRC rev-parse HEAD) -join '').Trim()
$tree = ((& git -C $SRC rev-parse 'HEAD^{tree}') -join '').Trim()
if ($head -ne '7563dc15c8bceb473ab129c534e312b9cc684ea2') { [Console]::Error.WriteLine("exit 31: HEAD $head is not the pinned commit"); exit 31 }
if ($tree -ne 'a750ed95fee2011d51364894c0acdb8771dfe46c') { [Console]::Error.WriteLine("exit 31: tree $tree is not the pinned tree"); exit 31 }
if (@(git -C $SRC status --porcelain).Count) { [Console]::Error.WriteLine('exit 31: the source clone is not clean'); exit 31 }
$badEol = @(git -C $SRC ls-files --eol -- AGENTS.md CLAUDE.md .claude/skills | Where-Object { $_ -match 'w/crlf' })
if ($badEol.Count) { [Console]::Error.WriteLine('exit 31: CRLF checkout: ' + $badEol[0]); exit 31 }
```

A unique temporary directory is used so a pre-created `$env:TEMP/aegis-src`
cannot be mistaken for the clone, and the checkout is **proven** — commit, tree
and a clean status — before anything is copied. The commit is the one your install
record will name; never `main` for a verification run, because the identities in
section 2 are measured at a commit.

**Line endings are part of the pin.** Every pin and the aggregate are computed
over LF bytes. The source repository's `.gitattributes:6` is `* text=auto eol=lf`
at the pinned commit, so a clone checks out LF even where Git for Windows sets
`core.autocrlf=true` — measured on 2026-10-27: `core.autocrlf` was `true` and
`git ls-files --eol` still reported `w/lf` for all 39 v1 paths, with 0 CRLF bytes.
That is a property of the attribute, **not of the defaults**: a zip export, a
copied working tree, or an overridden attribute carries no guarantee. Clone with
the two `-c` flags above, fail closed on the `ls-files --eol` check, and rely on
the harness's byte-level CRLF check after the copy (`exit 31`).

### P4 — Name the package

The copy list is the 57 paths in section 2.3. The loop is driven by that list,
never by a directory enumeration of `.claude/skills`. The published harness in
section 7.1 carries the list as `$package`; a mistyped row changes the row count
or the aggregate, and both fail closed.

### P5 — Destination pre-checks (before any write)

The runnable implementation of P5-P9 is the harness in section 7.1; the bullets
below state what each step requires and why. The pre-checks run in this order and
before anything is written:

- **Scope.** Every one of the 57 destination paths (the 21 destination skill
  directories, the two startup files, the nine `docs/paths/` guides and
  `tools/skills-manifest.json`) and the declared `-RecordPath` output are examined,
  together with the existing components of the target path itself. A file elsewhere in your
  repository is never considered, so a populated product repository is a supported
  target.
- **Existing skill directories are resume-or-refuse.** A directory that already
  exists is accepted only when every file in it is one of that skill's packaged
  files and byte-identical to the pinned source — an install interrupted mid-copy
  then resumes. A file outside the package is refused as foreign material
  (**exit 20**); a byte that differs is refused as a pin mismatch (**exit 31**).
  Both name the file. This keeps the established `A20-E-DEST-EXISTS` semantics —
  the destination is the skill directory `$root\<skill-name>`, not a file inside
  it — while making a partial install recoverable instead of permanently blocked.
- **Source paths fail closed.** Every packaged path must exist; must contain no
  `..` segment; must not be a reparse point at the leaf **or at any parent
  segment** (the check walks `.claude`, `.claude/skills`, the skill directory and
  `references/`); and must resolve inside the clone (**exit 21**).
- **Destination links fail closed.** The target root, every existing ancestor of
  the target, every existing intermediate directory and leaf on the 57 intended
  destination paths, and the existing components of `-RecordPath` are inspected
  with `[IO.File]::GetAttributes`; a junction, symbolic link or other reparse
  point stops the run (**exit 23**) with the exact path and link type before any
  package or record write. A missing component ends that path's walk, because
  nothing below it can exist. The check does not follow, repair or delete the
  link, and it does not claim to survive concurrent replacement of a checked
  directory.
- **Every non-skill destination is preflighted before any write.** An existing guide
  or manifest leaf must be byte-identical to the pinned source; a differing file or
  a non-file at a guide/manifest destination stops the run (**exit 20**) with the
  path and **zero package files written**, exactly as a copy-step collision would.
  An identical guide is accepted and resumes the install. A regular file at any
  destination parent path is also refused (**exit 20**) before any write. (The
  startup files have their own exit-22 rule below.)
- **Startup files never overwrite.** An existing `AGENTS.md`/`CLAUDE.md` that
  differs byte-wise from the source is refused (**exit 22**); an identical one is
  accepted and counted, and is re-checked at copy time rather than trusted from
  P5.
- **Paths are normalized before comparison.** `$SRC` and `$TGT` are made absolute
  with no trailing separator, the package list is matched case-sensitively
  (`-cnotin`), and the aggregate's row order is ordinal — a relative or
  trailing-separator target cannot make every file look foreign, and a
  culture-aware sort cannot reorder the rows.

### P6 — Copy by allow-list only, then the startup files

Copy the **57 listed paths in list order**: the installer loop copies every path
in the sorted `$package` list (section 7.1), creating parent
directories as needed and copying each file byte-identically. For a selected
skill that means its `SKILL.md` and every file under `references/` that the
package lists, preserving the relative path; nothing else is copied from the
skill directory. Then copy the two startup files to the
target root — `AGENTS.md` -> `<target>/AGENTS.md` and `CLAUDE.md` ->
`<target>/CLAUDE.md` — byte-identically. Composition: 21 `SKILL.md` + 24
`references/*` = 45 skill-directory files (15 skills x2,
`agent-startup-context-gate`, `test-plan-designer` and
`aegis-feedback-tracker` x3 each, `project-orchestrator` x4,
`model-routing-policy` and `skill-selection-advisor` x1 each), plus the 2 startup
files, the 9 guides, the manifest = 57. Nothing is ever deleted, so the procedure cannot
damage an existing tree, and an existing file is **never overwritten**: it is
skipped only after its hash matches the pinned source, so an interrupted run
resumes where it stopped.

### P7 — Refuse eval material, scoped to the installed skills

After the copy, a directory or file named `evals`, `evals.json` or
`trigger-evals.json` anywhere **inside the 21 installed skill directories** fails
the run (**exit 30**) and is named. A directory named `evals` is caught as well as
the eval files; your own unrelated skills and files elsewhere are not scanned.
This is the established verifier's semantics, including its stated limit: the check
runs after the write, so a contaminated *source* would be copied first and
reported. Remove it (with the human's approval, because deletion is a boundary)
before retrying.

### P8 — Verify the closure and the pins, against independent values

The published harness in section 7.1 implements every check and exits nonzero on
the first failure:

1. **Count and scope:** exactly 57 packaged files present, and under the 21 installed skill directories no file outside the list (**exit 30**); 45 skill-directory files plus the 2 startup files, the 9 guides and the manifest.
2. **Skill pins:** each of the 21 `SKILL.md` files, with CRLF->LF normalization, equals its `tools/skills-manifest.json` entry (**exit 31**).
3. **Reference and startup pins:** each of the 24 reference files, the 9 guides and the manifest, plus the 2 startup files (36 source pins) matches the pinned source, after P3 has proven the source is the pinned commit and tree and is clean (**exit 31**).
4. **Siblings:** every sibling `SKILL.md` linked by an installed skill exists in
   the destination (**exit 32**).
5. **No forbidden material:** no eval material, `scripts/`, executable or other
   file outside the package inside an installed skill directory (**exit 30**).
6. **Startup shell:** the recorded `sh` executes `echo ok` (**exit 1**). The
   gate's own presence/owner check is a J1 step, not an install check.

**The independent anchor is the aggregate, not the destination.** Checks 2 and 3
compare the destination with the same clone used for copying, so on their own they
prove only internal consistency. P8 therefore recomputes the aggregate over the
installed 57 rows and **fails closed unless it equals the published
`9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853` over 7,273
serialized bytes and 57 rows**, and P3/P8 verify `git rev-parse HEAD` and
`HEAD^{tree}` against the pinned commit and tree before trusting any source-side
pin. A contaminated clone that does not reproduce the published aggregate does not
pass.

### P9 — Write the consumer install record

The harness writes `docs/consumer-install-record.md` when given `-RecordPath`. It
refuses an existing record there with **exit 24** before it writes anything, unless
`-AllowExistingRecord` keeps a record that was already an existing regular file at
the preflight. A record path that is an existing directory or another non-file, or
that **equals, contains or is nested under** one of the installer's own 57 outputs,
is refused at **exit 24** too, including when the switch is passed, because P9 can
only keep a receipt that already exists as a file and a path under a package file
can never be written. A reparse point at `-RecordPath` is refused earlier and at
a different code: the containment walk stops it at **exit 23** before the record
checks run, and P9 re-reads the record leaf's attributes after the preflight, so a
junction or file symbolic link swapped in **after** that walk is also refused at
**23** - the switch neither follows nor authorises it (section 7.2). A record file
that appears after the preflight is refused at **24** with or without the switch,
and no new record is written. The switch does not read or verify the kept record's
contents, so its "identical install" is the caller's attestation, not an installer
check. The write
itself goes to a unique create-new temp file in the record's own directory that is
renamed into place, so an interrupted or failed write leaves no partial record
(**exit 25**, section 7.2); directory creation is inside the same failure contract,
and because P9 runs after P6 an exit-25 stop reports that the package copy is
complete while no record was written.
The record contains the source commit and tree; the date; the PowerShell, Git and
`sh` versions; the owner record's **presence only** (never its value); the install
mode P2 accepted, and the statement that a `human-only` install made no agent
commit and changed no Git identity (or, for `agent-commit`, that every agent
commit needs the accepted non-owner identity, current authority and a DCO
`Signed-off-by` trailer); the 57 rows (path, bytes, LF, SHA-256) in ordinal
order; the aggregate with its row count and serialized byte length; the disclosed non-resolving source-repo citations (section 3: the scenario-a runbook and the two coverage-map links) and startup pointers; and the rule that a later
mismatch is a stop. Without `-RecordPath` the harness still prints the three
aggregate numbers.

A record written by the harness carries one line with the three published values:

    - Rows: 57; serialized bytes: 7273; aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853

The saved record's labels are `Rows:` and `serialized bytes:` (with a colon); the
install run's console P9 line uses `rows=` and `serialized_bytes=` for the same two
numbers (section 9.2). The read-only `-Verify` run prints the five `P8:` lines and no
`P9:` line, so it prints no `rows=` or `serialized_bytes=` field, and it never opens a
saved record (section 7.2). Compare the record line, not the console labels. With
`$record` set to the record path, each of these read-only commands prints a matching
line only when its own field matches, so a command that prints nothing names the wrong
field:

    Select-String -LiteralPath $record -SimpleMatch '- Rows: 57;'
    Select-String -LiteralPath $record -SimpleMatch 'serialized bytes: 7273;'
    Select-String -LiteralPath $record -SimpleMatch 'aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853'

No output is the stop signal: reject the receipt and compare the three fields with the
published values to see which one differs. No automated step checks a saved record:
`-Verify` refuses `-RecordPath` (section 7.2), re-reads the 57 installed files and
compares the recomputed aggregate with its own built-in constants, so a record that says
`Rows: 56` still leaves `-Verify` at exit 0. This comparison is the check that rejects
it.

Then hand over to your host agent: the front door reads
`docs/project-state.md` first, finds none, proposes the cold-start document, and
begins Stage 0.

### 7.1 The published harness (P2 gate + P5-P9, runnable as written)

Save P2's block as `install-mode.ps1` and the block below as
`install-starter.ps1` in the same directory, then run the harness under
PowerShell 7.

**Where the two scripts come from.** Both install scripts are committed in this repository at `scripts/consumer-install/install-mode.ps1` and `scripts/consumer-install/install-starter.ps1`. Save them from the blocks below or from a checkout of the revision that publishes this page. The P3 pinned clone (`7563dc15c8bceb473ab129c534e312b9cc684ea2`) carries the earlier helper-script revision (it still pins `191dbcd5`), not the blocks below, so do not run that copy - the pin is what P3 and P8 check the 57 package files against, and the two helper scripts are not part of the 57. Whichever copy you use, check the published hash before you run them, which is D1 condition (1) made checkable. For each file, the committed file is the same bytes as the block below, followed by one newline, so a hash taken over the saved file matches this table.

| File | Path in this repository | Bytes | LF | SHA-256 |
| --- | --- | --- | --- | --- |
| install-mode.ps1 | scripts/consumer-install/install-mode.ps1 | 6493 | 105 | fd01fce7806c74e92f0fdf877c1cb58ed7704e8f24a316cccbce91b1dd7398ea |
| install-starter.ps1 | scripts/consumer-install/install-starter.ps1 | 40896 | 687 | ca2e29e4bc9d6963da734611359d3ebd7cb96e9f1cc118316345c06729cda8a0 |

The `install-mode.ps1` row is the identity the page already published and does not move; the `install-starter.ps1` row is the identity of the block below at this revision. Recompute the row from the file you hold (`(Get-FileHash -Algorithm SHA256 <path>).Hash`) and check this hash before you run the file; a mismatch means the bytes are not the published file, so stop.

The install command for the invocation block below is:

```powershell
$PSNativeCommandArgumentPassing = 'Standard'   # 7.3+: quote-safe native arguments for the call below (inert at or below 7.2)
pwsh -NoProfile -File .\install-starter.ps1 -Src C:\path\to\pinned-clone -Tgt C:\path\to\product -Sh 'C:\Program Files\Git\bin\sh.exe' -Mode human-only -OwnerAuthorization '<the owner''s words>' -RecordPath C:\path\to\product\docs\consumer-install-record.md
```

It is a complete, runnable form of the P2 gate invocation and P5-P9: the failure
paths write to stderr and `exit`, never `Write-Error`, so an inherited
`$ErrorActionPreference = 'Stop'` cannot turn a documented code into exit 1. It
defines `$package` (the 57 paths) and takes `$Src`, `$Tgt`, `$Mode`,
`-OwnerAuthorization`, `$ModeGate`, `$Sh`, `-RecordPath`, `-AllowExistingRecord` and
`-Verify` as parameters. An existing `-RecordPath` is refused at **exit 24** before the first
package write unless `-AllowExistingRecord` keeps a record that was already an
existing regular file at the preflight; a path that is an existing directory or
another non-file, or that equals, contains or is **nested under** a package output,
is refused at **exit 24** too, and P9 skips a receipt only when the switch is
present and the record existed at the preflight. A reparse point at `-RecordPath`
is refused earlier, at **exit 23**, by the containment walk (section 7.2), and P9
re-reads that leaf's attributes before keeping or writing the record, so a link
swapped in after the walk is refused at **23** as well; the switch neither follows
nor authorises it. A record file that appears after the preflight is refused at
**24** with or without the switch. The switch does not read or verify the kept
record's contents.
The record is written through a unique create-new temp file in
the record's own directory, checked with the same containment preflight and renamed
into place, so a failed or interrupted record write leaves either no record or the
whole record (**exit 25**), never a partial file; directory creation is inside the
same failure contract, so it cannot surface as exit 1. It
runs P2's `install-mode.ps1` as a child process before it reads a source pin or
writes a file, and exits with that gate's code; `-ModeGate` overrides the default
location beside the harness, and the gate's identity is checked before it runs (a check-then-use guard, not a defence against replacing the file between the check and the invocation): the
file's SHA-256 must equal the published `fd01fce7806c74e92f0fdf877c1cb58ed7704e8f24a316cccbce91b1dd7398ea` (or, for the same block saved without its final newline, `36bce8638b4cbde31dbbec772c335c41fd9136004d029430cc5bf6c8112877f4`), or the harness refuses at **exit 1** instead of trusting a substituted or edited gate. After the gate accepts, the harness trims the mode
once and uses that normalized value for the install record and every later branch,
so a padded token cannot record a policy it did not authorize. Before it creates
a directory or copies a file, it refuses a target root, target ancestor,
intermediate destination directory, existing destination leaf or install-record
path that is a junction, symbolic link or other reparse point (**exit 23**,
naming the exact path and link type); the refusal happens before any package or
record write. On a quiescent target tree with no such reparse point on a
destination path, it writes nothing outside the 57 package paths and the install
record. The preflight is not a boundary against concurrent replacement of a
directory between the check and the write (section 1.3).

**The role check as step 0.** The harness performs the same four-landmark probe against its `-Tgt` before it runs the mode gate and before it reads a source pin or writes anything, so a reader who runs only the harness still gets the role refusal. All four landmarks present stops at **exit 40** with the message in P1; 1-3 landmarks is an ambiguous workspace, and because the harness cannot ask a question it also stops at **exit 40**, names the number of landmarks it found and the ones present, and puts the one role/location question in the message. Nothing is written on either branch, and the check runs before the mode gate in both install and verify mode.

**Shell discovery.** If you pass `-Sh`, the harness uses that value exactly as given; if you omit it, the harness searches for a POSIX shell: on Windows, PATH first, then the Git installation that owns `git` (its `bin\sh.exe`, then `usr\bin\sh.exe`) and the two standard Git for Windows locations; elsewhere, `/bin/sh` first, then `/usr/bin/sh`, then PATH. A shell that is absent, or one that is found but does not answer, is the documented prerequisite failure at **exit 1**; the message names the fix, including install Git for Windows and a POSIX sh, and the absent case keeps `no sh at <path>`.

**Verify mode (read-only).** `-Verify -Src <pinned clone> -Tgt <product>` checks an installed tree and writes nothing into your product repository or the install record (P3 reads the source clone with `git status`, which may let Git refresh that clone's own index metadata - not a product or record write): it repeats the P5a containment walk read-only over the target and the 57 destination paths before P7, so a junction, symbolic link or other reparse point on that chain is refused at **exit 1** (the install path refuses the same walk at **23**); it also runs the source-path validation read-only, so a missing, hidden or reparse-point source path is refused at **21**, and a manifest that cannot be read or parsed, or whose source revision is not an ancestor of the pin, is refused at **31**; it still requires `-Src` and `-Tgt`, still runs P3's pin assertions (a mismatch is **exit 31**), skips the mode gate and prints `VERIFY: mode gate skipped (read-only; nothing is written)`, skips P5 and P6 and continues at P7, then runs P8 unchanged, so the five `P8:` lines print exactly as in an install run, and it ends with `VERIFY: read-only run complete; 57 files verified; nothing written`. It needs no `-Mode` and no `-OwnerAuthorization`, and `-RecordPath` is refused (**exit 1**) because a read-only run may not write a record. Verify uses the harness's own exit codes - 0 clean, 1 for a missing or unusable target or shell, 21 for a source path that is missing, hidden or a reparse point, 30/31/32 for the P7/P8 findings - and reports no findings-only 1 and no exit 2. It checks the 57 installed files and not the state file: `check-project-state` stays deferred because no written shape rule for docs/project-state.md exists outside skill prose and Python tooling, and the starter promises no Python (section 5).

```powershell
param(
  [Parameter(Mandatory)][string]$Src,
  [Parameter(Mandatory)][string]$Tgt,
  [string]$Mode,
  [string]$OwnerAuthorization,
  [string]$ModeGate,
  [string]$Sh,
  [string]$RecordPath,
  [switch]$AllowExistingRecord,
  [switch]$Verify
)
# Published P2-gate + P5-P9 harness for docs/consumer-starter-package.md (v2).
# Requires PowerShell 7. Failure paths write to stderr and exit; they never use
# Write-Error, so an inherited $ErrorActionPreference = 'Stop' cannot turn a
# documented exit code into exit 1.
$ErrorActionPreference = 'Stop'
# State the native-argument mode explicitly (PowerShell 7.3+; inert at or below
# 7.2). Every native call below - the P2 child pwsh, git and sh - receives a path,
# a fixed authorization marker or a repository argument, and Standard is the
# quote-safe mode; the invocation guard stays the only control at or below 7.2.
$PSNativeCommandArgumentPassing = 'Standard'
$PinCommit = '7563dc15c8bceb473ab129c534e312b9cc684ea2'
$PinTree   = 'a750ed95fee2011d51364894c0acdb8771dfe46c'
$AggSha    = '9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853'
$AggRows   = 57
$AggBytes  = 7273
$GateSha   = 'fd01fce7806c74e92f0fdf877c1cb58ed7704e8f24a316cccbce91b1dd7398ea'
$GateBodySha = '36bce8638b4cbde31dbbec772c335c41fd9136004d029430cc5bf6c8112877f4'

function Stop-Step([int]$Code, [string]$Message) {
  [Console]::Error.WriteLine(('exit {0}: {1}' -f $Code, $Message))
  exit $Code
}
function Get-BytesSha256([byte[]]$Bytes) {
  $sha = [Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-','').ToLowerInvariant() }
  finally { $sha.Dispose() }
}

# E2 - the POSIX sh is discovered, not hard-coded. -Sh stays authoritative and is
# used exactly as given; otherwise PATH is searched, then the Git installation
# that owns git (its bin\sh.exe, then usr\bin\sh.exe), then the two standard Git
# for Windows locations on Windows, and /bin/sh then /usr/bin/sh elsewhere. The
# late P8 probe still executes the result, so a shell that is found but does not
# answer remains the documented exit 1 after the package copy.
function Resolve-Sh([string]$Requested) {
  if ($Requested) { return $Requested }
  if ($IsWindows) {
    $onPath = Get-Command sh -CommandType Application -ErrorAction SilentlyContinue |
      Select-Object -First 1
    if ($onPath) { return $onPath.Source }
    $git = Get-Command git -CommandType Application -ErrorAction SilentlyContinue |
      Select-Object -First 1
    if ($git) {
      $gitRoot = Split-Path -Parent (Split-Path -Parent $git.Source)
      foreach ($candidate in @((Join-Path $gitRoot 'bin\sh.exe'),
                               (Join-Path $gitRoot 'usr\bin\sh.exe'))) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
      }
    }
    foreach ($candidate in @('C:\Program Files\Git\bin\sh.exe',
                             'C:\Program Files\Git\usr\bin\sh.exe')) {
      if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    return $null
  }
  foreach ($candidate in @('/bin/sh', '/usr/bin/sh')) {
    if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
  }
  $onPath = Get-Command sh -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
  if ($onPath) { return $onPath.Source }
  return $null
}

$Tgt = [IO.Path]::GetFullPath($Tgt).TrimEnd([IO.Path]::DirectorySeparatorChar)
$Src = [IO.Path]::GetFullPath($Src).TrimEnd([IO.Path]::DirectorySeparatorChar)
if (-not (Test-Path -LiteralPath $Tgt -PathType Container)) { Stop-Step 1 "target not found: $Tgt" }
if (-not (Test-Path -LiteralPath $Src -PathType Container)) { Stop-Step 1 "source clone not found: $Src" }

# P1 as step 0 - the four-landmark role check runs before the mode gate and
# before any pin is read. A target carrying all four landmarks is the source
# library or a fork of it (exit 40). One to three landmarks is an ambiguous
# workspace: P1 says to ask exactly one role/location question and write
# nothing, and this harness cannot ask, so it refuses at exit 40 too, names the
# N landmarks it found and puts the one question in the message.
$landmarks = @(
  [bool]((Test-Path -LiteralPath (Join-Path $Tgt 'README.md')) -and
         (Select-String -LiteralPath (Join-Path $Tgt 'README.md') -Pattern '^# Project Aegis' -Quiet -ErrorAction SilentlyContinue)),
  (Test-Path -LiteralPath (Join-Path $Tgt 'docs/skills-catalog.md')),
  (Test-Path -LiteralPath (Join-Path $Tgt 'scripts/validate-skills.py')),
  (Test-Path -LiteralPath (Join-Path $Tgt 'artifacts/audits/skill-contract-audit-baseline.json')))
$landmarkCount = @($landmarks | Where-Object { $_ }).Count
if ($landmarkCount -eq 4) {
  Stop-Step 40 'STOP: this workspace carries all four Project Aegis source-package landmarks, so it is the Project Aegis source library or a fork of it, not an installation target. Install into your own product repository instead. Nothing was changed by this attempt.'
}
if ($landmarkCount -ge 1) {
  $landmarkNames = @('README.md with a # Project Aegis title', 'docs/skills-catalog.md',
                     'scripts/validate-skills.py', 'artifacts/audits/skill-contract-audit-baseline.json')
  $found = @(for ($i = 0; $i -lt $landmarkNames.Count; $i++) { if ($landmarks[$i]) { $landmarkNames[$i] } })
  Stop-Step 40 ('This workspace has {0} of the four Project Aegis source-package landmarks ({1}), so it is ambiguous whether it is (a) a copy of the Project Aegis source library or a fork of it, or (b) your own product repository. Is it (a) or (b)? Nothing has been written.' -f $landmarkCount, ($found -join '; '))
}
# Resolve sh once, early; the late P8 probe below still executes it.
$Sh = Resolve-Sh $Sh

# P2 - the install-mode gate from section P2 is the separate published block. It
# runs as a child process before any pin is read or any file is written, and this
# harness exits with the gate's own code. Verify mode skips it: a read-only check
# needs no install authority, so it also needs no -Mode or -OwnerAuthorization,
# and -RecordPath is refused because verify writes nothing.
if ($Verify) {
  if ($RecordPath) { Stop-Step 1 "verify writes no record: -RecordPath is not allowed with -Verify; nothing was written" }
  Write-Output 'VERIFY: mode gate skipped (read-only; nothing is written)'
} else {
  if (-not $ModeGate) {
    if (-not $PSScriptRoot) { Stop-Step 43 "no -ModeGate given and this script has no directory: save P2's block as install-mode.ps1 beside the harness, or pass -ModeGate" }
    $ModeGate = Join-Path $PSScriptRoot 'install-mode.ps1'
  }
  if (-not (Test-Path -LiteralPath $ModeGate -PathType Leaf)) { Stop-Step 43 "install-mode.ps1 not found at $ModeGate; save P2's block beside the harness, or pass -ModeGate" }
  # R3-2 - the gate is the authorization check, so its identity is checked before
  # it runs. Only the published P2 block is accepted: the file with its single
  # trailing LF (6,493 B / 105 LF / fd01fce7...) or the same block saved without
  # that final newline (6,492 B / 104 LF / 36bce863..., the form the repository's
  # own validator test passes). Any other bytes, including a no-op gate or a
  # doubled trailing newline, are refused at exit 1.
  try {
    $gateBytes = [IO.File]::ReadAllBytes($ModeGate)
  } catch {
    Stop-Step 1 ("-ModeGate could not be read: {0} ({1})" -f $ModeGate, $_.Exception.Message)
  }
  $gateHash = Get-BytesSha256 $gateBytes
  $gateBodyHash = $gateHash
  if ($gateBytes.Length -gt 1 -and $gateBytes[-1] -eq 10) {
    $gateBodyHash = Get-BytesSha256 ([byte[]]$gateBytes[0..($gateBytes.Length - 2)])
  }
  if ($gateHash -ne $GateSha -and $gateBodyHash -ne $GateBodySha) {
    Stop-Step 1 ("-ModeGate is not the published install-mode.ps1: {0} (sha256 {1}; expected {2} with one final LF, or {3} without it)" -f $ModeGate, $gateHash, $GateSha, $GateBodySha)
  }
  $pwshExe = (Get-Process -Id $PID).Path
  if (-not $pwshExe) { $pwshExe = Join-Path $PSHOME 'pwsh' }
  if (-not (Test-Path -LiteralPath $pwshExe)) { $pwshExe = Join-Path $PSHOME 'pwsh.exe' }
  # P2 - the gate's own check is presence-only: it trims the value, refuses a
  # blank one at exit 43, and never compares the words. The child therefore
  # receives this fixed authorization marker instead of the owner's exact words,
  # which stay on this harness's own invocation command line. A blank value
  # keeps the empty string, so the gate still refuses at exit 43.
  $GateAuthorization = ''
  if ($OwnerAuthorization -and $OwnerAuthorization.Trim()) {
    $GateAuthorization = 'owner-authorization-stated'
  }
  & $pwshExe -NoProfile -File $ModeGate -Tgt $Tgt -Mode $Mode -OwnerAuthorization $GateAuthorization
  $gateCode = $LASTEXITCODE
  if ($gateCode -ne 0) { Stop-Step $gateCode "the P2 install-mode gate refused; nothing was copied" }
  # The gate accepted this mode after trimming; use that same normalized value for
  # the install record and every later branch, never the raw argument.
  $Mode = $Mode.Trim()
}

# P4 - the 57-path package list, transcribed from section 2.3 (ordinal order).
$package = @(
  '.claude/skills/aegis-feedback-tracker/SKILL.md'
  '.claude/skills/aegis-feedback-tracker/references/accuracy-privacy-and-saving.md'
  '.claude/skills/aegis-feedback-tracker/references/tracker-file-formats.md'
  '.claude/skills/agent-startup-context-gate/SKILL.md'
  '.claude/skills/agent-startup-context-gate/references/context-source-checklist.md'
  '.claude/skills/agent-startup-context-gate/references/shared-local-resource-coordination.md'
  '.claude/skills/ai-sdlc-operating-model/SKILL.md'
  '.claude/skills/ai-sdlc-operating-model/references/stage-gate-map.md'
  '.claude/skills/architecture-designer/SKILL.md'
  '.claude/skills/architecture-designer/references/architecture-artifacts.md'
  '.claude/skills/change-classification-gate/SKILL.md'
  '.claude/skills/change-classification-gate/references/classification-matrix.md'
  '.claude/skills/code-reviewer/SKILL.md'
  '.claude/skills/code-reviewer/references/severity-rubric.md'
  '.claude/skills/domain-modeler/SKILL.md'
  '.claude/skills/domain-modeler/references/domain-artifacts.md'
  '.claude/skills/human-approval-boundary/SKILL.md'
  '.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md'
  '.claude/skills/model-routing-policy/SKILL.md'
  '.claude/skills/phased-work-handoff-designer/SKILL.md'
  '.claude/skills/phased-work-handoff-designer/references/handoff-sheet.md'
  '.claude/skills/plan-audit-reviewer/SKILL.md'
  '.claude/skills/plan-audit-reviewer/references/plan-audit-checklist.md'
  '.claude/skills/plan-of-record-author/SKILL.md'
  '.claude/skills/plan-of-record-author/references/plan-of-record-package.md'
  '.claude/skills/product-spec-writer/SKILL.md'
  '.claude/skills/product-spec-writer/references/product-spec-sheet.md'
  '.claude/skills/project-orchestrator/SKILL.md'
  '.claude/skills/project-orchestrator/references/answer-shape.md'
  '.claude/skills/project-orchestrator/references/project-state-template.md'
  '.claude/skills/project-orchestrator/references/recording-and-authority.md'
  '.claude/skills/release-readiness-reviewer/SKILL.md'
  '.claude/skills/release-readiness-reviewer/references/readiness-evidence.md'
  '.claude/skills/requirements-gathering-facilitator/SKILL.md'
  '.claude/skills/requirements-gathering-facilitator/references/elicitation-sheet.md'
  '.claude/skills/scoped-approval-register/SKILL.md'
  '.claude/skills/scoped-approval-register/references/register-format.md'
  '.claude/skills/screenshot-evidence-planner/SKILL.md'
  '.claude/skills/screenshot-evidence-planner/references/evidence-rules.md'
  '.claude/skills/skill-selection-advisor/SKILL.md'
  '.claude/skills/tech-spec-writer/SKILL.md'
  '.claude/skills/tech-spec-writer/references/tech-spec-sheet.md'
  '.claude/skills/test-plan-designer/SKILL.md'
  '.claude/skills/test-plan-designer/references/qa-scenario-extensions.md'
  '.claude/skills/test-plan-designer/references/test-plan-template.md'
  'AGENTS.md'
  'CLAUDE.md'
  'docs/paths/add-ai-safely.md'
  'docs/paths/after-launch.md'
  'docs/paths/check-your-app.md'
  'docs/paths/design-and-build-ui.md'
  'docs/paths/find-a-specialist.md'
  'docs/paths/get-audit-ready.md'
  'docs/paths/release-with-agents.md'
  'docs/paths/something-is-broken.md'
  'docs/paths/test-your-app.md'
  'tools/skills-manifest.json'
)
if ($package.Count -ne 57) { Stop-Step 31 "package list has $($package.Count) rows, expected 57" }
$skillDirs = @($package | Where-Object { $_ -like '.claude/skills/*' } |
  ForEach-Object { ($_ -split '/')[0..2] -join '/' } | Sort-Object -Unique)
if ($skillDirs.Count -ne 21) { Stop-Step 31 "package list yields $($skillDirs.Count) skill directories, expected 21" }

# P3 identity - the clone must be the pinned commit/tree and clean.
$head = (& git -C $Src rev-parse HEAD 2>$null | Out-String).Trim()
$tree = (& git -C $Src rev-parse 'HEAD^{tree}' 2>$null | Out-String).Trim()
$dirty = @(& git -C $Src status --porcelain 2>$null)
if ($head -ne $PinCommit) { Stop-Step 31 "source HEAD $head is not the pinned commit $PinCommit" }
if ($tree -ne $PinTree) { Stop-Step 31 "source tree $tree is not the pinned tree $PinTree" }
if ($dirty.Count) { Stop-Step 31 "source clone is not clean: $($dirty[0])" }

function Get-FileSha256([string]$Path) {
  $sha = [Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($Path)))).Replace('-','').ToLowerInvariant() }
  finally { $sha.Dispose() }
}
function Get-LfCount([byte[]]$Bytes) { return @($Bytes | Where-Object { $_ -eq 10 }).Count }
function Get-CrCount([byte[]]$Bytes) { return @($Bytes | Where-Object { $_ -eq 13 }).Count }

# Source path validation (the source half of P5a). It proves the pinned clone
# carries every package file at a regular, non-reparse path inside the clone.
# Install mode runs it before any write (exit 21); verify mode runs the same
# read-only check before P7, so a missing, hidden (assume-unchanged) or linked
# source is a documented 21 rather than a raw hashing exception in P8.
function Assert-SourcePackage([int]$Code = 21) {
  try {
    $srcPrefix = $Src + [IO.Path]::DirectorySeparatorChar
    foreach ($rel in $package) {
      if ($rel -match '(^|/)\.\.(/|$)') { Stop-Step $Code "unsafe source path $rel" }
      $srcPath = Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
      if (-not (Test-Path -LiteralPath $srcPath -PathType Leaf)) { Stop-Step $Code "missing source file: $srcPath" }
      $segments = @(($rel -split '/') | Select-Object -SkipLast 1)
      $walk = $Src
      foreach ($seg in $segments) {
        $walk = Join-Path $walk $seg
        $parentItem = Get-Item -LiteralPath $walk -Force -ErrorAction SilentlyContinue
        if (-not $parentItem) { Stop-Step $Code "missing source directory: $walk" }
        if ($parentItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { Stop-Step $Code "reparse-point source segment: $walk" }
      }
      $leafItem = Get-Item -LiteralPath $srcPath -Force -ErrorAction Stop
      if ($leafItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { Stop-Step $Code "reparse-point source: $srcPath" }
      $resolved = (Resolve-Path -LiteralPath $srcPath).ProviderPath
      if (-not $resolved.StartsWith($srcPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Step $Code "source resolves outside the clone: $resolved"
      }
    }
  } catch {
    Stop-Step $Code ("source path check failed: {0}" -f $_.Exception.Message)
  }
}

# Destination containment helpers (the P5a walk). The install preflight uses them
# at exit 23 before any write; verify mode re-runs the same walk read-only at exit
# 1 before P7, so a linked target cannot be followed and hashed as if it were the
# installed tree. They read attributes only: they never follow, repair or delete
# the link.
$destChecked = @{}
# The refusal text depends on the phase: P5 runs before any write, while P9's
# record-temp re-walk runs after the 57 package files are written.
$nothingWritten = 'nothing was written'
$refusingBeforeWrite = 'refusing before any write'
function Get-DestinationAttributes([string]$Path, [int]$Code = 23) {
  try { return [IO.File]::GetAttributes($Path) }
  catch {
    $inner = $_.Exception.InnerException
    if (($inner -is [IO.FileNotFoundException]) -or ($inner -is [IO.DirectoryNotFoundException])) { return $null }
    Stop-Step $Code ("destination path cannot be inspected: {0} ({1}); {2}" -f $Path, $_.Exception.Message, $nothingWritten)
  }
}
function Assert-DestinationPath([string]$Path, [string]$Root, [int]$Code = 23) {
  $full = [IO.Path]::GetFullPath($Path)
  if ($Root) {
    $prefix = $Root.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    if (-not $full.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
      Stop-Step $Code ("destination path leaves the target boundary: {0}; {1}" -f $full, $nothingWritten)
    }
  }
  $components = New-Object System.Collections.Generic.List[string]
  $cursor = $full
  while ($cursor) {
    $components.Insert(0, $cursor)
    $parent = [IO.Path]::GetDirectoryName($cursor)
    if (-not $parent -or $parent -eq $cursor) { break }
    $cursor = $parent
  }
  foreach ($component in $components) {
    $key = $component.ToLowerInvariant()
    if ($destChecked.ContainsKey($key)) {
      if (-not $destChecked[$key]) { break }
      continue
    }
    $attrs = Get-DestinationAttributes $component $Code
    if ($null -eq $attrs) { $destChecked[$key] = $false; break }
    $destChecked[$key] = $true
    if ($attrs -band [IO.FileAttributes]::ReparsePoint) {
      $kind = 'reparse point'
      $target = ''
      $item = Get-Item -LiteralPath $component -Force -ErrorAction SilentlyContinue
      if ($item) {
        if ($item.LinkType) { $kind = $item.LinkType }
        if ($item.Target) { $target = ' -> ' + (@($item.Target) -join ', ') }
      }
      Stop-Step $Code ("destination reparse point ({0}{1}): {2}; {3}" -f $kind, $target, $component, $refusingBeforeWrite)
    }
  }
}

# Verify mode repeats the P5a containment walk read-only, before P7. A junction,
# symbolic link or other reparse point on the target chain or any of the 57
# destination paths is refused at exit 1 (an unusable target); the message names
# the exact path and link type, and nothing is written, followed or hashed.
if ($Verify) {
  $destChecked.Clear()
  Assert-DestinationPath $Tgt $null 1
  foreach ($rel in $package) {
    Assert-DestinationPath (Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)) $Tgt 1
  }
  Assert-SourcePackage 21
}

# VERIFY - read-only; skips P5/P6 and continues at P7
if (-not $Verify) {
  # P5a - destination containment. A junction, symbolic link or other reparse point
  # on the way to a write can redirect it outside the target, so every component of
  # every intended destination path, the target chain and the install-record path is
  # inspected before a directory is created or a byte is written. Any reparse point
  # and any path that cannot be inspected stops the run (exit 23). The check reads
  # attributes only: it never follows, repairs or deletes the link.
  # P5 - source path validation runs before any destination check or write.
  Assert-SourcePackage 21
  # P5b - run the containment preflight before the destination is enumerated or any
  # directory is created. The target chain is walked from the volume root, so a
  # linked target root or ancestor is refused rather than followed.
  Assert-DestinationPath $Tgt $null
  foreach ($rel in $package) {
    Assert-DestinationPath (Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)) $Tgt
  }
  # P5b2 - after the containment/reparse preflight, so a linked target or ancestor is
  # refused at 23 before anything is followed. A regular file at a package parent
  # path (e.g. a file named tools) would stop P6 from creating that directory, so it
  # is refused at 20 before any write.
  foreach ($rel in $package) {
    $parts = $rel -split '/'
    $walk = $Tgt
    for ($i = 0; $i -lt $parts.Count - 1; $i++) {
      $walk = Join-Path $walk $parts[$i]
      if (Test-Path -LiteralPath $walk) {
        if (-not (Test-Path -LiteralPath $walk -PathType Container)) {
          Stop-Step 20 ("destination parent path exists and is not a directory: {0} (for {1}); nothing was written" -f $walk, $rel)
        }
      } else { break }
    }
  }
  $recordExistedAtPreflight = $false
  if ($RecordPath) {
    $RecordPath = [IO.Path]::GetFullPath($RecordPath)
    Assert-DestinationPath $RecordPath $null
    # P9 keeps an existing record only when it was already a regular file here.
    # A record that appears later is refused at 24, never silently skipped.
    $recordExistedAtPreflight = Test-Path -LiteralPath $RecordPath -PathType Leaf
    if ($AllowExistingRecord -and (Test-Path -LiteralPath $RecordPath) -and
        -not (Test-Path -LiteralPath $RecordPath -PathType Leaf)) {
      Stop-Step 24 ("install record path is not a regular file: {0}; -AllowExistingRecord only keeps an existing record file, nothing was written" -f $RecordPath)
    }
    # The record must not be one of the installer's own outputs: P6 would create it
    # and P9 would then treat a package file as an existing record and exit 0
    # without a receipt (the C7 outcome through a different door).
    $recordFull = $RecordPath.TrimEnd([IO.Path]::DirectorySeparatorChar)
    $recordPrefix = $recordFull + [IO.Path]::DirectorySeparatorChar
    foreach ($rel in $package) {
      $packageFull = [IO.Path]::GetFullPath((Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)))
      if ([string]::Equals($recordFull, $packageFull, [StringComparison]::OrdinalIgnoreCase) -or
          $packageFull.StartsWith($recordPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Step 24 ("install record path overlaps a package output: {0}; nothing was written" -f $RecordPath)
      }
      # The reverse direction: a record path nested under a package output can never
      # be written - its ancestor is a package file - so P9 would fail late at 25.
      # Refuse it here, at 24, before the copy.
      if ($recordFull.StartsWith($packageFull + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        Stop-Step 24 ("install record path overlaps a package output (nested under {0}): {1}; nothing was written" -f $packageFull, $RecordPath)
      }
    }
  }
  # P5d - non-skill destinations are preflighted before any write. An existing guide
  # or manifest leaf must be byte-identical to the pinned source; a differing file or
  # a non-file at that path stops at 20 with zero package files written. The startup
  # files keep their own exit-22 rule just below.
  foreach ($rel in $package) {
    if ($rel -clike '.claude/skills/*') { continue }
    if ($rel -in 'AGENTS.md','CLAUDE.md') { continue }
    $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    if (Test-Path -LiteralPath $dst) {
      if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
        Stop-Step 20 ("non-skill destination exists and is not a regular file: {0}; nothing was written" -f $rel)
      }
      $srcHash = Get-FileSha256 (Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar))
      if ((Get-FileSha256 $dst) -ne $srcHash) {
        Stop-Step 20 ("non-skill destination differs from the pinned source: {0}; nothing was written" -f $rel)
      }
    }
  }
  # P5c - the install record is the receipt for THIS run. An existing path at
  # -RecordPath would let P9 skip the receipt silently (the C7 footgun: exit 0 with
  # package files installed and no fresh record), so the run stops here, before the
  # first package write, unless the caller explicitly asks to resume an identical
  # install and keep the existing record.
  if ($RecordPath -and -not $AllowExistingRecord -and (Test-Path -LiteralPath $RecordPath)) {
    Stop-Step 24 "install record already exists: $RecordPath; nothing was written. Pass -AllowExistingRecord to resume an identical install and leave the existing record unchanged"
  }
  foreach ($rel in $skillDirs) {
    $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    if (-not (Test-Path -LiteralPath $dst)) { continue }
    $existing = @(Get-ChildItem -LiteralPath $dst -Recurse -Force -File -ErrorAction Stop)
    foreach ($file in $existing) {
      $candidate = $file.FullName.Substring($Tgt.Length + 1).Replace('\','/')
      if ($candidate -cnotin $package) { Stop-Step 20 "existing skill directory holds a file outside the package: $candidate" }
      $sourceHash = Get-FileSha256 (Join-Path $Src ($candidate -replace '/', [IO.Path]::DirectorySeparatorChar))
      if ((Get-FileSha256 $file.FullName) -ne $sourceHash) { Stop-Step 31 "existing installed file differs from the pinned source: $candidate" }
    }
  }
  foreach ($rel in 'AGENTS.md','CLAUDE.md') {
    $dst = Join-Path $Tgt $rel
    if (Test-Path -LiteralPath $dst) {
      if ((Get-FileSha256 $dst) -ne (Get-FileSha256 (Join-Path $Src $rel))) { Stop-Step 22 "startup file differs: $dst" }
    }
  }

  # P6 - copy by allow-list only. Existing identical files are skipped, never
  # overwritten, so a partial install resumes instead of blocking every retry.
  foreach ($rel in $package) {
    $srcPath = Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
    $parent = Split-Path -Parent $dst
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
    if (Test-Path -LiteralPath $dst) {
      if ((Get-FileSha256 $dst) -eq (Get-FileSha256 $srcPath)) { continue }
      if ($rel -cnotin 'AGENTS.md','CLAUDE.md') { Stop-Step 20 "$dst appeared after P5 and differs from the pinned source" }
      Stop-Step 22 "startup file changed during the copy: $dst"
    }
    Copy-Item -LiteralPath $srcPath -Destination $dst -ErrorAction Stop
  }
}
# P6 has completed: a later refusal must say the package copy is complete instead
# of claiming that nothing was written.
$nothingWritten = 'the package copy is complete; no record was written'
$refusingBeforeWrite = 'refusing after the package copy; no record was written'

# P7 - eval material, scoped to the 21 installed skill directories. A directory
# named evals is caught as well as the eval files. Unrelated files elsewhere in
# the target are outside the install and are neither read nor rejected.
foreach ($dir in $skillDirs) {
  $full = Join-Path $Tgt ($dir -replace '/', [IO.Path]::DirectorySeparatorChar)
  # A missing skill directory is a P8 closure finding (exit 30), not a P7 crash:
  # Get-ChildItem on an absent directory would throw first, which would turn a
  # verify run over an incomplete target into an undocumented exit 1.
  if (-not (Test-Path -LiteralPath $full -PathType Container)) { continue }
  $bad = @(Get-ChildItem -LiteralPath $full -Recurse -Force -ErrorAction Stop |
    Where-Object { $_.Name -in 'evals','evals.json','trigger-evals.json' })
  if ($bad.Count) { Stop-Step 30 "eval material present: $($bad[0].FullName)" }
}

# P8 - closure, pins, siblings, forbidden material and the independent aggregate.
$rows = New-Object System.Collections.Generic.List[object]
$missing = @($package | Where-Object {
  -not (Test-Path -LiteralPath (Join-Path $Tgt ($_ -replace '/', [IO.Path]::DirectorySeparatorChar)) -PathType Leaf)
})
if ($missing.Count) { Stop-Step 30 "missing $($missing.Count) of 57: $($missing[0])" }

$extra = @()
foreach ($dir in $skillDirs) {
  $full = Join-Path $Tgt ($dir -replace '/', [IO.Path]::DirectorySeparatorChar)
  foreach ($file in @(Get-ChildItem -LiteralPath $full -Recurse -Force -File -ErrorAction Stop)) {
    $candidate = $file.FullName.Substring($Tgt.Length + 1).Replace('\','/')
    if ($candidate -cnotin $package) { $extra += $candidate }
  }
}
if ($extra.Count) { Stop-Step 30 "file outside the package in an installed skill directory: $($extra[0])" }

$installedSkillFiles = 0
foreach ($dir in $skillDirs) {
  $full = Join-Path $Tgt ($dir -replace '/', [IO.Path]::DirectorySeparatorChar)
  $installedSkillFiles += @(Get-ChildItem -LiteralPath $full -Recurse -Force -File -ErrorAction Stop).Count
}
if ($installedSkillFiles -ne 45) { Stop-Step 30 "installed skill files: $installedSkillFiles, expected 45 (57 paths minus the 2 startup files, minus 9 guides, minus the manifest)" }

foreach ($rel in $package) {
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $bytes = [IO.File]::ReadAllBytes($dst)
  if ((Get-CrCount $bytes) -ne 0) { Stop-Step 31 "CRLF bytes in $rel - the aggregate and pins are LF-based" }
  $item = Get-Item -LiteralPath $dst -Force
  $rows.Add([pscustomobject]@{
    Path = $rel; Bytes = $item.Length; LF = (Get-LfCount $bytes); SHA256 = (Get-FileSha256 $dst)
  })
}
$ordered = @($rows | Sort-Object -Property Path -CaseSensitive)
# Ordinal sort: culture-aware ordering is not acceptable for the aggregate.
$paths = [string[]]@($ordered | ForEach-Object { $_.Path })
[Array]::Sort($paths, [System.StringComparer]::Ordinal)
$sb = New-Object System.Text.StringBuilder
$byPath = @{}
foreach ($r in $ordered) { $byPath[$r.Path] = $r }
foreach ($p in $paths) {
  $r = $byPath[$p]
  [void]$sb.Append(('{0}' -f $r.Path) + [char]9 + ('{0}' -f $r.Bytes) + [char]9 + ('{0}' -f $r.LF) + [char]9 + $r.SHA256 + [char]10)
}
$serialized = [Text.Encoding]::UTF8.GetBytes($sb.ToString())
$sha = [Security.Cryptography.SHA256]::Create()
try { $aggregate = ([BitConverter]::ToString($sha.ComputeHash($serialized))).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose() }
if ($rows.Count -ne $AggRows) { Stop-Step 31 "aggregate rows: $($rows.Count), expected $AggRows" }
if ($serialized.Length -ne $AggBytes) { Stop-Step 31 "serialized bytes: $($serialized.Length), expected $AggBytes" }
if ($aggregate -ne $AggSha) { Stop-Step 31 "aggregate $aggregate does not match the published $AggSha" }

$manifestPath = Join-Path $Src 'tools/skills-manifest.json'
try {
  $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
} catch {
  Stop-Step 31 ("manifest could not be read or parsed: {0} ({1})" -f $manifestPath, $_.Exception.Message)
}
$manifestSourceRevision = [string]$manifest.source_revision
if ($manifestSourceRevision -notmatch '^[0-9a-f]{40}$') { Stop-Step 31 "manifest source_revision '$manifestSourceRevision' is not a 40-hex commit" }
$manifestPins = 0
foreach ($rel in ($package | Where-Object { $_ -like '.claude/skills/*/SKILL.md' })) {
  $skill = ($rel -split '/')[2]
  $entry = @($manifest.skills | Where-Object { $_.name -eq $skill })
  if ($entry.Count -ne 1) { Stop-Step 31 "no unique manifest entry for $skill" }
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $text = [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($dst)).Replace(([string][char]13 + [char]10), [string][char]10)
  $h = [Security.Cryptography.SHA256]::Create()
  try { $actual = ([BitConverter]::ToString($h.ComputeHash([Text.Encoding]::UTF8.GetBytes($text)))).Replace('-','').ToLowerInvariant() }
  finally { $h.Dispose() }
  if ($actual -ne $entry[0].sha256) { Stop-Step 31 "manifest pin mismatch: $rel" }
  $manifestPins++
}
# The manifest names the commit the package was built from; that revision must be
# an ancestor of the install pin, because a manifest cannot name the commit that
# contains it. A non-ancestor manifest revision is a pin mismatch (exit 31).
& git -C $Src merge-base --is-ancestor $manifestSourceRevision $PinCommit 2>$null
if ($LASTEXITCODE -ne 0) {
  Stop-Step 31 "manifest source revision $manifestSourceRevision is not an ancestor of the install pin $PinCommit"
}

$sourcePins = 0
foreach ($rel in ($package | Where-Object { $_ -notlike '.claude/skills/*/SKILL.md' })) {
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $srcFile = Join-Path $Src ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  # In verify mode a source problem is a pre-write 21; after the P6 copy it is a
  # post-copy pin failure, so install mode reports 31 and keeps 21's documented
  # "nothing written" promise.
  $sourceCode = 31
  if ($Verify) { $sourceCode = 21 }
  if (-not (Test-Path -LiteralPath $srcFile -PathType Leaf)) { Stop-Step $sourceCode "missing source file: $srcFile; $nothingWritten" }
  try { $srcHash = Get-FileSha256 $srcFile } catch { Stop-Step $sourceCode ("source file could not be read: {0} ({1}); {2}" -f $srcFile, $_.Exception.Message, $nothingWritten) }
  if ((Get-FileSha256 $dst) -ne $srcHash) { Stop-Step 31 "source pin mismatch: $rel" }
  $sourcePins++
}
if ($manifestPins -ne 21 -or $sourcePins -ne 36) { Stop-Step 31 "pin counts $manifestPins/$sourcePins, expected 21/36" }

$siblingMissing = @()
foreach ($rel in ($package | Where-Object { $_ -like '.claude/skills/*' })) {
  $dst = Join-Path $Tgt ($rel -replace '/', [IO.Path]::DirectorySeparatorChar)
  $text = Get-Content -LiteralPath $dst -Raw
  foreach ($m in [regex]::Matches($text, '\.\./([a-z0-9-]+)/SKILL\.md')) {
    $sibling = $m.Groups[1].Value
    if (-not (Test-Path -LiteralPath (Join-Path (Join-Path $Tgt '.claude\skills') (Join-Path $sibling 'SKILL.md')) -PathType Leaf)) {
      $siblingMissing += ('{0} links {1}/SKILL.md' -f (($rel -split '/')[2]), $sibling)
    }
  }
}
if ($siblingMissing.Count) { Stop-Step 32 "missing sibling SKILL.md: $($siblingMissing -join '; ')" }

if (-not $Sh) { Stop-Step 1 "no sh at any discovered location; install Git for Windows (it ships bin\sh.exe and usr\bin\sh.exe) or make a POSIX sh available, then re-run (or pass -Sh)" }
if (-not (Test-Path -LiteralPath $Sh -PathType Leaf)) { Stop-Step 1 "no sh at $Sh; install Git for Windows or make a POSIX sh available, then re-run (or pass -Sh)" }
$shOut = (& $Sh -c 'echo ok' 2>$null | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $shOut -ne 'ok') { Stop-Step 1 "sh did not answer: $Sh; install Git for Windows or make a POSIX sh available, then re-run (or pass -Sh)" }

Write-Output ('P8: count_check=PASS installed={0} extra=0' -f $rows.Count)
Write-Output ('P8: manifest_pins=PASS {0}/{0}' -f $manifestPins)
Write-Output ('P8: source_pins=PASS {0}/{0}' -f $sourcePins)
Write-Output 'P8: siblings=PASS absent=0'
Write-Output 'P8: forbidden=PASS none'
if ($Verify) {
  Write-Output 'VERIFY: read-only run complete; 57 files verified; nothing written'
  exit 0
}
Write-Output ('P9: rows={0} serialized_bytes={1} aggregate={2} (matches the published value)' -f $rows.Count, $serialized.Length, $aggregate)
if ($RecordPath) {
  $RecordPath = [IO.Path]::GetFullPath($RecordPath)
  # P9 must not keep or write through a reparse point that was swapped in after
  # the preflight. The leaf's attributes are read, never followed, and the switch
  # does not authorise a link.
  $recordLeaf = Get-DestinationAttributes $RecordPath 24
  if ($recordLeaf -and ($recordLeaf -band [IO.FileAttributes]::ReparsePoint)) {
    Stop-Step 23 ("install record reparse point appeared after the preflight: {0}; {1}" -f $RecordPath, $nothingWritten)
  }
  if ($AllowExistingRecord -and $recordExistedAtPreflight -and
      (Test-Path -LiteralPath $RecordPath -PathType Leaf)) {
    Write-Output "P9: install record already present, left unchanged: $RecordPath"
  } else {
    $record = New-Object System.Text.StringBuilder
    $ownerName = (& git -C $Tgt config --local --get aegis.ownerName 2>$null)
    $ownerEmail = (& git -C $Tgt config --local --get aegis.ownerEmail 2>$null)
    $ownerPresent = 'absent - the P2 gate (exit 41) stops before any copy; values never recorded'
    if ($ownerName -and $ownerEmail) { $ownerPresent = 'present on both keys (values not recorded)' }
    elseif ($ownerName -or $ownerEmail) { $ownerPresent = 'incomplete - one key missing; the P2 gate (exit 41) stops before any copy; values never recorded' }
    $branch = (& git -C $Src symbolic-ref -q --short HEAD 2>$null)
    $headState = 'detached HEAD'
    if ($branch) { $headState = 'on branch ' + $branch }
    [void]$record.AppendLine('# Consumer install record - starter package v2')
    [void]$record.AppendLine('')
    [void]$record.AppendLine('- Source: ModernNomad-98/Project-Aegis at commit ' + $head + ' (tree ' + $tree + '), ' + $headState + ', clean.')
    [void]$record.AppendLine('- Manifest source revision: ' + $manifestSourceRevision + ' (an ancestor of the install pin; a manifest cannot name the commit that contains it, so it names an earlier commit by design)')
    [void]$record.AppendLine('- Installed: ' + (Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK'))
    [void]$record.AppendLine('- Tools: PowerShell ' + $PSVersionTable.PSVersion.ToString() + '; ' + ((& git --version) -join '').Trim() + '; sh ' + $Sh)
    [void]$record.AppendLine('- Owner record: ' + $ownerPresent)
    [void]$record.AppendLine('- Install mode: ' + $Mode + ' (owner-stated; the P2 gate accepted it before the copy)')
    if ($Mode -ceq 'human-only') {
      [void]$record.AppendLine('- Agent commit: none made by this install; no Git identity was written. A later agent commit is re-gated by the same check.')
    } else {
      [void]$record.AppendLine('- Agent commit: only under the accepted non-owner identity, with current authority and a DCO Signed-off-by trailer on every commit.')
    }
    [void]$record.AppendLine('- Rows: 57; serialized bytes: ' + $serialized.Length + '; aggregate: ' + $aggregate)
    [void]$record.AppendLine('- Result: P5-P8 exit 0. A later mismatch in any row is a stop, not a warning.')
    [void]$record.AppendLine('- Section 3 discloses the non-resolving source-repo citations (docs/acceptance/scenario-a-runbook.md, the two docs/skills/coverage-map.json links, and the catalog''s source-only link targets) and the startup files'' Role A governance pointers; the advisor disclosure: the source catalog is not installed, so the advisor reports it as missing and gives only a provisional (non-definitive) shortlist; it is included as the README''s shortlist door and as the pointer to the source-only catalog; links from the nine copied guides to skills outside the package follow section 4.1 install-on-demand')
    [void]$record.AppendLine('')
    [void]$record.AppendLine('| Path (consumer-relative) | Bytes | LF | SHA-256 |')
    [void]$record.AppendLine('| --- | --- | --- | --- |')
    foreach ($pth in $paths) {
      $r = $byPath[$pth]
      [void]$record.AppendLine(('| {0} | {1} | {2} | {3} |' -f $r.Path, $r.Bytes, $r.LF, $r.SHA256))
    }
    $recordDir = Split-Path -Parent $RecordPath
    $recordTemp = $null
    # Atomic record write. A unique create-new temp leaf is written in the record's
    # own directory and renamed into place only once complete, so a pre-existing
    # <record>.tmp cannot be followed or truncated and a kill during this write
    # leaves either no record or the whole record - never a partial file at
    # -RecordPath. Directory creation is inside the same failure contract: any
    # failure stops at 25 (or at 24 if a record appeared during the run).
    try {
      if (-not (Test-Path -LiteralPath $recordDir -PathType Container)) {
        New-Item -ItemType Directory -Path $recordDir -ErrorAction Stop | Out-Null
      }
      $recordTemp = Join-Path $recordDir ([IO.Path]::GetFileName($RecordPath) + '.' + [guid]::NewGuid().ToString('N') + '.tmp')
      # Re-walk from the volume root: the P5a cache may remember an ancestor that
      # did not exist then, and the record directory has since been created.
      $destChecked.Clear()
      Assert-DestinationPath $recordTemp $recordDir 25
      $recordBytes = (New-Object Text.UTF8Encoding($false)).GetBytes($record.ToString())
      $recordStream = [IO.File]::Open($recordTemp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
      try {
        $recordStream.Write($recordBytes, 0, $recordBytes.Length)
        $recordStream.Flush($true)
      } finally { $recordStream.Dispose() }
      [IO.File]::Move($recordTemp, $RecordPath, $false)
    } catch {
      if ($recordTemp -and (Test-Path -LiteralPath $recordTemp -PathType Leaf)) { Remove-Item -LiteralPath $recordTemp -Force -ErrorAction SilentlyContinue }
      if (Test-Path -LiteralPath $RecordPath -PathType Leaf) {
        Stop-Step 24 ("install record appeared during the run: {0}; the package copy is complete but no new record was written" -f $RecordPath)
      }
      Stop-Step 25 ("install record could not be written atomically: {0} ({1}); the package copy is complete but no record was written" -f $RecordPath, $_.Exception.Message)
    }
    Write-Output "P9: install record written: $RecordPath"
  }
}
Write-Output 'OK: 57 installed files; closure, pins, siblings, eval and aggregate checks passed'
exit 0
```
Role B planning: the consumer repository uses the same plan-of-record-author and plan-audit-reviewer contracts; this design-round re-pin installs those contracts at the new pin 7563dc15c8bceb473ab129c534e312b9cc684ea2, while an install from the retired published pin 2fef11dd still carries the previous contracts.
J1 step 5 (an independently audited plan) is unchanged and remains the consumer planning route.

If `-RecordPath` already exists, the block stops with **exit 24** before it writes
any package file or any record, and names the path. The same code refuses a record
path that is an existing directory or another non-file, and a record path that
equals, contains or is nested under a package output, including when the switch is
passed. A reparse point at `-RecordPath` does not reach that check: the containment
walk that runs first refuses it at **exit 23** (section 7.2), so it is never
followed, and P9 re-checks the leaf so a link swapped in after the walk is also
refused at **23** with the package copy already complete. Pass
`-AllowExistingRecord` to keep an already-existing record instead: only when the
path was an existing regular file at the preflight does the block print the path,
leave the file unchanged - it never overwrites a record - and exit 0. It does not
read or verify that file's contents, so the "identical install" the switch names is
operator-attested, not installer-checked. A record file that appears between the
preflight and P9 is refused at **24** with or without the switch and no new record
is written; the package copy has already completed by then. A fresh receipt needs a
fresh path. The record write creates a unique
create-new temp file in the record's own directory, passes it through the same
containment preflight and renames it into place, so a pre-existing `<record>.tmp`
is neither followed nor truncated and a kill during P9 leaves no partial record
(section 7.2, codes 24 and 25). Directory creation is inside the exit-25 failure
contract. The pre-I9 measurement recorded in this section observed the older
behaviour (exit 0 and the record left unchanged); that observation is historical,
not the current contract.

**Verified for v1, not for this revision.** The block was extracted from this page
and run on 2026-10-27 against (a) a fresh local clone of the pinned commit `ffb040c7` and
(b) a populated target containing `README.md`, `.gitignore`, a source directory,
an unrelated skill directory and `.claude/settings.json`. Result: exit 0; 39
installed files; 17/17 manifest pins; 22/22 source pins; 0 missing siblings;
aggregate `0c885bcd...a5a7` over 5,152 bytes; install record written and **6,586 B**.
The block was re-extracted and re-run on 2026-10-27 after the P9 record line above
was corrected; that run also recorded `present on both keys` on a target that
carries both `aegis.*` keys, and `on branch <name>` on a clone checked out to a
branch. Negative runs: one changed byte in an installed reference -> **exit 31**
naming that file; an `evals/` directory inside an installed skill -> **exit 30**; a
second run on the completed target -> **exit 0** (resume), and a run whose
`-RecordPath` already exists also exits 0 and reports the record left unchanged.
The command, outputs and the extraction method are recorded in the fix-round
evidence record. The Stage E
validation used a larger harness that is not part of this repository; this page now
carries its own executable form, so a reader does not have to take the checks on
trust.

That measured run covers the **39-file v1 definition**; it remains the v1
measurement. The v2 block differs from it in the two added `$package` rows, the
values and labels derived from them (the counts `41`, `18`, `39`, `18/23`,
the record's row count, the `$AggSha`/`$AggRows`/`$AggBytes` constants, and
the comment and install-record header text that names the row count), and — since
the 2026-10-28 install-mode revision — the P2 gate invocation and the install
record's mode lines.

**Verified for v2 on 2026-10-28 (the block before the install-mode revision).**
The block then on this page was extracted exactly (17,305 B / 294 LF, sha256
`78f8a2f93bb46f274d6bc59027e69108bd1ebd416b9b0661d521a69c5753bf86`) and run as
written under PowerShell 7.6.6 against a fresh clone of `ffb040c7` and an
isolated consumer destination outside this repository. Result: **exit 0**;
41 installed files; 18/18 manifest pins; 23/23 source pins; 0 missing siblings;
aggregate `fcff1124…b699` over 5,420 serialized bytes; install record **6,816 B**.
Negative fixtures: a changed destination byte -> **exit 31** naming the file; an
eval-answer file in an installed skill -> **exit 20** naming it (P5 refuses before
P7); a conflicting `AGENTS.md` -> **exit 22**, existing bytes unchanged; a source
missing a required reference -> **exit 21**; a changed source byte -> **exit 31**
on the aggregate comparison; a second run on the completed target -> **exit 0**,
48/48 destination files identical, existing record left unchanged (that rerun
observation predates AEP3-I9: the current block refuses an existing record at
**exit 24** unless `-AllowExistingRecord` is passed, section 7.2). A fresh
isolated consumer context read the installed lifecycle material and distinguished
a valid scope from a late-recorded revocation, a malformed target and a
duplicate-ID history, refusing the invalid ones without performing any action. The
commands, outputs, host versions and retained UNRUNs are in
[the v2 evidence record](evidence/consumer-readiness/local-starter-v2.md); the v1
measurement above is unchanged.

**Verified for the install-mode revision on 2026-10-28** (re-verified after the
Stage D correction of the same date). P2's block and the section 7.1 block were
re-extracted exactly (P2 `install-mode.ps1` **6,493 B / 105 LF**, sha256
`fd01fce7806c74e92f0fdf877c1cb58ed7704e8f24a316cccbce91b1dd7398ea`; harness
`install-starter.ps1` **19,076 B / 321 LF**, sha256
`435c7b64db3cfb8df0645525422bc6781e60108a24f46c1327f997c516c91a6c`) and run on
the same measured host against a worktree of `ffb040c7` and isolated consumer
fixtures. Results: a `human-only` install with `owner_match=yes` exited **0**
with 41 installed files, 18/18 manifest pins, 23/23 source pins and the published
aggregate; it wrote a **7,025 B** record whose mode lines record that no agent
commit was made and no Git identity was written, and left the fixture at **0
commits** with its local Git configuration byte-identical. An `agent-commit`
route exited **0**, and its fixture commit carried the measured non-owner author
and committer plus a DCO `Signed-off-by`. An owner identity on the
`agent-commit` route exited **42** before any commit, writing the matched field
and value plus the question to **stderr**; a padded `-Mode ' agent-commit '` was
refused identically (before this correction it was wrongly accepted with exit 0
and `owner_match=no`). A padded `-Mode ' human-only '` was accepted as
`human-only`, and the harness recorded that normalized mode and the human-only
policy, not the raw token. A missing owner exited **41**; a missing, empty or
malformed mode and a missing authorization exited **43**; a missing owner or a
malformed identity **with no mode** exited **43** (the mode is checked first); a
malformed effective identity with `human-only` exited **42**; and the section
7.1 harness with no mode exited **43** with **0 files** written. A later
`agent-commit` proposal on the installed `human-only` tree exited **42** until
the human stated the distinct agent identity. Restoring the old unconditional
owner-match branch made the same `human-only` fixture exit **42**. A
command-scoped `git -c` identity that the gate's separate `git var` cannot see
was refused **42** on the identity it measured, rather than approved. The
commands, outputs, exit codes and retained UNRUNs are in
[human-commit-install-v1](evidence/consumer-readiness/human-commit-install-v1.md).

**Verified for the destination-containment revision on 2026-10-28.** The section
7.1 block was re-extracted exactly (**21,977 B / 385 LF**, sha256
`5b0393cc40ee7d2518299cff49e25a02f77aca970a4a6ce61d8c4bb061f0a0a0`; P2's block
is unchanged at **6,493 B / 105 LF**, sha256
`fd01fce7806c74e92f0fdf877c1cb58ed7704e8f24a316cccbce91b1dd7398ea`) and run
natively on the same Windows host against a worktree of `ffb040c7` and isolated
consumer fixtures. A clean target exited **0** with 41 package files and the
record. A linked target root, a linked target ancestor, a junction at
`.claude/skills`, a junction at one skill's `references/`, a dangling junction
and an install-record path through a junction each exited **23**, naming the
exact path and `Junction`; before and after inventories were identical and no
package or record byte was written through a link. An ordinary external
`-RecordPath` still exited **0** and wrote the record at its declared location.
A file symbolic link at an existing leaf is **UNRUN** on this host: creating one
requires administrator privilege, and no machine policy was changed to obtain
it. The concurrent-replacement limit in sections 1.3 and 12 is unchanged. The
Windows validator suite is **OK: 350** (baseline **342**), exit 0. The commands,
exit codes, inventories and fixture topology are in
[destination-links-v1](evidence/consumer-readiness/destination-links-v1.md).

**Recorded for the WS4 revision (2026-12-06).** The block this page carried before WS4 measured the pre-WS4 block **30,269 B / 515 LF**, sha256 `aac291178889db1f9ad7357bec7f0066a0f2f07e19228e71e4350f270f56d2d8` - the D1 hash gap, because no published identity matched it. WS4 ships that block as a file with the role check, shell discovery, read-only verify mode and the both-commits record added, and publishes the head identity in section 7.1; the pre-WS4 identity stays here so the gap is closed with a measurement rather than an assertion. The native Windows run of the changed harness is **UNRUN** at this head (owner item 32, 2026-12-10), and nothing on this page is a run claim for it.

### 7.2 Exit codes

Each code stops; none warns and continues.

| Code | Meaning | What you see | Next permitted action |
| --- | --- | --- | --- |
| 1 | Prerequisite failure | `exit 1: no sh at <path>` from the published harness, or `STOP: no Git sh.exe found` from the prerequisite snippet; also a missing source/target clone, a `sh` that did not answer, a `-ModeGate` file whose SHA-256 is not the published `install-mode.ps1`, or, in verify mode, a `-RecordPath` (verify writes no record: `-RecordPath` is not allowed with `-Verify`), or a junction, symbolic link or other reparse point on the target chain or a destination path (the install path refuses that same walk at 23). The source/target and gate checks run before any write. The published harness probes `sh` at the end of P8, so that path stops **after** the 57 files are written - the install is resumable from there and no record is written | Check that Git's `sh.exe` is found and the source/target paths exist, or drop `-RecordPath` when using `-Verify`, then re-run; the install is resumable from the post-copy stop. |
| 20 | Destination collision (skill file, guide or manifest) | The exact destination. P5 preflight collisions (foreign material in a skill directory, a differing or non-file guide/manifest leaf, or a regular file at a destination parent path) are refused **before any write**. A P6 copy-time collision (a file that appeared after P5 and differs) can occur **after earlier rows were copied**, so the target may be partially installed; nothing is overwritten. | Remove or rename the colliding destination, or choose a different target, then re-run. |
| 21 | Unsafe or missing source path | The `..`/reparse-point segment or the missing file; nothing written | Supply the missing source file or remove the `..`/link path, then re-run; nothing was written. |
| 22 | Startup-file conflict | The differing file; existing bytes unchanged | Move the existing startup file aside (after keeping a copy), then re-run; the installer never merges it in place. |
| 23 | Unsafe destination path (junction, symbolic link or other reparse point) | The exact path and the link type/target; refused before any package or record write, including a reparse point at `-RecordPath`, which is a **23** and never a 24. P9 re-reads the record leaf's attributes after the preflight (attributes only, never followed), so a link swapped in after the walk is refused at **23** too; by then the package copy is complete and no record is written | Remove the junction or symbolic link and restore the real directory or file at that path, then re-run. |
| 24 | Install record path cannot be used | The exact path. An existing path at `-RecordPath`, an existing directory or other non-file under `-AllowExistingRecord`, and a path that equals, contains **or is nested under** one of the 57 package outputs are all refused before any package or record write. `-AllowExistingRecord` keeps a record only when the path was an existing regular file at the preflight, leaves it unchanged, and does not read or verify its contents (the identical-install claim is operator-attested). A record **file** that first appears after the preflight is refused at 24 with or without the switch and no new record is written, though the package copy has already completed. A reparse point at the record path is refused by the containment walk at **23**, not here, and P9 re-checks the leaf for one that appeared after that walk | Choose a new `-RecordPath`; use `-AllowExistingRecord` only to keep an existing identical record. |
| 25 | The install record could not be written atomically | The record path and the underlying error; the unique same-directory temp file is removed (best effort) and no new record is left at `-RecordPath`, so a partial receipt cannot be read as one. The message states that the **57 package files are already written** at this point ("the package copy is complete but no record was written"); a P9 containment failure on the record temp reports the same scope. Directory creation for the record is part of this same contract, so a directory-creation failure is 25, not 1 | Free the record path (permissions/space) and re-run; the 57 package files are already written. |
| 30 | Closure, count or eval-material failure | The offending path or the count found | Quarantine the named file (keep it, do not delete) or restore the missing file, then re-run. |
| 31 | Pin or byte mismatch (including a CRLF checkout or an aggregate mismatch, and in install mode a source file that disappears or becomes unreadable after the P6 copy) | The exact file, or the aggregate comparison that failed | Restore the named file from the pinned source, or move your local edit aside, then re-run. |
| 32 | Missing sibling dependency | The installed skill that links it and the absent sibling it names, as `<skill> links <sibling>/SKILL.md` | Restore the missing sibling file from the pinned source, then re-run the same command. |
| 40 | Wrong repository role, or an ambiguous workspace (1-3 landmarks) | The four-landmark stop message (P1), or the count of landmarks found plus the one role/location question (P1 and section 7.1) | This is the source library or a fork; install into your own product repository instead. The harness cannot take the answer itself: run the manual P1 step, resolve the one role/location question with the human, and if the target is genuinely a product repository move those landmark files outside it (or choose a clean product folder) before re-running. |
| 41 | Owner record missing | The exact `aegis.*` remediation text (section 8.2) | Set the owner name/email as section 8.2 shows, then re-run. |
| 42 | Commit identity missing or owner-matching on the `agent-commit` route | On **stderr**: the parse failure, or the matched field and value plus the resolved author/committer and one question (section 8.3). A `human-only` install does not exit 42 on an owner match, because it makes no commit; it is not a relaxed agent check. Both modes still need a parsable identity, because P2 reports `owner_match=` in its acceptance line. This is the **prerequisite layer**; the gate's own snippet exits **1** for the same owner match (`SKILL.md:137-138`), so a gate refusal is not an install failure | Set the commit identity for the chosen mode, then re-run. |
| 43 | Install mode or owner authorization not stated, empty or unrecognised | The exact question and the two valid `-Mode` tokens (P2). Nothing written; no package file copied | State the `-Mode` and the owner-authorization words, then re-run. |

Each code above is a first-class refusal: a run that stops has not installed a partial success, and an
identical rerun is distinguishable from the initial run. Recover from the reported state using the
message and the **Next permitted action** in the fourth column above; the record rule for that code
still applies. The governance-state equivalent in
[consumer-status-presentation-v1.md](consumer-status-presentation-v1.md) is **PROPOSED**: that document
is not a live status view and is not an install-recovery step.

### 7.3 Historical: transitioning an installed v1 package to v2

This section is retained as history for the v1->v2 (39->41 file) transition. It is not the current 57-file package procedure; do not use its 41-row completion rule for the current package. The current definition is sections 2, 7.1 and 7.2.

A consumer repository that already holds the published 39-file v1 starter moves to
the 41-file v2 starter by running the **same** procedure in sections P0-P9 with the
current profile. There is no updater, no downgrade engine and no in-place
substitution of the old record.

**Prerequisites.** The target is the consumer repository already described in P1;
its 39 v1 files are byte-identical to the pin `ffb040c7a363648856475280646bbd142dfabe4e`
(tree `88a5aee4ad928a49c2fb945032585843ec652da7`) and its v1 install record is
intact **inside the target repository** at the path the v1 procedure wrote (by default
`docs/consumer-install-record.md`); a v1 record kept outside the target is not a
valid starting point for this completion rule. Every already-existing selected skill directory
must contain **only** that skill's packaged files and every one of those must be
byte-identical to the pin: a foreign file (for example
`.claude/skills/code-reviewer/notes.md`) is refused with exit **20**, and a
differing byte with exit **31**, before any write. This applies to the newly selected
`scoped-approval-register` directory too if it already exists - an identical partial
resumes, a foreign file is refused at 20, a differing byte at 31. The owner states
one install mode and the words that authorize **this transition**; a v1
authorization is not reused by inference, and `-Mode` must be that exact token
with `-OwnerAuthorization` carrying those words. P2 validates only that the token
is recognised and the authorization is nonempty - it cannot confirm that the
words belong to this transition, so ensuring that is the owner/operator's duty,
not an installer control. For the **initial** transition the caller supplies a **new, nonexisting** record
path inside the target repository, for example
`docs/consumer-install-record-v2.md` (the identical-rerun exception is stated
below). An external record path is a supported harness capability (case S4-6)
but does not satisfy this transition's completion rule. The v2
profile adds exactly two skill files -
`.claude/skills/scoped-approval-register/SKILL.md` and
`.claude/skills/scoped-approval-register/references/register-format.md` - because v2
expands the selected profile from 17 to 18 skills over the same package pin.

**Procedure.** Save P2's block as `install-mode.ps1` beside the section 7.1 harness,
as section 7.1 instructs; the harness then defaults `-ModeGate` to that file. Pass
`-ModeGate` explicitly only when the gate lives somewhere else. Before the first
run, check the three preconditions the installer does not check for you:

- **The v1 receipt.** It must exist at the v1 path **inside the target repository**
  (by default `docs/consumer-install-record.md`), hold 39 rows and aggregate to
  the published v1 value
  `0c885bcd07d62d244da06748e81f006c0f4f93b3fae3cc54f611c7c72218a5a7` over
  5,152 serialized bytes. Confirm that now: the run installs the two package files
  before any completion check, so a missing, invalid or outside-the-target v1
  record is a stop here, not a discovery after the install.
- **The v2 record path.** It must not exist for the initial run. Since AEP3-I9
  the installer enforces this: an existing file there stops the run with **exit
  24** before any package file or record is written (section 7.2). A path that is
  not a regular file, and a path that equals one of the 41 package outputs (the historical v2 package; section 7.2 records the
  current 57-file rule; for
  example `AGENTS.md`), are refused at **24** as well. The `Test-Path` guard in
  the block below still stops earlier, which is only a faster failure. If a file is already there - stale, partial, or copied from
  another run - quarantine it (move it aside) before the run, so audit evidence
  survives.
- **The harness directory.** It holds the section 7.1 harness and the
  `install-mode.ps1` saved beside it (section 7.1).

Then run the harness with the owner-selected mode. Every variable the block uses
is set in the block; replace the `C:\path\to\...` values and `$Sh`, select one
mode, and set `$IdenticalRerun` to `$true` only for the identical-rerun case
described below:

```powershell
$IdenticalRerun = $false                   # $true only for an identical rerun of a completed transition
$Mode = 'human-only'                       # or 'agent-commit'; must be the mode the owner authorized
$Harness = 'C:\path\to\harness\install-starter.ps1'  # section 7.1 harness; install-mode.ps1 beside it
$Src = 'C:\path\to\pinned-clone'
$Tgt = 'C:\path\to\product'
$Sh = 'C:\Program Files\Git\bin\sh.exe'
$V1Record = 'C:\path\to\product\docs\consumer-install-record.md'       # the v1 receipt (prerequisite)
$RecordPath = 'C:\path\to\product\docs\consumer-install-record-v2.md'  # the v2 receipt; new on the initial run
$OwnerAuthorization = Read-Host -MaskInput 'Owner authorization (non-secret attestation)'
if ([string]::IsNullOrWhiteSpace($OwnerAuthorization) -or $OwnerAuthorization -match '[\x00-\x1F"]|\\$' -or $OwnerAuthorization.StartsWith('-')) { throw 'Owner authorization contains unsupported characters' }
$TgtFull = [IO.Path]::GetFullPath($Tgt).TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
foreach ($p in @($RecordPath, $V1Record)) { $full = [IO.Path]::GetFullPath($p); if (-not $full.StartsWith($TgtFull, [StringComparison]::OrdinalIgnoreCase)) { throw "Record path is outside the target: $p" } }
if (-not (Test-Path -LiteralPath $V1Record -PathType Leaf)) { throw "v1 record is missing: $V1Record" }
$V1Sha256Before = (Get-FileHash -Algorithm SHA256 -LiteralPath $V1Record).Hash  # completion rule 5 requires this unchanged
if ($IdenticalRerun) { if (-not (Test-Path -LiteralPath $RecordPath -PathType Leaf)) { throw "rerun needs the existing record: $RecordPath" } }
elseif (Test-Path -LiteralPath $RecordPath) { throw "Record path already exists: $RecordPath" }
$HarnessArgs = @('-NoProfile', '-File', $Harness, '-Src', $Src, '-Tgt', $Tgt, '-Sh', $Sh, '-Mode', $Mode, '-OwnerAuthorization', $OwnerAuthorization, '-RecordPath', $RecordPath)
if ($IdenticalRerun) { $HarnessArgs += '-AllowExistingRecord' }   # the record must already exist on an identical rerun
pwsh @HarnessArgs
```

The `$IdenticalRerun = $true` path is the **identical rerun** of a completed
transition: the record at `$RecordPath` must already verify as this target's
41-row v2 receipt for the prior identical run (completion rule 2). That is the
only difference - the block still runs the authorization guard, the v1 receipt
check and the containment check, and it replaces the nonexistent-path guard with
a "the record must exist" check. The harness does not verify that requirement:
`-AllowExistingRecord` keeps the file without reading it, so the record's
identity and freshness are the operator's attestation (section 7.1).

The prefix comparison is the Windows, case-insensitive form; on a case-sensitive
host use `[StringComparison]::Ordinal`. The existence guard is a **pre-check**,
not an atomic guarantee (the TOCTOU window is section 1.3): an existing path stops
the script before the harness runs, and the harness refuses one at **exit 24**; P9
re-checks at write time and refuses at **24** if a record file appeared after the
preflight, so the guarantee does not depend on this pre-check. A reparse point at
the record path is refused by the containment check at **23** and is never
followed.

The whole block requires PowerShell 7.1+ (`pwsh`), because `Read-Host -MaskInput`
is not available in Windows PowerShell 5.1. `Read-Host -MaskInput` keeps the
authorization off the console only; it is **non-secret attestation text** because
the harness receives it as a command-line argument (visible to process listings
and audit), so run on a host where that exposure is acceptable. Masking is
shoulder-surfing protection only. Quote every path because real paths may contain
spaces.

**Authorization argument, by PowerShell version.** The guard above rejects
control characters (`\x00-\x1F`), a double quote, a leading `-` and a trailing
backslash. The trailing backslash, the control characters and the quote are what
break PowerShell 7.1/7.2: those versions have no
`$PSNativeCommandArgumentPassing` and always use the legacy native argument
passing, in which a value containing a space and ending in `\` is emitted with
the backslash immediately before the closing quote. The quote is then escaped and
the child `pwsh -File` can absorb the following argument (`-RecordPath`, for
example). On those versions the guard is the control that makes the invocation
safe; do not weaken it to `[\r\n"]`. PowerShell 7.3+ adds
`$PSNativeCommandArgumentPassing`: the published harness sets it to `Standard`
before its first native call and the section 7.1 invocation sets it before the
call, so the quote-safe mode is stated explicitly rather than inherited (this
host's 7.6.6 defaults to `Windows`, which also delivered a trailing backslash
intact). Keep the guard on every version - it
costs nothing above 7.3 and it is the only protection at or below 7.2.

Do **not** pass the old record path. An existing record is refused at **exit 24**,
so the run stops instead of installing the two files and keeping a 39-row record
that still describes the v1 result and must not be presented as the new one. For
the **initial** transition the new path must not exist. The only exception is the
**identical rerun** of a completed transition, which points at the existing record
and passes `-AllowExistingRecord` (case C6 in the evidence record); the harness
then leaves the record byte-identical and writes no new one, without reading it to
confirm what it says. The installer does not
bind a record to a run ID, target or nonce, so "fresh" versus "a copied
identical record" is **operator-attested**, not installer-enforced; a record
copied from another target or run must be declared invalid. Any existing file there
- stale, partial, or copied from another run - must be quarantined (moved aside)
before the run, so audit evidence survives.

Case C7 in the v1-to-v2 evidence record is the observed form of the old behaviour:
with a stale file at the new path the pre-I9 harness installed the two package
files, exited **0**, printed `P9: install record already present, left unchanged`,
and left the stale file byte-identical. Case C3 is the same preservation for the
old path. Both are retained as history and neither satisfies the completion rule
below; on the current harness the same run stops at exit 24 before any package
write. AEP3-I9 also removed the partial-record window this page previously recorded
as UNRUN: the record is written to a unique create-new temp file in the record's
own directory and renamed into place, so a kill during P9 leaves no record at
`-RecordPath` rather than a partial one (code 25 is the failed-write stop). A kill
between the temp write and the rename can leave a uniquely named
`<record>.<guid>.tmp`; it is never read as a record, and the operator may remove it.

**Expected result (the tested `human-only` route).** Exit 0; 41 selected paths
present; from a clean 39-file start exactly the two added package files are new
(this count excludes the new record); the 39 v1 **files** are byte-identical to the
pin at the destination; unrelated product files, the old record, the local Git
configuration and the commit unchanged; a fresh 41-row record (**7,025 B** in
this fixture; the file size is observed, not a constant) whose aggregate is
`fcff1124d9d15e7d7230fd317350e0eb3b097b453bb6b911cdc1e2485525b699` over **5,420
serialized bytes**. The `agent-commit` route was not exercised here and is
**UNRUN**: P2's identity contract still applies, and this page makes no claim about
a commit that route would make.

**Refusals and interruption.** A changed pre-existing selected file is refused with
exit **31**; a foreign file in a selected skill directory with exit **20**; a
differing startup file (`AGENTS.md`/`CLAUDE.md`, exit **22** in section 7.2); a
destination link with exit **23** (section 7.2 is the authoritative code table). Each refusal names the file, preserves its
bytes and writes no new record. A reparse point at the target root, at an existing
intermediate directory, at one of the 41 leaf paths, or at the record path or one of
its parents - a junction, symbolic link or other link type - is refused before the
affected write by inspecting attributes only; the record leaf is re-checked at P9,
so a link swapped in after the preflight is refused at **23** with the package copy
complete. That attribute check is not a defence against concurrent
replacement of a checked directory (section 1.3). Native evidence covers directory
junctions; creating a file symbolic link was not available under the recorded host's
privileges (Developer Mode or `SeCreateSymbolicLinkPrivilege` can allow it), so
that leaf case is **UNRUN**, not claimed. Remediation depends on the code: for **31**, restore the named file from the
pin or move the local edit aside with the human's approval; for **20**, quarantine
the foreign file; for **22**, reconcile `AGENTS.md`/`CLAUDE.md`; for **23**, remove
or repoint the link; for **24**, quarantine the existing path, or pass
`-AllowExistingRecord` only for an identical resume of an existing regular file
(never for a directory or a package-output path; a reparse point at that path is
**23**, to be removed or repointed); for **25**, fix the named
directory or write error and rerun - the package files are already in place and
the run is resumable. Quarantine (move aside) rather than delete, so audit evidence
survives; then rerun. If the copy
is interrupted, an unchanged rerun resumes under P5's identical-byte policy and
writes the fresh record when the interruption happened before P9; a partial file that
differs from the pin is refused with exit **31** and preserved. Real process kills
reproduced both outcomes: a 40-of-41 all-matching partial resumed to 41 files plus
the fresh record, and a partial with a 0-byte last file (41 paths present) was
refused at 31 with the bytes preserved and no record. An identical rerun after a
completed transition changes no package file and leaves an existing record at the
same path unchanged; it must pass `-AllowExistingRecord`, because an existing
record is otherwise refused at **exit 24**.

**Completion rule.** The transition is complete only when **all** of these hold:

1. the run exited 0;
2. the record is at the declared path inside the target repository, and the
operator attests that it is fresh for this run, or - for the identical-rerun case
only - an existing record that verifies and belongs to this target and a prior
identical run; a record copied from another target or run is invalid. Row count
and aggregate alone do not establish provenance;
3. the record has 41 measured rows in the harness's `[System.StringComparer]::Ordinal`
order (UTF-16 code-unit order, not culture-aware collation), its header's
`Rows`, `Serialized bytes`, `Aggregate SHA-256`, source commit and source tree
agree with the measured values, and a recomputation with the row format and
aggregate algorithm of sections 9.1 and 9.2 equals
`fcff1124d9d15e7d7230fd317350e0eb3b097b453bb6b911cdc1e2485525b699` over 5,420
serialized bytes (the 7,025 B record file is the observed fixture size, not a
universal constant);
4. all 41 selected paths are present and byte-identical to the pin;
5. unrelated product files, the local Git configuration and the commit are
unchanged, and the v1 record is **at the v1 path inside the target repository**,
with its file bytes unchanged from the value captured before the run
(`$V1Sha256Before`) and, recomputed under sections 9.1 and 9.2 over those 39 rows,
the published v1 aggregate
`0c885bcd07d62d244da06748e81f006c0f4f93b3fae3cc54f611c7c72218a5a7` over 5,152
serialized bytes; a v1 record moved within the repository, edited, or kept outside
the target does not satisfy this item.

Proceed only if every numbered item above holds. A present-but-invalid record is
quarantined (moved aside) and the run repeated; a missing record is generated by
rerunning. Row count and aggregate alone are not sufficient. Adding the two files while reusing the old record path is not a completed
transition. Keep the v1 record: after success the repository holds both
the existing v1 record path (39 rows, the v1 receipt) and the chosen new record
path, for example `docs/consumer-install-record-v2.md` (41 rows, the v2 receipt
for this transition). A second declared record path is permitted only for an
identical resume (S4-8), must be labelled as such, and is a separate receipt. For
audit clarity prefer one declared v2 receipt per transition; never overwrite or
rename the v1 file.

The native results for this exact case are in
[local-starter-transition-v1-to-v2](evidence/consumer-readiness/local-starter-transition-v1-to-v2.md).
They cover only this 39-to-41 transition at the recorded pin; downgrade, arbitrary
future versions, other operating systems and concurrent writers remain out of scope
(section 12).

## Setup readiness and verification

This section joins three views that the procedure keeps apart: what you need before the first command (section 6), what the installer checks and what each check proves (the P8 and P9 checks and section 7.1), and what a stop means (section 7.2). It adds no command and no check: every statement below quotes the existing procedure, and no row records a pass the procedure did not produce.

**The prerequisite states.** Section 6 states the rule that decides the state: a dependency that is not observed on your host, is blocked by host policy, or cannot be determined is stated as **UNKNOWN** with the exact remaining action and the resolver; a dependency that does not apply to your chosen configuration is **NOT APPLICABLE** with the reason; a check that did not execute is **UNRUN**; an executed refusal is **UNMET**; it is never converted to a pass. Section 12 repeats it for a later check: a check that was skipped, blocked by host policy, or not applicable is recorded with its exact remaining action and is never converted to a pass. The definitions:

- **MET** - only where the run observed the check pass, with the observable stated in the row.
- **UNMET** - only where an executed check was refused, with the observed refusal stated in the row.
- **UNKNOWN** - where the check was not observed on your host, was blocked by host policy, or cannot be determined; the remaining action and the resolver are named.
- **NOT APPLICABLE** - only where the check does not apply to your chosen configuration; the reason is named.
- **UNRUN** - the check did not execute; it is never a pass and never a prerequisite class.

A row takes the strongest state its observation supports and no stronger state. Section 6's prerequisites are observed on one measured host and are "a checklist, not a claim that another host behaves the same way". The state column below is therefore scoped to your setup: before you run the documented checks, the page has no observation of your host, so each row names its state and the remaining action, and no row is a pass.

**The seven readiness rows.**

| # | Readiness item | State | What that state means here (the MET observable, the UNMET refusal, or the resolver) | One next action |
| --- | --- | --- | --- | --- |
| 1 | Host, OS and host-agent capability | **UNRUN** | Not observed on your host. The page observed one host - the measured host in section 6, with PowerShell and Windows paths, and DeepSeek Harness (`deepseek-flash`) as the host agent - and its rows are "a checklist, not a claim that another host behaves the same way". MET on the measured host: DeepSeek Harness (`deepseek-flash`), the agent used for the measured run, reading `AGENTS.md`/`CLAUDE.md` and running the journey. UNMET is a host coding agent that does not read those files or does not run the gate's own check at J1 step 2. | Record your host at P0: `$PSVersionTable.PSVersion.ToString()`, `git --version`, the resolved `sh` path and your host agent's version (or `host-agent: unknown` and where you looked). Have the host agent run the startup gate's own presence/owner check at J1 step 2; the install does not run it. |
| 2 | Git 2.x and an LF checkout | **UNRUN** | Not observed on your host. MET on the measured host: `git 2.55.0.windows.5`, and `git ls-files --eol` reports `w/lf` for all 39 v1 paths with 0 CRLF bytes (measured 2026-10-27; the two v2 files checked from the pinned blobs on 2026-10-28). UNMET is an executed check that finds a CRLF checkout, which changes the bytes and the aggregate and stops at exit 31. | Clone the pinned commit at P3 and let P3/P8 prove the checkout. If you reuse a checkout, run `git ls-files --eol`; restore any non-LF path from the pinned source, or move your local edit aside, then re-run (exit 31). |
| 3 | A POSIX `sh`, invoked by absolute path | **UNRUN** | Not observed on your host. Presence is not execution: P8 probes the recorded `sh` with `echo ok` at the end of P8, after the 57 files are written, and UNMET is that failed probe, reported as `exit 1: no sh at <path>`. MET on the measured host: `C:\Program Files\Git\bin\sh.exe` exists and runs (exit 0); `Get-Command sh` is empty and `Get-Command bash` resolves to the WindowsApps WSL stub, which fails. | Resolve the absolute path at P0 with `& <path> -c 'echo ok'` and stop if it does not print `ok`; pass that path as `-Sh` to section 7.1. A bare `sh` or `bash` is not a substitute. |
| 4 | PowerShell 7 for the scripted procedure | **UNRUN** | Not observed on your host. MET on the measured host: PowerShell 7.6.6 runs the published harness. UNMET is an observed host with no PowerShell 7 - the version query returns 5.1 or nothing. On the measured host the 5.1 effective policy is Restricted, so `powershell.exe -File` fails at load (exit 1) while the same file under pwsh 7 exits 0; that is a host-policy block, so it stays UNRUN with the remaining action "run the same `.ps1` under pwsh 7", not UNMET. Do not paste the harness into a 5.1 session: `exit N` closes the session and the code cannot be observed. | Run section 7.1 as `pwsh -NoProfile -File .\install-starter.ps1 ...`; keep PowerShell 5.1 for interactive inspection only. |
| 5 | Target-path writability and containment | **UNRUN** | Not observed on your target. No byte is written until P5, and before a directory is created or a file copied the harness refuses a target root, target ancestor, intermediate destination directory, existing destination leaf or install-record path that is a junction, symbolic link or other reparse point (exit 23); P5 also refuses a preflight collision such as foreign material in a skill directory or a differing guide/manifest leaf (exit 20). Writability itself is proven only by the run: MET is exit 0 with the 57 files written; UNMET is an executed stop at 20, 23 or 25, with 25 reporting that the package copy is complete while no record was written. The preflight is not a boundary against another process replacing a directory between the check and the copy (section 1.3). | Run section 7.1 against a target with no reparse point on a destination path. On exit 20 or 23, use the exact path in the message and the next permitted action for that code (section 7.2); on exit 25, free the record path and re-run - the 57 files are already written. |
| 6 | Owner record and identity match | **UNRUN** | Not observed on your host. The owner record is `--local` Git config and the effective identity is whatever `git var` reports; P2 reads the owner record (exit 41) and then the effective identity (exit 42), so the observation is the P2 run itself. MET is P2's acceptance line, which reports `owner_match=`; UNMET is exit 41 (owner record missing or incomplete) or exit 42 (identity missing or unparsable, or an `agent-commit` identity matching the owner). A `human-only` install does not exit 42 on an owner match because it makes no commit - a mode decision, not a relaxed agent check - and both modes still need a parsable identity because P2 reports `owner_match=` in its acceptance line. | Run P2. If it exits 41, set the owner name and email as section 8.2 shows; if it exits 42 for a missing or unparsable identity, set a parsable one; if it exits 42 because an `agent-commit` identity matches the owner, either set a distinct non-owner identity with the human's words and re-run `-Mode agent-commit`, or take the `human-only` route, as section 8.3 shows. |
| 7 | No existing install record at `-RecordPath` | **UNRUN** | Not observed on your target. P9 refuses an existing path at `-RecordPath` with exit 24 before the first package write. MET is an observed fresh path: the preflight found no existing file there and the run wrote a new record (`P9: install record written: <path>`). UNMET is exit 24 for an existing path without `-AllowExistingRecord`, or for a path that is a directory or another non-file, or that equals, contains or is nested under one of the 57 package outputs. The `-AllowExistingRecord` branch is **UNRUN, never MET**: the switch keeps a record that was already an existing regular file at the preflight, but it does not read or verify it, so its "identical install" is the caller's attestation, not an installer check; the remaining action is to verify that record yourself (its rows and aggregate, per sections 9.1 and 9.2) or to choose a new path. | Choose a new `-RecordPath` under the target. Use `-AllowExistingRecord` only to keep an existing regular file, and then treat that kept record as operator-attested, not installer-verified. |

**The mode choice: `human-only` or `agent-commit`.** The mode is the owner's statement, made before either identity record is read; there is no default and no inference from the identity values.

| `-Mode` | What the owner asserts | What this install may then do | The P2 acceptance line |
| --- | --- | --- | --- |
| `human-only` | "I will make my own commits; this install authorizes no agent commit." | Copy and verify the 57 files and write the install record, recording the mode. It makes no commit and changes no Git configuration. | `P2: mode=human-only owner_match=<yes or no> identity=not-recorded install_commit=none identity_mutation=none` then `P2: accepted; this install makes no commit and changes no Git configuration; a later agent commit is re-gated by this same check` |
| `agent-commit` | "An agent will commit in this repository." | The same copy and record, but the effective author and committer must be valid non-owner identities; an owner match stops at exit 42. | `P2: mode=agent-commit owner_match=no identity=<name> <email>` then `P2: accepted; every agent commit additionally needs current commit authority and a DCO Signed-off-by trailer` |

The mode and the owner's exact words are checked first (exit 43), then the owner record (exit 41), then the effective identity (exit 42); all three stop before the copy, and the gate writes nothing, makes no commit and never runs `git config` in write mode. The harness trims the mode once and uses that normalized value for the install record and every later branch, so `-Mode ' human-only '` is branched on and recorded exactly as `human-only`; section 9.1 lists the install mode P2 accepted among the record's contents. A missing, empty or unrecognised mode, or a missing authorization, exits 43 before anything is written, so the record cannot name a mode the gate did not accept.

**The verification rows.** After a successful copy the harness prints five `P8:` lines; with `-RecordPath` it also prints two `P9:` lines - the aggregate line and the record line - then exits 0. Each line proves only its own check; no single line is a complete verification, and the aggregate is the independent anchor. The same output with exit 0 and the install record written at the chosen path is what the guided walkthrough calls installation success (its "Installation success vs full-route completion" paragraph), and that success is not consumer readiness.

| Check (the line as printed) | Proves | Does not prove |
| --- | --- | --- |
| `P8: count_check=PASS installed=57 extra=0` | Exactly 57 packaged files are present, and under the 21 installed skill directories no file outside the list is present (45 skill-directory files plus the 2 startup files, the 9 guides and the manifest). | That any file's bytes match a pin, that a sibling exists, that no forbidden material remains, that the recorded `sh` executes, or that the aggregate equals the published value - count and scope only. |
| `P8: manifest_pins=PASS 21/21` | Each of the 21 `SKILL.md` files, with CRLF->LF normalization, equals its `tools/skills-manifest.json` entry. | That the manifest is the pinned one (that is `source_pins`), that the reference, guide and startup files match, or that the destination is uncontaminated: it compares the destination with the same clone used for copying, so on its own it proves only internal consistency. |
| `P8: source_pins=PASS 36/36` | Each of the 24 reference files, the 9 guides, the manifest and the 2 startup files (36 source pins) matches the pinned source, after P3 proved the source is the pinned commit and tree and is clean. | The 21 `SKILL.md` files (that is `manifest_pins`), sibling presence, forbidden material, or the aggregate; like `manifest_pins` it compares the destination with the copy clone, so it is consistency, not the independent anchor. |
| `P8: siblings=PASS absent=0` | Every sibling `SKILL.md` linked by an installed skill exists in the destination. | That the sibling's bytes or pins are right (a present file is not thereby a pinned file), that no forbidden material remains, or that the aggregate matches. |
| `P8: forbidden=PASS none` | No eval material, `scripts/`, executable or other file outside the package is present inside the 21 installed skill directories. | That unrelated files elsewhere in the target are absent - they are outside the install and are neither read nor rejected - nor any pin or the aggregate. |
| `P9: rows=57 serialized_bytes=7273 aggregate=9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853 (matches the published value)` | The aggregate recomputed over the installed 57 rows equals the published value over 7,273 serialized bytes and 57 rows. This is the independent anchor, and P3/P8 verify `git rev-parse HEAD` and `HEAD^{tree}` against the pinned commit and tree before trusting any source-side pin. | That an install record exists - without `-RecordPath` the harness still prints the three aggregate numbers; that a mismatch would name an individual row - it does not; or that the record belongs to this target and run - row count and aggregate alone do not establish provenance. |
| `P9: install record written: <path>` (or `P9: install record already present, left unchanged: <path>`) | That the record path was written by this run, or - with `-AllowExistingRecord` - that an existing regular file was left unchanged. The write goes to a unique create-new temp file in the record's own directory that is renamed into place, so an interrupted or failed write leaves no partial record (exit 25). | That the record's contents are correct or fresh: the kept-record branch does not read or verify the file, so an unchanged record is the caller's attestation, not an installer check; and this line alone does not prove the aggregate - that is the `P9: rows=...` line. The record is identity evidence, not a signature or a tamper-proof seal (section 12). |

**The section 7.2 fallback.** A state is read with the refusal rules, not in place of them:

> Each code above is a first-class refusal: a run that stops has not installed a partial success, and an identical rerun is distinguishable from the initial run. Recover from the reported state using the message and the **Next permitted action** in the fourth column above; the record rule for that code still applies.

The quoted "fourth column above" is the **Next permitted action** column of the section 7.2 exit-code table; nothing in this section adds a permitted action of its own.

**What this view does not say.** The states above are not a readiness, approval, J1, closure or enforcement claim, and no row is MET for your host until you observe it. Section 1.2 limits the package's completeness to J1 and says the package makes no consumer-readiness claim; section 1.3 says installing ships the startup gate's contract and its check, not a hook and not a security boundary, and that approvals remain the human's; section 1.4 says this page reports what one measured host observed and that nothing on it is an approval. The rendered accessibility of this section, a second host, the startup gate's own presence/owner check (a J1 step run by your host agent, not by the install), and every row you have not executed remain UNRUN; none is converted to a pass.

## 8. The two identity records

### 8.1 What "owner" means

The human who authorizes: the person the Aegis route calls "you" and the actor an
`A-*` approval names. The owner is **not** the source repository's owner and
**not** the agent.

| Record | Keys | Scope that counts | What it is for | Who reads it |
| --- | --- | --- | --- | --- |
| **Owner record** | `aegis.ownerName`, `aegis.ownerEmail` | `--local` **only** — the gate reads these with `git config --local` (`SKILL.md:117-120, 126-127`) | Names the human every approval belongs to; never committed; the identity the gate refuses to see commit | The gate's presence/owner check before the first commit (`SKILL.md:126-141`) |
| **Commit identity** | `user.name`, `user.email` (any scope; `git var` is authoritative) | local, global, `GIT_AUTHOR_*`/`GIT_COMMITTER_*`, `GIT_CONFIG_*` (`SKILL.md:99-110`) | Signs the commit | Git, and the gate, which compares it with the owner record and **refuses a match on either name or email** (`SKILL.md:105-110, 137, 209-211`) |

A command-scoped `git -c user.name=…` given only to a later `git commit` is **not
visible** to P2's separate `git var` process. P2 measures the fallback/default
identity, not that override, so a `git -c` identity used for the commit is
**unobserved** by the gate. It is therefore **unsupported** on this route and
**must not be used for commits**; the route does not claim to fail closed on it.
Set the identity in a scope `git var` reads (local or global config, or the
`GIT_AUTHOR_*`/`GIT_COMMITTER_*` variables) before P2; keep the startup gate's
own check and the mandatory manual provenance step, and verify the identity the
commit actually records. The same rule applies to the harness, which invokes the
gate as its own process and records only what that process measured.

The approval record stays separate from both: `docs/project-state.md` carries the
role ("project owner") and the approval ID, because the schema forbids identifying
people in the committed file ("No secrets, no live identifiers … never by
credential or real name") and the manual-only contract forbids personal data in its
register. The install record therefore stores only the owner record's **presence**
(not its value): never the name, the email address or any hash of it.

### 8.2 If the owner record is absent (exit 41)

Stop before writing anything, then show exactly this and nothing else:

```text
The starter package records who owns this repository, because every approval in
docs/project-state.md names the person who authorized it. No owner record exists in
this repository's local Git configuration.

Set it for this repository only (it is never committed):
  git config --local aegis.ownerName  "Your Name"
  git config --local aegis.ownerEmail "you@example.com"

These two keys are the record the startup gate reads before your first commit.
Your user.name and user.email are a different record: they sign the commits, and the
gate refuses a commit whose identity matches the owner on either name or email.

Then run the installation again. Nothing was changed by this attempt.
```

Never proceed with an invented identity; never reuse the source repository's
committer; never write the installing agent's name; never set identity on the
human's behalf without their words.

### 8.3 If the agent-commit identity is missing or matches the owner (exit 42)

The 42 stop has two forms, both written to **stderr**.

When the effective author or committer is missing/unparsable, the gate prints the
parse failure and the identity hint; on the `human-only` route the hint says
explicitly that the install makes no commit and needs no agent commit, and only
requires a parsable identity for the owner-match report.

When an `agent-commit` attempt matches the owner record on name or email, the
gate prints the matched field and value, the resolved author and committer, and
asks **exactly one** question:

> Git reports this repository's commit identity as matching the recorded owner on `<matched>`. Will an agent commit in this repository, or will you commit yourself?

`<matched>` is the field/value list that actually matched (`author name "…"`,
`author email "…"`, `committer name "…"` or `committer email "…"`), printed as
a `matched=` line; the gate never labels the author as the owner when only the
committer matched.

Then:

- If an agent will commit and the human names a distinct agent identity, set it
  **only with their words**, for that repository (`git config --local user.name` /
  `user.email`), and re-run P2 with `-Mode agent-commit`; a passing run prints
  the resolved author identity in its `identity=<name> <email>` field and
  continues (the gate does not print the committer on success).
- If the human says they will commit themselves, that is the **`human-only`
  mode**: re-run P2 with `-Mode human-only` and the owner's words as
  `-OwnerAuthorization`. A solo owner may commit under their own identity (the
  decided policy below), and the `human-only` install is accepted even when the
  effective identity is the owner's, because it makes **no commit** and writes no
  Git configuration. The recorded mode is the answer; nothing about the identity
  is changed or hidden. This page claims no bypass of the agent check: the
  `agent-commit` route still refuses the same identity.
- If the answer is unclear, do not guess and do not write: the gate exits 43 and
  copies nothing.

**A `human-only` install still needs a parsable Git identity**, even though it
makes no commit: P2's acceptance line reports `owner_match=`, which is the same
exact-equality check a later agent commit will apply, and an unparsable identity
would make that report meaningless. It does **not** require the human to let an
agent commit, choose an agent identity, or change any Git configuration. Set
`user.name` and `user.email` for the repository (or the `GIT_AUTHOR_*`/
`GIT_COMMITTER_*` variables) and re-run the same `-Mode human-only` command.

**A `human-only` install does not authorize a later agent commit.** Before an
agent-authored commit in that repository, run this procedure again with
`-Mode agent-commit` (or the startup gate's own presence/owner check, which is
unchanged). That re-gate needs the current commit authority, an effective
non-owner author and committer, and the gate's mandatory manual provenance step
(`.claude/skills/agent-startup-context-gate/SKILL.md:143-169`); every agent
commit also carries a DCO `Signed-off-by` trailer. The owner's statement about
who commits is not a reusable authorization for an agent to commit.

**A solo consumer is the normal case.** If the owner's name and email are the same
as the machine's Git identity, an agent commit under that identity is refused by
the gate's unchanged check. The documented **agent** identity is a repository-local
name and email that are not the owner's, used for agent-authored commits, with the
owner record keeping the human's own values. That requirement is the gate's
fail-closed rule for agent commits; it is not a rule that the owner may not commit
as themselves.

#### Owner decision (review row 6) - resolved

**Decided: a solo owner may commit under their own identity. Only agent-authored
commits must use the documented repository-local agent identity.**

Source: owner decision via [OWNER BRIEF] #910 comment 6463527894
(2026-10-28T07:43:52Z; the owner's answer is recorded as ~00:45 PDT), quoted
verbatim:

> Only agent commits must use the separate agent identity. Update the package to
> say so, fresh final review at the new head, then merge under the standing
> no-protected-path grant.

The brief's resolution for row 6: "a solo owner may commit under their own
identity; only agent-authored commits must use the documented repository-local
agent identity." That is the one policy here; the alternative of requiring the
owner's own commits to use a separate identity is removed.

The gate's shipped check is unchanged: it compares the effective author and
committer with the owner record and exits 1 on a name or email match
(`.claude/skills/agent-startup-context-gate/SKILL.md:137-138`), and this
prerequisite layer exits 42 on the same condition for the `agent-commit` route.
The check cannot distinguish an agent's commit from the owner's; the policy
decides which commits must use the agent identity, and the check remains the
fail-closed guard that an agent commit must satisfy. A `human-only` install makes
no commit, so it never reaches that check, and it does not weaken it. No gate
change is made or claimed.

This decision does not make the package consumer-ready: the 9 Stage E acceptance
rows listed in the evidence record remain UNRUN, and none is converted by this
section. No instruction in this page grants an exception to any check.

## 9. The install record and its aggregate

The install record is the consumer's own artifact. It is not the source
repository's evidence and does not replace the separate acceptance record.

### 9.1 What it contains

- The record states both commits: the source commit **and tree** the install copied from, and the earlier manifest source revision with the reason the manifest names an earlier commit by design (a manifest cannot name the commit that contains it); the date.
- The tool versions from P0 and the resolved `sh` path.
- One row per installed file: consumer-relative path, bytes, LF count, SHA-256.
- The aggregate and its three published numbers (rows, serialized bytes, SHA-256).
- The disclosed non-resolving source-repo citations (the scenario-a runbook, the two coverage-map links, and the source-only catalog link targets) and the startup governance pointers disclosed in section 3; links from the nine guides follow section 4.1.
- The owner record's presence (not its value).
- The install mode P2 accepted and what it did or did not authorize (no agent
  commit and no identity change for `human-only`; the non-owner identity and
  provenance rule for `agent-commit`).
- The statement that a later mismatch is a stop.

The record writes the aggregate on one line with its own labels: `- Rows: 57;
serialized bytes: 7273; aggregate: <64-hex>`. The install run's console writes the
same two numbers as `rows=` and `serialized_bytes=` (section 9.2); the read-only
`-Verify` run prints the five `P8:` lines and no `P9:` line, so it has no `rows=` or
`serialized_bytes=` field, and it never opens a saved record. Section 7 P9 gives the
three read-only checks for that line, and states what `-Verify` does and does not check.

The section 7.1 harness writes this file when given `-RecordPath`, so the record
is produced by the same run that passed the checks; it is not retyped by hand.

### 9.2 The aggregate algorithm

The aggregate is a SHA-256 over a byte-exact serialization, so two operators can
reproduce it:

1. **Row set.** One row per installed file: all 57 package paths, consumer
   relative, using `/` separators (no leading `./`).
2. **Row fields, in this order:** `path`, `bytes` (decimal, no padding), `lf`
   (decimal count of `0x0A` bytes), `sha256` (lowercase hex, 64 chars).
3. **Separators:** one TAB (`0x09`) between fields, one LF (`0x0A`) after the last
   field of each row, including the final row. No header, no trailing blank line,
   no spaces.
4. **Sort order:** paths in **ordinal** (byte-wise, case-sensitive) order —
   `[Array]::Sort($paths, [System.StringComparer]::Ordinal)` in PowerShell,
   `LC_ALL=C sort` in a POSIX shell. Culture-aware sorts are not acceptable: they
   order differently on different hosts.
5. **Encoding:** UTF-8 with no BOM. All paths are ASCII, so the serialization is
   stable.
6. **Aggregate:** SHA-256 of the concatenated serialization, lowercase hex,
   published with the row count and the serialization byte length so a mismatch is
   diagnosable by inspection; the console labels are `rows=57` and
   `serialized_bytes=7273` at the pin, while the saved record writes the same two
   numbers as `Rows: 57` and `serialized bytes: 7273` (section 9.1).
7. **Base value (commit `7563dc15c8bceb473ab129c534e312b9cc684ea2`):**
   `9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853` over
   **7,273** serialized bytes for **57** rows.

The section 7.1 harness computes this exact serialization and **compares it
fail-closed** with the base value above; it exits 31 on a row-count,
serialized-length or hash difference, and the check reports the row count,
serialized length and aggregate hash; it does not name an individual row.
A mismatch is a finding, not a rounding.

The arithmetic makes the length checkable: the 57 consumer-relative paths total 2,993 bytes and the 57 full 64-character digests total 3,648 bytes; adding the three TAB separators per row (171), one LF per row (57) and the decimal fields (404 characters across the bytes and lf columns) gives exactly 7,273.

## 10. Recording authority on the consumer route

### 10.1 Precedence

Highest first, applied in your product repository:

1. **A current direct human instruction in this session** for this exact action.
   Existing authorization stays effective and is transcribed rather than
   re-requested. **For a MANUAL-ONLY skill, the instruction is not sufficient by
   itself:** the exact skill name, reason, trigger, scope and date are transcribed
   into your own append-only register before invocation
   (`.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md:19-23`),
   or the skill is not invoked.
2. **An effectively ACTIVE consumer-local grant** — an `A-*` entry in
   `docs/project-state.md` whose allowed scope names the action, the exact path
   and the exact content hash, with its full lifecycle history considered.
3. **A trigger-scoped manual-only override** in your own append-only register —
   valid only for exactly the named MANUAL-ONLY skill, the named trigger, the
   current pin and the recorded scope; revoked or un-re-pinned means invalid
   (`.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md:23-27`).
4. **The skill default**: preview the exact path and byte-for-byte content, ask
   once, append only after the yes.
5. **Never**: a source-repository register entry. `AEGIS-APR-*` grants apply to
   `ModernNomad-98/Project-Aegis` and do not transfer to any other repository. A
   consumer that cites one is claiming authority it does not have.

### 10.2 Preservation and denial

- **Valid scoped-authority reuse is preserved.** A grant whose scope, path and
  content hash match is used without asking again, and the reasoning entry names
  the grant ID. Reuse never widens the wording.
- **Stale, revoked, consumed or superseded authority is denied — hard.** A later
  lifecycle event governs; revoking a successor never revives a predecessor;
  historical `ACTIVE` text is never sufficient.
- **Changed content is denied.** Any byte change between the previewed content and
  the write invalidates the authorization and needs a new preview and approval.
  Implementation authority is never inferred from scope, spec or design acceptance.
- **Grant verification is independent of the writer.** A grant is verified
  independently of the actor that writes the state file; the DECISION entry records
  the grant ID, the content hash compared, and that independent verification
  result. A writing agent may not verify its own grant and then cite its own
  verification. **Solo-consumer reading:** in a one-agent product repository the
  human's content-specific yes to that exact path and content is the check that
  stands in for independent verification - human confirmation, not a second
  independent agent - and the DECISION entry records it as human confirmation.
  An agent's self-verification is never recorded as one.
- **Missing owner, missing mode and malformed identity are stops, not
  defaults.** No owner record -> exit 41; an unstated or unrecognised install mode,
  or a missing owner authorization -> exit 43; no acceptable commit identity on the
  `agent-commit` route -> exit 42 (section 8). No covering grant -> stop and
  request one. No owning skill -> stop and name the install (section 4.2).

### 10.3 Two records, one domain split

The override register governs only manual-only triggers; `A-*` entries govern
everything else. Where they overlap, the later lifecycle event wins. That ordering
is this package's reading of two documents that do not address each other; if the
case is genuinely unclear, stop and ask rather than picking one.

### 10.4 What a consumer must never import

No file from `docs/approvals/`, no `AEGIS-APR-*` text, no source-repository
configuration, and no source-repository landmark or validator installation that
would make your product repository look like the library - specifically, do not
install the four landmarks P1 probes for, the source `scripts/` tree, or the
source repository's own configuration. The two startup files `AGENTS.md` and
`CLAUDE.md` **are** installed deliberately (section 2.2); this rule does not
exclude them. `docs/skills-catalog.md` is **not** installed by this package (the
advisor's catalog-missing fallback covers its absence); it remains one of the four
source-library landmarks P1 probes, and that is precisely why it is not installed. The package
contains no approval record of any kind; the copy never reads the register, and a
source-repository grant is never authority in your repository. The two install
scripts in `scripts/consumer-install/` are the procedure's own files: the two helper scripts are not installed into your product repository, so running or saving them does not import the source `scripts/` tree this rule forbids.

**Role-probe note.** The P1 probe is the four-marker version (consumer 0/4, source
4/4); the installed startup files refer to the same four landmarks and are copied
byte-identically from the pin. The package contains no approval record of any
kind.
## 11. Screenshot evidence: policy versus capture

Policy is a design act; capture is an action that creates new data about a real
screen. This package installs only the policy side.

| Side | Owner | What it may do | What it must not do |
| --- | --- | --- | --- |
| Policy | `screenshot-evidence-planner` (installed) | Decide which checkpoints are evidence-worthy, the deterministic naming convention, mandatory pre-storage masking (block-out, not blur), per-capture metadata, storage/retention/access, linkage to cases/PRs/closeout, capture-quality rules | Capture, store or delete any evidence (`SKILL.md:16, 58-102, 137`) |
| Execution — screen clickthrough | `clickthrough-test-engineer` — **MANUAL-ONLY**, not installed | Run the authorized clickthrough pass under the policy | Be auto-applied, chained, preloaded or simulated; be replaced by a paraphrased procedure (`.claude/skills/human-approval-boundary/references/consumer-manual-only-policy.md:11, 35`; planner Use-When 27-28 and hand-off stop condition 173-174) |
| Execution — browser/Playwright screenshot capture | `playwright-e2e-engineer` — **MANUAL-ONLY**, not installed | Capture the screenshot/Playwright artifacts the policy defines | Same prohibitions; it is a *different* owner from the clickthrough case, and each action needs that owner's own authority |

**Handoff rules.**

1. The policy is written first, as your own file, and a capture run must cite it.
2. Captures are never taken before masking exists, because "evidence is stored
   masked or not stored" (`screenshot-evidence-planner/SKILL.md:139-147`).
3. A capture request is answered with the exact MANUAL-ONLY skill name for that
   evidence type and the requirement that a human name it and that a trigger-scoped
   override be recorded first — or with a refusal.
4. The planner's own owner-question rule applies if checkpoints, storage or
   retention are undecided (`SKILL.md:65-71, 84-96`), and its answer sets policy
   only, never authorization to capture.

In J1 there is no UI slice, so the honest record is: **the planner is invoked for
the policy half only** — it produces the policy handoff (checkpoints, naming,
masking, retention) that AC-30 records — with **no captures in J1**; the capture
case is UNRUN with the exact remaining action (a human names the MANUAL-ONLY
executor for the evidence type and records the override). The 57-file set
therefore includes the planner as a policy dependency, not as a capture
dependency. The measured host has no Playwright runner and the
local GUI answers unauthenticated, so even outside J1 a capture claim would be
UNRUN until a runner exists or an authenticated context is supplied. That is never
a pass.

## 12. Limits, and how to report them

- **The package is complete for J1 only** (section 1.2). Anything else is a stop
  with the owning skill named, never an improvisation.
- **No machine enforcement of the semantic minimum.** A source test
  (`scripts/tests/test_validator.py`) now proves that the table and the executable
  array select the same rows, that each selected skill's allow-list closure
  (`SKILL.md` plus every `references/` file) is carried, and that removing either
  `scoped-approval-register` row from either selector fails deliberately. Nothing
  checks that the 21-skill list is still the right *minimum*; the derivation rule,
  the install checks and this disclosure are the mitigation. A future change to the
  package needs a new measurement, not a memory.
- **Some source-repo links do not resolve in your copy** (section 3), by design: rewriting them
  would change pinned bytes. The install record lists them.
- **One host is one host.** The measured acceptance evidence covers one PowerShell 7 on Windows
  machine, one slice and J1. **Linux: owner-reported MET on one Linux container** (owner exception
  18, 2026-12-06; one Ubuntu 24.04 container; the raw record and log are not in this repository —
  UNVERIFIED here; the exact harness and commands are not recorded). **macOS: UNKNOWN**
  (not run). No second-host claim follows.
- **Destination containment covers the inspected, quiescent tree.** The preflight
  refuses an existing reparse point on the target chain, a destination path or the
  install-record path (exit 23), but it cannot detect a process that replaces a
  checked directory between the check and the copy. A linked path is refused,
  never followed.
- **The solo-owner commit-identity policy is decided** (section 8.3): a solo owner
  may commit under their own identity; only agent-authored commits must use the
  documented repository-local agent identity. The gate's fail-closed check for
  agent commits is unchanged; the package still makes no consumer-readiness claim.
- **The install mode is an owner statement, not a verified identity.** The P2 gate
  requires an explicit mode and the owner's words and refuses an unclear answer,
  but it cannot prove who supplied them (section 1.3). It is a decision procedure
  with documented refusals, not a security boundary, and it never edits Git
  configuration.
- **The startup gate is behaviour, not a boundary** (section 1.3): it can be
  bypassed by anyone who chooses to, and its Windows lock lane is SKIP/UNRUN.
- **The install record is evidence of identity, not a signature or a tamper-proof
  seal.** The manifest and the per-file source pins come from the same checkout;
  the independent anchors are the pinned commit/tree and the published aggregate,
  which P8 compares fail-closed (section 7.1).
- **Report UNRUN as UNRUN.** A check that was skipped, blocked by host policy, or
  not applicable is recorded with its exact remaining action; it is never converted
  to a pass.

- **Consumer governance status is docs-only and proposed.** The merged governance controls (checker
  and revision-state store, freeze/snapshot evidence, review tooling) do not create a consumer status
  view and do not establish enforcement. T2 is open, T5 mounted coverage is UNKNOWN, T6 authenticated
  verdicts are UNVERIFIED/BLOCKED, and the plan-revision and review-head counters are displayed, not
  inferred. See [consumer-status-presentation-v1.md](consumer-status-presentation-v1.md).

If an installation or a later check fails, record the exact command, the exit code,
the message and the state it left behind. A failed or partial result is evidence; a
softened one is not.
