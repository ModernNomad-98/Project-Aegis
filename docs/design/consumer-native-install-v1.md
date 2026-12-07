# Native install - staged upgrade and recovery - v1 design

**Status:** design-first page for **WS5, Native install - staged upgrade and recovery**, of the Aegis non-technical-user fix plan v2. **Base:** main b9c091631bc95a694d5a02baf778152270fd6321, tree d563d277266dad183dd3778e119be96efd5161f5. **Scope:** this page, plus the WS5 acceptance rows that are recorded outside the repository at _A/evidence/ws5-native-2026-12-07/A-ROWS.json. **It adds no code, no verb, no installer, no updater and no capability.** No install target, stage, activation, rollback or upgrade is executed by this page. The whole contract is **UNRUN** (see section 13).

**Revision 2 - Stage F corrections.** This revision corrects F-01, F-02 and F-03 from the Stage F review at `81f0ffdb`, under the owner's decision MONITOR 7477745216 (O-WS5-1 and O-WS5-2, 2026-12-07T09:31:58Z). F-01 makes this page subordinate to WS0-R2 (#1313), not its superseding authority (section 1). F-02 defines the conversion-artifact state and its ordering against drift preservation (sections 5.1, 6, 9 and 11). F-03 extends the collision gate to every stage-diff status, path-type, parent-path and Windows case-only collisions (sections 7, 9 and 11). The three owner acceptance sentences are unchanged.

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
| **A/M path** | A path whose status is A or M in git diff --name-status PRE..STAGE. |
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

P5-P9 run **only in the disposable stage**, not in the live target. Before activation, **the live installation and its receipt are untouched**. A partial package copy, a partial stage commit or a failed stage verification leaves only stage content, and **a partial stage is discarded**, never activated. Activation is a git fast-forward; it is a non-additive tree replacement, not an installer copy. An interrupted activation leaves the live branch ref at the pre-upgrade commit or the stage head, and the live worktree may be partially updated by git; recovery uses the retained ref. A post-activation verification failure rolls back to the pre-upgrade commit and re-verifies the old receipt.

### 4.3 What can remain in each (the H1 table)

| Interruption point | Interrupted initial install (OP-1) | Staged upgrade (OP-4) |
| --- | --- | --- |
| During P5 destination pre-checks | nothing written; the live target is unchanged | nothing written; the live installation is unchanged; the stage has no package bytes |
| During P6 copy | some declared files copied; a newly copied file may be truncated; no receipt; the live target is the copy destination | a partial package copy exists only in the stage; the live installation and its receipt are untouched |
| After the copy, before or during P9 | 53 files present and **no receipt** (record-phase failure) | the stage may hold a complete package with no stage record; the live installation and its receipt are untouched; the stage is discarded |
| During stage verification | not applicable: the initial install has no stage | a stage finding stops the upgrade; the live installation is unchanged; the partial stage is never activated |
| During activation | not applicable: the initial install has no activation | the branch ref is at the pre-upgrade commit or the stage head; the worktree may be partially updated; recover from the retained ref; no installer copy is involved |
| After activation, during post-activation verification | not applicable | roll back to the pre-upgrade commit (or revert the activation if later commits exist) and verify the old receipt |
| Recovery point | the pinned source and the consumer's decision to remove or restore the named file | the pre-upgrade commit, the retained ref and the old receipt |

### 4.4 The receipt is not the only non-additive write

The receipt write is create-new and atomic, so an interrupted receipt write leaves no partial receipt. That property is real, but **the receipt is not the only non-additive write**: activation's tree replacement is a non-additive write. The staged upgrade replaces the live package tree at the fast-forward, and the old receipt is retained beside it. Any sentence that treats the receipt as the only non-additive write is false for the staged upgrade and is not used here.

## 5. The staged upgrade contract (OP-4)

### 5.1 Old-receipt comparison (before staging)

Recompute every old receipt row and the aggregate from the live installation, and hash the old receipt itself. Require the live installation to be **byte-identical to its own old receipt**: per-file bytes, LF count and SHA-256, plus the aggregate. The receipt is evidence of identity, not a signature or a tamper-proof seal; a consistent alteration of both the receipt and the files is outside this comparison and remains the operator's attestation.

