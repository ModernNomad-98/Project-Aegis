# Consumer install, verify, repair and upgrade lifecycle - v1 design

**Status:** design-first page for the **Consumer install / verify / repair / upgrade lifecycle** slice of the Aegis Maturity Package item **Consumer Packaging Manifest and Read-Only Verification** (plan row P-11; closure CL-15). **Base:** main `e99fa451cbd214a3155e07330436b3c87907e78a`, tree `f83e3153b6a107a38cae5f068b8c17690e084745`. **Scope:** this page plus new executable preservation tests. **It adds no verb, no installer code and no capability.** No install target is exercised by this slice, and the consumer install record remains **UNRUN**. **Docs revision (2026-11-13, P4a):** the phase-aware recovery wording in the reading key, section 4, section 6 and section 7 was clarified against the documented installer phases (pre-write refusal, partial-copy failure, post-copy record failure, retry, verification), and the starter-package citations in section 2 were changed from line numbers to section identifiers because that page gained a guided walkthrough. No installer, test, payload-pin or non-claim changed. **Semantic note:** this revision changes an earlier claim, not only wording — fail-closed no longer implies "target unchanged": a record-phase failure can occur after the complete package copy finishes, leaving the 53 package files and no receipt (section 6.4). State S4 can therefore be entered from a complete package copy. **Status note (2026-11-13):** section 6.4 now names the **P5 destination pre-checks** and the **P6 copy phase** separately, keeps the installer refusal codes distinct from the read-only verifier's findings exit 1, and scopes the section 7.3 preservation claim to **pre-existing** skill bytes/file set; the invariants asserted by the documented procedure remain in section 7.2. **Upgrade revision (2026-12-06, WS0-R2):** section 4 and the S5 row, section 5.4, OP-4, PI-15/PI-16, sections 6.2-6.4, 7.2-7.3, 9, 11, 12 and 13 now use a separate staged target and a verified activation/rollback contract. The installer's 20/22/31 refusals apply to the staged target; ordinary version differences are not upgrade refusals. The old receipt is compared before staging, edits are preserved, and the live installation changes only at activation. No executable change; every new operation remains UNRUN.

**Reading key.** *Role A* is the Project Aegis source library; *Role B* is a consumer/product repository that copies Aegis files into its workspace. **UNRUN** means not executed, with the exact remaining action named; it is never a pass. *Fail-closed* means the operation stops without attempting a repair. The target state a refusal leaves depends on its phase, and section 6 states it per refusal: a pre-write refusal leaves the target unchanged; a late failure (for example the `sh` probe after the package copy, exit 1, or the receipt write, exit 25) can occur after the 53 package files are written, leaving a complete package and no record (section 6.4). *Preservation invariant* is a property that must hold after every accepted, refused or interrupted operation; the section 7.3 claim is scoped to **pre-existing** skill bytes and the pre-existing skill file set. **Installer refusals** (20 foreign material or appeared-after declared file, 22 startup-file conflict, 31 byte drift - section 6.4) are distinct from the **read-only verifier's findings exit 1** (`CHANGED`/`ABSENT`/`UNRECOGNIZED`; it never writes).

## 1. Purpose and non-goals

The read-only verifier slice is merged (`docs/design/distributed-payload-manifest-v1.md`; `tools/distributed_payload/`). It answers "do these payload bytes match this manifest?" and deliberately does nothing else. The remaining lifecycle questions - what a consumer may install, what a refusal looks like, what happens when a run is interrupted, and how an install is upgraded - had no single design page. This page supplies it.

**In scope:** the lifecycle model (states and transitions), the accepted and refused path for each of install / verify / repair / upgrade, the preservation invariants that make skill loss impossible by construction, the negative and interruption cases, and executable tests for the cases the shipped code can actually decide.

**Out of scope, deliberately:**

