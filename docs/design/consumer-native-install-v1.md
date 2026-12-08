# Native install - staged upgrade and recovery - v1 design

**Status:** design-first page for **WS5, Native install - staged upgrade and recovery**, of the Aegis non-technical-user fix plan v2. **Base:** main b9c091631bc95a694d5a02baf778152270fd6321, tree d563d277266dad183dd3778e119be96efd5161f5. **Scope:** this page, plus the WS5 acceptance rows that are recorded outside the repository at _A/evidence/ws5-native-2026-12-07/A-ROWS.json. **It adds no code, no verb, no installer, no updater and no capability.** No install target, stage, activation, rollback or upgrade is executed by this page. The whole contract is **UNRUN** (see section 13).

**Revision history.** Revision 2 - Stage F corrections (F-01, F-02, F-03) at the review of `81f0ffdb` (owner decision MONITOR 7477745216). Revision 3 - Stage D corrections (R-1 to R-9 and L-2) at the re-audit of `9006a0dc`: strict exit handling for the gate commands, an atomic proof-checked restore, a distinct new record path, exact parent-component checks, conversion-neutral activation with raw-blob verification, non-destructive rollback, a repository lock and expected-old-ref activation, a host case probe, and the AR-2 mechanism aligned with section 6. Revision 4 - the owner's design decisions D1-D4 (MONITOR 7482832281, 2026-12-07T13:01:38Z): a two-step fast-forward-verified activation with ref-lag recovery, the recorded proof-checked conversion restore as the one pre-activation live write, the published installer inputs (-Tgt and -RecordPath) with committed-attribute and per-file byte verification and no consumer Git-policy change, and a NUL-delimited literal-pathspec collision inventory. The three owner acceptance sentences remain unchanged. Revision 5 - Stage C corrections (F1, F2, F4, F5, F6, F7) at the review of `120d4b38`: the new record path is materialized, indexed and verified by activation and by the post-activation and recovery checks; the index state is explicit for each activation and rollback step; the stage-install commit is built from verified blob bytes without `git add`; rollback restores the ref, index and worktree and removes stage-only paths; the stage-diff set is NUL-delimited; and literal pathspecs cover every path command. F3 stays in the backlog.

**Reading key.** *Role A* is the Project Aegis source library; *Role B* is a consumer/product repository that copies Aegis files into its workspace. **UNRUN** means not executed, with the exact remaining action named; it is never a pass. **Native install** is the install or upgrade a consumer runs on their own host through the shipped install scripts; this page describes its **staged upgrade** and its **recovery**, not the read-only verifier, and it is subordinate to the lifecycle design (section 1). **Live installation** is the committed package, receipt and branch the consumer actually uses. **Stage** is the separate branch and worktree where the new package is built and verified before it reaches the live installation. **Activation** is the git fast-forward that moves the live branch to the verified stage head; it is not an installer copy. **Old receipt** is the consumer install record written by the prior install. **Preflight** is the installer's P5 destination pre-check set, or the equivalent per-path byte comparison the upgrade uses before activation. **A/M path** is a path whose status is A (added) or M (modified) in the stage diff. **Converting checkout** is a checkout that applies CRLF/EOL conversion to the bytes it writes (core.autocrlf or .gitattributes); it is not a byte-preserving restore.

## 1. Purpose and non-goals

The merged lifecycle design states an upgrade in section 5.4 and OP-4, but its base text still describes the earlier verified-replace model: "replace on a new branch", "never a half-written package", and the v1 refusals surviving "before any write" (docs/design/consumer-install-verify-repair-v1.md:99-108, :119, :212). The WS0-R2 design resolution found three High defects in that model (H1, H2, H3) and left their correction to the WS0-R2 candidate, which is parked. WS5 is the only consumer of the staged-upgrade contract, so it needs one subordinate page that states the corrected contract, the two interruption states, the byte-preserving recovery and the collision gate without depending on a parked candidate.

**In scope:**

- the staged upgrade (OP-4) for an existing native install: old-receipt comparison, separate stage, stage-clear commit, install in the stage, verification before activation, fast-forward activation, post-activation verification and rollback;
- the interrupted **initial** install (OP-1) only as the contrasting state H1 requires: it is not staged, and it can leave copied files and no receipt;
- the byte-preserving recovery after a converting checkout (H2);
- the collision refusal for every stage-diff path - every A/M path and every D/T/R/C path - in both the live and the stage worktree, including ignored and untracked content, path-type, parent-path and Windows case-only collisions (H3);
- the record-path condition (M1), the receipt-less installation limitation and fallback (M2), and the retention wording (L1) recorded by the same design note;
- the three WS5 acceptance rows AR-1, AR-2 and AR-3, stated here and executed from the WS5 package.

**Out of scope, deliberately:**

- no installer, updater, repair, prune or uninstall code is written or executed here; the staged upgrade is a contract, not a new command;
- no install target is chosen, created or written; no consumer repository is chosen;
- no change to the starter page's P0-P9 procedure, exit codes or pinned counts;
- no re-pin; the re-pin is a later WS5 stage and is gated by PLAN.md section 8;
- no macOS or Linux claim; one Windows host is the only measured environment for the git facts in section 2;
- no authority to install, merge, publish or release. A clean read of this page is evidence, never an approval.

