# Host and enforcement qualification — 2026-12-04

**Status:** partial. Native Windows is qualified for the starter journey; **WSL2's Python lane is qualified and its PowerShell lane is UNRUN**; VirtualBox and other assistants are **UNRUN**. This record separates them so no result is generalised across hosts.

## Host matrix

| Host | Presence | What was run | Result |
| --- | --- | --- | --- |
| **Native Windows** | Windows NT 10.0.26200; PowerShell 7.6.6; Git 2.55.0.windows.5; Git `sh.exe` present at `C:\Program Files\Git\bin\sh.exe`; Python 3.14.7 | The three refusal tests (`40`, `21`, `30`), `validate-skills`, the Markdown link corpus, and every change this night in isolated git worktrees | **QUALIFIED for the starter journey on this host** |
| **WSL2** | `Ubuntu-24.04` starts: Linux 6.18.33.2-microsoft-standard-WSL2, Python 3.12.3, git and sh present, **pwsh absent**; `docker-desktop` running | The **Python lane** at `4195762b`: `python3 scripts/validate-skills.py` → `OK: 264 skill(s) valid, 0 warning(s)`; `python3 -m unittest scripts.tests.test_check_prohibited_identifiers` → 31 tests OK | **Python lane qualified; PowerShell lane UNRUN** — the starter harness needs `pwsh`, which the distro lacks |
| **VirtualBox** | Installed: `C:\Program Files\Oracle\VirtualBox\VBoxManage.exe` 7.2.20r175154 (not on PATH); VMs `aegis-ber-stage-a-vbox`, `aegis-l3-ubuntu`, `aegis-ber-stage-a-vbox2`; none running | Nothing | **UNRUN** — present but not exercised |
| **Other assistants / hosts** | Not identified | Nothing | **UNRUN** |

## Enforcement surface

- The Guard CLI exists in `tools/aegis_guard/cli.py`; its exit literals `0/10/2/3` were checked by a one-off probe in TECH-04 and are **not pinned by a test** — the suite compares `cli.EXIT_*` constants.
- The tracked-tree no-hooks scan found **0 active hook surfaces** in the checkout; that is a source-tree claim, not a host-level guarantee.
- **Working-tree isolation:** every repository change this night was made in a separate git worktree, removed afterwards; worktrees share the same `.git`, so this is isolation of the working tree, not a security boundary. No VM or guest run was performed (the owner declined one).

## Limits

- Native Windows qualification covers the starter journey's refusals and the skill/validator checks, **not** a full J1 journey (stages 2–12 remain UNRUN).
- WSL2 and VirtualBox results must be produced separately; nothing here transfers to them.
- The `sh` present is Git's; a host without Git's `sh` exercises the code-1 path, which has no fixture.

Written by: DeepSeek (DeepSeek Harness; configured route `deepseek-flash`; serving model not observable).
