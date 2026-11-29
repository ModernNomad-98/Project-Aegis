---
name: aegis-feedback-tracker
description: 'Keep the Aegis improvement tracker automatically in any repository that uses Aegis: at each session start, when the owner says "track this problem" or similar, and when a process problem, beginner trap or good practice is noticed, append a cited entry to docs/aegis-feedback-log.md and keep its anonymized copy, time log and owner-questions record in step; answer "what have we learned?" from the whole log. Starts unasked; never needs naming. Entries cite a record or say "not recorded", are never rewritten and hold no personal data. Asks once per session before the first write, shows each entry first and writes only the tracker files (documentation-write exception); delegated agents only report; saving and sharing stay with the delivery route and the owner. Do NOT use to reconcile chat-only decisions (chat-backlog-reconciliation), close out a task (ai-closeout-reporter), list skills used (skill-usage-ledger), record an approval (scoped-approval-register) or govern agent memory (agent-memory-governance).'
---

# Aegis Feedback Tracker

**Reading key:** **Role A** is the Project Aegis source-library checkout and **Role B** is a user's own product repository that copied the Aegis skills in (`AGENTS.md` defines both). The **session lead** is the agent the owner works with directly: in Role A the coordinator, in Role B the single session agent. The **tracker writer** is the one agent that writes the tracker files: in Role B the single session agent, in Role A the one agent the coordinator names in its brief. The **tracker working tree** is, in Role A, a separate working tree that holds only tracker files; it is named in the writer's brief and is provided to the writer, never created by this skill. The **delivery route** is the project's own branch, pull request, review and merge process. The **documentation-write rule** is Exception 1 in section 5 of `docs/skill-generation-standard.md`, which lets an auto-invocable skill create or append ordinary documentation when the exact path and content are shown first and a current-session instruction covers the write. **WF-n** means Workflow step n. **RF** is `references/tracker-file-formats.md` and **RA** is `references/accuracy-privacy-and-saving.md`.

## Purpose

Keep an Aegis improvement tracker alongside the real work: a record of what went wrong in the process and what worked, so the next Aegis improvement cycle can learn from this project. This is a side job. Keep entries short and never let tracking slow the real work. The full log is append-only: entries are added, never rewritten. The tracker has four files (RF): the log, its anonymized copy, the owner's time log and the owner-questions record; only on request it adds an experience journal with its own anonymized copy. This skill is instructions only. It grants no write, commit, push, pull-request, merge, publication or Project-copy authority (see "What authorizes a tracker write" at the end of the Workflow).

## Use When

The owner never has to name this skill. It starts on these triggers in any repository that uses Aegis, in either role.

- Use when: the first substantive repository task of a session begins, after `agent-startup-context-gate` and role classification. Only the session lead runs this start step (WF-1).
- Use when: the owner says "track this problem" or similar. It is a Part A entry with the owner's exact words and the date, and it is itself the instruction for that entry (WF-2).
- Use when: you notice something that slowed the owner down, confused them, cost them a decision they should not have needed, or would trip up a complete beginner. It is a Part B entry; do not wait to be asked.
- Use when: something worked well. It is a Part B entry headed "Worked well", so good practice is kept too.
- Use when: a problem comes back. Add a new entry that names the earlier one ("the B-012 pattern a second time"). Repeats are the most useful signal.
- Use when: the owner moves an entry to Part A or strikes it (WF-3).
- Use when: the owner asks "what have we learned?" (WF-11) or asks for an end-to-end account (WF-10).
- Do NOT use when: the request is a conceptual question with no repository action.
- Do NOT use when: the job is a neighbour's: reconciling chat-only decisions is `chat-backlog-reconciliation`; closing out one task is `ai-closeout-reporter`; listing the skills used is `skill-usage-ledger`; measuring which skills fire is `skill-usage-instrumenter`; recording an approval is `scoped-approval-register`; governing agent memory is `agent-memory-governance` (manual-only).
- **A delegated agent does not run this skill** (a stage agent, a helper, a reviewer subagent). It lists what it noticed under "For the tracker" in its final report and, where its stage writes a record file, in that file. The one exception is the Role A tracker writer, which runs WF-3 to WF-10 under its brief and never WF-1 or WF-2.

