# Host and enforcement qualification — 2026-12-04

**Status:** partial. Native Windows is qualified for the starter journey; **WSL2's Python lane is qualified**. The **WSL2 PowerShell lane and the VirtualBox guest were executed on 2026-12-05 under direct owner instruction and are transcribed as `AEGIS-APR-179`; both remain NOT QUALIFIED**. Other assistants and hosts are **UNRUN**. This record separates them so no result is generalised across hosts. The WS6 record for the Claude CLI, Cursor and Gemini CLI host sessions is **UNRUN** at 2026-12-07: no session has run and no label has moved; see [the dated record](host-qualification-2026-12-07.md).

## Host matrix

| Host | Presence | What was run | Result |
| --- | --- | --- | --- |
| **Native Windows** | Windows NT 10.0.26200; PowerShell 7.6.6; Git 2.55.0.windows.5; Git `sh.exe` present at `C:\Program Files\Git\bin\sh.exe`; Python 3.14.7 | The three refusal tests (`40`, `21`, `30`), `validate-skills`, the Markdown link corpus, and every change this night in isolated git worktrees | **QUALIFIED for the starter journey on this host** |
| **WSL2** | `Ubuntu-24.04` starts: Linux 6.18.33.2-microsoft-standard-WSL2, Python 3.12.3, git and sh present, **pwsh absent from the system PATH** (a user-local 7.4.6 was installed for the run); `docker-desktop` running | The **Python lane** at `4195762b`: `python3 scripts/validate-skills.py` → `OK: 264 skill(s) valid, 0 warning(s)`; `python3 -m unittest scripts.tests.test_check_prohibited_identifiers` → 31 tests OK | **Python lane qualified; PowerShell lane executed 2026-12-05 under the owner's direct instruction ("do everything you can without my involvement…", 2026-12-04), transcribed as `AEGIS-APR-179`, still NOT QUALIFIED.** At `b10e1cff` (full-history clone; a shallow clone drops 2 of 3 tests) `pwsh 7.4.6` was installed user-locally from the official tarball (no sudo) and `python3 scripts/tests/test_starter_refusals.py` passed 3/3 (exit 40 / 21 / 30). APR-126's forbidden scope covers BER Stage A/B tests and source transfer, not these starter-package refusal tests; the run rests on the owner's direct instruction, which the register preamble accepts as source evidence before transcription; `AEGIS-APR-179` is that transcription. Record: `_A/evidence/tech12-wsl2-2026-12-05/RECORD.md` |
| **VirtualBox** | Installed: `C:\Program Files\Oracle\VirtualBox\VBoxManage.exe` 7.2.20r175154 (not on PATH); VMs `aegis-ber-stage-a-vbox`, `aegis-l3-ubuntu`, `aegis-ber-stage-a-vbox2`; `aegis-l3-ubuntu` was started headless for the run and returned to its **saved** state afterwards | `aegis-l3-ubuntu` (Ubuntu 24.04, kernel **7.0.0-43**) at `adafa2cf`; `pwsh 7.4.6`; `scripts/tests/test_starter_refusals.py` → **3/3 OK** (exit 40 / 21 / 30); guest clone depth was not recorded, but the pinned commit was present (all three tests ran) | **REAL RUN, OWNER-DIRECTED ("11a - virtual box, you run it", 2026-12-04), transcribed as `AEGIS-APR-179`, still NOT QUALIFIED.** APR-028 authorises setup only and APR-127 requires the VM untouched; the run rests on the later direct instruction, and the guest was returned to its saved state afterwards. `AEGIS-APR-179` records the deviation. Record: `_A/evidence/tech12-vbox-2026-12-05/RECORD.md` |
| **Other assistants / hosts** | Not identified | Nothing; the Claude CLI, Cursor and Gemini CLI WS6 sessions have not run | **UNRUN** |

## Enforcement surface

- The Guard CLI exists in `tools/aegis_guard/cli.py`; its exit literals `0/10/2/3` were checked by a one-off probe in TECH-04 and are **not pinned by a test** — the suite compares `cli.EXIT_*` constants.
- The tracked-tree no-hooks scan found **0 active hook surfaces** in the checkout; that is a source-tree claim, not a host-level guarantee.
- **Working-tree isolation:** every repository change this night was made in a separate git worktree, removed afterwards; worktrees share the same `.git`, so this is isolation of the working tree, not a security boundary. The WSL2 and VirtualBox runs of 2026-12-05 were executed **under direct owner instruction and are transcribed as `AEGIS-APR-179`; both remain NOT QUALIFIED**. They are recorded in `_A/evidence/HOST-RUN-DEVIATION-2026-12-05.md`. The deviation was the missing transcription, not the instruction; `AEGIS-APR-179` closes it.

## Limits

- Native Windows qualification covers the starter journey's refusals and the skill/validator checks, **not** a full J1 journey (stages 2–12 remain UNRUN).
- WSL2 and VirtualBox results were produced separately on 2026-12-05 and are recorded in their own rows; nothing here transfers to them; their runs are owner-directed and transcribed as `AEGIS-APR-179`, and both lanes remain NOT QUALIFIED.
- The `sh` present is Git's; a host without Git's `sh` exercises the code-1 path, which `test_missing_sh_exits_1` now covers; interruption still has no fixture.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
