# Route B — the one-page install card

**Use this card if** you are new to Git, terminals and Aegis. It is the printable short version of
the starter package's [guided walkthrough](consumer-starter-package.md#the-guided-walkthrough);
[section 7](consumer-starter-package.md#7-the-install-procedure) is the normative procedure, and
the six steps below follow its P0–P9 order. Start at [README Start here](../README.md#start-here).
Hosts and what is proven: [hosts](../README.md#host-status-what-is-shipped-and-what-is-proven).

1. **P0 + P1 — open your product folder and prove the role.** Where: PowerShell 7. If you already
  have a product folder, open it; if not, `mkdir my-product`, `cd my-product`, and `git init` only
  if it has no repository yet. Check the root with `(git rev-parse --show-toplevel).Trim() -eq
  (Get-Location).Path` (it prints `True`; not `--is-inside-work-tree`). Run the P1 four-landmark
  role probe: if the folder is the source library or the role is ambiguous, stop and ask — write
  nothing. Record the PowerShell, Git, shell and host-agent versions (P0). See:
  [prerequisites](consumer-starter-package.md#6-before-you-install-prerequisites). Safe stop: no
  product or package files have changed.
2. **P2 — state the mode and the owner's words.** Where: PowerShell 7 in your product folder. Set
  the owner record and the commit identity:
  `git config --local aegis.ownerName "<name>"`, `git config --local aegis.ownerEmail "<email>"`,
  `git config --local user.name "<name>"`, `git config --local user.email "<email>"`. An
  `agent-commit` identity must differ from the owner; `human-only` still needs a parsable
  identity. See: [section 8](consumer-starter-package.md#8-the-two-identity-records). Safe stop:
  yes — only local Git config changes.
3. **P3 — clone the pinned source into a helper folder.** Where: PowerShell 7. Clone the library
  into a helper folder outside your product (for example `C:\aegis-install\`) at pin
  `191dbcd5a6f84ab531df1063093830261f936f09`. See: `git rev-parse HEAD` prints the pin,
  `HEAD^{tree}` prints `675dd8c6…`, and `git status` is empty. Safe stop: yes — your product
  folder is untouched.
4. **P4 + P5 — name the package and run the destination pre-checks.** Where: PowerShell 7. P4 is a
  definition step: confirm the 53-path package list (section 2.3). P5 checks destination
  containment, resume-or-refuse and the record path before any write, and stops with the codes in
  [section 7.2](consumer-starter-package.md#72-exit-codes). See: no package file is written yet.
  Safe stop: yes.
5. **P6–P8 — copy, refuse eval material, verify.** Where: PowerShell 7. Save the
  [harness](consumer-starter-package.md#71-the-published-harness-p2-gate--p5-p9-runnable-as-written)
  in the helper folder; the single install run below covers P6–P8 and prints five `P8:` lines,
  then exits 0. Probe the shell first:
  `$sh = 'C:\Program Files\Git\bin\sh.exe'; & $sh -c 'echo ok'` prints `ok`. Safe stop: yes — CP5.
6. **P9 — write and read the install record, then start product work.** Where: PowerShell 7.
  Define `$record = Join-Path $PWD 'docs\consumer-install-record.md'`; run the harness once with
  `-RecordPath $record` and the absolute `-Sh` path, the explicit `-Mode`, and the owner's
  `-OwnerAuthorization` words; then open `$record`. See: `rows=53`, `serialized_bytes=6713` and
  aggregate `889d032d…`, expected for pin `191dbcd5` (see the
  [evidence record](evidence/consumer-readiness/local-starter-v2.md)). Safe stop: CP6, then
  CP7 in a new host-agent session on your product folder; no code yet.

**What this card does not change.** Only Claude Code (CLI 2.1.311) has a proven tool gate. Codex
and DeepSeek Harness are instruction only; Gemini and Copilot have no instruction file in this
repository and are not supported here. Real protection needs the
[container profile](aegis-enforcement/README.md). macOS is UNKNOWN; Linux is owner-reported MET on
one Linux container (one run, exact harness not recorded). This card adds no command, no claim and
no capability; [section 7](consumer-starter-package.md#7-the-install-procedure) is the procedure.