**Supersession boundary (revised after F-01).** The owner has selected WS0-R2 (#1313) first for the governing upgrade contract and has **declined this page as the superseding authority while the lifecycle design conflicts** (MONITOR 7477745216, decision O-WS5-1, 2026-12-07T09:31:58Z). WS0-R2 stays parked under Peter's existing fifth-candidate decision; when its correction merges, the lifecycle design governs the upgrade contract. This page is therefore **not** the superseding authority for the native install today. It is a subordinate, documentary design statement and comparison material: its native-install contract is **deferred** until the owner revisits the order after WS0-R2 merges and an independent review confirms what writes, what survives an interruption and how user content is preserved. Where this page and the lifecycle design (or its WS0-R2 correction) differ, the lifecycle design governs and this page yields. No section of this page may be cited as overriding that order, and a clean read of this page is not an approval.

## 2. Verified starting state

Every row is a fact checked at the base commit by the WS5 Stage A planner, with its evidence. Rows marked *documentary* are claims read from a repository document that this page did not execute.

| # | Fact | Evidence |
| --- | --- | --- |
| F1 | The lifecycle page's base section 5.4 says the upgrade replaces "on a new branch" and that an interruption leaves "the old install intact or a complete new record beside it - never a half-written package"; OP-4 says the old install and old record remain intact "until the new record is written"; PI-15 states the same OP-4 contract; section 7.3 says "The only non-additive write (the receipt)". None of these is true for the staged upgrade. | docs/design/consumer-install-verify-repair-v1.md:99-108, :119, :212, :224. |
| F2 | The WS0-R2 design resolution states H1, H2 and H3 and their design fixes, and says the WS5 acceptance rows must add the initial-install caveat, the byte-preserving normalization and the per-A/M-path ignored gate. | _A/evidence/ws0-r2-upgrade-2026-12-06/DESIGN-RESOLUTION-H1H3.md (4,247 B, sha256 76dabec177bdf274cfd2586d91be39be157c511e91967e8702c73bc467cf6ae0); #910 issuecomment-7469537178. |
| F3 | The documented install runs P0-P9; P5 destination pre-checks run before any write; P6 copies the 53 declared files; P9 writes the receipt. An interrupted P6 copy can leave some declared files and a truncated newly-copied file; a record-phase failure can leave 53 files and no receipt. A re-run skips complete identical files and refuses a differing or truncated declared file (20/22/31); it never resumes a partial file. | docs/consumer-starter-package.md sections 7 (P5-P9), 7.2, 9 and 12; documentary. |
| F4 | A receipt is the consumer's own artifact with one row per installed file and an aggregate over the serialized rows; it is evidence of identity, not a signature or a tamper-proof seal. The old receipt is therefore usable for a byte-identity comparison only, and a consistent alteration of both receipt and files is outside that comparison. | docs/consumer-starter-package.md section 9 and section 12; documentary. |
| F5 | The WS4 shipped install scripts are not on main at this base: scripts/consumer-install/install-mode.ps1 and scripts/consumer-install/install-starter.ps1 do not exist. WS4 PR #1314 is open (head c4541e275eab54dad126270fdfc884e8f84dcdd7, merge state BLOCKED). This page therefore names the planned paths but does not link them. | Test-Path of both paths returned False; gh pr view 1314 (2026-12-07). |
| F6 | WS2 has no pull request and its completion is gated by the December 7/8 hold; the WS2 plan is at R11 and not yet merged. WS2 completion is a prerequisite for the WS5 re-pin. | gh pr list --search "ws2 in:title" returned no rows; #910 STATUS 7475455265 and 7476105835. |
| F7 | WS0-R2 PR #1313 is open at 595519966547ddfe413a8dd01a9a66e19adc9f24 and its merge state is BLOCKED; the review's High findings are not corrected on main. The WS0-R2 plan records the owner design sign-off and the Fable 5.2 review before WS5 as owner gates, not passes. | gh pr view 1313; _A/evidence/ws0-r2-upgrade-2026-12-06/PLAN.md sections 8 and 9. |
| F8 | No native install page exists at this base, and no existing page is named consumer-native-install. | Test-Path docs/design/consumer-native-install-v1.md returned False; git grep found no such path. |
| F9 | The model rule for the work (Plan Opus 5.5 xhigh, code Sonnet 5.5 xhigh, Read/retrieval Haiku 5.5; after two consecutive failures, replan, audit and review with Fable 5.2 once) cannot be met by the DeepSeek harness used for this Stage A draft. The required distinct-model review is UNRUN and an owner gate, not a claim. | _A/plans/Aegis-Fix-Plan-v2-2026-12-06.md:3-5, :70; WS5 PLAN.md section 9. |
| F10 | The December 8 unaided pre-WS1 baseline package exists and is not touched by this plan; it is UNRUN, and its own run is a separate dated activity on current main. | _A/evidence/ws7-baseline-2026-12-08/ (BASELINE-OBSERVATION.md 1,459 B, sha256 a5c4954d7aefdc13d271722586626ed31822b0449fbef96130e8e462e7b664c1; two further files); PLAN.md section 8. |
| F11 | The executable git facts this page relies on were checked in a scratch repository at this base: a checkout under core.autocrlf=true converted LF bytes to CRLF; correcting the setting did not rewrite them; git cat-file with a byte-preserving redirect and git checkout-index from a clean index both restored the blob bytes; a converting checkout re-converted them; and the three collision commands reported unstaged, staged, untracked and ignored content distinctly. | captures/GIT-PROBE.txt in the WS5 package; commands and observed output there. |
| F12 | The published starter harness accepts -Tgt and -RecordPath; this design maps them to the stage root and a fresh receipt inside that root, keeps the old receipt, and does not change the harness or the consumer's Git policy. | docs/consumer-starter-package.md:998-1011; documentary. |

## 3. Terms

| Term | Meaning in this page |
| --- | --- |
| **native install** | The install the consumer runs on their own host through the shipped scripts: the initial install (OP-1) and, for an existing install, the staged upgrade (OP-4). |
| **initial install (OP-1)** | P5-P9 run in the live target, writing the declared package paths and a new receipt. It is not staged and has no activation. |
| **staged upgrade (OP-4)** | A new package built and verified in a separate stage branch/worktree, then activated into the live branch by fast-forward. It is not an in-place installer run. |
| **live installation** | The live branch, worktree, package bytes and old receipt the consumer uses. |
| **live worktree** | The worktree checked out on the live branch. |
| **stage worktree** | The separate worktree checked out on the stage branch, created from the pre-upgrade commit. |
| **stage-clear commit** | The commit in the stage that removes the old declared package paths, so P5-P9 install into empty declared destinations. |
| **stage-install commit** | The commit in the stage that contains the new package and the new record. |
| **activation** | The fast-forward of the live branch from the pre-upgrade commit to the stage-install commit. It runs no installer copy. |
| **pre-upgrade commit** | The live branch head before activation; the recovery point, retained under a retained ref. |
| **old receipt** | The consumer install record of the live installation before the upgrade. |
| **preflight** | The P5 destination pre-checks, or the equivalent per-path byte comparison before activation. |
| **A/M path** | A path whose status is A or M in the NUL-delimited stage diff (`git diff --name-status -z --no-ext-diff --no-renames PRE..STAGE`, section 7.1). |
| **stage-diff path** | Any path in the stage diff, whatever its status: A, M, D, T, R or C. The collision gate's input is the stage-diff path set, not only its A/M rows. |
| **path-type change** | A path whose git tree mode changes across the stage diff between file, executable file, symlink and directory; it refuses. |
| **parent-path collision** | A file, symlink, untracked file or ignored file at a directory component that a stage path needs, so the stage directory cannot be created without displacing content. |
| **conversion artifact** | A declared package path whose worktree bytes differ from its old receipt row only by CRLF/EOL conversion and whose pre-upgrade blob raw bytes exactly match that receipt row. It is the one path class section 6 may restore; anything less is drift. |
| **interrupted initial install** | An OP-1 run that stopped during or after the copy and before a receipt existed. |
| **converting checkout** | A checkout that applies CRLF/EOL conversion (core.autocrlf, .gitattributes eol). It is not byte-preserving. |
| **ignored content** | A path git reports with status !! because a .gitignore rule matches it; it is not tracked and a plain git status omits it unless --ignored is passed. |
| **retained ref** | A ref that keeps the pre-upgrade commit reachable after activation, for recovery. |
| **receipt-less installation** | A live installation with no old receipt; OP-4 cannot prove its byte identity. |

## 4. The native install: initial install versus staged upgrade (H1)

H1 is the caveat that the two operations must not be described by one sentence. The initial install runs in the live target; the staged upgrade does not. What can remain after an interruption is different in each.

### 4.1 Initial install (OP-1) runs in the live target

P5-P9 run in the live target. The pre-write phase is fail-closed: a P5 refusal leaves the target unchanged. The copy phase is not atomic: an interrupted initial install can leave a **partial package copy**, and a newly copied file can be truncated. A record-phase failure can leave the 53 package files with **no receipt**. There is no stage to discard and no activation.

A retry of the initial install skips complete identical files and refuses a differing or truncated declared file (20 for a differing guide or manifest, 31 for a differing non-startup skill file, 22 for a startup file). It never resumes a partial file. The remedy is for the consumer to remove the truncated file or restore its correct bytes from the pinned source, then re-run. The initial install has no rollback point: the recovery point is the pinned source plus the consumer's own decision, not a pre-upgrade commit.

### 4.2 Staged upgrade (OP-4) runs in the stage, then activates

P5-P9 run **only in the disposable stage**, not in the live target. Before activation, **the live installation and its receipt are untouched**, with one scoped exception: the recorded, proof-checked conversion-artifact restore in section 6 may write a declared package path in the live worktree before activation, and only that. A partial package copy, a partial stage commit or a failed stage verification leaves only stage content, and **a partial stage is discarded**, never activated. Activation is a git fast-forward: the ref move advances the live branch to a descendant stage head, and the index and worktree are then updated to the stage tree, including the new record path. It is a non-additive tree replacement, not an installer copy. An interrupted activation leaves either the pre-upgrade ref (no live change) or the stage head with the files or index lagging behind; section 5.6 recovers that state. A post-activation verification failure rolls back and re-verifies the old receipt.

### 4.3 What can remain in each (the H1 table)

| Interruption point | Interrupted initial install (OP-1) | Staged upgrade (OP-4) |
| --- | --- | --- |
| During P5 destination pre-checks | nothing written; the live target is unchanged | nothing written; the live installation is unchanged; the stage has no package bytes |
| During P6 copy | some declared files copied; a newly copied file may be truncated; no receipt; the live target is the copy destination | a partial package copy exists only in the stage; the live installation and its receipt are untouched |
| After the copy, before or during P9 | 53 files present and **no receipt** (record-phase failure) | the stage may hold a complete package with no stage record; the live installation and its receipt are untouched; the stage is discarded |
| During stage verification | not applicable: the initial install has no stage | a stage finding stops the upgrade; the live installation is unchanged; the partial stage is never activated |
| During activation | not applicable: the initial install has no activation | the branch ref is at the pre-upgrade commit or the stage head; the worktree and index may be partially updated; recover from the retained ref and finish step 2 from the recorded stage blobs; no installer copy is involved |
| After activation, during post-activation verification | not applicable | roll back to the pre-upgrade commit (or revert the activation if later commits exist) and verify the old receipt |
| Recovery point | the pinned source and the consumer's decision to remove or restore the named file | the pre-upgrade commit, the retained ref and the old receipt |

### 4.4 The receipt is not the only non-additive write

The receipt write is create-new and atomic, so an interrupted receipt write leaves no partial receipt. That property is real, but **the receipt is not the only non-additive write**: activation's tree replacement is a non-additive write, and the recorded conversion-artifact restore (section 6) is a pre-activation non-additive write to a declared package path. The staged upgrade replaces the live package tree at activation, and the old receipt is retained beside it. Any sentence that treats the receipt as the only non-additive write is false for the staged upgrade and is not used here.

## 5. The staged upgrade contract (OP-4)

### 5.1 Old-receipt comparison (before staging)

Recompute every old receipt row and the aggregate from the live installation, and hash the old receipt itself. Require the live installation to be **byte-identical to its own old receipt**: per-file bytes, LF count and SHA-256, plus the aggregate. The receipt is evidence of identity, not a signature or a tamper-proof seal; a consistent alteration of both the receipt and the files is outside this comparison and remains the operator's attestation.

Every difference, absence, non-file or unlisted file in a declared package directory is classified before any write. A **conversion artifact** is a declared package path whose worktree bytes differ from its old receipt row only by the CRLF/EOL conversion that core.autocrlf or a .gitattributes eol rule would produce, and whose pre-upgrade blob raw bytes exactly match the old receipt row. A conversion artifact is not drift: section 6 may restore it from its blob bytes as the one defined exception to the preservation rule. Every other difference is **drift**: an absent, non-file or unlisted file, a path whose blob bytes do not match its receipt row, or a converted path whose receipt-row/blob identity cannot be proven. Drift stops the upgrade before staging and is named; its bytes are **preserved, never overwritten, deleted or repaired**. Classification precedes any restore: a path is never restored first and classified afterwards. A path whose classification cannot be proven as a conversion artifact is genuine or ambiguous drift, and both are treated the same way: preserved, named and stopped. A package that drops a pre-existing path is a **profile shrink**; it is refused by name and needs a separate owner decision.

### 5.2 Separate stage worktree and the stage-clear commit

Create a new branch from the live installation's pre-upgrade commit and check it out in a **separate worktree**. In that worktree only, a **stage-clear commit** removes the old declared package paths from the stage index: from the pre-upgrade tree, `GIT_LITERAL_PATHSPECS=1 git update-index --force-remove -- PATH` for each old declared package path, then `git write-tree` and `git commit-tree`, and move the stage branch to that commit with `git update-ref refs/heads/STAGE STAGE_CLEAR PRE_UPGRADE_COMMIT`; then `git read-tree -u STAGE_CLEAR` empties the old declared package paths from the stage worktree too, and only those paths change because every other path is unchanged. No checkout and no `git add` is used for the removal. The new package must declare every old path; a profile shrink is refused as in section 5.1. The live worktree and the live branch are not changed.

### 5.3 Install in the stage

Run P5-P9 with the published harness's **existing inputs**, **in the stage only**: -Tgt <stage root> and -RecordPath <fresh receipt path inside the stage root>. No installer input or procedure changes; the harness already accepts both (docs/consumer-starter-package.md:998-1011). The stage destinations are empty after the stage-clear commit, so 20/22/31 compare only stage-local content with the new source. Ordinary version differences are not refusals. The old receipt is neither edited nor passed as -RecordPath. The **new record path must differ from the old receipt path**, must be **inside the stage root and not inside a declared package output**, and **must not overwrite any existing live path outside the declared package set**; the stage diff must not modify the old receipt path.

The **stage-install commit is built from the verified stage bytes**, not with `git add`:

1. For every path the stage install wrote - every new declared package path and the new record path - read the file's bytes, verify the raw SHA-256 against its stage receipt row, and write the blob with `GIT_LITERAL_PATHSPECS=1 git hash-object -w --no-filters -- PATH`. The new record path has no receipt row; its expected value is the raw SHA-256 of the stage record file's bytes, recorded before this step and reused by sections 5.5 and 5.6. Record the returned blob object name for each path. `--no-filters` is required: a clean filter or EOL conversion must not change the committed bytes.
2. On the stage-clear index, set each entry to its recorded blob with `git update-index --add --cacheinfo <mode>,<blob>,<path>`, where the mode is the stage file's mode (100644, or 100755 for an executable file). Do not run `git add` for any of these paths: `git add` applies the clean filter and EOL conversion and can store bytes that differ from the stage receipt row.
3. `git write-tree` writes STAGE_TREE, `git commit-tree STAGE_TREE -p STAGE_CLEAR -F <message-file>` creates STAGE_INSTALL_COMMIT, and `git update-ref refs/heads/STAGE STAGE_INSTALL_COMMIT STAGE_CLEAR` moves the stage branch with the stage-clear commit as the expected old value. The commit creation writes neither the index nor the worktree.
4. Re-read every blob from the commit with `git cat-file blob STAGE_INSTALL_COMMIT:PATH`, hash its raw bytes and require equality with the stage receipt row; require the new record path's raw bytes to equal the recorded stage record bytes. Record each verified blob and mode. These records are what activation writes in section 5.5 and what its recovery and post-activation checks compare in section 5.6.

A stage-install commit built any other way - in particular one created with `git add` under a converting policy - does not satisfy section 5.5 item 4 and is not activated.

### 5.4 Verify the staged target before activation

Run the read-only verifier against the stage: every new path, the new receipt rows and aggregate, and the stage diff from the pre-upgrade commit. The stage diff must touch only declared package paths plus the new record path, must not list the old receipt path, and must not include .gitattributes or any other Git-policy file: this design verifies committed attributes read-only and changes no consumer Git policy. A new record path equal to the old receipt path or outside the stage root, or any live path overwritten outside the declared package set, is refused. Any finding stops the upgrade. The live installation is unchanged apart from recorded conversion restores, and a partial stage is never activated.

### 5.5 Activate by fast-forward

Activation requires all of the following, and all of them are revalidated immediately before the ref move:

1. The live branch is at the pre-upgrade commit, and its expected old value is recorded. The live index is at the pre-upgrade tree with no staged change anywhere: step 2 replaces the whole index, so a staged change refuses activation rather than being discarded.
2. The H3 collision gate in section 7 is clean on every stage-diff path - every A/M path and every D/T/R/C path - in both worktrees.
3. The old receipt is at its preflight hash.
4. The stage verification in section 5.4 is clean, and the raw blob bytes of every declared package path in the **stage-install commit** equal that path's stage receipt row, and the raw blob bytes at the new record path equal the recorded stage record bytes (a clean-filtered blob is not accepted as proof).
5. **Ancestry is verified explicitly**: git merge-base --is-ancestor PRE_UPGRADE_COMMIT STAGE_HEAD exits 0. Any other result refuses. No ref move performs this check, so it is a separate precondition.
6. **Committed attributes and per-file bytes are verified, and consumer Git policy is left alone.** Read the stage-install commit's .gitattributes rules and the repository's conversion configuration as evidence; change no core.autocrlf, .gitattributes or other consumer setting. Byte identity is proven per file by the raw blob check in item 4.
7. The retained ref is recorded, and its creation is verified.
8. A **repository lock** is held for the activation, and the recorded conversion restores (section 6) are complete and verified: no other pre-activation live write has occurred.

Record the retained ref, take the repository lock, then **activate by fast-forward** in two steps with one commit point:

- **Step 1 - the commit point: move the live branch ref.** Revalidate the live HEAD, the old receipt hash and the clean live worktree, then compare-and-swap the ref under the lock: git update-ref refs/heads/LIVE STAGE_HEAD EXPECTED_OLD. The compare-and-swap refuses a different old value; ancestry is enforced by item 5, not by the ref move, and the ref move does not touch the index or the worktree.
- **Step 2 - update the index and worktree to the stage tree, byte-preservingly.** Revalidate that the index equals the pre-upgrade tree and that the old receipt is at its preflight hash. Then set the index to the stage tree without writing the worktree: `git read-tree STAGE_HEAD` (no `-u`, so no checkout, no filter and no conversion). The **stage write set** is every declared package path **plus the new record path**; materialize each from its recorded stage blob with the section 6.2 procedure (temporary file in the same directory, raw SHA-256 check against the stage receipt row - for the record path, against the recorded stage record bytes - and atomic rename). Create the parent directories the stage tree adds for the stage write set and no others; a parent component that is a file, a symlink or another non-directory refuses (section 7.2 already gates it). A per-path `git update-index --add --cacheinfo <mode>,<stage-blob>,<path>` may replace `git read-tree STAGE_HEAD` only when it is applied to every path in the stage write set; either way the index must equal the stage tree afterwards. `git read-tree -u`, `git checkout`, `git restore`, `git add` and `git checkout-index` are never used for the activation write: each can apply checkout conversion, and none is byte-preserving. Then verify every path in the stage write set: its index entry is the recorded stage blob, its raw worktree bytes equal the stage receipt row (for the record path, the recorded stage record bytes), and the index tree equals the stage tree. Verify the old receipt is byte-unchanged at its preflight hash. Activation runs no installer copy; the package is already committed on the stage branch.

### 5.6 Verify after activation, or recover

After step 2, re-run the read-only verifier against the new receipt and compare the **raw worktree bytes** of every declared package path with the new receipt rows. Verify the **new record path**: it exists at the recorded path, is tracked, its index entry is the recorded stage blob and its raw worktree bytes equal the recorded stage record bytes. Require the index tree to equal the stage tree and the old receipt to be byte-unchanged at its preflight hash. Converted post-activation bytes are a verification failure even when the ref moved; so is a live tree missing its new receipt.

- **Ref advanced, files or index lag.** If the live ref is the stage head but the worktree or index still shows pre-upgrade content for some paths in the stage write set, do not rerun activation. Under the lock, revalidate that the ref is still the stage head, then inspect each lagging path, including the new record path (absent from the pre-upgrade tree). For each path, the pre-upgrade state is its pre-upgrade blob and the target state is its recorded stage blob. If the index entry is the pre-upgrade blob, set it to the recorded stage blob with `git update-index --add --cacheinfo <mode>,<stage-blob>,<path>`; if it is already the recorded stage blob, leave it. If the worktree bytes equal the pre-upgrade blob, or the record path is absent, write the recorded stage bytes with the section 6.2 procedure (temporary file, raw SHA-256 against the stage receipt row - for the record path, the recorded stage record bytes - and atomic rename); if they already equal the stage bytes, leave them. Any other index entry or worktree bytes is a user edit made during the interruption: stop, name it and do not overwrite it; a path matching neither the pre-upgrade state nor the stage state is an unexpected user edit and stops the upgrade. **Finish step 2 for that path only when HEAD is the stage head, the index entry is the recorded stage blob and the raw worktree bytes equal the stage receipt row (for the record path, the recorded stage record bytes); verify all three after the write.**
- **Post-activation verification fails.** Roll back **non-destructively** to the full pre-upgrade state; never use git reset --hard. Require a clean live worktree for the stage write set and no staged change outside it, or take a byte-preserving backup of every path the rollback touches - the declared package paths, the new record path, any staged change the index restore would discard and any untracked content it removes - and keep untracked and ignored consumer content that the rollback does not have to remove. On a branch that is not shared or published, compare-and-swap the live ref back to the pre-upgrade commit with the stage head as the expected old value; if the live ref has moved past the stage head, that compare-and-swap refuses and the same revert path is used instead, so no later commit is discarded. On a shared or published branch, revert the activation range instead: require the range from the pre-upgrade commit to the stage head to be linear (`git rev-list --merges PRE_UPGRADE_COMMIT..STAGE_HEAD` is empty) and use `git revert` over that range; if the range contains a merge commit, no mainline is guessed and no merge commit is reverted - the rollback stops and the merge-commit range is escalated. The rollback restores **all four parts**: the ref (the compare-and-swap, or the revert), the **index** to the pre-upgrade tree (`git read-tree PRE_UPGRADE_COMMIT` after the ref compare-and-swap; after a revert, the reverted index, which must equal the pre-upgrade tree), the **worktree** of every declared package path byte-preservingly from the pre-upgrade blobs (section 6.2 procedure; raw bytes equal the old receipt row), and **removal of stage-only paths** - the new record path and every declared package path that exists in the stage tree but not in the pre-upgrade tree - after the backup, or after proving the bytes equal the stage bytes, so no user content is deleted without a preserved copy, along with any directory the stage created that this removal leaves empty. Then verify the rollback: HEAD is the pre-upgrade commit, or after a revert the reverted tree equals the pre-upgrade tree (`git diff --quiet PRE_UPGRADE_COMMIT` and `git diff --cached --quiet PRE_UPGRADE_COMMIT` both exit 0); the index tree equals the pre-upgrade tree; every declared package path's raw worktree bytes equal its old receipt row; every stage-only path is absent and every stage-created directory is removed or holds only preserved consumer content; untracked and ignored content is preserved; and the old receipt is byte-unchanged at its preflight hash. A revert conflict stops the rollback and is not hand-resolved; a path a revert converted is restored with the section 6.2 procedure before that verification. No package file is hand-edited in any recovery step.

### 5.7 Interruption and recovery states

| State | What can remain | Recovery |
| --- | --- | --- |
| Stage copy interrupted | a partial package copy in the stage worktree; the live installation and its receipt are untouched | discard the stage and retry; never resume the partial stage into the live tree |
| Stage verification fails | a complete or partial stage; the live installation is unchanged | discard the stage; fix the source or the stage; never activate a stage that has a finding |
| Conversion restore interrupted | the target is at its original converted bytes or at the restored bytes, never half-written, because the rename is atomic; a temporary file may remain in the target directory; other package paths and the old receipt are untouched | remove the temporary file, verify the target's raw bytes: already restored -> record and continue; original converted bytes -> retry from the blob; anything else -> unexpected edit, stop and name it |
| Activation interrupted before the ref move | the live branch at the pre-upgrade commit; the live installation and its receipt untouched apart from recorded restores; a partial stage only | the ref move did not happen; discard or retry the stage; no live write |
| Activation interrupted after the ref move (ref advanced, files or index lag) | the live ref at the stage head; the old receipt and the retained ref present; some declared paths may still hold pre-upgrade bytes, the new record path may be absent, and the index may still hold the pre-upgrade tree; no path outside the pre-upgrade and stage trees is written | section 5.6 recovery: revalidate the ref, then finish step 2 for each path still at its pre-upgrade state - index entry to the recorded stage blob and raw worktree bytes to the stage receipt row (the record path to the recorded stage record bytes) - so HEAD, index and worktree are at the stage state; stop and name any unexpected user edit; never reset --hard |
| Post-activation verification fails | the live branch at the stage head; the old receipt and the retained ref still exist; the worktree may hold stage bytes | roll back non-destructively as section 5.6 says: clean worktree or backup, no reset --hard, untracked content retained; restore the ref, index and worktree to the pre-upgrade state and remove stage-only paths; on a shared branch use git revert over a linear range and escalate a merge commit in it; verify the old receipt; stop and escalate if byte identity cannot be restored |
| Converting checkout before the preflight | converted worktree bytes; the preflight cannot pass | classify each affected path as a conversion artifact or drift; restore only a proven conversion artifact from the blob bytes and repeat the preflight (section 6); drift stops the upgrade |
| Collision in either worktree | the live installation is unchanged; the upgrade is refused | every stage-diff path is gated, including D/T/R/C, path-type, parent-path and case-only conflicts; name the path and content class; the consumer decides what to do with the content; never overwrite it |

## 6. H2 - byte-preserving recovery after a converting checkout

### 6.1 The failure

A checkout run under a converting setting (core.autocrlf true, or an eol attribute in .gitattributes) writes converted bytes into the worktree. **Changing core.autocrlf or .gitattributes does not rewrite bytes already converted in the worktree.** The per-path preflight therefore cannot pass until the affected paths are restored byte-for-byte. A "fix" that runs another converting checkout can write the converted bytes again; the setting change and the checkout are not a repair. This design does not change the consumer's Git policy: it reads the committed attributes as evidence and proves per-file byte equality (section 5.5). The recovery below is limited to paths classified in section 5.1 as conversion artifacts; a converted path whose identity cannot be proven against the old receipt is genuine or ambiguous drift and is preserved (section 6.5).

### 6.2 Restore the affected paths from the blob bytes

Identify the affected paths from the preflight findings or the old-receipt byte comparison. Before writing, classify each affected path under section 5.1, and require all of the following or stop: the path is a declared package path; its old receipt row matches the raw SHA-256 of the pre-upgrade blob; and its worktree bytes differ from that receipt row only by the conversion. A path that fails any condition is **drift**, not a conversion artifact: it is preserved and the upgrade stops.

**Record each restore before writing**: the path, the old receipt row hash, the pre-upgrade blob hash, the temporary file name and the outcome. The record is an activation precondition (section 5.5 item 8).

**Restore atomically, and never write the blob directly over the live path.** For each proven conversion artifact:

1. **lstat first.** lstat the target and every ancestor. Refuse a symlink at the target or any ancestor, a non-regular target (directory, device or other special file), and a path whose resolved location is outside the worktree root; the resolved location must stay under the live worktree.
2. **Obtain the blob bytes into a temporary file in the same directory as the target** (same filesystem, so the rename is atomic). Either byte-preserving source is acceptable:
   - **git cat-file path.** Read the blob and write its stdout to the temporary file. On Windows, a raw redirect through cmd is byte-preserving; a text-mode redirect is not guaranteed to be. On a POSIX shell the ordinary > redirect writes the command's stdout bytes, which is byte-preserving; that path was not probed here.
     ~~~
     git cat-file blob PRE_UPGRADE_COMMIT:PATH
     ~~~
   - **Clean-index path.** With a clean index holding the pre-upgrade blob for the path (consumer Git policy left unchanged; the committed attributes are read as evidence), materialize the path into a temporary directory beside the target:
     ~~~
     GIT_LITERAL_PATHSPECS=1 git checkout-index --prefix=<temp-dir>/ --force -- PATH
     ~~~
     and use that file as the temporary file.
3. **Verify the temporary file's raw SHA-256 against the old receipt row.** Do not rely on git hash-object alone as a byte check: it applies the clean filter, so it can report the blob identity for a converted worktree file.
4. **Rename the temporary file over the target**, atomically, in the same directory.

On a failed write, a failed temporary-file verification, a refused lstat, or a failed rename, **the original bytes stay untouched and the restore is retryable from the blob**; a failed write is **not** drift. If the restore is interrupted, the temporary file may remain and the target is either its original bytes or its restored bytes, never half-written, because the rename is atomic. On retry, remove the temporary file and verify the target's raw bytes: if it already equals the receipt row, record it and continue; if it still equals the converted original, retry from the blob; if it is anything else, stop and name it as an unexpected edit. Only a completed rename whose raw bytes do not equal the old receipt row is a conversion-artifact mismatch: that path is not a conversion artifact after all, it is drift, and the upgrade stops (section 6.3). Never use a converting checkout for this restore: the git checkout and git restore forms that write a path apply the same conversion machinery and can re-write converted bytes. The scratch probe in captures/GIT-PROBE.txt shows a converting checkout converting LF to CRLF, the corrected setting leaving the converted bytes in place, and both byte-preserving methods restoring the blob bytes.

If the blob's raw bytes at the pre-upgrade commit do not match the old receipt row - for example because a conversion was committed before or after the receipt was written - the path is not a conversion artifact. Its receipt-row/blob identity cannot be proven, so the upgrade stops and escalates, and it never rewrites history to make the bytes fit.

### 6.3 Repeat the preflight

After the restore, **repeat the preflight**: re-run the same per-path P5 destination pre-checks or the old-receipt byte comparison against the restored paths. Only a clean preflight proceeds. The restore is not a repair: it touches only the affected paths, it does not overwrite unrelated consumer content, and it does not change the pinned source. A restored path that still differs after the restore is drift: the upgrade stops and does not restore it again. A failed write or a failed temporary verification is not a restored path: the original bytes are kept and the restore is retried from the blob.

### 6.4 The uncorrectable-setting fallback

This design does not change the consumer's Git policy. If the committed attributes, or the only write path the host offers, would convert the bytes and no byte-preserving materialization can produce the receipt bytes, stop and escalate. This uncorrectable-setting fallback is not the normal recovery in sections 6.2 and 6.3: it stops the upgrade, and it never rewrites history, runs a converting checkout, or changes core.autocrlf or .gitattributes to make the bytes fit. A consumer whose policy cannot produce byte-equal files does not get a silent converted upgrade.

### 6.5 What this section does not do

It adds no repair verb, no force flag and no history rewrite. It does not overwrite general drift, delete foreign content or hand-edit a package file. Its one write is the proven conversion-artifact restore in section 6.2: it replaces converted worktree bytes of a declared package path whose old receipt row and pre-upgrade blob agree, by temporary file, verification and atomic rename, and it writes nothing for any other path. It then repeats the existing preflight.

## 7. H3 - collision refusal in either worktree

### 7.1 The stage-diff path set (every status, not only A/M)

Derive the **stage-diff path set** from the stage diff with rename and copy detection disabled and ext-diff disabled, NUL-delimited, so no path hides behind an R or C row and no unusual pathname is quoted, escaped or split:

~~~
git diff --name-status -z --no-ext-diff --no-renames PRE_UPGRADE_COMMIT..STAGE_INSTALL_COMMIT
~~~

Parse the output as NUL-delimited records in code: with `-z` each record is a status letter, a NUL, the path and a NUL (a rename or copy would contribute two status/path pairs, but --no-renames prevents one). Never parse a quoted line and never use a line break as a record separator. A non-zero exit, any stderr, or a record that cannot be parsed unambiguously refuses. The path set, its parent-component set and its intersection with each worktree inventory (section 7.2) are all built and checked from that one NUL-delimited parse. Keep the whole set: **every A/M path** and every path whose status is D (deleted), T (path type changed), R (renamed) or C (copied). With --no-renames a rename appears as a D row plus an A row and a copy appears as an A row, so no path is omitted from the list; if an R or C row still appears, or any other status (for example U, unmerged), treat it as a refusal rather than a row to skip. That set is the collision-gate input. A path that is A in the stage and already exists in the live worktree is the new-only destination case: it may be an ignored consumer file.

### 7.2 Structural checks: status, path type, parent path and case

For every stage-diff path, before the three per-path commands, check the classes those commands cannot see.

**Literal path discipline.** Every command in this page that takes a path argument runs under `GIT_LITERAL_PATHSPECS=1` or an equivalent literal form, so `*`, `?` and `[` in a path are never expanded as a glob. The `git cat-file` forms that name an object as `COMMIT:PATH` (`git cat-file -t`, `-e`, `blob`) take no pathspec. `git check-ignore` rejects pathspec magic (a guarded call fails with "pathspec magic not supported by this command"), so its path is supplied as one NUL-terminated `--stdin` record instead (section 8.1). `git hash-object` writes the bytes it reads and takes a literal file path, and `git update-index --cacheinfo` names an index entry rather than a pathspec; neither can expand a glob. A path command without its literal form is a refusal, not a warning.

**Inventory authority.** For each worktree, build the path inventory from NUL-delimited commands and parse it in code - never from a quoted porcelain line: git status -z --untracked-files=all --ignored, git ls-files -z, and git ls-tree -r -z HEAD (the stage HEAD in the stage worktree). Normalize every path, keep the entry class (tracked, untracked file, untracked directory, ignored file, ignored directory), and treat a trailing slash as a directory. Intersect the inventory **in code** with the stage path set from section 7.1 and with the set of every parent component of every stage path. A collision is an exact match, a parent match, or a descendant match: a stage file path with an untracked or ignored directory at or above it, a stage directory component with a file or symlink at it, or a descendant under a stage path that must be a file. Do not enumerate with a path-limited git status; intersecting parsed NUL records avoids pathspec magic, quoting and directory collapsing. A path that cannot be parsed unambiguously (NUL or invalid encoding, an unclear case alias, an unresolved directory class) refuses.

- **Status refusal.** A D or T row refuses by name before activation: a D row would delete a live path (the profile-shrink refusal in section 5.1) and a T row would replace a file with a directory, a directory with a file, or swap a symlink. An R or C row, or any other status, also refuses. The upgrade does not "resolve" a status change.
- **Path-type change.** Compare the tree mode of each path that exists on both sides: GIT_LITERAL_PATHSPECS=1 git ls-tree PRE_UPGRADE_COMMIT -- PATH and GIT_LITERAL_PATHSPECS=1 git ls-tree STAGE_INSTALL_COMMIT -- PATH. A mode difference between a file (100644), an executable file (100755), a symlink (120000) and a directory (040000) is a path-type change and refuses; a path absent on one side is already covered by its A or D status.
- **Parent-path collisions (exact component).** Take each parent component P from the inventory intersection and confirm that exact component directly. Check the tracked object type with git cat-file -t HEAD:P and the worktree entry with lstat(P): a blob (file or symlink) or a commit where the stage needs a directory refuses; a tree, or a missing component, is permitted. lstat must report a real directory (not a symlink) whenever P exists in the worktree. The inventory already carries untracked and ignored entries at P, including directory entries, so untracked or ignored content exactly at P refuses while an unrelated file deeper in the subtree neither passes nor blocks the gate. Separately, check the exact stage path on disk: lstat(PATH) must not be a directory (including an empty untracked directory), a symlink or another non-regular entry where the stage writes a file.
- **Case-only collisions and case aliases (host probe, fail closed).** Determine case sensitivity from the actual filesystem, not from core.ignorecase alone: on a Windows or macOS-like host run the case-fold check regardless of the setting; elsewhere probe by creating a uniquely named temporary file in the worktree and testing whether its upper-case and lower-case variants resolve to the same file, then removing both. An inconclusive probe is treated as case-insensitive. Case-fold every path in the stage path set, the live path set and both worktree inventories with Unicode simple case folding (not a locale collation), and refuse if a stage path case-folds equal to a different live path, if two stage paths differ only by case, or if two inventory entries are case aliases of one path. Where the filesystem's own case comparison differs from simple folding (for example NTFS), the probe result governs and an ambiguous comparison refuses.
- **Both worktrees.** Run every check above in the live worktree and in the stage worktree, the stage checks against the stage HEAD.

### 7.3 The three commands on every A/M path

For **every A/M path**, in the **live worktree**, confirm the inventory intersection with the three per-path commands. Every path-taking command in this page is literal (section 7.2), so a path containing *, ? or [ is never expanded; apply the strict exit rules in section 7.4. Every command must complete with the stated exit code and **no stderr output**; any stderr refuses.

~~~
GIT_LITERAL_PATHSPECS=1 git diff --quiet HEAD -- PATH
GIT_LITERAL_PATHSPECS=1 git diff --cached --quiet HEAD -- PATH
GIT_LITERAL_PATHSPECS=1 git status --porcelain=v1 -z --untracked-files=all --ignored -- PATH
~~~

The status command's space-separated form `GIT_LITERAL_PATHSPECS=1 git status --porcelain=v1 --untracked-files=all --ignored -- PATH` is the same content; -z is required whenever the output is parsed. The same three commands, with the same literal pathspecs, strict rules and --ignored discipline, run in both the live and stage worktrees, the stage worktree against the stage HEAD. The shorter form `GIT_LITERAL_PATHSPECS=1 git status --porcelain --untracked-files=all --ignored -- PATH` is the same machine-readable format. Every D, T, R or C path is in the set but is refused by section 7.2 instead of being cleared here: the gate never treats a missing, failed or partly read command as a pass.

### 7.4 How to read the result

- `GIT_LITERAL_PATHSPECS=1 git diff --quiet HEAD -- PATH`: exit 0 means no unstaged difference for that path; exit 1 means content is present and refuses; any exit greater than 1 is an error and refuses. Any stderr output also refuses.
- `GIT_LITERAL_PATHSPECS=1 git diff --cached --quiet HEAD -- PATH`: exit 0 means no staged difference; exit 1 means a staged change and refuses; any exit greater than 1 refuses. Any stderr output also refuses.
- `GIT_LITERAL_PATHSPECS=1 git status --porcelain=v1 --untracked-files=all --ignored -- PATH`: clean only when exit is 0, stdout is empty and stderr is empty. A row for untracked content (??) or ignored content (!!) is a collision. A non-zero exit, or any stderr, refuses even when stdout is empty: a failed status command must never read as clean.
- --untracked-files=all is required: the default collapses an untracked directory to one entry and can hide the file that collides.
- --ignored is required: the default omits ignored content. Without it, an ignored consumer file at a new-only destination is invisible to the gate and could be silently overwritten.
- A path absent from a worktree (a D row) is not cleared: its status refuses it (section 7.2).
- Any output at a parent component, any different tree mode, and any case-fold match also refuses, even when the three per-path commands are clean (section 7.2).
- An inventory path that cannot be parsed unambiguously, an unresolved directory class, or an inventory command that fails refuses the upgrade (section 7.2).

### 7.5 Refuse on any content in either worktree

The upgrade **refuses** on any content at an A/M path, and on every D, T, R or C status, every path-type change, and every parent-path, descendant, ignored-directory, case-alias or case-only collision, in either worktree. The refusal names the path, the worktree and the class (unstaged, staged, untracked, ignored, deleted, type-changed, renamed/copied, parent-blocked or case-only) and leaves the live installation unchanged. The consumer decides what to do with their content; the upgrade never overwrites, deletes or "cleans" it. The same --ignored discipline applies to the stage worktree: an ignored scratch or temp file left by the stage install is a collision too, and a D or T row left in the stage is a refusal, not stage debris.

### 7.6 When the gate runs

The gate runs **before activation**, after the stage-install commit exists and before the ref move, and it is **re-run immediately before the ref update under the repository lock** (section 5.5). The activation compares the live HEAD with the value the gate checked (expected-old-ref); a changed live HEAD, receipt hash or worktree state since the gate refuses the activation and retries nothing. It is additive to, not a replacement for, the old-receipt comparison (section 5.1) and the stage verification (section 5.4). A gate failure stops the upgrade; the stage is discarded and the live installation is unchanged.

### 7.7 Refusals

| Attempt | Refusal | What stays unchanged |
| --- | --- | --- |
| Activate while an A/M path has an unstaged edit in the live worktree | git diff --quiet returns 1; refuse and name the path | the live installation and its receipt |
| Activate while an A/M path has a staged edit in the live worktree | git diff --cached --quiet returns 1; refuse and name the path | the live installation and its receipt |
| Activate while an A/M path is untracked in either worktree | git status shows ?? and exits 0; refuse and name the path | the content and the live installation |
| Activate while an A/M path is ignored in either worktree | git status --ignored shows !! and exits 0; refuse and name the path | the ignored content and the live installation |
| Activate while a gate command fails or writes stderr | any non-zero status exit, any stderr, or a diff exit greater than 1 refuses | the live installation and its receipt |
| Activate while the live HEAD, receipt or worktree changed after the gate | the expected-old-ref comparison fails under the repository lock; no ref move | the live installation and its receipt |
| Activate while ancestry is not proven | git merge-base --is-ancestor returns non-zero; refuse before the ref move | the live installation and its receipt |
| Activate while an inventory path is ambiguous or an inventory command fails | the path and the failure are named; refuse | the content and the live installation |
| The ref advanced but files or index lag | section 5.6 recovery completes both index and worktree only for paths at their pre-upgrade state; an unexpected edit stops the upgrade | the user's edited bytes |
| Activate while the stage worktree has an ignored temp file at an A/M path | the same three commands in the stage worktree; refuse | the live installation and the stage content |
| Activate while a stage-diff path is D, T, R or C | the status and the path are named; refuse before the fast-forward | the live installation and its receipt |
| Activate while a path changes tree mode (file, executable, symlink or directory) | GIT_LITERAL_PATHSPECS=1 git ls-tree shows different modes at the same path; refuse | the live tree and its content |
| Activate while a parent component is a file, symlink, untracked or ignored in either worktree | any output or a non-tree type at the component refuses; the component is named | the content and the live installation |
| Activate while two paths differ only by case on a case-insensitive host (or where the host probe is inconclusive) | the case-fold comparison names both paths; refuse | the content and the live installation |

## 8. Record path (M1), receipt-less installs (M2) and retention wording (L1)

### 8.1 M1 - the new record path must be non-ignored, tracked and in the stage-install commit

The new record path is the published harness's -RecordPath: it must be **inside the stage root**, **not inside a declared package output**, **non-ignored**, **tracked**, and **present in the stage-install commit**, must **differ from the old receipt path**, and must **not overwrite any existing live path outside the declared package set**. The harness writes a fresh record: -AllowExistingRecord is not used, so an existing regular file at the record path is refused at exit 24 before any package write. Before staging: require the path to be inside the stage root and outside the package outputs; require it to differ from the old receipt path; require it not to exist on the live branch outside the declared package set; and test it with `git check-ignore -q -z --stdin`, supplying the path as one NUL-terminated record: `git check-ignore` consumes pathnames and rejects pathspec magic, so this NUL record is its literal form (`GIT_LITERAL_PATHSPECS=1` fails with "pathspec magic not supported by this command"). Exit 0 means ignored and refuses, exit 1 means not ignored and continues, any exit greater than 1 is an error and refuses, and any stderr refuses. After the install: check that it is tracked and present in the stage-install commit (`GIT_LITERAL_PATHSPECS=1 git ls-files --error-unmatch -- PATH` and `git cat-file -e STAGE_INSTALL_COMMIT:PATH`), and check that the stage diff, read NUL-delimited as section 7.1 requires, does not list the old receipt path. After activation, section 5.6 verifies the record path again: tracked, its index entry at the recorded stage blob, and its raw bytes at the recorded stage record bytes. An ignored record path is refused before staging; an untracked, absent or old-receipt-modifying record path is refused after the install: a record that activation would not carry is not a record.

### 8.2 M2 - a receipt-less installation cannot be upgraded

OP-4 requires the old receipt. A **receipt-less installation cannot be upgraded**: without the receipt there is no byte-identity reference, and the old-receipt comparison in section 5.1 cannot run. This is a documented limitation, not a silent pass. The fallback is the documented fresh-install-on-a-new-branch route with a new record path (the starter page's section 7.3 transition), or a stop for the owner's decision. That fallback still runs the H3 collision gate and the preservation rules; it is not an exemption from them. The upgrade never invents a receipt and never treats an absent receipt as a clean comparison.

### 8.3 L1 - the retained ref keeps the old branch head/commit

The old branch itself is not what is retained. The **old branch head/commit retained under the retained ref** is the recovery point: the branch may move or be deleted, but the retained ref keeps the pre-upgrade commit reachable. This page uses that wording and does not say "old branch retained".

## 9. Preservation invariants

- **PI-N1 (live installation untouched before activation, one scoped exception).** No P5-P9 copy runs in the live worktree; the live installation and its old receipt are unchanged until activation, except the recorded, proof-checked conversion-artifact restore in section 6.2, which is the one allowed pre-activation live write.
- **PI-N2 (old receipt retained).** The old receipt is byte-unchanged after activation; the new receipt is written inside the stage root at a new path that differs from the old receipt path and is outside the declared package outputs, and the stage diff does not modify the old receipt path.
- **PI-N3 (partial stage never activated).** A stage with a finding or an incomplete package is discarded; it is never fast-forwarded.
- **PI-N4 (activation is a two-step fast-forward).** Activation verifies ancestry explicitly, then moves the live branch by an expected-old-ref compare-and-swap (the commit point), then sets the index to the stage tree and updates the worktree byte-preservingly for every declared package path and the new record path, verifying HEAD, index and worktree at the stage state. It runs no installer copy, no force and no in-place package overwrite; the package is already committed on the stage branch.
- **PI-N5 (drift preserved; conversion artifact defined).** A differing, absent, non-file or unlisted file is drift, except a declared package path classified in section 5.1 as a conversion artifact, whose old receipt row and pre-upgrade blob raw bytes agree and whose worktree bytes differ only by the conversion. Drift is named and never overwritten, deleted or repaired; the conversion-artifact restore is the one narrow exception and is limited by PI-N6.
- **PI-N6 (byte-preserving recovery of a proven conversion artifact).** The H2 recovery restores affected paths from the blob bytes, never with a converting checkout, only after section 5.1 classifies the path as a conversion artifact, and it succeeds only when the raw bytes after the restore equal the old receipt row; otherwise it stops, leaves the bytes as drift and repeats the preflight.
- **PI-N7 (collision refusal in both worktrees, every status).** Every stage-diff path is gated in both worktrees from a NUL-delimited inventory intersected in code with the stage path and parent sets, then confirmed with literal-pathspec three commands, including ignored and untracked content; D/T/R/C refused by name; path-type, parent, descendant, ignored-directory and case-alias collisions refused; an ambiguous path or a failed command refuses. Any content refuses.
- **PI-N8 (record path carried).** The new record path is the -RecordPath input, inside the stage root and outside the package outputs, non-ignored, tracked, present in the stage-install commit, and distinct from the old receipt path; activation writes it into the live worktree and index, where it is verified tracked with the recorded stage blob and raw stage bytes.
- **PI-N9 (receipt-less installs refused).** A receipt-less installation is refused with the documented limitation and fallback, not upgraded.
- **PI-N10 (no new capability).** This page adds no code, no verb and no installer; the staged upgrade is a contract for a future implementation.

## 10. Interruption cases

A crash is not a lifecycle transition. The question for each state is only: what may exist afterwards, and is the live installation or its receipt at risk?

| ID | Interruption | May exist afterwards | Invariant | Executable? |
| --- | --- | --- | --- | --- |
| I-N1 | During the initial-install P6 copy | partial package copy in the live target; a truncated newly-copied file; no receipt | the initial-install caveat (section 4.1); the retry refuses the partial file, never resumes it | UNRUN - no install target exercised |
| I-N2 | After the initial-install copy, before or during the receipt write | 53 files present; no receipt | the initial-install caveat (section 4.1); the receipt is create-new and atomic, but the package copy is not | UNRUN - documentary |
| I-N3 | During the stage copy | partial package copy in the stage only; the live installation and its receipt are untouched | PI-N3; the partial stage is discarded | UNRUN - no stage exercised |
| I-N4 | During stage verification | a complete or partial stage; no activation | PI-N3; the live installation is unchanged | UNRUN |
| I-N5 | During activation | before the ref move: the live ref, index and worktree are at the pre-upgrade commit; after the ref move: the live ref is the stage head and the index or worktree may lag, with some declared paths at pre-upgrade bytes, the new record path possibly absent and no path outside the two trees written | PI-N4; finish step 2 in both index and worktree only for paths at their pre-upgrade state, verify HEAD, index and worktree at the stage state, and stop on unexpected edits (section 5.6) | UNRUN |
| I-N6 | During post-activation verification | the live branch at the stage head; the old receipt and the retained ref still exist | PI-N2 and section 5.6; roll back the ref, index and worktree to the pre-upgrade state, remove stage-only paths, and verify the old receipt | UNRUN |
| I-N7 | A converting checkout before the preflight | converted worktree bytes; the preflight cannot pass | PI-N5 and PI-N6; classify as a conversion artifact or drift, restore only a proven conversion artifact from blob bytes and repeat the preflight | UNRUN - the mechanism is probed in captures/GIT-PROBE.txt; the upgrade is not run |
| I-N8 | An ignored consumer file at a new-only destination | the ignored file is present; the stage adds the path | PI-N7; the gate refuses; the file is preserved | UNRUN - the status commands are probed; the upgrade is not run |
| I-N9 | During the recorded conversion restore | the target is at its original or restored bytes, never half-written; a temporary file may remain; other paths are untouched | PI-N1, PI-N5 and PI-N6; remove the temporary file, verify the target, retry from the blob, stop on unexpected content (section 6.2) | UNRUN - the mechanism is probed in captures/GIT-PROBE.txt; the restore is not run |

## 11. Refusals

| Refusal | Observable | What stays unchanged |
| --- | --- | --- |
| Old receipt absent, unreadable or not byte-identical to the live installation | the first differing or absent row is named; the upgrade stops before staging | the live installation and the old receipt |
| Conversion artifact cannot be proven: a receipt row and its pre-upgrade blob do not match | the path and the receipt-row/blob mismatch are named; the upgrade stops and the bytes are drift | the worktree bytes, the live installation and the old receipt |
| Drift at a declared package path that is not a conversion artifact | the path and the difference are named; the bytes are preserved | the drift bytes, the live installation and its receipt |
| Stage-diff path with status D, T, R or C | the status and the path are named; the upgrade refuses before activation | the live installation and its receipt |
| Path-type change, parent-path collision or case-only collision in either worktree | the path, the class and the worktree are named; refuse | the content and the live installation |
| Profile shrink (the new package drops a pre-existing path) | the missing path is named; the upgrade stops | the live installation |
| Stage verification finding | the file and the finding class are named; the stage is discarded | the live installation and its receipt |
| H3 collision in either worktree | the path, the worktree and the content class (unstaged, staged, untracked, ignored, parent-blocked, case-only) are named; the upgrade refuses | the content, the live installation and its receipt |
| New record path ignored or untracked | the path is named; the upgrade refuses before staging | the live installation |
| New record path equals the old receipt path or would overwrite a live path outside the declared package set | the path and the collision are named; the upgrade refuses before staging | the live installation and the old receipt |
| Restore target is a symlink, a non-regular file, or resolves outside the worktree | lstat of the target or an ancestor fails the check; the original bytes stay and the upgrade stops | the original bytes and the live installation |
| Restore write, temporary verification or rename fails | the temporary file is removed, the original bytes are kept, and the restore is retried from the blob | the original bytes |
| Gate or activation precondition changes between the check and the ref update | the expected-old-ref comparison fails under the repository lock; no fast-forward | the live installation and its receipt |
| Activation precondition fails (live branch moved, receipt changed, ancestry not proven, expected old ref changed, a staged change anywhere in the live index) | the failed precondition is named; no ref move and no index write | the live installation, its receipt and the consumer's staged content |
| Ref advanced but files or index lag | section 5.6 recovery; only paths at their pre-upgrade state are completed, in both index and worktree; an unexpected edit stops the upgrade | the user's edited bytes |
| New record path missing, untracked or byte-different after activation | section 5.6 verification fails; roll back non-destructively; a live tree short its new receipt is never a pass | the pre-upgrade installation and the old receipt |
| Shared-branch rollback range contains a merge commit | the range is not linear; no mainline is guessed and no merge commit is reverted; the rollback stops and escalates | the stage and pre-upgrade content; the owner decides the revert mainline |
| Conversion restore interrupted | the temporary file is removed and the target verified; retry from the blob; an unexpected edit stops | the original or restored bytes |
| Inventory path ambiguous or inventory command failure | the path and the failure are named; refuse | the content and the live installation |
| Record path outside the stage root or inside a package output | the path is named; refuse before staging | the live installation and the old receipt |
| Converting setting cannot be corrected | the affected paths and the setting are named; the upgrade stops and escalates | the live installation; no converted upgrade |
| Receipt-less installation | the missing receipt is named; the documented limitation and fallback apply | the live installation |

## 12. Acceptance rows

The three WS5 acceptance rows are stated here and executed from the WS5 package (A-ROWS.json). They are not self-certifying: a pass is a recorded command result at the implementation head, not a claim in this page.

| Row | Owner condition (exact) | Mechanism (separate expansion) |
| --- | --- | --- |
| AR-1 | distinguish an interrupted initial install from a staged upgrade and record what can remain in each | H1: OP-1 in the live target can leave a partial package copy, a possibly truncated file and no receipt; OP-4 runs P5-P9 only in the disposable stage, the live installation and receipt are untouched before activation, a partial stage is discarded, and activation is a git fast-forward. |
| AR-2 | restore affected paths from blob bytes and repeat preflight | H2: classify a path as a conversion artifact only when its old receipt row equals the pre-upgrade blob raw bytes and the worktree differs only by the conversion; restore only a proven conversion artifact from the blob bytes (git cat-file, or a clean index under the corrected setting), never a converting checkout; write by temporary file, verify the raw SHA-256 against the receipt row, rename atomically, and repeat the preflight; any path that cannot be proven is drift and is preserved. |
| AR-3 | refuse a collision in either worktree, including ignored or untracked content | H3: derive every stage-diff path from the NUL-delimited `git diff --name-status -z --no-ext-diff --no-renames PRE..STAGE` and parse its records in code - every A/M path and every D/T/R/C path. Build each worktree's NUL-delimited inventory from git status -z --untracked-files=all --ignored, git ls-files -z and git ls-tree -r -z, intersect it in code with the stage path and parent sets, then confirm every A/M path with GIT_LITERAL_PATHSPECS=1 git diff --quiet HEAD -- PATH, GIT_LITERAL_PATHSPECS=1 git diff --cached --quiet HEAD -- PATH and GIT_LITERAL_PATHSPECS=1 git status --porcelain=v1 -z --untracked-files=all --ignored -- PATH under the strict exit/stderr rules. Refuse D, T, R and C by name, compare GIT_LITERAL_PATHSPECS=1 git ls-tree modes for a path-type change, and refuse any parent, descendant, ignored-directory, case-alias or ambiguous-path collision or command failure. |

These rows carry the owner's exact three sentences from #910 issuecomment-7475659498; the H1/H2/H3 tags and the mechanism clauses are the stated expansion in the separate column and in sections 4, 6 and 7. The design note is _A/evidence/ws0-r2-upgrade-2026-12-06/DESIGN-RESOLUTION-H1H3.md; its H1, H2 and H3 sections are the source of the expansion. Revision 2 rewrote the AR-3 mechanism after Stage F finding F-03 to cover every stage-diff status and the path-type, parent-path and case-only classes; the owner sentence in the criterion column is not edited. Revision 3 aligned the AR-2 mechanism with section 6 and with the A-ROWS R3 AR-2 (conversion-artifact classification, receipt/blob verification, only a proven conversion artifact). Revision 4 applied the owner's D1-D4 decisions (MONITOR 7482832281) to sections 4, 5, 6, 7, 8 and 9; the owner sentences are unchanged in every revision. Revision 5 corrected the activation write set and index state, the stage-install commit construction, the rollback set, the NUL-delimited stage-diff set and the literal-pathspec discipline; it does not edit the owner sentences. The Stage A package (A-ROWS.json) is not edited by this page; the planner rebinds it to the new head.

## 13. UNRUN register

- No install target was chosen, created or written; no consumer repository was chosen.
- No initial install, staged upgrade, activation, rollback, recovery or verify run is executed by this page.
- The two shipped install scripts are not on main at this base (WS4 PR #1314 is open); this page names their planned paths but does not link them and does not claim they exist.
- The three WS5 acceptance rows are UNRUN at this base; Stage E runs them at the implementation head.
- The H2 mechanism is probed in a scratch repository only (captures/GIT-PROBE.txt); no consumer worktree is restored.
- The H3 commands are probed in a scratch repository only; no collision gate is run against a live or stage worktree.
- The revised H2 conversion-artifact classification and the revised H3 gate are documentary; no conversion-artifact restore and no extended collision gate has been run against a live or stage worktree.
- The revision 2, revision 3, revision 4 and revision 5 text has not been re-reviewed; Stage D, E and F re-run at this head.
- The two-step activation, the ref-lag recovery, the -Tgt and -RecordPath mapping, the committed-attribute check and the NUL-delimited inventory are documentary; none has been executed against a live or stage worktree.
- The stage-install commit construction, the new record path's materialization and verification, and the full rollback set are documentary; none has been executed against a live or stage worktree.
- The consumer's Git policy is read as evidence and not changed; no host conversion round-trip or per-file byte-equal activation has been run.
- The atomic-restore procedure, the repository lock and expected-old-ref activation, the host case probe and the record-path distinctness check are documentary; none has been executed against a live or stage worktree.
- The A-ROWS evidence package is rebound by the planner to this head; this page does not edit the package.
- No Windows, macOS or Linux native run is executed; the design claims no host-specific result.
- The WS0-R2 correction is parked and selected first; this page is subordinate to it and is not the superseding authority (section 1). It adopts the H1/H2/H3 conditions but does not claim the lifecycle page is corrected on main.
- The re-pin is not run; it is a later WS5 stage, gated by PLAN.md section 8.
- The December 8 unaided pre-WS1 baseline is not run, not modified and not linked by this page.

## 14. Traceability

| Reference | Relationship |
| --- | --- |
| _A/evidence/ws0-r2-upgrade-2026-12-06/DESIGN-RESOLUTION-H1H3.md | The design handoff: H1, H2 and H3 and their design fixes. This page carries them for the native install as a subordinate statement (section 1). |
| #910 issuecomment-7469537178 | The posted design note; the three conditions are taken from it. |
| #910 issuecomment-7475099010 and issuecomment-7475659498 | The Stage A draft authorization and the later row instruction for WS5. |
| #910 issuecomment-7482832281 | The owner's WS5 design decision MONITOR of 2026-12-07T13:01:38Z: D1-C (ancestry and expected old ref, ref-lag recovery, raw-byte verification, stop on unexpected edits), D2-A (recorded proof-checked conversion restore only, drift preserved), D3-A (committed attributes or per-file byte equality, consumer policy left alone, -Tgt and -RecordPath mapping), D4-C (NUL-delimited inventory and literal per-path confirmation). |
| #910 issuecomment-7477745216 | The owner decision MONITOR of 2026-12-07T09:31:58Z: O-WS5-1 selects WS0-R2 first and declines this page as the superseding authority; O-WS5-2 reopens the two High design findings corrected in revision 2. |
| [the Stage F review cited by O-WS5-2](https://github.com/ModernNomad-98/Project-Aegis/pull/1321#pullrequestreview-6218269148) | The review at 81f0ffdb whose two High design findings F-02 and F-03 revision 2 corrects. |
| [the install lifecycle design](consumer-install-verify-repair-v1.md) | The base page whose section 5.4, OP-4 and PI-15 describe the earlier verified-replace model; the WS0-R2 correction is the separate record. |
| [the decisions record](consumer-install-verify-repair-decisions-v1.md) | Decisions D1-D5 and the owner decisions; this page changes no decision. |
| [the starter package page](../consumer-starter-package.md) | The documented P0-P9 install, the receipt and aggregate, the v1-to-v2 transition, and the limits this page builds on. |
| [the Aegis Maturity Package record](../roadmaps/aegis-maturity-package.md) | The readable program item and its boundaries. |
| scripts/consumer-install/install-mode.ps1 and scripts/consumer-install/install-starter.ps1 | The WS4 shipped install scripts; not on main at this base (WS4 PR #1314), so named in text, not linked. |
| _A/evidence/ws5-native-2026-12-07/A-ROWS.json | The WS5 acceptance rows AR-1, AR-2 and AR-3, with executable closures. |

**Reviewability limitation (accepted).** The WS5 evidence package - PLAN.md, A-ROWS.json, plan-binding.json and the captures including GIT-PROBE.txt - lives outside the repository under _A/evidence/ws5-native-2026-12-07/, so a reviewer of the published branch cannot fetch it. This page records the paths and the sha256 values it relies on (for example the design note above), which lets a reviewer holding the package verify them; without the package those references are documentary and the page's own statements stand alone. This is an accepted limitation of this revision, not a claim that the evidence is publicly retrievable; moving the package into the repository or adding immutable links is a separate decision.

## 15. Change discipline

- **No new verb and no code.** This page documents the staged upgrade; it does not implement it. A later implementation needs its own plan, tests, audit, validation and review, and the owner's grant where a protected path is touched.
- **The staged upgrade is OP-4's contract, not a new capability.** It uses the existing install P5-P9, the read-only verifier, the receipt and git branches/worktrees/fast-forward. It adds no registry, schema or hook.
- **The initial install is not restated as staged.** Any sentence that says the installer writes only the staged target, or that a partial copy can exist only in the stage, must be scoped to the staged upgrade; the initial-install partial-copy caveat of section 4.1 survives.
- **The receipt is not the only non-additive write.** Activation's tree replacement is a non-additive write and is stated as such.
- **A converting checkout is not a recovery tool.** The only H2 recovery is the blob-byte restore in section 6, and only for a proof-checked conversion artifact; drift is never restored.
- **No in-place claim survives.** The page does not say the old install remains intact until the new record is written, does not say the upgrade is an in-place replace, and does not use the receipt-is-the-only-non-additive-write claim; the old sentence appears only as a base fact in the F1 row, marked false for the staged upgrade.
- **The page is subordinate, not authority.** WS0-R2 (#1313) is selected first; while the lifecycle design conflicts, this page does not govern and its contract is deferred (section 1).
- **Only a proven conversion artifact is written.** The H2 restore is limited to a declared package path whose old receipt row and pre-upgrade blob agree; general drift is never overwritten (section 6).
- **The collision gate covers every stage-diff status.** D/T/R/C as well as A/M, with path-type, exact parent-path, descendant, ignored-directory and case-alias collisions, in both worktrees, from a NUL-delimited inventory intersected in code and confirmed with literal pathspecs; every gate command is read by its exit code and stderr, not its stdout alone (section 7).
- **Activation has one commit point.** Ancestry and the expected old ref are checked before activation; the ref move is the commit point and the index and worktree update is a separate, recoverable step for every declared package path and the new record path; raw bytes are verified and unexpected user edits stop recovery (sections 5.5 and 5.6).
- **The stage-install commit is built from verified bytes.** The stage tree is written from `git hash-object -w --no-filters` blobs and `git update-index --cacheinfo` entries; `git add` is not used for the package or record paths, and every blob is re-read against its stage receipt row before activation (section 5.3).
- **The rollback restores the whole state.** The ref, index and worktree return to the pre-upgrade state and stage-only paths are removed only after backup; a shared-branch revert range must be linear, and a merge commit in it escalates rather than choosing a mainline (section 5.6).
- **The consumer's Git policy is not changed.** Committed attributes are read as evidence and byte identity is proven per file; no core.autocrlf or .gitattributes setting is changed by this design (sections 5.4, 5.5 and 6).
- **The record path is a harness input.** -Tgt is the stage root and -RecordPath is a fresh receipt inside it, distinct from the old receipt, which is retained (sections 5.3 and 8.1).
- **The restore is atomic and proof-checked.** The H2 restore writes a temporary file, verifies the raw SHA-256 against the receipt row and renames atomically; a failed write keeps the original bytes and is retried, never treated as drift (section 6.2).
- **The record path is distinct.** The new record path differs from the old receipt path, and the stage diff never modifies the old receipt (sections 5.3, 5.4 and 8.1).
- **A moved base voids the line anchors.** Re-read the base facts and re-run the closures at the implementation head.