Every difference, absence, non-file or unlisted file in a declared package directory is classified before any write. A **conversion artifact** is a declared package path whose worktree bytes differ from its old receipt row only by the CRLF/EOL conversion that core.autocrlf or a .gitattributes eol rule would produce, and whose pre-upgrade blob raw bytes exactly match the old receipt row. A conversion artifact is not drift: section 6 may restore it from its blob bytes as the one defined exception to the preservation rule. Every other difference is **drift**: an absent, non-file or unlisted file, a path whose blob bytes do not match its receipt row, or a converted path whose receipt-row/blob identity cannot be proven. Drift stops the upgrade before staging and is named; its bytes are **preserved, never overwritten, deleted or repaired**. Classification precedes any restore: a path is never restored first and classified afterwards. A package that drops a pre-existing path is a **profile shrink**; it is refused by name and needs a separate owner decision.

### 5.2 Separate stage worktree and the stage-clear commit

Create a new branch from the live installation's pre-upgrade commit and check it out in a **separate worktree**. In that worktree only, a **stage-clear commit** removes the old declared package paths. The new package must declare every old path; a profile shrink is refused as in section 5.1. The live worktree and the live branch are not changed.

### 5.3 Install in the stage

Run P5-P9 with the new pinned source and a new record path, **in the stage only**. The stage destinations are empty after the stage-clear commit, so 20/22/31 compare only stage-local content with the new source. Ordinary version differences are not refusals. The old receipt is not edited.

### 5.4 Verify the staged target before activation

Run the read-only verifier against the stage: every new path, the new receipt rows and aggregate, and the stage diff from the pre-upgrade commit. The stage diff must touch only declared package paths plus the new record path. Any finding stops the upgrade. The live installation is unchanged, and a partial stage is never activated.

### 5.5 Activate by fast-forward

Activation requires all of the following:

1. The live branch is at the pre-upgrade commit.
2. The H3 collision gate in section 7 is clean on every stage-diff path - every A/M path and every D/T/R/C path - in both worktrees.
3. The old receipt is at its preflight hash.
4. The stage verification in section 5.4 is clean.
5. The stage head is a descendant of the pre-upgrade commit, so a fast-forward is possible.
6. The pre-upgrade commit is recorded under a retained ref.

Record the retained ref, then **activate by fast-forward**: move the live branch to the stage head with git merge --ff-only (or an equivalent fast-forward that refuses a non-descendant). Never force. Activation runs no installer copy. The package is already committed on the stage branch.

### 5.6 Verify after activation, or recover

Re-run the read-only verifier against the new receipt after activation. On failure, roll back the live branch to the pre-upgrade commit (or revert the activation if later commits exist) and verify the old receipt. No package file is hand-edited in any recovery step.

### 5.7 Interruption and recovery states

| State | What can remain | Recovery |
| --- | --- | --- |
| Stage copy interrupted | a partial package copy in the stage worktree; the live installation and its receipt are untouched | discard the stage and retry; never resume the partial stage into the live tree |
| Stage verification fails | a complete or partial stage; the live installation is unchanged | discard the stage; fix the source or the stage; never activate a stage that has a finding |
| Activation interrupted | the live branch ref at the pre-upgrade commit or the stage head; the live worktree may be partially updated by git | re-read the ref and status; complete the fast-forward or restore the pre-upgrade tree from the retained ref; no installer copy is involved |
| Post-activation verification fails | the live branch at the stage head; the old receipt and the retained ref still exist | roll back to the pre-upgrade commit (or revert) and verify the old receipt; stop and escalate if byte identity cannot be restored |
| Converting checkout before the preflight | converted worktree bytes; the preflight cannot pass | classify each affected path as a conversion artifact or drift; restore only a proven conversion artifact from the blob bytes and repeat the preflight (section 6); drift stops the upgrade |
| Collision in either worktree | the live installation is unchanged; the upgrade is refused | every stage-diff path is gated, including D/T/R/C, path-type, parent-path and case-only conflicts; name the path and content class; the consumer decides what to do with the content; never overwrite it |

## 6. H2 - byte-preserving recovery after a converting checkout

### 6.1 The failure

