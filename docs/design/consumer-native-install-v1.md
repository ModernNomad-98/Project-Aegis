# Native install - staged upgrade and recovery - v1 design

**Status:** design-first page for **WS5, Native install - staged upgrade and recovery**, of the Aegis non-technical-user fix plan v2. **Base:** main b9c091631bc95a694d5a02baf778152270fd6321, tree d563d277266dad183dd3778e119be96efd5161f5. **Scope:** this page, plus the WS5 acceptance rows that are recorded outside the repository at _A/evidence/ws5-native-2026-12-07/A-ROWS.json. **It adds no code, no verb, no installer, no updater and no capability.** No install target, stage, activation, rollback or upgrade is executed by this page. The whole contract is **UNRUN** (see section 13).

**Reading key.** *Role A* is the Project Aegis source library; *Role B* is a consumer/product repository that copies Aegis files into its workspace. **UNRUN** means not executed, with the exact remaining action named; it is never a pass. **Native install** is the install or upgrade a consumer runs on their own host through the shipped install scripts; this page governs its **staged upgrade** and its **recovery**, not the read-only verifier. **Live installation** is the committed package, receipt and branch the consumer actually uses. **Stage** is the separate branch and worktree where the new package is built and verified before it reaches the live installation. **Activation** is the git fast-forward that moves the live branch to the verified stage head; it is not an installer copy. **Old receipt** is the consumer install record written by the prior install. **Preflight** is the installer's P5 destination pre-check set, or the equivalent per-path byte comparison the upgrade uses before activation. **A/M path** is a path whose status is A (added) or M (modified) in the stage diff. **Converting checkout** is a checkout that applies CRLF/EOL conversion to the bytes it writes (core.autocrlf or .gitattributes); it is not a byte-preserving restore.

## 1. Purpose and non-goals

The merged lifecycle design states an upgrade in section 5.4 and OP-4, but its base text still describes the earlier verified-replace model: "replace on a new branch", "never a half-written package", and the v1 refusals surviving "before any write" (docs/design/consumer-install-verify-repair-v1.md:99-108, :119, :212). The WS0-R2 design resolution found three High defects in that model (H1, H2, H3) and left their correction to the WS0-R2 candidate, which is parked. WS5 is the only consumer of the staged-upgrade contract, so it needs one page that states the corrected contract, the two interruption states, the byte-preserving recovery and the collision gate without depending on a parked candidate.

**In scope:**

- the staged upgrade (OP-4) for an existing native install: old-receipt comparison, separate stage, stage-clear commit, install in the stage, verification before activation, fast-forward activation, post-activation verification and rollback;
- the interrupted **initial** install (OP-1) only as the contrasting state H1 requires: it is not staged, and it can leave copied files and no receipt;
- the byte-preserving recovery after a converting checkout (H2);
- the collision refusal for every A/M path in both the live and the stage worktree, including ignored and untracked content (H3);
- the record-path condition (M1), the receipt-less installation limitation and fallback (M2), and the retention wording (L1) recorded by the same design note;
- the three WS5 acceptance rows AR-1, AR-2 and AR-3, stated here and executed from the WS5 package.

**Out of scope, deliberately:**

- no installer, updater, repair, prune or uninstall code is written or executed here; the staged upgrade is a contract, not a new command;
- no install target is chosen, created or written; no consumer repository is chosen;
- no change to the starter page's P0-P9 procedure, exit codes or pinned counts;
- no re-pin; the re-pin is a later WS5 stage and is gated by PLAN.md section 8;
- no macOS or Linux claim; one Windows host is the only measured environment for the git facts in section 2;
- no authority to install, merge, publish or release. A clean read of this page is evidence, never an approval.

**Supersession boundary.** This page is the authority for the native install's staged upgrade and recovery. The lifecycle page's base section 5.4, OP-4 and PI-15 still describe the earlier model; the WS0-R2 design note is the correction record for that page, and the WS0-R2 candidate is parked. Until that correction merges, do not read the two pages as one contract: for the native install, this page governs, and the lifecycle page's pre-staged text is not authority for a staged upgrade. The owner decision that would settle the order is recorded in PLAN.md of the WS5 package, not decided here.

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

Any difference, absence, non-file, or unlisted file in a declared package directory is **drift**. Drift stops the upgrade before staging and is named. The bytes are **preserved, never overwritten, deleted or repaired**. A package that drops a pre-existing path is a **profile shrink**; it is refused by name and needs a separate owner decision.

### 5.2 Separate stage worktree and the stage-clear commit

Create a new branch from the live installation's pre-upgrade commit and check it out in a **separate worktree**. In that worktree only, a **stage-clear commit** removes the old declared package paths. The new package must declare every old path; a profile shrink is refused as in section 5.1. The live worktree and the live branch are not changed.

### 5.3 Install in the stage

Run P5-P9 with the new pinned source and a new record path, **in the stage only**. The stage destinations are empty after the stage-clear commit, so 20/22/31 compare only stage-local content with the new source. Ordinary version differences are not refusals. The old receipt is not edited.

### 5.4 Verify the staged target before activation

