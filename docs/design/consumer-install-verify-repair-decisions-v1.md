# Consumer install lifecycle - decisions of record and open choices (v1)

**Status:** decisions record for WS0 of the Aegis non-technical-user fix plan v2 (2026-12-06). **Base:** `b63c529d9098f8cedd4542575e1a69876d08b5a7`, tree `a6aff189420808ab776109f983eeb876b58edfb4`. **Grants no authority.** D1-D5 are the owner's fixed decisions. O-1/O-2/O-3 were open at plan time; the owner approved all four recommendations (O-1, O-2, O-3 and OD-1) on 2026-12-06 (section 3.1). This page records decisions and recommendations; it implements nothing. **Revision (2026-12-06, WS0-R2):** section 2.4 now states the ledger's writability and tamper-evidence limits precisely, including the L3 container's read-write workspace. D1-D5 and sections 3 and 3.1 are unchanged. **Revision (2026-12-07, fifth candidate):** records the bounded WS0-R2 revision that lifts the staged upgrade's activation, interruption, recovery and collision-refusal text from the WS5 page into the lifecycle page, with the shared fixes (the receipt is not the only non-additive write; the new record path must be non-ignored, tracked and in the stage-install commit (M1); a receipt-less installation cannot be upgraded (M2)). D1-D5 and sections 3 and 3.1 remain unchanged - no D1-D5 or 3.1 text repeats the corrected L3 ledger claim, and the frozen spans are byte-identical. **Stage D correction (2026-12-07):** records that the lifecycle page applies the exact-head review 6223332289; this record's decisions, section 2.4 and sections 3 and 3.1 are unchanged by that revision. **Supersession boundary:** the lifecycle page and this record are the governing lane for the consumer install lifecycle; the WS5 page (`docs/design/consumer-native-install-v1.md`) is subordinate comparison material and source text, is wholly UNRUN, and is not the superseding authority.

## 1. Decisions of record (owner-fixed)

The five decisions below are the owner's. They were recorded in the plan of record (section 3, 2026-12-06) and are restated here so the design page and later workstreams have one citable decisions record. They are not this page's choices.

| # | Decision | Meaning | Cost / residual risk | Source |
| --- | --- | --- | --- | --- |
| **D1** | An agent may run the installer under five conditions: (1) it runs the published script unchanged and stops on any error; (2) the owner states the install mode and authorization in their own words, and the agent never chooses them; (3) setting owner git config needs an explicit yes; (4) installs go only into an empty folder or a new branch; (5) hooks only after a separate yes. | The agent-led install route the starter documents, bounded by the five conditions. | Conditions 2, 3 and 5 are promises about agent behaviour that the script cannot enforce; `-OwnerAuthorization` is free text (`install-mode.ps1:30-36`). No published hash exists for the current 515-LF `install-starter.ps1` block (515 LF / 30,269 B / `aac29117...`), so condition (1) cannot be checked until WS4 publishes one. The authorship gap remains; the stronger option is that the owner pastes the install line. | plan section 3 (2026-12-06); owner directive item 9 |
| **D2** | Supported hosts: Claude Code, DeepSeek Harness, Codex, Gemini, Copilot. | The five hosts the starter may claim. | Only Claude Code has a proven block-before-tool gate in this repository; the other four ship "instruction only" until a native test proves more, and each needs a signed-in run only the owner can provide. | plan section 3 |
| **D3** | One complete starter that can finish a local app; no second pack. | One starter closure, not a second package. | A larger package: more files to pin, a longer re-pin, more text for the agent to load; the size is unknown until the WS5 closure is derived. | plan section 3 |
| **D4** | Hooks in PowerShell 7 (Windows) and sh (Mac/Linux), one shared Aegis Guard policy. | Three implementations (Python today, plus the two ports) enforce one shared policy. | Three implementations to keep in step; plain sh has no JSON reader, so the ports cover only the reduced rule set in section 2. | plan section 3 |
| **D5** | On Linux the eval runner treats a process group whose only members are zombies as cleaned up; document `--init`. | A finished process that the system has not yet reaped does not fail the cleanup check. | Relaxes a fail-closed safety check (`process_control.py:18-20`); maintainer-only (Track M), not beginner work. | plan section 3 |