A checkout run under a converting setting (core.autocrlf true, or an eol attribute in .gitattributes) writes converted bytes into the worktree. **Correcting core.autocrlf or .gitattributes does not rewrite bytes already converted in the worktree.** The per-path preflight therefore cannot pass until the affected paths are restored byte-for-byte. A "fix" that runs another converting checkout can write the converted bytes again; the setting change and the checkout are not a repair. The recovery below is limited to paths classified in section 5.1 as conversion artifacts; a converted path whose identity cannot be proven against the old receipt is drift and is preserved (section 6.5).

### 6.2 Restore the affected paths from the blob bytes

Identify the affected paths from the preflight findings or the old-receipt byte comparison. Before writing, classify each affected path under section 5.1, and require all of the following or stop: the path is a declared package path; its old receipt row matches the raw SHA-256 of the pre-upgrade blob; and its worktree bytes differ from that receipt row only by the conversion. A path that fails any condition is **drift**, not a conversion artifact: it is preserved and the upgrade stops. Restore only a proven conversion artifact, from the pre-upgrade commit:

1. **git cat-file path.** Read the blob and write it with a byte-preserving redirect. On Windows, a raw redirect through cmd is byte-preserving; a text-mode redirect is not guaranteed to be. On a POSIX shell the ordinary > redirect writes the command's stdout bytes, which is byte-preserving; that path was not probed here.
   ~~~
   git cat-file blob PRE_UPGRADE_COMMIT:PATH
   ~~~
   Write that output to PATH without changing its bytes.
2. **Clean-index path.** With the index holding the pre-upgrade blob and the corrected setting in place, write the path from the clean index:
   ~~~
   git checkout-index --force -- PATH
   ~~~

Never use a converting checkout for this restore: git checkout -- PATH and git restore PATH apply the same conversion machinery and can re-write converted bytes. The scratch probe in captures/GIT-PROBE.txt shows a converting checkout converting LF to CRLF, the corrected setting leaving the converted bytes in place, and both byte-preserving methods restoring the blob bytes.