## Inputs to Inspect

1. The tracker files in `docs/` that exist: `docs/aegis-feedback-log.md`, `docs/aegis-feedback-anonymized.md`, `docs/time-log.md`, `docs/owner-questions.md`, and `docs/aegis-experience-journal.md` with its anonymized copy if present. In Role A, read both the default-branch copy and the pending copy in the tracker working tree.
2. In Role A, the tracker writer's brief: the tracker working tree it names, the "For the tracker" lists it hands over, and the owner's answer to this session's one question, quoted word for word with its time and source.
3. The records each statement must cite: pull request numbers, commits, repository paths and lines, decision IDs, review comments. A chat summary is not a record.
4. The owner time zone the project records, and the owner's message times if the host exposes them.
5. The "For the tracker" lists in delegated agents' final reports and stage records.
6. The existing entry IDs: an existing log keeps its own scheme (RF, "Entry numbering").

## Workflow

Every tracker write below shows the exact path and exact content first and relies on this session's approval: the owner's one answer for the session, or "track this problem" for that entry.

1. **Start (session lead only; a delegated agent skips this step).** Read the tracker files in `docs/` that exist. Tell the owner in two lines that `aegis-feedback-tracker` is on and where it lives (the two-line notice is in Output Format): the four paths and, in Role A, the named tracker writer and its working tree. For a file that does not exist yet, show its exact path and the exact content of its template from references/tracker-file-formats.md; it is created at the session's first tracker write, under that approval, and not before. No question is asked at the start. Then carry on with the work.
2. **Ask once.** Before the session's first tracker write, ask the owner one question: may tracker entries be added this session, each shown first? A yes is the approval for every tracker append this session; do not ask again. "Track this problem" is itself the approval for that entry. A no means nothing is added this session; list the items for the owner instead. In Role A the coordinator asks, and passes the answer to the tracker writer quoted word for word with its time and source.
3. **Classify the signal:** Part A (the owner raised it), Part B (noticed, not yet confirmed by the owner), Worked well, Repeat (names the earlier entry), or an owner move or strike of an existing entry.
4. **Draft the entry** in the format of references/tracker-file-formats.md. Check each statement against a record before saving it: cite it, or say "as reported by the build session" for what only you saw, or "not recorded" where no record holds it. Never fill a gap with a guess. Quote the owner only with words you can show; otherwise write "exact wording was not kept" and summarise. Cite repository-relative identifiers only. Remove personal details first (RA, "Privacy").
5. **Show, then append (tracker writer only).** Show the exact path and exact content of the new entry before the write; in Role A the writer returns them without writing, the coordinator shows them to the owner unchanged, and only then does the writer append them. Append the entry at the end of `docs/aegis-feedback-log.md` under this session's approval. A correction, a move or a strike is a new dated line beneath the entry; the entry itself is never rewritten. Pending entries stay in the file, never only in the chat.
6. **Mirror** the same entry into `docs/aegis-feedback-anonymized.md` in the same step, with identifying details removed and the owner-experience line kept (exact path and exact content shown with the entry; same approval).
7. **Owner questions.** As each question to the owner is answered, append the question and the answer word for word, with its time, as a new row at the end of `docs/owner-questions.md` (exact path and exact content shown; same approval). Decision records and the time log quote from this file, so nothing depends on the chat's memory. In Role A the row is added at the next tracker round.
8. **Time log.** Add a row at the end of `docs/time-log.md` from the owner's message times (exact path and exact content shown; same approval): measured or estimated, local time, gaps over 30 minutes left out, chats merged into one timeline.
9. **Batch hand-over.** At the end of a work block, and before the session ends, hand the pending entries to the project's delivery route for a statement check by an agent that did not draft them and for its normal branch and pull request; this skill takes none of those steps itself. Save entries in batches with other records, not one change per entry. Every review report and its list of follow-ups goes into the repository or the pull request through the delivery route, never only in the chat, and this skill creates no issue. Then tell the owner in one line what was handed over, and say "Project copy not kept in step" with the reason when a claude.ai Project copy could not be kept in step.
10. **Experience journal, only when the owner asks for an end-to-end account.** Create `docs/aegis-experience-journal.md` and its anonymized copy from the templates (exact path and exact content shown; same approval). The journal points to log entries by number and does not repeat them.
11. **"What have we learned?"** Read the whole log first; do not summarise from memory. Group the entries by theme, most frequent first, with entry numbers; say which are fixed for this project and which are still open for Aegis; give the count of entries. Name which entries are repeats.