## 2. D4 - the reduced policy subset

D4 ships three implementations of one shared policy. The two hooks enforce only the three rules below; the Python guard keeps the full rule set, and the difference is listed here rather than hidden.

### 2.1 Enforced by the ports

- deny `Read`/`Write`/`Edit` on protected paths (`.aegis/`, `.claude/settings*.json`, `.env`);
- deny `Bash` unless the exact command text is on the allow list;
- deny `git push` and merge.

### 2.2 Dropped categories (item-by-item enumeration in 2.3)

| # | Dropped rule | Guard anchor | Why dropping is safe |
| --- | --- | --- | --- |
| DROPPED-001 | Network base-name denial | `tools/aegis_guard/cli.py:41-51` | Only commands whose exact text is allow-listed run (2.1); a base-name rule would repeat a decision the allow list already makes explicitly. The port does not claim the Python guard's network taxonomy. |
| DROPPED-002 | git/npm/pip subcommand policy beyond push/merge | `tools/aegis_guard/cli.py:52-58` | `git push` and merge remain denied (2.1); every other subcommand runs only as an exact allow-listed string, so the allow list, not the subcommand name, is the authority. |
| DROPPED-003 | Shell-wrapper, metacharacter and escape inspection | `tools/aegis_guard/cli.py:60-80` | The port compares exact command text with the allow list, so a wrapper, metacharacter or escape is refused unless the whole string was deliberately allow-listed; the richer scan remains a Python-guard rule. |
| DROPPED-004 | Path-shaped secret denials beyond `.env` | `tools/aegis_guard/cli.py:81-95` | The reduced policy protects the three named paths in 2.1 and `.env` is one of them; the longer list is defence-in-depth in the Python guard and is not claimed for the ports. |
| DROPPED-005 | Path-argument requirements for Grep/Glob | `tools/aegis_guard/cli.py:96-97` | An explicit search path is a scope and convenience rule, not a write-safety rule; the port's write gate is the protected-path rule in 2.1. |
| DROPPED-006 | Policy-field machinery (allowed_roots, deny_outside_repo, ...) | `tools/aegis_guard/cli.py:98-117` | WS3 replaces the JSON policy with a line-based shared policy, so the fields and their validation have no port equivalent; the three kept rules in 2.1 are the whole ported policy. |
| DROPPED-007 | Session-marker startup requirement | `tools/aegis_guard/cli.py:118` | This is the dropped startup-file-read condition: `CLAUDE.md` line 1 is an `@AGENTS.md` import that may never appear as a Read; the write gate requires only that an owning `SKILL.md` was read. |
| DROPPED-008 | Windows path normalisation and device names | `tools/aegis_guard/cli.py:119-124` | These are host-specific path defences; the ports enforce the three rules in 2.1, and the documented install writes only declared package paths, so device-name and drive-form checks are outside the port contract. |

### 2.3 Item-by-item enumeration

Every dropped rule from the Python guard at base `b63c529d`, one row each, with its `tools/aegis_guard/cli.py` anchor. The category number is the 2.2 row the item belongs to. A few rules are implemented in a helper outside their category's headline constant block; the row's own anchor is the exact one. `bash_allowlist` is the one policy field whose rule survives (2.1); only its JSON field machinery is dropped.