Verify the restore with the **raw bytes** of the file: the SHA-256 of the file must equal the old receipt row (or the blob's raw bytes). Do not rely on git hash-object alone as a byte check: it applies the clean filter, so it can report the blob identity for a converted worktree file. A restored path whose raw SHA-256 does not equal the old receipt row is not a conversion artifact after all: stop, treat its bytes as drift and do not retry with a converting checkout.

If the blob's raw bytes at the pre-upgrade commit do not match the old receipt row - for example because a conversion was committed before or after the receipt was written - the path is not a conversion artifact. Its receipt-row/blob identity cannot be proven, so the upgrade stops and escalates, and it never rewrites history to make the bytes fit.

### 6.3 Repeat the preflight

After the restore, **repeat the preflight**: re-run the same per-path P5 destination pre-checks or the old-receipt byte comparison against the restored paths. Only a clean preflight proceeds. The restore is not a repair: it touches only the affected paths, it does not overwrite unrelated consumer content, and it does not change the pinned source. A restored path that still differs after the restore is drift: the upgrade stops and does not restore it again.

### 6.4 The uncorrectable-setting fallback

If the converting setting cannot be corrected on the host (for example a policy that fixes core.autocrlf or an attribute the consumer cannot change), stop and escalate. This uncorrectable-setting fallback is not the normal recovery in sections 6.2 and 6.3: it stops the upgrade, and it never rewrites history or runs a converting checkout to make the bytes fit. A consumer who cannot correct the setting does not get a silent converted upgrade.

### 6.5 What this section does not do

It adds no repair verb, no force flag and no history rewrite. It does not overwrite general drift, delete foreign content or hand-edit a package file. Its one write is the proven conversion-artifact restore in section 6.2: it replaces converted worktree bytes of a declared package path whose old receipt row and pre-upgrade blob agree, and it writes nothing for any other path. It then repeats the existing preflight.

## 7. H3 - collision refusal in either worktree

### 7.1 The stage-diff path set (every status, not only A/M)

Derive the **stage-diff path set** from the stage diff with rename and copy detection disabled, so no path hides behind an R or C row:

~~~
git diff --name-status --no-renames PRE_UPGRADE_COMMIT..STAGE_INSTALL_COMMIT
~~~

Keep the whole set: **every A/M path** and every path whose status is D (deleted), T (path type changed), R (renamed) or C (copied). With --no-renames a rename appears as a D row plus an A row and a copy appears as an A row, so no path is omitted from the list; if an R or C row still appears, or any other status (for example U, unmerged), treat it as a refusal rather than a row to skip. That set is the collision-gate input. A path that is A in the stage and already exists in the live worktree is the new-only destination case: it may be an ignored consumer file.

### 7.2 Structural checks: status, path type, parent path and case

For every stage-diff path, before the three per-path commands, check the classes those commands cannot see.

- **Status refusal.** A D or T row refuses by name before activation: a D row would delete a live path (the profile-shrink refusal in section 5.1) and a T row would replace a file with a directory, a directory with a file, or swap a symlink. An R or C row, or any other status, also refuses. The upgrade does not "resolve" a status change.
- **Path-type change.** Compare the tree mode of each path that exists on both sides: git ls-tree PRE_UPGRADE_COMMIT -- PATH and git ls-tree STAGE_INSTALL_COMMIT -- PATH. A mode difference between a file (100644), an executable file (100755), a symlink (120000) and a directory (040000) is a path-type change and refuses; a path absent on one side is already covered by its A or D status.
- **Parent-path collisions.** For each stage path, check every parent component, shallowest first: a stage path dir/file cannot activate if the live worktree has a file, symlink, untracked file or ignored file named dir. Apply the same three per-path commands to each parent component P - git diff --quiet HEAD -- P, git diff --cached --quiet HEAD -- P and git status --porcelain=v1 --untracked-files=all --ignored -- P - and check the component's object type with git cat-file -t HEAD:P. Any content at a component, or a non-tree type (blob or commit) where the stage needs a directory, refuses; a tree, or a component that does not exist yet, is permitted - activation creates a new directory and a missing component is not itself a collision.
- **Windows case-only collisions.** On a case-insensitive host (core.ignorecase true is the signal), build the stage path list, the live path list and the worktree inventories of both worktrees from git ls-tree -r --name-only, git ls-files --cached and git status --porcelain=v1 --untracked-files=all --ignored, then case-fold every path with Unicode simple case folding, not a locale collation. If a stage path case-folds equal to a different live path, or two stage paths differ only by case, refuse: Windows would write one over the other, and a case-only rename is a refusal there, not a rename.
- **Both worktrees.** Run every check above in the live worktree and in the stage worktree, the stage checks against the stage HEAD.

### 7.3 The three commands on every A/M path

For **every A/M path**, in the **live worktree**, require all three of the following to be empty:

~~~
git diff --quiet HEAD -- PATH
git diff --cached --quiet HEAD -- PATH
git status --porcelain=v1 --untracked-files=all --ignored -- PATH
~~~

The same three commands, with the same --ignored discipline, run in the **stage worktree** against the stage HEAD. The shorter form git status --porcelain --untracked-files=all --ignored -- PATH is the same machine-readable format. Every D, T, R or C path is in the set but is refused by section 7.2 instead of being cleared here: the gate never treats a missing command as a pass.

### 7.4 How to read the result

- git diff --quiet HEAD -- PATH exits 0 when the worktree has no unstaged difference for that path, and 1 when it does. A non-zero exit means **content is present** and the gate must refuse. An exit greater than 1 is an error and is also a refusal, never a clean result.
- git diff --cached --quiet HEAD -- PATH exits 0 when the index has no staged difference for that path, and 1 when it does. A staged change is content and must refuse.
- git status --porcelain=v1 --untracked-files=all --ignored -- PATH prints a row for untracked content (??) and for ignored content (!!), and **exits 0 even when it prints**. Test the output, not the exit code. Any output is a collision.
- --untracked-files=all is required: the default collapses an untracked directory to one entry and can hide the file that collides.
- --ignored is required: the default omits ignored content. Without it, an ignored consumer file at a new-only destination is invisible to the gate and could be silently overwritten.
- A path absent from a worktree (a D row) is not cleared: its status refuses it (section 7.2).
- Any output at a parent component, any different tree mode, and any case-fold match also refuses, even when the three per-path commands are empty (section 7.2).

### 7.5 Refuse on any content in either worktree

The upgrade **refuses** on any content at an A/M path, and on every D, T, R or C status, every path-type change, every parent-path collision and every case-only collision, in either worktree. The refusal names the path, the worktree and the class (unstaged, staged, untracked, ignored, deleted, type-changed, renamed/copied, parent-blocked or case-only) and leaves the live installation unchanged. The consumer decides what to do with their content; the upgrade never overwrites, deletes or "cleans" it. The same --ignored discipline applies to the stage worktree: an ignored scratch or temp file left by the stage install is a collision too, and a D or T row left in the stage is a refusal, not stage debris.

### 7.6 When the gate runs

The gate runs **before activation**, after the stage-install commit exists and before the fast-forward. It is additive to, not a replacement for, the old-receipt comparison (section 5.1) and the stage verification (section 5.4). A gate failure stops the upgrade; the stage is discarded and the live installation is unchanged.

### 7.7 Refusals

| Attempt | Refusal | What stays unchanged |
| --- | --- | --- |
| Activate while an A/M path has an unstaged edit in the live worktree | git diff --quiet returns 1; refuse and name the path | the live installation and its receipt |
| Activate while an A/M path has a staged edit in the live worktree | git diff --cached --quiet returns 1; refuse and name the path | the live installation and its receipt |
| Activate while an A/M path is untracked in either worktree | git status shows ??; refuse and name the path | the content and the live installation |
| Activate while an A/M path is ignored in either worktree | git status --ignored shows !!; refuse and name the path | the ignored content and the live installation |
| Activate while the stage worktree has an ignored temp file at an A/M path | the same three commands in the stage worktree; refuse | the live installation and the stage content |
| Activate while a stage-diff path is D, T, R or C | the status and the path are named; refuse before the fast-forward | the live installation and its receipt |
| Activate while a path changes tree mode (file, executable, symlink or directory) | git ls-tree shows different modes at the same path; refuse | the live tree and its content |
| Activate while a parent component is a file, symlink, untracked or ignored in either worktree | any output or a non-tree type at the component refuses; the component is named | the content and the live installation |
| Activate while two paths differ only by case on a case-insensitive host | the case-fold comparison names both paths; refuse | the content and the live installation |

## 8. Record path (M1), receipt-less installs (M2) and retention wording (L1)

### 8.1 M1 - the new record path must be non-ignored, tracked and in the stage-install commit

The new record path must be **non-ignored**, **tracked**, and **present in the stage-install commit**. Before staging, check that the path is not ignored (git check-ignore -q PATH exits non-zero for a non-ignored path). After the install, check that it is tracked and present in the stage-install commit (git ls-files --error-unmatch PATH and git cat-file -e STAGE_INSTALL_COMMIT:PATH). An ignored or untracked record path is refused before staging: a record that activation would not carry is not a record.

### 8.2 M2 - a receipt-less installation cannot be upgraded

OP-4 requires the old receipt. A **receipt-less installation cannot be upgraded**: without the receipt there is no byte-identity reference, and the old-receipt comparison in section 5.1 cannot run. This is a documented limitation, not a silent pass. The fallback is the documented fresh-install-on-a-new-branch route with a new record path (the starter page's section 7.3 transition), or a stop for the owner's decision. The upgrade never invents a receipt and never treats an absent receipt as a clean comparison.

### 8.3 L1 - the retained ref keeps the old branch head/commit

The old branch itself is not what is retained. The **old branch head/commit retained under the retained ref** is the recovery point: the branch may move or be deleted, but the retained ref keeps the pre-upgrade commit reachable. This page uses that wording and does not say "old branch retained".

## 9. Preservation invariants

- **PI-N1 (live installation untouched before activation).** No P5-P9 copy runs in the live worktree; the live installation and its old receipt are unchanged until the fast-forward.
- **PI-N2 (old receipt retained).** The old receipt is byte-unchanged after activation; the new receipt is written at a new path in the stage.
- **PI-N3 (partial stage never activated).** A stage with a finding or an incomplete package is discarded; it is never fast-forwarded.
- **PI-N4 (activation is a fast-forward).** Activation runs no installer copy, no force and no in-place package overwrite; the package is already committed on the stage branch.
- **PI-N5 (drift preserved; conversion artifact defined).** A differing, absent, non-file or unlisted file is drift, except a declared package path classified in section 5.1 as a conversion artifact, whose old receipt row and pre-upgrade blob raw bytes agree and whose worktree bytes differ only by the conversion. Drift is named and never overwritten, deleted or repaired; the conversion-artifact restore is the one narrow exception and is limited by PI-N6.
- **PI-N6 (byte-preserving recovery of a proven conversion artifact).** The H2 recovery restores affected paths from the blob bytes, never with a converting checkout, only after section 5.1 classifies the path as a conversion artifact, and it succeeds only when the raw bytes after the restore equal the old receipt row; otherwise it stops, leaves the bytes as drift and repeats the preflight.
- **PI-N7 (collision refusal in both worktrees, every status).** Every stage-diff path is gated in both worktrees: every A/M path with the three commands, including ignored and untracked content; D/T/R/C refused by name; path-type, parent-path and case-only collisions refused. Any content refuses.
- **PI-N8 (record path carried).** The new record path is non-ignored, tracked and present in the stage-install commit.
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
| I-N5 | During activation | branch ref at the pre-upgrade commit or the stage head; the worktree may be partially updated by git | PI-N4; recover from the retained ref | UNRUN |
| I-N6 | During post-activation verification | the live branch at the stage head; the old receipt and the retained ref still exist | PI-N2; roll back and verify the old receipt | UNRUN |
| I-N7 | A converting checkout before the preflight | converted worktree bytes; the preflight cannot pass | PI-N5 and PI-N6; classify as a conversion artifact or drift, restore only a proven conversion artifact from blob bytes and repeat the preflight | UNRUN - the mechanism is probed in captures/GIT-PROBE.txt; the upgrade is not run |
| I-N8 | An ignored consumer file at a new-only destination | the ignored file is present; the stage adds the path | PI-N7; the gate refuses; the file is preserved | UNRUN - the status commands are probed; the upgrade is not run |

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
| Activation precondition fails (live branch moved, receipt changed, stage not a descendant) | the failed precondition is named; no fast-forward | the live installation and its receipt |
| Converting setting cannot be corrected | the affected paths and the setting are named; the upgrade stops and escalates | the live installation; no converted upgrade |
| Receipt-less installation | the missing receipt is named; the documented limitation and fallback apply | the live installation |

## 12. Acceptance rows

The three WS5 acceptance rows are stated here and executed from the WS5 package (A-ROWS.json). They are not self-certifying: a pass is a recorded command result at the implementation head, not a claim in this page.

| Row | Owner condition (exact) | Mechanism (separate expansion) |
| --- | --- | --- |
| AR-1 | distinguish an interrupted initial install from a staged upgrade and record what can remain in each | H1: OP-1 in the live target can leave a partial package copy, a possibly truncated file and no receipt; OP-4 runs P5-P9 only in the disposable stage, the live installation and receipt are untouched before activation, a partial stage is discarded, and activation is a git fast-forward. |
| AR-2 | restore affected paths from blob bytes and repeat preflight | H2: restore the affected paths from the pre-upgrade blob with git cat-file or from a clean index under the corrected setting, never a converting checkout; verify raw bytes and repeat the preflight. |
| AR-3 | refuse a collision in either worktree, including ignored or untracked content | H3: derive every stage-diff path with git diff --name-status --no-renames PRE..STAGE - every A/M path and every D/T/R/C path. Refuse D, T, R and C by name, compare git ls-tree modes for a path-type change, check every parent component, and check Windows case-only collisions. For each A/M path require empty git diff --quiet HEAD -- PATH, git diff --cached --quiet HEAD -- PATH and git status --porcelain --untracked-files=all --ignored -- PATH in both the live and stage worktrees; refuse on any content, including ignored or untracked content. |

These rows carry the owner's exact three sentences from #910 issuecomment-7475659498; the H1/H2/H3 tags and the mechanism clauses are the stated expansion in the separate column and in sections 4, 6 and 7. The design note is _A/evidence/ws0-r2-upgrade-2026-12-06/DESIGN-RESOLUTION-H1H3.md; its H1, H2 and H3 sections are the source of the expansion. Revision 2 rewrote the AR-3 mechanism after Stage F finding F-03 to cover every stage-diff status and the path-type, parent-path and case-only classes; the owner sentence in the criterion column is not edited. The Stage A package (A-ROWS.json) is unchanged and continues to execute its closure against this page.

## 13. UNRUN register

- No install target was chosen, created or written; no consumer repository was chosen.
- No initial install, staged upgrade, activation, rollback, recovery or verify run is executed by this page.
- The two shipped install scripts are not on main at this base (WS4 PR #1314 is open); this page names their planned paths but does not link them and does not claim they exist.
- The three WS5 acceptance rows are UNRUN at this base; Stage E runs them at the implementation head.
- The H2 mechanism is probed in a scratch repository only (captures/GIT-PROBE.txt); no consumer worktree is restored.
- The H3 commands are probed in a scratch repository only; no collision gate is run against a live or stage worktree.
- The revised H2 conversion-artifact classification and the revised H3 gate are documentary; no conversion-artifact restore and no extended collision gate has been run against a live or stage worktree.
- The revision 2 text has not been re-reviewed; Stage D, E and F re-run at its head.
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
| #910 issuecomment-7477745216 | The owner decision MONITOR of 2026-12-07T09:31:58Z: O-WS5-1 selects WS0-R2 first and declines this page as the superseding authority; O-WS5-2 reopens the two High design findings corrected in revision 2. |
| [the Stage F review cited by O-WS5-2](https://github.com/ModernNomad-98/Project-Aegis/pull/1321#pullrequestreview-6218269148) | The review at 81f0ffdb whose two High design findings F-02 and F-03 revision 2 corrects. |
| [the install lifecycle design](consumer-install-verify-repair-v1.md) | The base page whose section 5.4, OP-4 and PI-15 describe the earlier verified-replace model; the WS0-R2 correction is the separate record. |
| [the decisions record](consumer-install-verify-repair-decisions-v1.md) | Decisions D1-D5 and the owner decisions; this page changes no decision. |
| [the starter package page](../consumer-starter-package.md) | The documented P0-P9 install, the receipt and aggregate, the v1-to-v2 transition, and the limits this page builds on. |
| [the Aegis Maturity Package record](../roadmaps/aegis-maturity-package.md) | The readable program item and its boundaries. |
| scripts/consumer-install/install-mode.ps1 and scripts/consumer-install/install-starter.ps1 | The WS4 shipped install scripts; not on main at this base (WS4 PR #1314), so named in text, not linked. |
| _A/evidence/ws5-native-2026-12-07/A-ROWS.json | The WS5 acceptance rows AR-1, AR-2 and AR-3, with executable closures. |

## 15. Change discipline

- **No new verb and no code.** This page documents the staged upgrade; it does not implement it. A later implementation needs its own plan, tests, audit, validation and review, and the owner's grant where a protected path is touched.
- **The staged upgrade is OP-4's contract, not a new capability.** It uses the existing install P5-P9, the read-only verifier, the receipt and git branches/worktrees/fast-forward. It adds no registry, schema or hook.
- **The initial install is not restated as staged.** Any sentence that says the installer writes only the staged target, or that a partial copy can exist only in the stage, must be scoped to the staged upgrade; the initial-install partial-copy caveat of section 4.1 survives.
- **The receipt is not the only non-additive write.** Activation's tree replacement is a non-additive write and is stated as such.
- **A converting checkout is not a recovery tool.** The only H2 recovery is the blob-byte restore in section 6, and only for a proof-checked conversion artifact; drift is never restored.
- **No in-place claim survives.** The page does not say the old install remains intact until the new record is written, does not say the upgrade is an in-place replace, and does not use the receipt-is-the-only-non-additive-write claim; the old sentence appears only as a base fact in the F1 row, marked false for the staged upgrade.
- **The page is subordinate, not authority.** WS0-R2 (#1313) is selected first; while the lifecycle design conflicts, this page does not govern and its contract is deferred (section 1).
- **Only a proven conversion artifact is written.** The H2 restore is limited to a declared package path whose old receipt row and pre-upgrade blob agree; general drift is never overwritten (section 6).
- **The collision gate covers every stage-diff status.** D/T/R/C as well as A/M, with path-type, parent-path and Windows case-only collisions, in both worktrees (section 7).
- **A moved base voids the line anchors.** Re-read the base facts and re-run the closures at the implementation head.
