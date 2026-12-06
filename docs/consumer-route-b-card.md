# Route B — the one-page install card

**Use this card if** you are new to Git, terminals and Aegis. It is the printable short
version of the starter package's
[guided walkthrough](consumer-starter-package.md#the-guided-walkthrough);
[section 7](consumer-starter-package.md#7-the-install-procedure) remains the normative
procedure, and this card adds no command and no second procedure. Start at
[README Start here](../README.md#start-here); the
[host table](../README.md#which-hosts-are-supported-and-what-is-proven) labels each host.

1. **Open your product folder.** In PowerShell 7 or any terminal, create a folder for your product
  or open the one you already use, run `git init` only if it has no repository yet, then confirm
  with `git rev-parse --is-inside-work-tree`. Where: your computer. See: `true`. Safe stop:
  yes — nothing has been written.
2. **Record your tools and resolve the shell.** Where: PowerShell 7. Check the
  [prerequisites](consumer-starter-package.md#6-before-you-install-prerequisites) and record the
  PowerShell 7, Git, absolute `sh` path and host-agent versions (P0). Set the two owner-record
  keys: `git config --local aegis.ownerName "<your name>"` and
  `git config --local aegis.ownerEmail "<your email>"`. See: `& <sh path> -c 'echo ok'` prints
  `ok`; pass that absolute path to section 7.1 as `-Sh`. Safe stop: yes — only those two keys.
3. **Put the pinned source outside your product.** Where: PowerShell 7. Make a helper folder
  outside your product folder (for example `C:\aegis-install\`) and clone the source there at
  commit `191dbcd5a6f84ab531df1063093830261f936f09` (P3). See: `git rev-parse HEAD` prints the
  pin, `HEAD^{tree}` prints `675dd8c6…`, and `git status` is empty. Safe stop: yes — your product
  folder is untouched.
4. **Run the published install.** Where: PowerShell 7. Save the
  [harness](consumer-starter-package.md#71-the-published-harness-p2-gate--p5-p9-runnable-as-written)
  in the helper folder and run it with the absolute `-Sh` path, the explicit `-Mode`, and the
  owner's `-OwnerAuthorization` words (P2, P5–P9). See: five `P8:` lines then the `P9:` line,
  exit 0. Safe stop: yes — CP5. If it stops, follow the code's next permitted action in 7.2.
5. **Read the receipt.** Where: your editor or terminal. Open
  `docs/consumer-install-record.md` in your product folder. See: `rows=53`,
  `serialized_bytes=6713`, and an aggregate beginning `889d032d…` that matches the published
  value. Safe stop: yes — CP6, the installation is complete.
6. **Start product work in a new session.** Where: a new host-agent session opened on your
  product folder. Run the first useful task (Stage 1 requirements only) and stop at CP7; no code
  yet. See: `docs/requirements.md` and `docs/project-state.md`, with no code and no commit. Safe
  stop: yes — CP7, then CP8 is the fresh-chat check.

**What this card does not change.** Only Claude Code (CLI 2.1.311) has a proven tool gate in this
repository; every other host is instruction only. Real protection needs the
[container profile](aegis-enforcement/README.md). macOS is UNKNOWN; Linux is MET on one Linux
container (one run, not a platform-support claim). This card adds no command, no claim and no
capability: [section 7](consumer-starter-package.md#7-the-install-procedure) is the procedure.