| # | Dropped item | Guard anchor | Category |
| --- | --- | --- | --- |
| DROPPED-001.01 | `curl` base name | `tools/aegis_guard/cli.py:43` | 001 |
| DROPPED-001.02 | `wget` base name | `tools/aegis_guard/cli.py:44` | 001 |
| DROPPED-001.03 | `ssh` base name | `tools/aegis_guard/cli.py:45` | 001 |
| DROPPED-001.04 | `scp` base name | `tools/aegis_guard/cli.py:46` | 001 |
| DROPPED-001.05 | `sftp` base name | `tools/aegis_guard/cli.py:47` | 001 |
| DROPPED-001.06 | `Invoke-WebRequest` base name | `tools/aegis_guard/cli.py:48` | 001 |
| DROPPED-001.07 | `Invoke-RestMethod` base name | `tools/aegis_guard/cli.py:49` | 001 |
| DROPPED-002.01 | `git fetch` subcommand | `tools/aegis_guard/cli.py:56` (`:589-592`) | 002 |
| DROPPED-002.02 | `git clone` subcommand | `tools/aegis_guard/cli.py:56` (`:589-592`) | 002 |
| DROPPED-002.03 | `npm publish` / `npx publish` | `tools/aegis_guard/cli.py:53`, `:57` (`:593-596`) | 002 |
| DROPPED-002.04 | `pip install` / `pip3 install` / versioned `pipN install` | `tools/aegis_guard/cli.py:54-55`, `:58` (`:597-600`) | 002 |
| DROPPED-002.05 | `uv pip install` | `tools/aegis_guard/cli.py:601-613` | 002 |
| DROPPED-003.01 | Shell wrapper `bash` | `tools/aegis_guard/cli.py:60` (`:535-544`) | 003 |
| DROPPED-003.02 | Shell wrapper `sh` | `tools/aegis_guard/cli.py:60` (`:535-544`) | 003 |
| DROPPED-003.03 | Shell wrapper `zsh` | `tools/aegis_guard/cli.py:60` (`:535-544`) | 003 |
| DROPPED-003.04 | Shell wrapper `cmd` | `tools/aegis_guard/cli.py:60` (`:535-544`) | 003 |
| DROPPED-003.05 | Shell wrapper `powershell` | `tools/aegis_guard/cli.py:60` (`:535-544`) | 003 |
| DROPPED-003.06 | Shell wrapper `pwsh` | `tools/aegis_guard/cli.py:60` (`:535-544`) | 003 |
| DROPPED-003.07 | Wrapper flags `-c`, `/c`, `-command`, `-encodedcommand` | `tools/aegis_guard/cli.py:61` (`:541-543`) | 003 |
| DROPPED-003.08 | Shell metacharacters and substitutions: `$(`, backtick, newline, carriage return, `;`, `&`, `\|`, `<`, `>`, `(`, `)` | `tools/aegis_guard/cli.py:62-74` (`:506-510`) | 003 |
| DROPPED-003.09 | Escape markers: backslash, single quote, double quote, `$` | `tools/aegis_guard/cli.py:75-80` (`:513-517`) | 003 |
| DROPPED-003.10 | Untokenizable command refusal (`shlex` failure) | `tools/aegis_guard/cli.py:639-641` | 003 |
| DROPPED-003.11 | Untokenizable nested command-fragment refusal | `tools/aegis_guard/cli.py:619-628` | 003 |
| DROPPED-003.12 | Windows executable suffix stripping (`.exe`, `.cmd`, `.bat`, `.com`, `.ps1`) | `tools/aegis_guard/cli.py:59` (`:547-555`) | 003 |
| DROPPED-004.01 | `.env.*` path denial | `tools/aegis_guard/cli.py:83` | 004 |
| DROPPED-004.02 | `.envrc` path denial | `tools/aegis_guard/cli.py:84` | 004 |
| DROPPED-004.03 | `.envrc.*` path denial | `tools/aegis_guard/cli.py:85` | 004 |
| DROPPED-004.04 | `.ssh/**` path denial | `tools/aegis_guard/cli.py:86` | 004 |
| DROPPED-004.05 | `.aws/**` path denial | `tools/aegis_guard/cli.py:87` | 004 |
| DROPPED-004.06 | `.gnupg/**` path denial | `tools/aegis_guard/cli.py:88` | 004 |
| DROPPED-004.07 | `.git-credentials` path denial | `tools/aegis_guard/cli.py:89` | 004 |
| DROPPED-004.08 | `id_rsa*` path denial | `tools/aegis_guard/cli.py:90` | 004 |
| DROPPED-004.09 | `*.pem` path denial | `tools/aegis_guard/cli.py:91` | 004 |
| DROPPED-004.10 | `*.key` path denial | `tools/aegis_guard/cli.py:92` | 004 |
| DROPPED-004.11 | `secrets/**` path denial | `tools/aegis_guard/cli.py:93` | 004 |
| DROPPED-004.12 | `credentials*` path denial | `tools/aegis_guard/cli.py:94` | 004 |
| DROPPED-005.01 | `Grep` requires an explicit non-empty path | `tools/aegis_guard/cli.py:97` (`:749-762`) | 005 |
| DROPPED-005.02 | `Glob` requires an explicit non-empty path | `tools/aegis_guard/cli.py:97` (`:749-762`) | 005 |
| DROPPED-005.03 | `path` / `file_path` / `notebook_path` argument validation | `tools/aegis_guard/cli.py:96` (`:764-780`) | 005 |
| DROPPED-006.01 | `schema` field | `tools/aegis_guard/cli.py:99` (`:276-282`) | 006 |
| DROPPED-006.02 | `allowed_tools` field | `tools/aegis_guard/cli.py:100` (`:742-747`) | 006 |
| DROPPED-006.03 | `denied_tools` field | `tools/aegis_guard/cli.py:101` (`:742-743`) | 006 |
| DROPPED-006.04 | `allowed_roots` field | `tools/aegis_guard/cli.py:102` (`:711-713`) | 006 |
| DROPPED-006.05 | `denied_paths` field | `tools/aegis_guard/cli.py:103` (`:714-717`) | 006 |
| DROPPED-006.06 | `deny_outside_repo` field | `tools/aegis_guard/cli.py:104` (`:294-295`, `:709-710`) | 006 |
| DROPPED-006.07 | `network_commands` field | `tools/aegis_guard/cli.py:105` (`:562-578`) | 006 |
| DROPPED-006.08 | `required_session_files` field | `tools/aegis_guard/cli.py:106` (`:882-888`) | 006 |
| DROPPED-006.09 | Unknown-field, missing-field and schema validation | `tools/aegis_guard/cli.py:98-108` (`:269-282`) | 006 |
| DROPPED-006.10 | String-list type, empty and NUL validation | `tools/aegis_guard/cli.py:109-117` (`:198-215`, `:284-292`) | 006 |
| DROPPED-006.11 | Denied-path glob validation | `tools/aegis_guard/cli.py:297-306` | 006 |
| DROPPED-006.12 | Policy SHA-256 identity in every decision | `tools/aegis_guard/cli.py:140-153`, `:316` | 006 |
| DROPPED-007.01 | `.aegis/project.json` session marker must exist | `tools/aegis_guard/cli.py:118` (`:835-837`, `:845-847`) | 007 |
| DROPPED-007.02 | Marker must be readable, UTF-8 and valid JSON | `tools/aegis_guard/cli.py:850-873` | 007 |
| DROPPED-007.03 | Marker schema must match `ADOPT_SCHEMA` | `tools/aegis_guard/cli.py:874-879` | 007 |
| DROPPED-007.04 | Every `required_session_files` entry must exist | `tools/aegis_guard/cli.py:882-888` | 007 |
| DROPPED-007.05 | `required_session_files` path normalization (repo-relative, no `..`, no drive or UNC, must name a file) | `tools/aegis_guard/cli.py:218-242` | 007 |
| DROPPED-008.01 | NUL rejection in path arguments | `tools/aegis_guard/cli.py:124` (`:697-698`) | 008 |
| DROPPED-008.02 | UNC `//` path rejection | `tools/aegis_guard/cli.py:119` (`:397-398`, `:699-700`) | 008 |
| DROPPED-008.03 | Drive-relative path rejection (`C:foo`) | `tools/aegis_guard/cli.py:120` (`:399-400`) | 008 |
| DROPPED-008.04 | Windows-absolute and any-drive path handling | `tools/aegis_guard/cli.py:119`, `:121` (`:363-367`) | 008 |
| DROPPED-008.05 | Device names `con`, `prn`, `aux`, `nul` | `tools/aegis_guard/cli.py:122` (`:404-406`) | 008 |
| DROPPED-008.06 | Numbered devices `com1`-`com9`, `lpt1`-`lpt9` | `tools/aegis_guard/cli.py:123` (`:404-406`) | 008 |
| DROPPED-008.07 | Path traversal (`..`) rejection | `tools/aegis_guard/cli.py:391-392`, `:701-702` | 008 |