Run the read-only verifier against the stage: every new path, the new receipt rows and aggregate, and the stage diff from the pre-upgrade commit. The stage diff must touch only declared package paths plus the new record path. Any finding stops the upgrade. The live installation is unchanged, and a partial stage is never activated.

### 5.5 Activate by fast-forward

Activation requires all of the following:

1. The live branch is at the pre-upgrade commit.
2. The H3 collision gate in section 7 is clean on every A/M path in both worktrees.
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
| Converting checkout before the preflight | converted worktree bytes; the preflight cannot pass | restore the affected paths from the blob bytes and repeat the preflight (section 6) |
| Collision in either worktree | the live installation is unchanged; the upgrade is refused | name the path and content class; the consumer decides what to do with the content; never overwrite it |

## 6. H2 - byte-preserving recovery after a converting checkout

### 6.1 The failure

A checkout run under a converting setting (core.autocrlf true, or an eol attribute in .gitattributes) writes converted bytes into the worktree. **Correcting core.autocrlf or .gitattributes does not rewrite bytes already converted in the worktree.** The per-path preflight therefore cannot pass until the affected paths are restored byte-for-byte. A "fix" that runs another converting checkout can write the converted bytes again; the setting change and the checkout are not a repair.

### 6.2 Restore the affected paths from the blob bytes

Identify the affected paths from the preflight findings or the old-receipt byte comparison. For each affected path, restore the blob bytes from the pre-upgrade commit:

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