### What authorizes a tracker write

This skill is instructions only. It grants no write, commit, push, pull-request, merge, publication or Project-copy authority, and no grant recorded in an earlier session authorizes its writes. A tracker write in the working tree happens only under a current-session instruction (the documentation-write rule). The owner's yes to the one question this skill asks once per session, before the session's first tracker write, covers every tracker append in that session and is not asked again. The owner saying "track this problem" is itself the instruction for that entry. Before each write, the exact path and exact content are shown; that needs no question. If the owner says no, nothing is written that session. The owner's specification asks for saving "without being asked each time"; this skill comes as close as the documentation-write rule allows: one question per session, never one per entry. The approval never covers decisions, approvals, money, risk, accounts or anything else the owner must see first, and it never relaxes the repository's review stages, merge conditions or human merge gate. Saving the batch (branch, pull request, merge, Project copies) is done by the project's delivery route under that route's own authority, not by this skill. The original words and the full rule text are in RA.

## Output Format

- **The two-line start notice (WF-1):**
  - Line 1: `aegis-feedback-tracker` is on: it records process problems and what worked, for Aegis to learn from.
  - Line 2: the four file paths, where pending entries are held (in Role A, the tracker writer and its working tree) and the save route (hand-over to the delivery route).
- **The one session question (WF-2),** as its own line when the first write comes.
- **The entry block** (RF, "Entry format"): `B-0NN — <short title in plain words> (<date>)`, then In the owner's words, What happened, Effect, Idea for Aegis, Status. Entries are short.
- **Correction, move and strike lines** (RF): dated, beneath the entry, with the owner's words for a strike.
- **The one-line hand-over notice (WF-9),** with "Project copy not kept in step: <reason>" where it applies.
- **The "For the tracker" list** a delegated agent returns: one line per item, each with the record it comes from or "not recorded", and the entry type it suggests.
- **The "what have we learned" report (WF-11):** themes, most frequent first; entry numbers, each with a one-line description (never a bare number to the owner); fixed for this project or still open for Aegis; the count of entries, with struck entries counted separately and left out of the themes.

## Validation Checklist

- [ ] Each statement is cited, or says "as reported by the build session" or "not recorded"; no gap is filled with a guess.
- [ ] Owner quotes are words that can be shown, otherwise "exact wording was not kept" and a summary; a personal detail in a quote is marked "[personal detail removed]".
- [ ] Entries are appended, never rewritten: a correction, a move or a strike is a dated line beneath the entry; the existing log keeps its own entry IDs.
- [ ] The anonymized copy changed in the same step, carries nothing from the remove list, and has the owner-experience line.
- [ ] No real names, contact details, account details, body or health figures, photos or videos, device names or computer user names, and nothing about anyone under 18 beyond "the owner, as a parent".
- [ ] Citations are repository-relative identifiers only (pull request number, commit, repository path and line, decision ID).
- [ ] Time basis is labelled "measured" or "estimated", is in local time, and never UTC alone.
- [ ] Pending entries are in a file and were handed over before the session ended, or the owner was told they are not saved.
- [ ] Review reports and their follow-up lists went to the repository or the pull request through the delivery route, not only into the chat.
- [ ] One writer; each write was shown first and covered by this session's answer or by "track this problem" for that entry.
- [ ] No authority was claimed, no decision, approval, money, risk or account matter was settled here, and nothing was sent or shared.