### 2.4 Ledger limits

The skill-read ledger is the hook-owned record of which `SKILL.md` files were opened. It is **writable** whenever the ledger path is inside a mount or directory the session's tools can write, or whenever an allow-listed command can execute code that can write the ledger path. The L3 container does not make it tamper-evident: the L3 profile has a read-only root, dropped capabilities and a non-root user, but the workspace `/work` is mounted read-write (`docs/aegis-enforcement/L3-claude-container.md`, section 'Profile' and section 'Results'; `docs/aegis-enforcement/L3-codex-container.md`, section 'Profile' and section 'Results'), and the L3 evidence recorded a Write tool creating `/work/allowed.txt` (`docs/aegis-enforcement/L3-claude-container.md`, section 'Results'). A ledger stored under `/work` can therefore be rewritten through ordinary `Write`/`Edit` calls; a ledger under `/tmp` can be rewritten by any command that runs (this follows from a session that can execute commands, and the L3 profile records `/tmp` as a writable `tmpfs` in its section 'Profile'; the L3 pages do not themselves measure a `/tmp`-ledger rewrite, so this is stated as an environment consequence, not an L3-measured fact). Denying Bash removes one route, not every write route, and a deny rule is policy, not evidence.

The ledger is **tamper-evident** on **one criterion, both halves required:** its entries are **anchored to a value the session cannot rewrite** (for example a host-side append-only sink, or a read-only mount written by the hook outside the container) **and** an alteration is **detectable from the record and that anchor**. **Unwritability and independent writing are defence-in-depth, not the criterion:** a ledger written outside every mount and path the session can write, by a writer whose content the session cannot control, is protected but is **tamper-evident only with the anchor and detectability**; a writable ledger can still be tamper-evident when the anchor detects the rewrite; and an unwritable ledger with no anchor is access-controlled, not tamper-evident. "Tamper-evident" does not mean "the agent cannot write the file"; a ledger the agent cannot write but no one anchors is access-controlled, not tamper-evident. Once any build or test command is allow-listed, that command can run arbitrary or network code (`tools/aegis_guard/README.md:168-172`) and rewrite a workspace ledger. Outside the conditions above the ledger is a reminder, not evidence, and this record says so.

