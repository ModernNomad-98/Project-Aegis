# Route B — the one-page install card

## Install with your AI assistant

**Use this card if** you are new to all of this. (Route B is the name of the beginners' route.) You
do not type any commands to install Aegis. Your AI coding assistant does the install and asks you a few simple
questions. Apart from preparing the empty folder, which adds only a hidden settings folder, it asks
for your yes before it installs a tool, saves a setting, installs Aegis or saves the short log.

Use a Windows computer if you can: that is where the installer has been checked. Macs have not been
tried, so the assistant stops on a Mac before it installs anything. Linux has one reported install.
The assistant-led steps on this card have so far been run only on Linux, in AI test runs; they have
not yet been run on Windows, where the installer itself is validated.

1. Open your AI coding assistant on your computer. It has to be one that can open a folder on your
   computer and work inside it. A chat-only assistant cannot do this install.
2. Make a new, empty folder for your app, for example in your Documents folder, and open that
   folder in your assistant. If you are not sure how, ask the assistant to show you. The folder
   must be empty: to keep your files safe, Aegis only installs into an empty folder.
3. Copy the whole line below, including the web address, and paste it into your assistant. The
   address is how the assistant finds the instructions, so do not leave it out. It is easiest to
   read this card on the same computer as your assistant, so that you can copy and paste.

   ```text
   Install Project Aegis here. Instructions: https://github.com/ModernNomad-98/Project-Aegis/blob/main/docs/install-with-your-assistant.md
   ```

4. Answer its questions, one at a time. If this computer is missing a free tool the install needs,
   the assistant first asks for a yes before it installs it. Approve an action only when you
   understand what it is for; if you do not, ask the assistant to explain.
5. When the assistant says Aegis is ready, start a new chat with the same folder open and describe
   the app you want to build.
6. Let Aegis guide the assistant through creating and testing your app, an independent review that
   includes a basic security check, and running it on your computer.
7. Open and use your working app.

**What you will be asked, one question at a time.**

- If this computer is missing a free tool the install needs: a yes or no before the assistant
  installs it. It tells you in plain words what the tool is for, and you can ask what it is called.
- The name and email to record as the owner of this project. They are kept in the folder's private
  settings on your computer and are not added to your app's files. If you choose to make the saved
  versions yourself, they are also the name and email on those saved versions, so they can be seen
  if you later share the project.
- Who should make saved versions of your app as it is built: you, or the assistant under a separate
  name of its own. A saved version is a snapshot of the app at one moment; it is not the same as
  saving a file, and your app's files stay in the folder either way. If you choose to make them
  yourself, the assistant stops at certain points and asks you to make one, and the work waits
  until you do; you can tell it later that you want it to make them instead. If you choose the
  assistant, it makes them under its own label and still follows the approval steps; saved versions
  made in this folder carry the assistant's name and email by default, including any you make
  yourself in this folder unless you set a different name. Only you can choose. The assistant will
  not choose for you or recommend one, and it will ask you to say back in one sentence what your
  choice means.
- A yes before it saves those settings in the folder, installs Aegis, and saves the short log.

**What "done" looks like.** The assistant tells you Aegis is installed and checked. It is instructed
to save a short technical log in your folder after first running a local check on the exact text.
The check is meant to reject the owner name and email you typed, the words you used to choose who
makes saved versions, your folder's name, and paths containing your home folder. The assistant saves
the log only if the check passes. If the check cannot pass, it saves no log and tells you plainly,
without repeating those values; the install can still have completed and passed its checks. You do
not need to read the log. It also tells you that two temporary folders were left
in your computer's temporary folder and that they are safe to delete. Then it asks you to start a
new chat with the same folder open and describe the app you want. In that chat it asks many
questions about your idea and asks your permission before each thing it records, writes a plan for
you to approve, builds and tests the app, has the code reviewed, and shows you how to start it when
it is ready.

**What to expect.** Step 7 is the goal, not a promise. In one AI-run trial on Linux, where an AI
played the person (not a study), a first small app took about 50 exchanges. The person's answers
were short, but many of the assistant's messages were long. In that trial the assistant could not
start a separate reviewer, so the independent checks did not run and the person chose to go on
without them. The independent
checks need an assistant that can start a separate reviewer; if yours cannot, it tells you, and for
important checks it stops or asks you to decide. A first app with screens may make the assistant
stop and name extra pieces that are not in the first install. A full security review, putting the
app online, AI features and detailed screen design are not part of the first install either.

**If the assistant stops.** It stops on purpose when something is not right. It tells you in plain
words what happened and whether anything changed. It never deletes your files. Do what it
suggests, or ask it to explain. If you are unsure, tell it to stop and ask someone you trust.

The assistant follows [the assistant's install instructions](install-with-your-assistant.md). No
study with real beginners has been run yet.

## Reference for engineers — the same install by hand

**Use this checklist if** you want to run the install yourself, step by step. It is a checklist
to use alongside the starter package's
[guided walkthrough](consumer-starter-package.md#the-guided-walkthrough);
[section 7](consumer-starter-package.md#7-the-install-procedure) is the normative procedure, and
these six steps follow its P0-P9 order. Run every step in the same PowerShell 7 window; two long
blocks (the P2 gate and the harness) are copied out of section 7 first. Where each action runs:
PowerShell 7 on your computer, except the product-work session in step 6. Start at
[README manual install](../README.md#manual-install-engineers-and-maintainers); hosts are in the
[host status table](../README.md#host-status-what-is-shipped-and-what-is-proven).

1. **P0 + P1 — open your product folder and prove the role.** Where: PowerShell 7. Set
   `$ErrorActionPreference = 'Stop'`. If you already have a product folder, run
   `$product = '<your product folder>'`,
   `Set-Location -LiteralPath $product -ErrorAction Stop`, and
   `if (-not (Test-Path -LiteralPath '.git')) { git init }`; if not, run one grouped
   `if/else` so a rejected path cannot fall through:
   `$product = Join-Path $HOME 'my-product'`;
   `if (Test-Path -LiteralPath $product) { throw 'STOP: the new-product path already exists; choose a new folder' } else { New-Item -ItemType Directory -Path $product; Set-Location -LiteralPath $product -ErrorAction Stop; if (-not (Test-Path -LiteralPath '.git')) { git init } }`.
   Check `$LASTEXITCODE` after the group.
   Prove the root:
   `$prefix = "$(git rev-parse --show-prefix)"`; if `$LASTEXITCODE` is not 0, run
   `git rev-parse --show-toplevel`, go there, or stop; if `$prefix.Trim()` is non-empty you are
   below the root, so go to the root or stop. Record the PowerShell, Git, shell and host-agent
   versions, set `$sh` from P0, and check `Test-Path -LiteralPath $sh`; see
   [section 6 prerequisites](consumer-starter-package.md#6-before-you-install-prerequisites).
   Then run the P1
   four-landmark role probe
   ([section 7 P1](consumer-starter-package.md#p1--prove-the-target-is-a-consumer-repository-not-the-library));
   if the folder is the source library (exit 40) or the role is ambiguous, stop — move or choose a
   clean product folder, never delete files to fix it. Safe stop: no product or package files have
   changed (`git init` creates only `.git\`).
2. **P2 — set both identities before the gate.** Where: PowerShell 7 in
   your product folder. Set the owner record and the commit identity first:
   `git config --local aegis.ownerName "<name>"`, `git config --local aegis.ownerEmail "<email>"`,
   `git config --local user.name "<name>"`, `git config --local user.email "<email>"`; check
   `$LASTEXITCODE` after each command. Then create the helper folder with
   `New-Item -ItemType Directory -Force 'C:\aegis-install'`, save the published P2 block there as
   `install-mode.ps1`, and run it: `pwsh -NoProfile -File 'C:\aegis-install\install-mode.ps1' -Tgt $PWD -Mode human-only
   -OwnerAuthorization '<your words>'`. The `agent-commit` identity must differ from the owner;
   `human-only` still needs a parsable identity. See
   [section 8](consumer-starter-package.md#8-the-two-identity-records). Safe stop: yes — only local
   Git config changes.
3. **P3 — clone the pinned source into a helper folder outside your product.** Where: PowerShell 7.
   `New-Item -ItemType Directory -Force 'C:\aegis-install'`; `git clone
   https://github.com/ModernNomad-98/Project-Aegis.git 'C:\aegis-install\Project-Aegis'`;
   `Set-Location -LiteralPath 'C:\aegis-install\Project-Aegis'`; `git switch --detach
   7563dc15c8bceb473ab129c534e312b9cc684ea2`; then `git rev-parse HEAD` prints the pin,
   `git rev-parse "HEAD^{tree}"` starts `a750ed95…`, and `git status --porcelain` prints nothing.
   Check `$LASTEXITCODE` after each command. Safe stop: yes — your product folder is untouched.
4. **P4 — name the 57-file package list.** Where: PowerShell 7. Open
   [section 2](consumer-starter-package.md#2-the-57-files-21-skills-2-startup-files-9-path-guides-and-the-manifest)
   and confirm the 57 paths the harness carries as `$package`: 21 skills carry 45 skill-directory
   files (21 `SKILL.md` + 24 references), plus the 2 startup files, the 9 path guides and the
   manifest. This is a definition step and writes nothing. Safe stop: yes.
5. **P5-P9 — one harness run; P8 is the check and P9 is the receipt.** Where: PowerShell 7, back in
   your product folder. Save the published [harness (section 7.1)](consumer-starter-package.md#71-the-published-harness-p2-gate--p5-p9-runnable-as-written) as
   `C:\aegis-install\install-starter.ps1`. Define `$src = 'C:\aegis-install\Project-Aegis'`,
   run `Set-Location -LiteralPath $product`, define
   `$record = Join-Path $PWD 'docs\consumer-install-record.md'`, and run
   `New-Item -ItemType Directory -Force (Split-Path $record)` if `docs` is missing. Run
   `pwsh -NoProfile -File 'C:\aegis-install\install-starter.ps1' -Src $src -Tgt $PWD -Sh $sh -Mode human-only
   -OwnerAuthorization '<your words>' -RecordPath $record`. The harness covers P5-P9: destination
   pre-checks, copy, eval refusal and verification, then the record (the record is optional for the
   harness; this checklist passes it so CP6 can be checked). **P8 is the check:** it prints
   five `P8:` lines — `count_check=PASS installed=57 extra=0`, `manifest_pins=PASS 21/21`,
   the 36 source pins at `source_pins=PASS 36/36`, `siblings=PASS absent=0`, and
   `forbidden=PASS none` — and the aggregate comparison (57 rows, 7,273 serialized bytes, the
   full aggregate) runs inside P8; a mismatch stops at exit 31 and prints no `P9:` line.
   **P9 is the receipt:**
   it prints `P9: rows=57 serialized_bytes=7273 aggregate=9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853 (matches the published value)`
   and writes the record; those are console labels, with `=`. Exit 0. If the harness exits non-zero, stop and use
   [section 7.2](consumer-starter-package.md#72-exit-codes). Safe stop: yes — CP5.
6. **P9 — read the saved record, then start product work.** Where: PowerShell 7, then a new
   host-agent session on your product folder. `Get-Content -LiteralPath $record`. The record does not use the console
   labels; its receipt line is:
   `- Rows: 57; serialized bytes: 7273; aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853`
   (section 7 P9). Check `Rows: 57`, `serialized bytes: 7273` and the full aggregate `9982777c…` —
   expected for pin `7563dc15` ([section 9.2](consumer-starter-package.md#92-the-aggregate-algorithm))
   — and reject the receipt if any of the three differs:
   wrong rows, wrong serialized bytes or a wrong aggregate. One read-only command per field checks
   all three, and each prints a matching line only when its own field matches, so a command that
   prints nothing names the wrong field:
   `Select-String -LiteralPath $record -SimpleMatch '- Rows: 57;'`;
   `Select-String -LiteralPath $record -SimpleMatch 'serialized bytes: 7273;'`;
   `Select-String -LiteralPath $record -SimpleMatch 'aggregate: 9982777ce54bdee2a2685437196333e7a4c9c2e56486c1163f236321616b2853'`.
   That comparison, not the harness, is what checks a saved receipt: `-Verify` re-reads the 57
   installed files, prints the five `P8:` lines and exits 0, and it never opens the saved record
   (`-RecordPath` is refused with `-Verify`, exit 1). Then CP6, and CP7 in a new host-agent session:
   Stage 1 requirements only, no code yet.

**This card restates commands from section 7; section 7 is the normative procedure. It adds no new command or claim.**

**Protection scope.** No claim that a hook is installed in your product folder or by this card.
Only Claude Code CLI 2.1.311 has a proven tool gate, under the qualified L3 container profile;
instruction-only hosts have no proven tool gate. See
[aegis-enforcement/README.md](aegis-enforcement/README.md) and the
[host status table](../README.md#host-status-what-is-shipped-and-what-is-proven).

**Platform.** PowerShell 7 on Windows is the validated scripted platform. **Linux: owner-reported MET on one Linux container**
(one run; exact harness and commands not recorded; UNVERIFIED here). **macOS: UNKNOWN** (not run).