## Gotchas

- Hosts often do not expose message times. The existing Role A `docs/time-log.md` already records "not derivable"; write that, not a guess.
- Parallel lanes appending to the same file collide on B-0NN numbers. Only the one tracker writer assigns numbers, at append time, after reading the file's last entry.
- Never copy a secret value into an entry; describe its class only. The existing Role A entry B-014 concerns a token in a remote URL.
- A chat summary is not a record.
- Owner-facing reports put a one-line description beside every entry ID, never a bare ID.
- Cite repository-relative identifiers (pull request number, commit, repository path and line, decision ID), never an account-qualified address, a local machine path, a user name, a token or its scopes.
- Pending entries in the working tree are workspace-persisted only (untracked or uncommitted). A disposable working tree or a cloud container loses them just as a shortened chat does, and they are not durable until the delivery route has committed the batch. Keep batches short, hand over before the session ends, and say in the start notice where pending entries live.
- A dirty shared working tree can sweep tracker files into an unrelated change and blocks steps that need a clean committed head. In Role A the separate tracker working tree avoids both. In Role B, keep the tracker files out of any change whose plan does not list them.
- In Role A the owner does not see the tracker writer's output. The coordinator shows the writer's exact draft to the owner before the writer appends it (WF-5).
- Residual, Role A: a session that cannot delegate has no tracker writer, because the coordinator may not author files. Such a session writes no tracker file; it lists the items for the owner in its final report, and they are not saved. That falls short of the specification's "keep pending entries in a file, never only in the chat"; say so to the owner and do not fill the gap.
- Residual: a host that skips startup files or skill discovery may never start this skill. No machine check can force it; the tracker files themselves are the only evidence.

## Stop Conditions

In every case: hand over and do not write.

- An entry would need a guess.
- A statement cannot be cited and would otherwise be presented as fact.
- The owner asks to send or share the anonymized copy: that is the owner's decision and action; it is never sent anywhere from here.
- No current-session instruction covers the write: no yes this session, and no "track this problem" for that entry; or the owner said no. List the items for the owner instead.
- The exact path and content were not shown before the write, or, in Role A, the coordinator has not yet shown the writer's exact draft to the owner.
- A save would need git, network or Project-tool access. That is the delivery route's work, never this skill's.
- The agent is a delegated agent other than the named tracker writer; or this is Role A and no tracker writer has been named, or the brief names no tracker working tree (the working tree is provided to the writer and never created by this skill). List the items under "For the tracker".
- The session is ending, or the working tree is about to be discarded, with pending entries not yet handed over. Hand them over now. If that is impossible, tell the owner in one line which entries are pending, where they are, and that they are not saved. Never say they are saved.
- A decision, approval, money, risk or account matter comes up while writing an entry. It still goes to the owner as usual; the tracker only records it as an entry.
- An existing entry holds personal data or account details. Do not rewrite it; tell the owner.

## Supporting Files

- [references/tracker-file-formats.md](references/tracker-file-formats.md) - templates for the four files and the journal with its copy, the entry format, the correction, move and strike lines, the anonymized format, the time-log and owner-questions tables, and the "For the tracker" list.
- [references/accuracy-privacy-and-saving.md](references/accuracy-privacy-and-saving.md) - the accuracy, anonymization, privacy, time and saving rules, the authority wording, the Role A tracker-round procedure, and the trace table that maps every rule of the owner's specification (R-01 to R-70) to its line here.
- `evals/evals.json` - behaviour cases: happy path, edge cases, should-not-do, refusal and privacy.
- `evals/trigger-evals.json` - discrimination against `chat-backlog-reconciliation`, `ai-closeout-reporter`, `skill-usage-ledger`, `skill-usage-instrumenter`, `scoped-approval-register` and `agent-memory-governance`.