**The upgrade record applies the same one-anchor rule as a consistency check, not as tamper-evidence** (the lifecycle page, section 5.4): its anchor is the repository ref the session creates, so it proves that the record and the ref agree, and the record is a reminder rather than evidence against a writer that holds the repository - as that page states, the anchor is not a signature. The **startup-file-read condition is dropped**: `CLAUDE.md` line 1 is an `@AGENTS.md` import that may never appear as a Read. The write gate requires only that an owning `SKILL.md` was read. The condition can return only if a native test proves imports are visible to hooks.

## 3. Open owner choices

These are the owner's to answer. The recommendation column is exactly that - a recommendation, not a decision.

| # | Choice | Recommendation | Consequence | Status |
| --- | --- | --- | --- | --- |
| **O-1** | Two re-pins instead of one | **Two** | The hook ports are the longest, least certain item; holding the complete starter for them delays the biggest beginner blockers. Cost: the section 7 contract list is paid twice. | WAITING-ON-OWNER |
| **O-2** | Keep one `AGENTS.md`, shortened, with maintainer rules moved to a page | **Accept** | The installer's byte-identity check stays (`install-starter.ps1:304` exit 22, `:408` exit 31) and there is no second rule set to drift; cost is that maintainer rules are no longer loaded automatically. | WAITING-ON-OWNER |
| **O-3** | `AGENTS.md` at most half of today's 43,458 bytes (at most 21,729 B) | **Accept as a target to confirm at the WS2 plan audit** | It stays a target, not a decided split or byte limit; today's blob is 43,458 B / 413 LF at `b63c529d`. | WAITING-ON-OWNER |