- no installer, updater, repair or prune command is written or executed here;
- no consumer repository is chosen and no consumer install record is produced (that requires the owner target decision referenced by plan row P-11's route; closure CL-16 tracks the owner record);
- no change to the documented procedure's commands, checks or exit codes in `docs/consumer-starter-package.md` (the page was later edited by the 2026-11-13 docs batch to add a guided walkthrough; the procedure itself is unchanged and was read-only input to this slice);
- no claim about macOS or Linux behaviour, no CI wiring, and no approval, merge or delivery.

## 2. Verified starting state

Every row is a fact checked at the base commit, with its evidence. Rows marked *documentary* are claims read from a repository document that this slice did not execute.

| # | Fact | Evidence |
| --- | --- | --- |
| F1 | The payload tool has exactly three verbs: `build`, `verify`, `check-manifest`. There is no install, repair, upgrade, uninstall, prune, cleanup or approve verb, and an unknown verb exits 2. | `tools/distributed_payload/__main__.py:93-123`; asserted by `tests/test_manifest.py::test_a09_cli_exposes_only_three_verbs` and by N-2 below. |
| F2 | `verify` opens target files read-only, has no write/delete/move/rename/chmod operation against the target, and reports findings instead of repairing them. | `tools/distributed_payload/verify.py:3-13`, `:121-123`, `:168-321`; asserted by `tests/test_verify.py::test_i04_no_mutation_for_clean_and_findings_runs` and N-3/N-4 below. |
| F3 | The only report write is an explicit `--report-out` destination outside the target root and outside the declared package directories; it is written to a same-directory temporary file, fsynced, then renamed over the destination, and the temporary file is removed in a `finally` block. | `verify.py:126-165`; interruption cases I-1/I-2 below. |
| F4 | A manifest build refuses an output path inside the payload root and validates before writing; the manifest is not part of any target tree. | `__main__.py:30-38`, `:56-62`; `manifest.py:469-484`. |
| F5 | At the v1 base the repository shipped no installer, updater, repair or prune script at any path. In v2 the two **shipped install script** files (`install-mode.ps1`, `install-starter.ps1`) ship as files on main (OP-1); WS4 publishes their hashes on the starter page. | v1: filesystem search over the base tree for `install*` / `*install*.ps1` / `*install*.py` returned no hit; the only v1 install surface was the documented procedure in F6. v2: OP-1 in section 5.5; plan section 6 (WS4). |
| F6 | `docs/consumer-starter-package.md` *documents* a Windows PowerShell 7 install procedure (P0-P9): it writes exactly 53 files (20 skill directories / 41 skill-directory files, `AGENTS.md`, `CLAUDE.md`, the nine guides and the manifest) plus a consumer install record, and every check stops rather than warning and continuing. (documentary) | `docs/consumer-starter-package.md` section 7 (target scope and P0–P9). |
| F7 | That documented procedure's exit codes are: 1 prerequisite, 20 destination collision, 21 unsafe source, 22 startup-file conflict, 23 unsafe destination, 24 unusable record path, 25 record not written atomically, 30 closure/count/eval material, 31 pin or byte mismatch, 32 missing sibling dependency, 40 wrong repository role, 41 owner record missing, 42 commit identity missing/owner-matching on the agent-commit route, 43 install mode or authorization unstated/unrecognised. (documentary) | `docs/consumer-starter-package.md` section 7.2. |
| F8 | The documented v1->v2 transition re-runs the same procedure with a new record path: there is no updater, no downgrade engine and the old record is never replaced in place; an already-existing skill directory carrying foreign material is refused at 20 and a differing byte at 31, before any write. (documentary) | `docs/consumer-starter-package.md` sections 7.3 and 12 (limits). |
| F9 | The consumer install record is the consumer's own artifact, written by that documented procedure, with one row per installed file and a computed aggregate; this slice neither writes one nor runs the procedure. | `docs/consumer-starter-package.md` sections 7.1 and 9; plan row P-11 route ("actual consumer installation requires P-20 target decision"). |
| F10 | At the base commit, `docs/design/consumer-install-verify-repair-v1.md` does not exist (this page creates it); the closure re-derivation is in section 10. | Official closure form `captures/closures.ps1` CL-15; candidate-scoped re-derivation in section 10. |

## 3. Terms

| Term | Meaning in this page |
| --- | --- |
| **install** | Materialising the declared package files into a Role B target and writing a consumer install record. Documented (F6-F8), not executed in this slice. |
| **verify** | Read-only comparison of a target tree against a manifest; reports `ABSENT`, `CHANGED`, `CHANGED_TYPE`, `UNRECOGNIZED`. Implemented (F1-F3). |
| **repair** | Writing into the target to remove a finding (restoring a missing file, overwriting drifted bytes, deleting unrecognized content). **Not implemented in v1; refused by construction.** |
| **upgrade** | Moving from one package profile version to another. In v1 this is *only* a fresh install run with a new record path (F8); `verify` never performs it. |
| **consumer install record** | The receipt the documented procedure writes at a new path inside the consumer repository (default `docs/consumer-install-record.md`), recording mode, host, file set and aggregate (F9). |
| **skill loss** | Any removal, hiding, truncation, overwrite or unreadable replacement of a skill file, or a skill directory that stops being discoverable. |
| **preservation invariant** | A property that must be true after an accepted, refused or interrupted operation; each is numbered PI-n in section 7. |

## 4. Lifecycle model

States describe the *target*, not the caller's intent. Transitions are labelled with the operation that causes them and the authority it needs.

| State | Meaning |
| --- | --- |
| **S0 absent** | The target has none of the declared package files. |
| **S1 installed, unverified** | The declared files are present but no verify run has been recorded against this manifest. |
| **S2 verified clean** | A verify run over this target and manifest returned exit 0 (a findings state, not an approval). |
| **S3 verified with findings** | A verify run returned exit 1; findings are reported and nothing was repaired. |
| **S4 refused / blocked** | The last operation was refused (wrong role, unsafe path, unusable record, identity, etc.) and stopped without repair. Pre-write refusals leave the target unchanged; late failures in the documented procedure can occur after the package copy and are stated per code in section 6.2 and section 6.4. |
| **S5 upgraded** | A new profile version was installed in a separate staged target, verified as the stage-install commit, and activated by fast-forward; the old branch, commit and receipt are retained. The old receipt is byte-unchanged. |

Transitions:

| From -> to | Operation | Authority required |
| --- | --- | --- |
| S0 -> S1 | install (documented procedure) | Owner-stated mode + owner authorization + identity rules (F6-F8); **not exercised here** |
| S1 -> S1 | install rerun with an existing record (`-AllowExistingRecord`) | operator-attested identical rerun; the record is left unchanged and its contents are not re-read (F7, code 25/24 semantics) |
| S1/S3 -> S2 | verify (clean) | none beyond running the read-only verifier |
| S1/S2 -> S3 | verify (findings) | none; findings are not repaired |
| S2/S3 -> S4 | any refused operation | the refusal itself; scope per sections 5.4, 6.2, 6.3 and 6.4 (pre-write refusals leave the target unchanged; late record-phase failures can follow a complete package copy; upgrade preflight and activation refusals leave the live installation unchanged) |
| S1..S3 -> S5 | upgrade = separate staged target + verified activation in section 5.4 (v1's fresh install with a new record remains the initial-install path) | a new owner authorization for the transition; the stage is a new branch, not the live tree |
| S3 -> S2 | *not available in v1* | would require repair, which v1 refuses; the accepted remedy is a fresh install run (S5) with conflict checks |
| any -> any | crash / interruption | no transition is claimed; section 9 states the crash windows |

**Verify never changes lifecycle state.** It is an observation: a clean run is exit 0 and a findings run is exit 1, and both leave the target byte-identical (F2, N-3). Only the documented install procedure creates S1/S5: it writes package bytes in the **staged target** for an upgrade, and a verified fast-forward creates S5 in the live installation (section 5.4); for an initial install it creates S1 directly. `verify` never writes and never activates.

## 5. Accepted paths

### 5.1 Verify - accepted and implemented

Preconditions: a valid manifest (schema `aegis.distributed-payload-manifest/1`); an existing target directory; a target path chain with no symlink/reparse point; if `--report-out` is used, a regular-file destination outside the target root and outside the declared package directories.

Accepted outcome: exit 0 when every declared entry matches on `bytes`, `lf`, `sha256_raw` and `sha256_normalized`, and no content inside declared package directories is undeclared. Exit 1 is likewise an *accepted run* - it reports findings; it is never a repair and never an approval (F1-F3). The report carries no `approved`, `qualified` or verdict field (`tests/test_verify.py::test_a22_no_authority_artifact_in_output`).

### 5.2 Install - accepted path, documented and not exercised here

Preconditions follow the documented procedure (F6-F8): a Role B target (P1 must not see all four source-package landmarks); an explicit `-Mode` and the owner's exact authorizing words; a valid owner record and, on the `agent-commit` route, a parsable non-owner effective author and committer; a pinned source clone; a new record path that is a regular-file destination outside the package outputs and inside the target.

Accepted outcome: exit 0, the 53 declared files present, the consumer install record written at the chosen new path. **This slice does not run that procedure and does not produce that record** (section 11).

**D1 hash gap (recorded, not closed here).** The current `install-starter.ps1` block on `docs/consumer-starter-package.md` is **515 LF / 30,269 B / sha256 `aac291178889db1f9ad7357bec7f0066a0f2f07e19228e71e4350f270f56d2d8`**. No published hash on that page matches it: the published harness hashes are for older versions - **19,076 B / 321 LF** (line 1634) and **21,977 B / 385 LF** (line 1663). Therefore D1 condition (1), "runs the published script unchanged", **cannot be checked** until WS4 publishes a hash for the current block. This design does not claim the condition is enforceable, and no published hash fixes the current script.

### 5.3 Repair - no accepted path in v1

Repair is not implemented anywhere in the repository (F1, F5). The verifier reports a finding and stops (F2); its own output says `repair: none` (`__main__.py:83`). There is no accepted repair path, no `--fix`, no `--force` and no implicit repair on a findings run.

The accepted remedy for S3 is **not** repair. A consumer-side decision can restore a missing file from the pinned source inventory or remove content they no longer want. A fresh install run is **not a general repair**: it refuses byte drift (31) and foreign or unrecognized material (20) instead of overwriting or deleting it, so by itself it cannot resolve every CHANGED or UNRECOGNIZED finding (F8). Adding a repair verb would require its own reviewed design, because it would be the first **repair** capability: the section 5.5 operations already write into consumer targets, so repair would not be the first operation to write there.

### 5.4 Upgrade — separate staged target, verified activation, recovery

The v2 upgrade path replaces both the v1 rule that upgrade is only a fresh install with a new record (F8) and the v2-draft rule that the installer replaces bytes in the live installation. **The live installation is never the install target.** The upgrade runs in this order:

1. **Compare the live installation with its old receipt.** Read the old receipt and verify the live installation is **byte-identical to its own record**; recompute every row (path, bytes, LF, sha256) and the aggregate from the live files, and hash the old receipt itself. The old receipt is evidence of identity, not a signature or a tamper-proof seal (starter page section 12); a consistent alteration of the receipt and the live files is outside this comparison and remains operator-attested. Any difference, absence, non-file, or file inside a declared package directory that the old receipt does not list is **drift**: stop before staging and name the path and reason. A drifted, missing, foreign or truncated file is **preserved, never overwritten**, deleted or repaired. A clean comparison is the precondition for the rest of this section. The live installation must also be a git worktree tracked at the pre-upgrade commit with a clean worktree; a dirty or untracked live worktree stops the upgrade before staging.
2. **Create the separate staged target.** Create a new branch from the live installation's pre-upgrade commit and check it out in a **separate worktree** (the *staged target*). In that worktree only, remove the old declared package paths in a **stage-clear commit**. The new package must declare every path the old receipt lists; a package that drops a pre-existing package path is a **profile shrink** and is refused by name (a smaller profile needs a separate owner decision). The live worktree and its branch are not changed by this step. Both this step and step 1 require the live installation to be tracked and clean at the pre-upgrade commit.
3. **Install and write the new receipt in the staged target.** Run the documented install (P5-P9) with the new pinned source and a **new** record path. The destinations are empty after the stage-clear commit, so the installer's 20/22/31 refusals compare only stage-local content with the new source. **Ordinary version differences are not refusals**: the old-version bytes were removed in the stage-clear commit, not overwritten in the live tree. The old receipt stays where it is and is not edited. After P5-P9, commit the installed declared package paths and the new receipt on the staged branch as the **stage-install commit**; that commit is the staged content verification and activation use.
4. **Verify the staged target before activation.** Read-only verify must show every new package path present and byte-identical, the new receipt's rows and aggregate equal to the staged files, and the **stage-install commit's tree** to differ from the pre-upgrade commit only in the declared package paths and the new record path. The stage worktree must have HEAD at the stage-install commit and be clean; otherwise stop. Any finding stops the upgrade; the live installation is unchanged. The staged target is disposable and is never activated from a failed or partial copy.
5. **Activate by fast-forward, only after verification.** Activation requires: the live branch still at the pre-upgrade commit; no uncommitted change or untracked file under a declared package path or at the new record path; the old receipt byte-identical to its preflight hash; stage verification clean. Record the pre-upgrade commit under a retained ref, then activate by fast-forward of the live branch to the **stage-install commit**. Activation copies no package file with the installer; the new package is already committed in that commit. The old branch head, old commit and old receipt remain reachable, and the old receipt is byte-unchanged.
6. **Verify after activation, or recover.** Re-run read-only verify against the new receipt and manifest. If it does not pass, roll back to the pre-upgrade commit by restoring the old declared package paths from the retained ref, deleting the new record path and every path present only in the stage-install commit, and returning the branch ref to the pre-upgrade commit (or, if later commits exist, revert the activation); never a whole-worktree reset, so preserved uncommitted non-package consumer edits survive. Then verify the live installation against the old receipt before reporting. A rollback never edits a package file by hand.

**Interruption and recovery.** Before activation the live installation is untouched: a failed or interrupted stage is discarded and retried; it is never resumed into the live tree. If activation itself is interrupted, the live branch ref is at the pre-upgrade commit or the stage-install commit, and the worktree may be partially updated by git; do not run the installer. On rollback, restore the old declared package paths from the retained ref and delete the new record path and every path present only in the stage-install commit, or complete the fast-forward to the stage-install commit; then verify the old receipt on rollback or the new receipt on completion; never a whole-worktree reset. If post-activation verification fails, roll back as in step 6. If the stage branch has moved, or the live branch has moved after stage creation, do not activate: re-create the stage from the current live commit and re-verify. The old install is the recovery point in every case.

### 5.5 New operations (v2): what each may write

The four v2 operations below are documented contracts, not executable code in this slice. Each answers the four questions this page has required since section 12: what it may write, how it proves it is not destroying consumer content, how it behaves on an interrupted write, and how it preserves unrecognized content.

| Operation | May write | If interrupted | Unrecognized content | How it proves it does not destroy consumer content |
| --- | --- | --- | --- | --- |
| **OP-1** | Shipped install scripts as files on main (`install-mode.ps1`, `install-starter.ps1`). **May write:** only the declared 53 package paths and a new record path, as today. | The documented section 6.4 phase truth applies unchanged: a partial copy is possible, and a retry refuses, never resumes. | Refused at 20, never adopted or deleted. | The WS4 file-equals-page test proves the shipped file and the page text are identical. The *published hash* fixes the bytes only once WS4 publishes one for the current block; it has not done so (section 5.2 records the 515 LF / 30,269 B / `aac29117...` block and the older 321-LF/385-LF published hashes), so D1 condition (1) cannot be checked yet. |
| **OP-2** | Read-only verify mode (re-runs the P8 checks). **May write:** nothing - no package file, no record, no report inside the target. | Nothing to leave behind. | Reported, never deleted. | A before/after hash of the whole target is equal (plan:128: "hash before equals hash after"). |
| **OP-3** | Local add-a-skill step (WS5, not WS4). **May write:** only the new skill's declared directory and a **new** install record at a **new** path that lists the full installed set; the existing record is never edited in place. | The new record is either absent or complete - PI-10's unique temp file, fsync and rename, temp removed in a `finally` - so no partial record is readable; the existing record stays byte-unchanged (PI-11); a partially copied skill directory is refused and **named** by the next run, never resumed. | A pre-existing directory or foreign file at the destination is refused (20), never merged or overwritten. | The new record carries bytes/LF/sha256 per file plus an aggregate; the old record is compared before and after and must be byte-identical; PI-10 makes a partial record unreachable. This is the PI-10/PI-11 consistency statement: **new record, atomic create-new, old record retained - never an in-place update.** |
| **OP-4** | Upgrade step for existing installs (separate staged target). **May write:** only the separate staged target: the stage-clear commit removes the old declared package paths in that target, the documented install writes the new declared package paths and a **new** record path, and no live path is written; the installed paths and the new record are committed on the staged branch as the **stage-install commit**. The live installation changes only at activation, by a fast-forward to that commit after verification (section 5.4). | **If interrupted:** the live installation and old receipt are untouched; a partial stage is discarded and retried, never resumed into the live tree. An interrupted activation is repaired by restoring the old declared package paths from the retained ref and deleting the new record path and every path present only in the stage-install commit (or completed by fast-forwarding to the stage-install commit), never a whole-worktree reset; recovery is section 5.4. | **Unrecognized content:** drift, a file the old receipt does not list, or a package that drops a pre-existing path stops the upgrade and is named; nothing is adopted or deleted. | **Proves:** the old receipt comparison (per-file and aggregate), the read-only verification of the stage-install commit's tree, the stage diff restricted to declared package paths plus the new record, and the post-activation verify; old branch, commit and record retained (PI-15/PI-16). |

**OP-1 refusal and UNRUN status.** OP-1 refuses at the installer's documented codes - 20, 22, 31 and the rest of section 6.2 - and this design does not execute the shipped files. It is **UNRUN**: no install target is exercised by this design, which is a document; WS4's file-equals-page test and hash publication are the proof actions.

**OP-2 refusal and UNRUN status.** OP-2 refuses invalid manifests and unsafe targets at exit 2 and reports findings at exit 1; it never writes. It is **UNRUN** here: WS4 runs the read-only verify mode against a target and records the before/after hash.

**OP-3 refusal and UNRUN status.** OP-3 refuses a pre-existing directory or foreign file at 20, a differing startup file at 22 and a differing skill byte at 31; it never merges, never overwrites and never edits the existing record. It is **UNRUN**: WS5 runs the add-a-skill step against a populated target and records the new/old record comparison.

**OP-4 refusal and UNRUN status.** OP-4 stops and names the first drifted, missing, foreign, profile-shrink or stage-verification failure; nothing is activated. It is **UNRUN**: WS5 runs the staged install, stage-install commit, stage verification, activation and rollback against an existing install and records the old-receipt comparison, stage hash, pre-upgrade commit, activation head and recovery result.

## 6. Refused paths

Refusals are the lifecycle's safety surface: each one is fail-closed — it stops and does not repair — and each leaves the state stated in its row. Most refusals are pre-write and leave the target unchanged; the record-phase exceptions are stated in section 6.2 and section 6.4.

### 6.1 Verify refusals (implemented, measured by N-3/N-6/N-7/N-9)

| Refusal | Observable | What stays unchanged |
| --- | --- | --- |
| Manifest unreadable, not JSON, unsupported schema, unknown/missing field, bad digest, unsafe path, duplicate, dependency error, manifest self-reference | `ManifestError`; CLI exit 2 | target bytes, and (with `--report-out`) no report is written |
| Target missing or not a directory | `ManifestError` (`target_missing` / `target_not_directory`); exit 2 | nothing is created |
| Target path chain contains a symlink/reparse point | `ManifestError` (`unsafe_target`); exit 2 | nothing is read through the link, nothing written |
| An entry's path component is a reparse point | finding `CHANGED_TYPE` and exit 1; the link is never followed | the link and its target are untouched |
| `--report-out` inside the target root, inside a declared package directory, equal to the manifest, an existing non-file, or under a missing parent | `ManifestError` (`unsafe_report_path`); exit 2 | no report, no overwrite of any skill or manifest byte |

### 6.2 Install refusals (documentary, F6-F8; not exercised here)

| Code | Refusal | Preservation effect stated by the document |
| --- | --- | --- |
| 1 | Prerequisite failure (no usable shell, missing source/target) | nothing written; the documented shell probe at the end of P8 is the one case stated as occurring after the 53 files are written, with no record |
| 20 | Destination collision: foreign material in a destination skill directory; a differing or non-file guide/manifest leaf; or a regular file at a destination parent path (P5 preflight), plus a P6 copy-time file that appeared after P5 and differs | the exact destination; P5 forms are refused before any write and nothing is overwritten; the P6 form can follow a partial copy (see section 6.4) |
| 21 | Unsafe or missing source path | nothing written |
| 22 | Startup-file conflict (`AGENTS.md`/`CLAUDE.md` differ) | existing bytes unchanged |
| 23 | Unsafe destination path (junction/symlink/reparse point) | refused before any package or record write; a link swapped in later is still refused at 23 and no record is written |
| 24 | Record path cannot be used (exists, non-file, overlaps a package output, appeared after preflight) | refused before any package or record write; no new record |
| 25 | Record could not be written atomically | the unique temp file is removed; no partial receipt is readable; the message states the 53 package files are already written |
| 30 | Closure, count or eval-material failure | stops before/at the check; no repair |
| 31 | Pin or byte mismatch (including CRLF) | the exact file; existing bytes unchanged |
| 32 | Missing sibling dependency | the installed skill and the absent sibling; nothing written |
| 40 | Wrong repository role (all four source-package landmarks present) | nothing written |
| 41 | Owner record missing or incomplete | nothing written |
| 42 | Commit identity missing/owner-matching on the `agent-commit` route | nothing written |
| 43 | Install mode or owner authorization unstated, empty or unrecognised | nothing written; no package file copied |

> **Staged upgrade and the refusal codes.** The 20/22/31 codes in section 6.2 are installer refusals against the target the installer is writing. In the upgrade path that target is the **staged target** after the stage-clear commit, not the live installation. The stage destinations are empty of old package bytes, so ordinary version differences are not refusals; 20 still catches foreign material or a file that appears during the stage copy, 22 still catches a differing startup file in the stage, and 31 still catches a differing stage-local skill file. The live installation is read for the old-receipt comparison and is never a P5/P6 target.

### 6.3 Repair and upgrade refusals

| Attempt | Refusal | Evidence |
| --- | --- | --- |
| `install`, `repair`, `upgrade`, `uninstall`, `prune`, `cleanup`, `approve` as a payload-tool verb | argparse rejects the choice; exit 2; nothing is written anywhere | F1; N-2 |
| Verify with an expectation that a missing file be restored | the file is reported `ABSENT` and is not created | F2; N-4 |
| Verify with an expectation that drifted bytes be rewritten | the entry is reported `CHANGED`; drifted bytes remain | F2; N-4 |
| Verify with an expectation that unrecognized content be deleted | `UNRECOGNIZED` is reported and the bytes remain | F2; N-4 |
| Upgrade of a v1 target to a v2 manifest by running `verify` | the v2-only entries are reported `ABSENT`; no directory or file is created | N-5 |
| Upgrade with an existing record path | documented exit 24 before any package or record write | F7/F8 (documentary) |
| Old receipt missing, malformed, or its aggregate does not match its rows | stop before staging; the live installation is unchanged | the old receipt is the only baseline; no stage without it |
| Drift: a declared package file differs from, is absent from, or is not listed by the old receipt; or a non-file appears at a declared path | stop before staging; name the path and reason; preserve the bytes; no overwrite, delete or repair | consumer edits and foreign content are never destroyed |
| Profile shrink: the new package does not declare a path the old receipt lists | refuse by name; the live installation is unchanged | removing an installed skill needs a separate owner decision |
| Stage install or stage verification fails | discard the stage; the live installation and old receipt are unchanged | a partial stage is never activated |
| Activation precondition fails (live branch moved; dirty package path or new record path) | refuse; live installation unchanged; re-create the stage from the current live commit and re-run the old-receipt comparison | no activation from a stale stage |
| Old receipt changed after preflight | stop and investigate; do not re-stage or activate; live installation unchanged | a changed receipt is evidence of drift; re-staging would hide it |
| Activation is interrupted | restore the old declared package paths from the retained ref and delete the new record path and every path present only in the stage-install commit (or complete the fast-forward to the stage-install commit); verify the applicable receipt | branch ref at the old or stage-install commit; preserved non-package edits untouched; never a whole-worktree reset; no installer copy |
| Post-activation verification fails | restore the old declared package paths from the retained ref, delete the new record path and every path present only in the stage-install commit, and return the branch ref to the pre-upgrade commit, or revert the activation if later commits exist; verify the old receipt; never a whole-worktree reset | the old install is the recovery point |

### 6.4 Phase truth for the documented install

The documented install is phased, and "refused" does not by itself mean "nothing was written". The phases below are the documented ones; the exit codes are the procedure's own (section 6.2; `docs/consumer-starter-package.md` sections 7.1–7.2). The copy has two documented steps: **P5 destination pre-checks** run before any package file is copied, then **P6 copy** copies the declared files. **Installer refusal codes are distinct from the read-only verifier's findings exit 1:** **20** has **four P5 preflight forms** — foreign material inside a declared package directory; a differing guide/manifest leaf; a non-file at a guide/manifest leaf; and a regular file at a destination parent path — all refused before any write, plus **one P6 copy-time form**: a declared file that appeared after P5 and differs at copy time, which can follow a partial copy (see the note below); **22** = startup-file conflict (`AGENTS.md`/`CLAUDE.md` differ) and applies **only** to those startup files; **31** = a declared **non-startup skill file** differs from the pinned source (byte drift) in the P5 pre-checks. A differing **guide or manifest** is refused as **20**, not 31. **Precedence: for the startup files `AGENTS.md`/`CLAUDE.md` in the P5 pre-checks, 22 takes precedence over 31.** The verifier's exit 1 reports `CHANGED`/`ABSENT`/`UNRECOGNIZED` findings and never writes; the two must not be conflated. Row-level claims about the documented procedure are documentary here (the procedure was read, not executed in this slice); the record-phase race claims (23/24 after the containment walk) are **UNRUN**.

> **Staged-upgrade phase difference.** In the upgrade path the P5-P9 phases run only in the **staged target** (section 5.4), after the stage-clear commit. The live installation is read for the old-receipt comparison and is not a P5/P6 target. A P6 interruption in the stage can leave a truncated newly copied file **in the stage**; that stage fails verification and is discarded, and it is never activated. The live installation is never partially copied by the installer, because activation is a git fast-forward to the verified **stage-install commit** after stage verification, not P6. An interrupted fast-forward can leave a partially updated worktree, which section 5.4 recovers without the installer.

| Phase | What may already exist | Refusals in this phase | What the document states | Retry / recovery |
| --- | --- | --- | --- | --- |
| P5 destination pre-checks and before-write refusal (before any write) | pre-existing files at declared destinations; nothing from this run | 1 (missing source/target), **20** (collision: foreign material in a skill directory, a differing/non-file guide or manifest leaf, or a regular file at a destination parent path inside a declared package directory), **22** (a pre-existing `AGENTS.md`/`CLAUDE.md` differs; **precedence over 31**), **31** (a pre-existing declared non-startup skill file differs from the pinned source; a differing guide/manifest is 20), 21, 23 (containment walk), 24 (preflight), 30, 32, 40, 41, 42, 43 | **Before-write refusal guarantee:** these checks run before any package or record write, so a refusal here leaves the target unchanged (no partial package copy) | fix the named condition and re-run; identical files already present are skipped; 22/31 are refused, never overwritten (22 takes precedence for the startup files). These are installer refusals, not the verifier's findings exit 1 |
| P6 copy phase | **A partial package copy is possible:** some of the 53 declared files may already be copied; an interrupted copy may leave a **newly copied file truncated** (documentary/UNRUN; `docs/consumer-starter-package.md` section 7.1) | **Copy-time refusals:** a **declared non-startup file that appeared after P5** and differs at copy time is refused **20**; a **startup file** (`AGENTS.md`/`CLAUDE.md`) that appeared after P5 and differs is refused **22**. A crash mid-copy is not itself a refusal | no deletion, move, rename or in-place overwrite of an existing file occurs; complete identical files are skipped. The page does not claim per-file atomic replacement across a power loss | re-run the same procedure: complete identical files are skipped, and the retry's **P5 destination pre-checks** detect a truncated or differing declared file and refuse it — **20** for a differing guide/manifest, **31** for a differing non-startup skill file, **22** for `AGENTS.md`/`CLAUDE.md` — never resuming it. The remedy is for the consumer to remove the truncated file or restore its correct bytes from the pinned source, then re-run. |
| Post-copy, record phase (P9) | the 53 package files (the package copy is complete) | 1 (the end-of-P8 `sh` probe), 23 (a reparse point that appeared at the record leaf after the walk), 24 (a record file that appeared after the preflight), 25 (atomic record write failed) — the 23/24 race claims are documentary and UNRUN (`docs/consumer-starter-package.md` sections 7.1–7.2) | the message states that the package copy is complete and no record was written | the package copy is complete and **no receipt exists**. Fix the named condition first: for 23, remove/replace the link at the record leaf; for 24, use a different, nonexistent record path (or deliberately reuse an existing identical record with `-AllowExistingRecord` only when that is what you intend). Then re-run to write the record. This is not a partial install |
| Verification (read-only) | whatever the target holds | verify exits 1 for findings; it never refuses by writing | verify reports `ABSENT` / `CHANGED` / `UNRECOGNIZED` and repairs nothing | verification never changes state; the accepted remedy is a consumer-side decision to restore or remove files from the pinned source inventory. A fresh install run refuses drift and foreign material rather than repairing them, and no invented repair/uninstall/update command exists |

**Note on code 20.** 20 has **four P5 preflight forms** — foreign material inside a declared package directory, a differing guide/manifest leaf, a non-file at a guide/manifest leaf, and a regular file at a destination parent path — all refused before any write, plus **one P6 copy-time form**: a declared file that appeared after P5 and differs at copy time, which can follow a partial copy of earlier rows (a startup file in that position is 22). These require the consumer's decision; they are not the verifier's findings exit 1.

Two consequences, stated so they are not overread:

- **A refusal is not automatically "target unchanged".** Only the pre-write phase has that property. A post-copy record failure leaves 53 valid package files and no receipt, and the documented message says so (section 6.2, code 25); the same scope applies to late 23/24 failures.
- **There is no repair, uninstall or update verb, and this page invents none.** Re-running skips **complete identical files**; a **truncated newly-copied file** is detected by the retry's **P5 destination pre-checks** as a differing declared file and refused (**20** for a guide/manifest; **31** for a skill file; **22** for `AGENTS.md`/`CLAUDE.md`, which takes precedence), never resumed - remove it or restore its correct bytes from the pinned source, then re-run. A **pre-existing differing declared file** is likewise refused (20 for a guide/manifest; 31 for a skill file; startup 22) and **never overwritten**; restoring or removing it is a consumer-side decision, not repair, and foreign material (20) requires the consumer's decision. An upgrade is the verified-replace path in section 5.4 (a fresh install with a new record path in v1); a findings run is evidence, never a fix. A fresh install run is not a general repair for CHANGED or UNRECOGNIZED findings (section 5.3).

## 7. Preservation invariants

### 7.1 Enforced by shipped code (measurable here)

- **PI-1 (no destructive operation in the verifier).** `verify.py` contains no `os.remove`, `os.unlink`, `os.rename`, `os.chmod`, `shutil` or `rmtree` operation against the target (F2; also asserted by the pre-existing test suite). The only `Path.replace` is the report temp-file rename outside the target (F3).
- **PI-2 (read-only target access).** Every target file is opened `"rb"` (`verify.py:121-123`); no target file is opened for writing, and no directory is created inside the target.
- **PI-3 (findings are observations).** A findings run leaves the target byte-identical; `UNRECOGNIZED` content is reported, never adopted, never deleted (`verify.py:252-290`; N-3/N-4).
- **PI-4 (declared scope only).** The verifier never claims ownership of the whole target: unrecognized scanning is confined to declared package directories, and content outside them is ignored (`verify.py:252-255`; pre-existing test `test_a16`).
- **PI-5 (report cannot overwrite a skill or the manifest).** `--report-out` is refused inside the target root, inside a declared package directory, at the manifest path, at an existing non-file, or under a missing parent (F3; N-6).
- **PI-6 (no partial record).** A report write goes to a unique same-directory temp file, is fsynced, then renamed; the temp is removed in a `finally` block, so an interruption leaves either no report or the previous complete report - never a partially written one (F3; I-1/I-2).
- **PI-7 (fail-closed refusal).** Every verify refusal occurs before any write; invalid input is rejected before target bytes are read beyond containment preflight (F2, F3; N-7/N-9).
- **PI-8 (no new write surface).** This design adds no verb, no flag and no code path that writes to a target. The design page and tests are the only additions (section 12).

### 7.2 Asserted by the documented install procedure (documentary; UNRUN here)

- **PI-9 (additive copy).** The procedure copies declared files into the target and refuses every conflict rather than overwriting: destination collision (20: foreign material, a differing/non-file guide or manifest, a regular file at a parent path), startup-file conflict (22), skill byte drift (31), unsafe destination (23). It does not move, rename or delete **pre-existing** skill bytes (F6-F8). Pre-write refusals leave the target unchanged; the record-phase failures in section 6.4 can follow a completed package copy and are stated by their codes.
- **PI-10 (atomic receipt).** The install record is written create-new and atomically; on failure the temp file is removed and no partial receipt remains (25). An existing record is left unchanged, and its contents are not re-read (24 semantics) (F7).
- **PI-11 (record retention on upgrade).** A v1->v2 transition uses a new record path; the previous record is retained byte-unchanged, and the transition requires its own authorization (F8).
- **PI-12 (shipped install scripts as files).** The two shipped install script files on main are the source the page text describes: OP-1 writes only the declared package paths and a new record path through the documented install, and never writes outside them. It is **UNRUN** here; the WS4 file-equals-page test and hash publication are its proof.
- **PI-13 (read-only verify mode).** OP-2 writes nothing - no package file, no record, no report inside the target - and leaves the target's before/after hash equal. It is **UNRUN** here.
- **PI-14 (local add-a-skill step).** OP-3 writes only the new skill's declared directory and a new record at a new path; it never edits the existing record in place and never merges or overwrites foreign content. The new record is atomic (PI-10) and the old record is byte-unchanged (PI-11). It is **UNRUN** here.
- **PI-15 (staged upgrade).** OP-4 writes only the separate staged target, commits the installed paths and the new record as the **stage-install commit**, and keeps the live installation and old receipt byte-unchanged until a verified fast-forward activation to that commit. Activation is refused on drift, a profile shrink, a moved branch, a dirty package path or a changed old receipt. The old branch, commit and receipt are retained for rollback. It is **UNRUN** here.
- **PI-16 (activation and recovery).** Activation is a git fast-forward from the pre-upgrade commit to the verified stage-install commit, not a package copy. If activation is interrupted, the old declared package paths are restored from the retained ref, the new record path and every path present only in the stage-install commit are deleted (or the fast-forward is completed), and the applicable receipt is verified; if post-activation verification fails, the same path-scoped rollback returns the branch ref to the pre-upgrade commit (or reverts the activation if later commits exist). Never a whole-worktree reset; no package file is hand-edited. It is **UNRUN** here.

### 7.3 Why loss of pre-existing skill bytes is not reachable by construction

To lose a skill, some operation must delete, move, rename, truncate, hide or overwrite a skill file, or make its directory undiscoverable. Enumerate every write surface in the shipped package and the documented procedure:

1. **`build`** writes one manifest file at the operator-named `--out` and refuses a destination inside the payload root (`__main__.py:30-38`; F4). The guard constrains only the payload root and knows nothing about consumer trees: a consumer file - a skill file included - named directly as `--out` would be replaced. That direct call is an operator command outside the documented procedure (the first limit below), and the documented procedure never calls `build` against a consumer tree.
2. **`verify`** writes nothing unless `--report-out` names a destination; that destination is refused inside the target and inside package directories, and it is written atomically outside the target (F3, PI-5/PI-6).
3. **`check-manifest`** writes nothing; it prints a detached identity (F1).
4. **The documented install procedure** copies declared files only, refuses its conflict classes (most before any write; the record-phase checks in section 6.4 can fire after the copy), and writes its record at a new path with create-new atomic semantics (F6-F8, PI-9/PI-10).
5. **No other verb, script or flag outside the enumerated write surfaces** - `build`, `verify`, `check-manifest`, the documented install, and the section 5.5 operations - writes into a consumer tree (F1, F5). The two install scripts are v2 files that write into a consumer tree only through the documented install; the read-only verify mode writes nothing.

Before activation, the installer writes only the separate staged target and no enumerated operation deletes, prunes, moves, renames or performs an installer copy over a pre-existing skill file in the live installation. Activation replaces the declared package paths with the verified stage-install tree after the old-receipt comparison, and a pre-existing file that differs from the old receipt is drift and stops the upgrade before staging; the old bytes remain in the pre-upgrade commit and the old receipt. The installer refusals (20 foreign material or appeared-after declared file, 22 startup-file conflict, 23 unsafe destination, 31 byte drift - section 6.4; not the verifier's findings exit 1) remain the pre-write checks **in the stage**. The copy is additive in the staged target; an interrupted P6 copy may leave a **truncated newly-copied declared file** (the page does not claim per-file atomic replacement across a power loss; that truncated-file possibility is **documentary/UNRUN** - this slice did not test truncation), which the retry's P5 destination pre-checks detect and **refuse, never overwriting it** (**31**; **22** for the startup files), never resuming it; the remedy is for the consumer to remove the truncated file or restore its correct bytes from the pinned source, then re-run. A **pre-existing differing file** is refused the same way and is **never overwritten**; restoring or removing it is a consumer-side decision, not repair. The only non-additive write (the receipt) is documented as create-new and atomic (PI-10). Therefore, within the enumerated surfaces and the staged activation, **no skill loss is possible by construction** for pre-existing skill bytes in the live installation. The old branch, old commit and old receipt are retained, so the pre-existing bytes remain recoverable. This covers unintended loss; the intended version replacement at activation is recoverable from the old commit. N-2/N-4/N-5/N-6/N-10 exercise the refusal and interruption paths and assert **pre-existing** skill bytes and the **pre-existing** skill file set are unchanged; I-1/I-2 exercise the receipt write.

**Limits of that claim (stated so it is not overread):**

- It covers the shipped package, the documented procedure, the section 5.5 operations and the staged upgrade/activation. It says nothing about a third-party tool, an operator command run outside the procedure, a filesystem failure, or an OS-level deletion.
- The install procedure itself is **UNRUN** in this slice, so PI-9/PI-10/PI-11 are documentary invariants, not measured ones; the staged install, activation and recovery are UNRUN, and PI-15/PI-16 are documentary. Only the verifier invariants (PI-1..PI-8) are executable and were executed here.
- "No skill loss" is not "no skill drift": drift is detectable by the read-only verifier (findings exit 1, distinct from the installer refusals 22/31) but is not repaired, and the design intentionally does not claim a repair capability.
- The no-skill-loss scope is **pre-existing skill bytes in the live installation**: a partial P6 copy can exist only in the disposable stage, which is never activated; a package that drops a pre-existing path is refused, not silently applied; no per-file write atomicity is claimed for the staged copy, and the live tree changes only by the verified activation.

## 8. Negative cases (executable)

These cases are implemented in the new module `tools/distributed_payload/tests/test_install_lifecycle.py` with fixtures under `tools/distributed_payload/tests/fixtures/lifecycle/`. Every target is materialised in a unique temporary directory; no repository file is written and no install target is touched. The last row (H-1) is a harness regression, not a lifecycle case: it keeps the executable suite from writing into the repository.

| ID | Case | Expected | Test |
| --- | --- | --- | --- |
| N-1 | The design page states the accepted paths, refused paths, preservation invariants, negative and interruption cases, and the UNRUN install record | page exists and carries the required contract terms | `test_n01_design_page_states_the_lifecycle_contract` |
| N-2 | Each lifecycle verb (`install`, `repair`, `upgrade`, `uninstall`, `prune`, `cleanup`, `approve`) is requested with plausible arguments | exit 2, `invalid choice`, target byte-identical, no install record created | `test_n02_lifecycle_verbs_are_absent_and_refuse_without_writing` |
| N-3 | A clean consumer-shaped package (skills under `.claude/skills/`) is verified | exit 0, no findings, `repair_available` false, mode `read-only`, target byte-identical | `test_n03_verify_accepts_a_clean_consumer_package_read_only` |
| N-4 | A skill file is deleted, another is drifted, a foreign file is added | exit 1 with `ABSENT` + `CHANGED` + `UNRECOGNIZED`; missing stays missing, drifted bytes stay drifted, foreign bytes preserved; target byte-identical | `test_n04_drifted_skill_tree_reports_and_never_repairs` |
| N-5 | A v2 manifest (one extra skill) is verified against a v1 target | only the new entries are `ABSENT`; no directory or file created; target byte-identical | `test_n05_upgrade_candidate_is_absent_and_never_materialised` |
| N-6 | `--report-out` names an existing skill file or a path inside the skill tree | exit 2, `unsafe_report_path`, skill bytes unchanged, no report created | `test_n06_report_destination_in_skill_tree_is_refused` |
| N-7 | The manifest is invalid but a report path is supplied | exit 2, no report written, skill bytes unchanged | `test_n07_invalid_manifest_refuses_before_touching_skills` |
| N-8 | The target root does not exist | `ManifestError` (`target_missing`), nothing created | `test_n08_missing_target_is_refused_without_creating_it` |
| N-9 | A report destination is a directory, the manifest itself, or under a missing parent | `ManifestError` (`unsafe_report_path`); nothing overwritten | `test_n09_report_destination_edge_cases_are_refused` |
| N-10 | Every refused lifecycle attempt is run against one skill-bearing target | the skill file set and every skill byte are unchanged after all attempts | `test_n10_refused_attempts_cannot_lose_a_skill` |
| H-1 | The harness's own CLI subprocess call and its scratch tree are exercised | the child command carries `-B`, so no bytecode is written under the repository; the scratch tree exists, is writable, and is 0o700 off Windows | `test_run_cli_passes_dash_b_to_the_cli_subprocess` |

## 9. Interruption cases

A crash is not a lifecycle transition. The question for each window is only: *what may exist afterwards, and is any skill byte at risk?*

| ID | Crash window | May exist afterwards | Invariant | Executable? |
| --- | --- | --- | --- | --- |
| I-1 | During the report write, before the rename (`fsync` interrupted) | no report at the destination; a same-directory temp file that the `finally` block removes | PI-6; target untouched | yes - `test_i01_interrupted_report_write_leaves_no_partial_record` |
| I-2 | During the report rename (rename fails) | the previous complete report, byte-unchanged; no temp left | PI-6; target untouched | yes - `test_i02_interrupted_report_rename_preserves_previous_record` |
| I-3 | During a verify read, before any report | nothing written; target unchanged | PI-2/PI-3 | pre-existing `test_a08_interrupted_verify_leaves_no_corruption` (process kill) |
| I-4 | During the documented install copy, before the receipt (documentary; initial install) | some declared files copied, no receipt; the initial-install re-run is retryable (re-runnable) and every conflict is refused on the retry, but it never resumes a partial file; the staged upgrade's discard/retry is I-7 | PI-9/PI-10 | **UNRUN** - no install target exercised |
| I-5 | Between install copy and receipt write (documentary) | 53 files present, no receipt (codes 1/24/25 state that scope explicitly) | PI-10 | **UNRUN** |
| I-6 | During the receipt write (documentary) | the temp file removed; no partial receipt; previous record unchanged if one existed | PI-10 | **UNRUN** |
| I-7 | During the staged install (P5-P9 in the stage) | a partial stage, discarded and retried; the live installation and old receipt unchanged | PI-15; the stage is disposable | **UNRUN** - WS5 |
| I-8 | During activation (fast-forward) | branch ref at the pre-upgrade commit or the stage-install commit; old declared package paths restored from the retained ref and the new record path plus every path present only in the stage-install commit deleted, never a whole-worktree reset | PI-16; applicable receipt (old on rollback, new on completion) | **UNRUN** - WS5 |
| I-9 | After activation, before or during post-activation verify | live at the stage-install commit; path-scoped rollback restores the old declared package paths, deletes the new record path and every path present only in the stage-install commit, and returns to the pre-upgrade commit; old receipt verified | PI-16; no hand-edited package file | **UNRUN** - WS5 |

The I-1/I-2 tests are deterministic: they interrupt the write in-process rather than racing a process kill, so they do not depend on host timing.

## 10. Executable evidence and closure

Run from the candidate root:

    python -B -m unittest discover -s tools/distributed_payload/tests -p test_*.py -v

The pre-existing suite is 37 tests (3 host-limited skips); this slice adds **thirteen** new test methods in one new module - the twelve contract cases (N-1..N-10 and I-1/I-2) plus the harness-hygiene regression (H-1) - so the expected total is **50** tests with the same 3 skips. The observed result is recorded in the lane receipt, not in this page.

**CL-15 re-derivation.** The official closure form is `Test-Path -LiteralPath "$C/docs/design/consumer-install-verify-repair-v1.md"` where `$C` is the frozen main checkout (`captures/closures.ps1`, CL-15). Re-derived at this candidate, the same predicate is:

    Test-Path -LiteralPath "<candidate>/docs/design/consumer-install-verify-repair-v1.md"

and it returns `True` at the candidate. The official form still returns `False` at the frozen `main` checkout until this design page is delivered and merged; that is expected and is not a candidate failure.

## 11. Explicit non-claims and UNRUN register

- **No install target was exercised.** No consumer repository was chosen, created or written.
- **The consumer install record remains UNRUN.** No `docs/consumer-install-record.md` was produced; the target decision that would allow one is the owner gate referenced by P-11's route (CL-16 tracks the owner record).
- The documented install procedure (F6-F8) was **read, not executed**; PI-9/PI-10/PI-11 and I-4/I-5/I-6 are documentary and UNRUN.
- **The four section 5.5 operations are UNRUN.** OP-1..OP-4 are documentary contracts; no install target, read-only verify-mode run, local add-a-skill step, staged upgrade, stage-install commit, stage verification, activation or rollback is executed by this design. WS4 and WS5 run them, and each operation's proof is named in section 5.5. The staged install, activation and recovery are WS5's to execute and record.
- macOS and Linux behaviour is UNRUN; one Windows host is the measured environment.
- `mode` enforcement remains UNRUN (declared in the manifest, not compared).
- The verifier is offline and stdlib-only; no network, credentials or provider calls occur in this slice.
- A clean verify run is a findings state, not an approval, qualification or merge authority. This page grants no authority to install, merge, publish or release.
- **No installer, updater, repair or prune code existed in the v1 slice, and none is claimed there.** In v2 the two **shipped install script** files (`install-mode.ps1`, `install-starter.ps1`) exist on main as OP-1 in section 5.5; no repair or prune code exists, and none is claimed.

## 12. Change discipline

- **No new verb without its own design and review.** Repair would be the first **repair** capability, not the first operation that writes into a consumer target: the section 5.5 operations already write there. Repair must not be added as a flag on `verify`. Its design would have to state, at minimum: what it may overwrite, how it proves it is not destroying consumer content, how it behaves on an interrupted write, and how it preserves unrecognized content. Those four questions are the contract section 5.5 applies to OP-1..OP-4, and section 5.5 is the design that now answers them.
- **Upgrade is the staged-target activation in section 5.4 (OP-4 in section 5.5)**, not an in-place updater and not a P6 copy into the live tree: it compares the old receipt, stages the new package separately, commits the stage-install tree, verifies it, activates by fast-forward to that commit, and retains the old branch, commit and receipt for rollback.
- **The install record stays opt-in and owner-gated.** A record is evidence of a run, not an approval, and this slice produces none.
- **Tests are additive.** New fixtures use a neutral `skills/` layout under `tools/distributed_payload/tests/fixtures/lifecycle/` and are materialised into `.claude/skills/` only inside temporary target directories. No nested `.claude/skills/` tree is committed to the repository: the skill validator treats a tracked nested tree as a hard error (`scripts/validate-skills.py:1546-1570`, `:1633-1639`), and the fixture layout keeps the root skills tree the only one.

## 13. Traceability

| Reference | Relationship |
| --- | --- |
| Plan row P-11 | This page and the new tests are its design-first slice; CL-15 is its closure. |
| `docs/design/distributed-payload-manifest-v1.md` | Normative design of the manifest and read-only verifier this page builds on; unchanged. |
| `docs/consumer-starter-package.md` | The documented install, exit-code and v1->v2 transition procedure this page reasons about. In v2 the two **shipped install script** files (`install-mode.ps1`, `install-starter.ps1`) ship as files on main, and WS4 publishes their hashes on this page. The procedure's commands, checks and exit codes are unchanged in WS0 and were not executed in this slice (the 2026-11-13 docs batch added a guided walkthrough only). |
| `docs/design/consumer-install-verify-repair-decisions-v1.md` | Decisions-of-record for D1-D5, the D4 reduced policy subset and its ledger limits, and the owner decisions O-1/O-2/O-3 and OD-1 recorded in section 3.1. Grants no authority. |
| `tools/distributed_payload/` | The shipped tool whose read-only guarantees PI-1..PI-8 describe; unchanged code. |
| `docs/roadmaps/aegis-maturity-package.md` | Readable item name "Consumer Packaging Manifest and Read-Only Verification" and the program's preservation boundaries. |

**Timestamp:** 2026-11-08 (design-first slice; commands, test counts and hashes are recorded in the lane receipt, not in this page).