Verify the restore with the **raw bytes** of the file: the SHA-256 of the file must equal the old receipt row (or the blob's raw bytes). Do not rely on git hash-object alone as a byte check: it applies the clean filter, so it can report the blob identity for a converted worktree file.

If the blob at the pre-upgrade commit is itself converted because the conversion was committed, the old receipt does not match that blob. That is a "later commits" case: stop and escalate, and do not rewrite history.

### 6.3 Repeat the preflight

After the restore, **repeat the preflight**: re-run the same per-path P5 destination pre-checks or the old-receipt byte comparison against the restored paths. Only a clean preflight proceeds. The restore is not a repair: it touches only the affected paths, it does not overwrite unrelated consumer content, and it does not change the pinned source.

### 6.4 The uncorrectable-setting fallback

If the converting setting cannot be corrected on the host (for example a policy that fixes core.autocrlf or an attribute the consumer cannot change), stop and escalate. The "later commits -> stop and escalate" clause applies to this uncorrectable-setting fallback, not to the normal recovery in sections 6.2 and 6.3. A consumer who cannot correct the setting does not get a silent converted upgrade.

### 6.5 What this section does not do

It adds no repair verb, no force flag and no history rewrite. It does not overwrite a pre-existing differing file, delete foreign content or hand-edit a package file. It restores only the affected paths from the pre-upgrade blob bytes and then repeats the existing preflight.

## 7. H3 - collision refusal in either worktree

### 7.1 The A/M path set

Derive the **every A/M path** set from the stage diff:

~~~
git diff --name-status PRE_UPGRADE_COMMIT..STAGE_INSTALL_COMMIT
~~~

Select every row whose status is A or M. That set is the collision-gate input. A path that is A in the stage and already exists in the live worktree is the new-only destination case: it may be an ignored consumer file.

### 7.2 The three commands on every A/M path

For **every A/M path**, in the **live worktree**, require all three of the following to be empty:

~~~
git diff --quiet HEAD -- PATH
git diff --cached --quiet HEAD -- PATH
git status --porcelain=v1 --untracked-files=all --ignored -- PATH
~~~

The same three commands, with the same --ignored discipline, run in the **stage worktree** against the stage HEAD. The shorter form git status --porcelain --untracked-files=all --ignored -- PATH is the same machine-readable format.

### 7.3 How to read the result

- git diff --quiet HEAD -- PATH exits 0 when the worktree has no unstaged difference for that path, and 1 when it does. A non-zero exit means **content is present** and the gate must refuse. An exit greater than 1 is an error and is also a refusal, never a clean result.
- git diff --cached --quiet HEAD -- PATH exits 0 when the index has no staged difference for that path, and 1 when it does. A staged change is content and must refuse.
- git status --porcelain=v1 --untracked-files=all --ignored -- PATH prints a row for untracked content (??) and for ignored content (!!), and **exits 0 even when it prints**. Test the output, not the exit code. Any output is a collision.
- --untracked-files=all is required: the default collapses an untracked directory to one entry and can hide the file that collides.
- --ignored is required: the default omits ignored content. Without it, an ignored consumer file at a new-only destination is invisible to the gate and could be silently overwritten.

### 7.4 Refuse on any content in either worktree

The upgrade **refuses** on any content at an A/M path in either worktree. The refusal names the path and the class of content (unstaged, staged, untracked or ignored) and leaves the live installation unchanged. The consumer decides what to do with their content; the upgrade never overwrites, deletes or "cleans" it. The same --ignored discipline applies to the stage worktree: an ignored scratch or temp file left by the stage install is a collision too.

### 7.5 When the gate runs

The gate runs **before activation**, after the stage-install commit exists and before the fast-forward. It is additive to, not a replacement for, the old-receipt comparison (section 5.1) and the stage verification (section 5.4). A gate failure stops the upgrade; the stage is discarded and the live installation is unchanged.

### 7.6 Refusals

| Attempt | Refusal | What stays unchanged |
| --- | --- | --- |
| Activate while an A/M path has an unstaged edit in the live worktree | git diff --quiet returns 1; refuse and name the path | the live installation and its receipt |
| Activate while an A/M path has a staged edit in the live worktree | git diff --cached --quiet returns 1; refuse and name the path | the live installation and its receipt |
| Activate while an A/M path is untracked in either worktree | git status shows ??; refuse and name the path | the content and the live installation |
| Activate while an A/M path is ignored in either worktree | git status --ignored shows !!; refuse and name the path | the ignored content and the live installation |
| Activate while the stage worktree has an ignored temp file at an A/M path | the same three commands in the stage worktree; refuse | the live installation and the stage content |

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
- **PI-N5 (drift preserved).** A differing, absent or unlisted file is drift; the upgrade names it and never overwrites, deletes or repairs it.
- **PI-N6 (byte-preserving recovery).** The H2 recovery restores affected paths from the blob bytes, never with a converting checkout, and repeats the preflight.
- **PI-N7 (collision refusal in both worktrees).** Every A/M path is checked with the three commands in both worktrees, including ignored and untracked content; any content refuses.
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
| I-N7 | A converting checkout before the preflight | converted worktree bytes; the preflight cannot pass | PI-N6; restore from blob bytes and repeat the preflight | UNRUN - the mechanism is probed in captures/GIT-PROBE.txt; the upgrade is not run |
| I-N8 | An ignored consumer file at a new-only destination | the ignored file is present; the stage adds the path | PI-N7; the gate refuses; the file is preserved | UNRUN - the status commands are probed; the upgrade is not run |

## 11. Refusals

| Refusal | Observable | What stays unchanged |
| --- | --- | --- |
| Old receipt absent, unreadable or not byte-identical to the live installation | the first differing or absent row is named; the upgrade stops before staging | the live installation and the old receipt |
| Profile shrink (the new package drops a pre-existing path) | the missing path is named; the upgrade stops | the live installation |
| Stage verification finding | the file and the finding class are named; the stage is discarded | the live installation and its receipt |
| H3 collision in either worktree | the path and the content class (unstaged, staged, untracked, ignored) are named; the upgrade refuses | the content, the live installation and its receipt |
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
| AR-3 | refuse a collision in either worktree, including ignored or untracked content | H3: for every A/M path, require empty git diff --quiet HEAD -- PATH, git diff --cached --quiet HEAD -- PATH and git status --porcelain --untracked-files=all --ignored -- PATH in both the live and stage worktrees; refuse on any content. |

These rows carry the owner's exact three sentences from #910 issuecomment-7475659498; the H1/H2/H3 tags and the mechanism clauses are the stated expansion in the separate column and in sections 4, 6 and 7. The design note is _A/evidence/ws0-r2-upgrade-2026-12-06/DESIGN-RESOLUTION-H1H3.md; its H1, H2 and H3 sections are the source of the expansion.

## 13. UNRUN register

- No install target was chosen, created or written; no consumer repository was chosen.
- No initial install, staged upgrade, activation, rollback, recovery or verify run is executed by this page.
- The two shipped install scripts are not on main at this base (WS4 PR #1314 is open); this page names their planned paths but does not link them and does not claim they exist.
- The three WS5 acceptance rows are UNRUN at this base; Stage E runs them at the implementation head.
- The H2 mechanism is probed in a scratch repository only (captures/GIT-PROBE.txt); no consumer worktree is restored.
- The H3 commands are probed in a scratch repository only; no collision gate is run against a live or stage worktree.
- No Windows, macOS or Linux native run is executed; the design claims no host-specific result.
- The WS0-R2 correction is parked; this page adopts its H1/H2/H3 conditions but does not claim the lifecycle page is corrected on main.
- The re-pin is not run; it is a later WS5 stage, gated by PLAN.md section 8.
- The December 8 unaided pre-WS1 baseline is not run, not modified and not linked by this page.

## 14. Traceability

| Reference | Relationship |
| --- | --- |
| _A/evidence/ws0-r2-upgrade-2026-12-06/DESIGN-RESOLUTION-H1H3.md | The design handoff: H1, H2 and H3 and their design fixes. This page carries them for the native install. |
| #910 issuecomment-7469537178 | The posted design note; the three conditions are taken from it. |
| #910 issuecomment-7475099010 and issuecomment-7475659498 | The Stage A draft authorization and the later row instruction for WS5. |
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
- **A converting checkout is not a recovery tool.** The only H2 recovery is the blob-byte restore in section 6.
- **No in-place claim survives.** The page does not say the old install remains intact until the new record is written, does not say the upgrade is an in-place replace, and does not use the receipt-is-the-only-non-additive-write claim; the old sentence appears only as a base fact in the F1 row, marked false for the staged upgrade.
- **A moved base voids the line anchors.** Re-read the base facts and re-run the closures at the implementation head.