**Nothing in this change depends on these choices.** The design page asserts no re-pin count, no `AGENTS.md` split and no byte target, and no workstream may cite a recommendation here as if it were decided. O-1/O-2/O-3 stay with the owner.

### 3.1 Owner decision update (2026-12-06 07:36:06 -08:00)

**This subsection supersedes the status of the choices in the plan-time record above.** The table above and its three status markers are retained unchanged as the as-planned skeleton that AR-4 checks; they are not the current status. The owner approved all four recommendations in the owner chat of 2026-12-06, recorded by the lead (coordinator) in `C:\src\Project Aegis\_A\evidence\owner-decisions\OWNER-DECISION-2026-12-06-0740.md` (owner: Peter Nguyen; source: "it is also my approval"). The record is a transcription, not itself an approval.

| ID | Owner decision | Approved status | Limits recorded in the source |
| --- | --- | --- | --- |
| **O-1** | Two re-pins instead of one | **APPROVED.** Startup files, installer and starter ship first; hooks second. | Does not authorize WS2-WS7 code; those wait for WS0 to be merged by the repository's merge route. |
| **O-2** | One shortened `AGENTS.md`, with maintainer rules moved to a page it points to | **APPROVED.** One startup file; installed copies stay byte-identical. | Same WS2-WS7 limit. |
| **O-3** | `AGENTS.md` at most 21,729 B (half of 43,458) | **APPROVED as a target, not a hard gate.** Review the result; do not cut rules to hit the byte count. | Same WS2-WS7 limit. |
| **OD-1** | The one-PR authority grant for D5 (the eval-runner zombie fix) | **APPROVED as a one-PR grant.** PR-2 (the second re-pin PR, carrying M2/D5) may proceed under the accepted Track M plan `PLAN.md` sha256 `9133a3c4e2902b8b98d24d421a61716a98c42de5498059fb2ce9f211e68e6129`, one PR only. | PR-2 only; no other PR, protected path, merge, host run or spend. D5 must follow the accepted plan and its audit conditions N-01..N-04. Merge authority stays with a separate agent. |

**What this update does not do.** It implements no WS2-WS7 code, no hooks, no re-pin, no D5 change and no merge. WS0 remains the two documentation files. The plan-time statement that nothing in this change depends on these choices still holds: WS0 adds no dependent code. The plan-time instruction not to cite a recommendation as decided is superseded for O-1/O-2/O-3 and OD-1; this subsection is their decision of record.

## 4. What this record does not authorize

This record grants no install, merge, publish or release authority. It records the owner-fixed decisions D1-D5, the D4 reduced policy subset for WS0, and the owner's 2026-12-06 approval of O-1/O-2/O-3 and OD-1 (section 3.1); it leaves the execution of those decisions to their own workstreams and the repository's merge route. Nothing here authorizes an installation, a re-pin, a merge or a release; the approval register and the delivery workflow govern those actions.

**Provenance:** drafted by the Stage C implementing agent (DeepSeek Harness, configured route `deepseek-flash`, serving model DeepSeek-V4.1-Flash) from the accepted plan. It is not an approval, a review or a merge.
