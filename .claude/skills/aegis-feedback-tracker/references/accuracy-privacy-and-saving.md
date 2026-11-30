# Accuracy, privacy and saving

This reference carries the owner's specification of the Aegis improvement tracker for `aegis-feedback-tracker`. A block set as a quotation below is the owner's exact wording, with the owner's own typography. Where the skill words a rule differently, section 8 quotes the original beside the new wording and names the conflict (C-n) that forced the change. Section 9 is the trace table: every rule row of the specification (R-01 to R-70) and each of its sub-clauses, with the lines that carry it. The specification is `owner-tracker-spec.txt` (84 newline-terminated lines and a last line without a newline; this table numbers the 85 lines an editor shows).

## 1. When to add an entry, the files and the start

The owner's wording for the parts of the specification that Workflow steps 1, 3 and 10, the Use When bullets and tracker-file-formats.md carry, copied unchanged. The entry format (lines 24 to 29) and the anonymized-copy lists (lines 44 to 47) are quoted in tracker-file-formats.md.

> You are working on a project built with Project Aegis. Alongside the work, keep an Aegis improvement tracker: a record of what went wrong in the process, and what worked, so the next Aegis improvement cycle can learn from this project. This is a side job. Keep entries short and never let tracking slow the real work.
> SET UP AT THE START
> Create these files in the repository’s docs/ folder if they do not exist (read them if they do). If this chat is in a claude.ai Project, keep a copy of each there too.
> docs/aegis-feedback-log.md: the full log. Part A is raised by the owner. Part B is noticed by you or your helpers and not yet confirmed by the owner (the owner can move an entry to Part A or strike it).
> docs/aegis-feedback-anonymized.md: the same entries with everything identifying removed.
> docs/time-log.md: the owner’s active working time.
> docs/owner-questions.md: every question you put to the owner and the owner’s answer, word for word, with the time, added as each happens. Decision records and the time log quote from this file, so nothing depends on the chat’s memory.
> docs/aegis-experience-journal.md and an anonymized copy: only when the owner asks for an end-to-end account. It points to log entries by number and does not repeat them.
> The owner says “track this problem” (or similar): add it to Part A with the owner’s exact words and the date.
> You notice something that slowed the owner down, confused them, cost them a decision they should not have needed, or would trip up a complete beginner: add it to Part B without waiting to be asked.
> Something worked well: add a Part B entry headed “Worked well”, so good practice is kept too.
> A problem comes back: add a new entry that names the earlier one (“the B-012 pattern a second time”). Repeats are the most useful signal.
> WHEN THE OWNER ASKS “WHAT HAVE WE LEARNED?”
> Read the whole log first; do not summarise from memory.
> Group the entries by theme, most frequent first, and give the entry numbers.
> Say which are fixed for this project and which are still open for Aegis, and give the count of entries.
> START: create or read the files, tell the owner in two lines that tracking is on and where it lives, then carry on with the work.

## 2. Accuracy

The owner's heading for this block: ACCURACY: do not assume, do not fabricate, do not make up what you do not know

> Check every statement against a record before saving it. Write what only you saw as “as reported by the build session”. Write what no record holds as “not recorded”. Never fill a gap with a guess.
> Quote the owner only with words you can show. Otherwise write “exact wording was not kept” and summarise.
> Add entries; never rewrite them. A later correction goes beneath the entry with its own date.
> Before a batch of entries is saved to the main line, a different agent checks each statement against the records.

How the skill carries it:

- **Check before saving.** Workflow step 4 drafts each statement against a record. A statement with no record is written "not recorded"; what only the writing agent saw is written "as reported by the build session". A gap is never filled with a guess, and an entry that would need one is not written (Stop Conditions).
- **Owner quotes.** Only words that can be shown: the chat record, the owner-questions file, a pull request comment. Otherwise "exact wording was not kept" and a summary. A quote that holds a personal detail follows section 7.
- **Entries are added and never rewritten.** A later correction goes beneath the entry with its own date; the same holds for a move and a strike (tracker-file-formats.md, "Corrections, moves and strikes").
- **The statement check ("a different agent").** Before a batch is saved to the main line, an agent that did not draft the entries checks each statement against the records. In Role A that is not the tracker writer. In Role B it is an independent reviewer subagent where one is available; where none is available the check is recorded as not done and the owner decides. The delivery route runs the check; this skill hands the batch over and does not run it.

## 3. The anonymized copy

The remove list, the keep list and the numbering (`U-1`, `A-1`) are in tracker-file-formats.md, "The anonymized copy". The copy is kept in step with every change to the full log, in the same step. It is never sent anywhere; passing it on is the owner's decision and action, so a request to send or share it is a stop condition, not a task.

## 4. The time log

The owner's wording:

> Count the owner’s own time at the keyboard, worked out from the times of the owner’s messages. Use the owner’s local time zone (America/Los_Angeles); never use UTC.
> A gap of more than 30 minutes between two messages is a break and is not counted. Shorter gaps are counted.
> Say how each figure was obtained: “measured” from message times, or “estimated” from other evidence.
> If more than one chat works on the project, merge their message times into one timeline. Never add them up.

Where the skill words the zone differently, see C-1 in section 8: the skill reads the zone the project records instead of hardcoding one, shows local time with its offset, and never writes a time in UTC alone. The table layout is in tracker-file-formats.md, "The time log".

## 5. Saving and authority

The owner's wording:

> The owner approves saving the tracker files above without being asked each time. Save them by the project’s normal route (branch and pull request), update the claude.ai Project copies in the same step so the two never drift, and tell the owner in one line afterwards.
> This approval covers only the tracker files. Decisions, approvals, money, risk, accounts and anything else the owner must see first still go to the owner as usual.
> Save entries in batches with other records, not one change per entry. Until a batch is saved, keep pending entries in a file, never only in the chat: the chat can be shortened and lose them.
> Helpers do not write the logs. They put what they noticed in their final report, and you write the entries. Save every review report and its list of follow-ups into the repository or the pull request, never only in the chat.

What the skill does, in the same order:

- **Approval (R-53).** A skill cannot create the approval the owner's first sentence describes. The skill asks the owner once per session, before the session's first tracker write; one yes covers every tracker append that session; "track this problem" is itself the instruction for that entry; showing each entry before the write needs no question; a no means nothing is written that session; and no grant recorded in an earlier session authorizes a write. The original words and the reasons are under C-5, C-6 and C-7 in section 8.
- **Scope (R-55, R-56).** The skill keeps the owner's words: the approval covers only the tracker files, and decisions, approvals, money, risk, accounts and anything else the owner must see first still go to the owner as usual. It never relaxes the repository's review stages, merge conditions or human merge gate.
- **Route (R-54.a).** The skill appends in the working tree only. Saving by the project's normal route (branch and pull request), and every commit, push, merge and Project-copy update, belong to the delivery route under its own authority.
- **Batches (R-57).** Entries go in batches with other records. A batch rides in a change only when that change's plan names the tracker files in scope; otherwise it is a dedicated documentation change at the end of a work block. Each runs every stage the repository requires (C-11).
- **Pending entries (R-58).** They are kept in a file, never only in the chat. In Role A the file is in the tracker working tree. They are workspace-persisted only until the delivery route has committed them; the skill never says unsaved entries are saved.
- **Review reports (R-61).** Every review report and its list of follow-ups is saved into the repository or the pull request by the delivery route. Where the backlog is a set of issues, an issue is created only with the owner's permission, so the follow-ups are listed in the pull request or the final report instead, and this skill creates none (C-12).

## 6. Who writes the tracker, and where pending entries live

**One rule in every place the skill, the always-on startup text and the pointer state it.**

- **Start step.** Only the session lead runs it. In Role A the coordinator reads the tracker files, tells the owner and asks the one question, and writes nothing. In Role B the single session agent does all of it.
- **Writer.** In Role B, the single session agent. In Role A, only the one tracker-writer agent the coordinator names in its brief (one at a time; the coordinator may brief a new run of it for each tracker round).
- **Every other agent** (delegated stage agents, helpers, reviewer subagents) skips the start step, writes no tracker file and lists what it noticed under "For the tracker" in its final report, and in its stage record where the stage writes one. The specification's words are "Helpers do not write the logs. They put what they noticed in their final report, and you write the entries."
- **Where Role A holds pending entries.** In the tracker files of the tracker working tree: a separate working tree, on a branch of its own made from the default branch, holding only tracker files, named in the writer's brief. **The working tree is provided to the writer. This skill never creates it, and it never runs the commands that would.** If the brief names none, the writer does not write (Stop Conditions) and the items stay in the reports of the agents that noticed them.
- **A Role A session that cannot delegate has no writer.** The coordinator may not author files, so such a session writes no tracker file and lists the items for the owner. That is a residual shortfall against "keep pending entries in a file, never only in the chat" (R-58); the skill says so to the owner and does not fill the gap.
- **A tracker round in Role A (C-20).** (1) The coordinator briefs the tracker writer with the "For the tracker" lists and the owner's session answer, quoted word for word with its time and source. (2) The writer drafts and returns the exact paths and content, writing nothing. (3) The coordinator shows them to the owner unchanged. (4) The writer appends exactly that content in the tracker working tree. The coordinator runs a round at the first handoff after items arrive, and always before the session ends. Until step 4, an item exists only in the noticing agent's report, or in its stage record where the stage writes one. The writer's authority arrives through the brief, and a brief's bare assertion is a claim, not evidence: the owner's answer is quoted in it, with its source.

## 7. Privacy

The owner's wording:

> No real names, contact details, account details or other personal data in any tracker file.
> No body or health figures, photos or videos.
> Nothing about anyone under 18 beyond “the owner, as a parent”.
> No device names and no computer user names.

How the skill carries it, and what it adds where two of the owner's rules collide:

- **The four lines hold in every tracker file**, the anonymized copy and the journal included.
- **Exact words against personal data (C-17).** The specification asks for the owner's exact words and also forbids personal data in any tracker file. Privacy wins: remove only the personal span, mark it `[personal detail removed]` and add `(quote shortened for privacy)`. The remaining words stay exact. If nothing usable is left, write "exact wording was not kept" and summarise.
- **Record citations against account details (C-18).** The specification asks for the record each fact comes from and also forbids account details, device names and computer user names. New entries cite repository-relative identifiers only: pull request number, commit, repository path and line, decision ID. They never carry an account-qualified address, a local machine path, a user name, a token or its scopes.
- **An existing entry that holds personal or account data** is not rewritten. The skill tells the owner (Stop Conditions). Whether to add a dated note beneath it, and whether a public repository's owner and name count as account detail, are the owner's decisions.
- **Never copy a secret value.** An entry names a secret's class only.

## 8. Where the skill words a rule differently, with the original beside it

The first column is the conflict number (the trace table's Note column cites it); the second is the owner's original wording, copied byte-exact, with its specification line; the third is how this skill words it and why. A few rows record a finding or a placement rather than a rewording (C-10, C-13, C-14).

| C-n | The original words | How the skill words it, and why |
| --- | --- | --- |
| C-1 | "Use the owner’s local time zone (America/Los_Angeles); never use UTC." (line 53) | The skill reads the owner's zone from the project's own record (Role A records America/Los_Angeles) instead of hardcoding it, because the skill ships to other owners. Tracker files show local time with its offset. A UTC source value (a commit time, an API timestamp) is converted, and the verbatim value is kept beside it when it is quoted. The skill never writes a UTC-only time. |
| C-2 | "dates" (line 45) | The full log keeps dates; the anonymized copy drops them but keeps the order. A dated line beneath each full-log entry records its anonymized ID, so "in step" can be checked. That line is an addition, not a rewrite. |
| C-3 | "Helpers do not write the logs." (line 65) / "and you write the entries" (line 65) | Same words, one rule: only the tracker writer writes. Role B: the single session agent. Role A: the one agent the coordinator names, because the coordinator may not author files. Every other agent reports under "For the tracker". See section 6. |
| C-4 | "tell the owner in two lines that tracking is on and where it lives" (line 85) | Two lines, and both name the skill as the repository's rule asks. Line 1: `aegis-feedback-tracker` is on: it records process problems and what worked, for Aegis to learn from. Line 2: the file paths, where pending entries are held and the save route. The one session question comes as its own line when the first write comes. |
| C-5 | "and tell the owner in one line afterwards" (line 62) | The exact entries are shown before the write (no question), and the one line goes to the owner after the hand-over, not after the write. The documentation-write rule requires the path and content to be shown first. |
| C-6 | "The owner approves saving the tracker files above without being asked each time." (line 62) | One question per session before the first write; one yes covers every tracker append that session. The owner chose this on 2026-11-29, answering "Ask once per session (Recommended)" (relayed by the coordinator and recorded in the D129 entry of the decision record). No standing grant and no approval-register entry stand behind it, and "track this problem" is itself the instruction for that entry. |
| C-7 | "Save them by the project’s normal route (branch and pull request)" (line 62) | The skill appends in the working tree only. The branch, pull request, review and merge happen through the repository's delivery workflow, run by the agents that hold those stages. |
| C-8 | "If this chat is in a claude.ai Project, keep a copy of each there too." (line 4) / "update the claude.ai Project copies in the same step so the two never drift" (line 62) | The skill never claims a Project copy was updated. If no Project tool is available, or the owner has not approved writing to it, the one-line notice says "Project copy not kept in step: <reason>". The owner keeps the copies in step. |
| C-9 | "B-0NN — <short title in plain words> (<date>)" (line 24) | A new log numbers every full-log entry B-0NN, with Part A and Part B as sections. An existing log keeps its own IDs (the Project Aegis log uses U-n, B-0NN and W-00N), because renumbering would change existing entries. A dated line records the scheme in use. "Worked well" is a Part B entry in a new log. |
| C-10 | "ANONYMIZED COPY: kept in step with every change to the full log" (line 41) | A finding, not a rewording: at the base, the Project Aegis log has five entries with no anonymized mirror (B-008, B-009, B-010, B-011, B-014). This skill's change leaves the four existing tracker files unchanged; the first tracker round after the change can close the gap, with the owner's yes for that session. |
| C-11 | "Save entries in batches with other records, not one change per entry." (line 64) | A batch rides only in a change whose plan names the tracker files in scope. Otherwise it is a dedicated documentation change at the end of a work block. Each still runs every stage the repository requires. |
| C-12 | "Save every review report and its list of follow-ups into the repository or the pull request, never only in the chat." (line 65) | Review reports and follow-up lists are saved by the delivery route, in the pull request or the final report. Where the backlog is a set of issues, issues are created only with the owner's permission, so the follow-ups are listed instead; this skill creates none. |
| C-13 | "Create these files in the repository’s docs/ folder if they do not exist (read them if they do)." (line 4) | Both roles use the same `docs/` paths. The Project Aegis library already keeps the four files there; copies made for other owners do not receive the library's own tracker files. |
| C-14 | "A problem comes back: add a new entry that names the earlier one (“the B-012 pattern a second time”)." (line 20) | Inside the log the bare reference is fine. In anything the owner reads as a report, a one-line description goes beside every entry ID, because the repository forbids reporting a bare label to the owner. |
| C-16 | "the owner can move an entry to Part A or strike it" (line 7) | A move and a strike become additions, in the spirit of C-2: a move is a new Part A entry that quotes the owner and names its source entry, plus a dated line beneath the old one ("Moved to Part A as <ID> by the owner on <date>."); a strike is a dated line beneath the entry ("Struck by the owner on <date>: "<owner's words>".") and the struck text stays. "What have we learned?" counts struck entries separately. The documentation-write rule excludes arbitrary replacement, deletion and renaming, and the owner's own "never rewrite them" says the same. |
| C-17 | "Quote the owner only with words you can show." (line 36) / "No real names, contact details, account details or other personal data in any tracker file." (line 71) | Privacy wins where the owner's exact words hold a personal detail (section 7). Remove only the personal span, mark it, and keep the rest exact. |
| C-18 | "What happened: facts only, each with the record it comes from (pull request number, commit, file and line, decision number)." (line 26) / "No device names and no computer user names." (line 74) | New entries cite repository-relative identifiers only (section 7); an account-qualified address, a local machine path, a user name, a token or its scopes never appear. |
| C-19 | "Create these files in the repository’s docs/ folder if they do not exist (read them if they do)." (line 4) | WF-1 reads the files that exist. For a missing file it shows the exact path and template content in the start notice. The file is created at the session's first tracker write, under the session's one yes or a "track this problem"; no question is asked at the start. If the owner says no, nothing is created and the skill says so. (The plan's alternative sentence, that a yes at the start creates the files at the start, is not carried: the question comes at the first write only, as Workflow step 2 says.) |
| C-20 | "Until a batch is saved, keep pending entries in a file, never only in the chat: the chat can be shortened and lose them." (line 64) / "added as each happens" (line 10) | In Role A the owner sees only the coordinator, so a tracker round has four steps (section 6): brief, draft returned unwritten, shown to the owner unchanged, then appended. An item that arrives between rounds waits in the noticing agent's report or stage record. "added as each happens" (line 10) becomes "at the next tracker round" in Role A. |
| C-21 | "Decision records and the time log quote from this file, so nothing depends on the chat’s memory." (line 10) | Decision records quote the owner-questions file once it holds the rows. The decision-log entry that registers this skill (D129) records the owner's 2026-11-29 answers before that file holds them, because this skill's change leaves the four tracker files unchanged; the first tracker round after the change adds the rows and cites D129. |

## 9. Trace table: every rule of the specification

How to read it. **ID** is the rule row: `R-nn` is one sentence (or one rule-bearing heading) of the specification and `R-nn.x` is one sub-clause of it. **Line** is the specification's line, numbered as an editor shows it (1 to 85). **Spec words** are copied byte-exact from that line; an ellipsis marks words left out between two quoted parts. **Carried at** gives `file:line` locations, where `SKILL.md`, `RF` and `RA` are `SKILL.md`, `references/tracker-file-formats.md` and this file. **Note** names the conflict (C-n) that reworded the rule, where one did.

Lines 14, 23, 50, 59 and 68 of the specification are section titles that state no rule of their own (WHEN TO ADD AN ENTRY, ENTRY FORMAT, TIME LOG, SAVING, PRIVACY); the rows beneath them cover them. The other 35 lines are blank. Totals: 70 rule rows and 149 rows with distinct IDs.

| ID | Line | Spec words | Carried at | Note |
| --- | --- | --- | --- | --- |
| R-01 | 1 | You are working on a project built with Project Aegis. | SKILL.md:16; RA:5 |  |
| R-02.a | 1 | keep an Aegis improvement tracker | SKILL.md:12; RA:5 |  |
| R-02.b | 1 | a record of what went wrong in the process | SKILL.md:12; SKILL.md:44; RA:5 |  |
| R-02.c | 1 | and what worked | SKILL.md:12; SKILL.md:44; SKILL.md:21; RA:5 |  |
| R-02.d | 1 | so the next Aegis improvement cycle can learn from this project | SKILL.md:12; RA:5 |  |
| R-03 | 1 | This is a side job. | SKILL.md:12; RA:5 |  |
| R-04.a | 1 | Keep entries short | SKILL.md:12; RF:46; RA:5 |  |
| R-04.b | 1 | never let tracking slow the real work | SKILL.md:12; SKILL.md:50; SKILL.md:92; RA:5 | C-20 (Role A rounds bounded to handoffs) |
| R-05 | 3 | SET UP AT THE START | SKILL.md:42; RA:5 | C-19 |
| R-06.a | 4 | Create these files in the repository’s docs/ folder if they do not exist | SKILL.md:42; RF:5; RA:5 | C-19 |
| R-06.b | 4 | (read them if they do) | SKILL.md:42; SKILL.md:31; RA:5 | reading the files costs more as they grow |
| R-07 | 4 | If this chat is in a claude.ai Project, keep a copy of each there too. | SKILL.md:50; RF:19; RA:104; RA:5 | C-8 |
| R-08 | 7 | docs/aegis-feedback-log.md: the full log. | RF:7; RA:5 | C-13 |
| R-09 | 7 | Part A is raised by the owner. | RF:7; SKILL.md:44; RA:5 |  |
| R-10.a | 7 | Part B is noticed by you or your helpers | RF:7; SKILL.md:44; SKILL.md:27; RA:5 | C-3 |
| R-10.b | 7 | and not yet confirmed by the owner | RF:26; RF:41; RA:5 |  |
| R-10.c | 7 | the owner can move an entry to Part A | SKILL.md:23; SKILL.md:44; SKILL.md:46; RF:83; RA:5 | C-16 |
| R-10.d | 7 | or strike it | SKILL.md:23; SKILL.md:44; SKILL.md:46; RF:84; RA:5 | C-16 |
| R-11 | 8 | docs/aegis-feedback-anonymized.md: the same entries with everything identifying removed. | RF:7; SKILL.md:47; RA:5 | C-2 |
| R-12 | 9 | docs/time-log.md: the owner’s active working time. | RF:7; SKILL.md:49; RA:5 |  |
| R-13.a | 10 | every question you put to the owner | SKILL.md:48; RF:141; RA:5 |  |
| R-13.b | 10 | and the owner’s answer | SKILL.md:48; RF:150; RA:5 |  |
| R-13.c | 10 | word for word | SKILL.md:48; RF:150; RA:39; RA:5 | C-17 |
| R-13.d | 10 | with the time | SKILL.md:48; RF:150; RA:5 | C-1 |
| R-13.e | 10 | added as each happens | SKILL.md:48; RA:85; RA:5 | C-3, C-20 (Role A: at the next tracker round) |
| R-14.a | 10 | Decision records … quote from this file | SKILL.md:48; RA:104; RA:5 | C-21 |
| R-14.b | 10 | the time log quote from this file | SKILL.md:48; RA:5 |  |
| R-14.c | 10 | so nothing depends on the chat’s memory | SKILL.md:48; SKILL.md:33; RA:5 |  |
| R-15.a | 11 | docs/aegis-experience-journal.md | SKILL.md:51; RF:166; RA:5 |  |
| R-15.b | 11 | and an anonymized copy | SKILL.md:51; RF:166; RA:5 | the specification names no file; RF names `docs/aegis-experience-journal-anonymized.md` by analogy with the log's copy (a naming choice, not a rewording) |
| R-15.c | 11 | only when the owner asks for an end-to-end account | SKILL.md:24; SKILL.md:51; RA:5 |  |
| R-16.a | 11 | It points to log entries by number | SKILL.md:51; RF:166; RA:5 |  |
| R-16.b | 11 | and does not repeat them | SKILL.md:51; RF:166; RA:5 |  |
| R-17.a | 17 | The owner says “track this problem” (or similar) | SKILL.md:3; SKILL.md:3; SKILL.md:43; RA:5 | C-6 |
| R-17.b | 17 | add it to Part A | SKILL.md:3; SKILL.md:44; RA:5 |  |
| R-17.c | 17 | with the owner’s exact words | SKILL.md:3; SKILL.md:45; RF:60; RA:5 | C-17 |
| R-17.d | 17 | and the date | SKILL.md:3; RF:49; RA:5 |  |
| R-18.a | 18 | something that slowed the owner down | SKILL.md:20; SKILL.md:44; RA:5 |  |
| R-18.b | 18 | confused them | SKILL.md:20; SKILL.md:44; RA:5 |  |
| R-18.c | 18 | cost them a decision they should not have needed | SKILL.md:20; SKILL.md:44; RA:5 |  |
| R-18.d | 18 | or would trip up a complete beginner | SKILL.md:20; SKILL.md:44; RA:5 |  |
| R-18.e | 18 | add it to Part B | SKILL.md:20; SKILL.md:44; RA:5 |  |
| R-18.f | 18 | without waiting to be asked | SKILL.md:20; SKILL.md:43; RA:5 | C-6 |
| R-19.a | 19 | Something worked well: add a Part B entry | SKILL.md:21; SKILL.md:44; RF:66; RA:5 | C-9 (Role A keeps its W-00N section) |
| R-19.b | 19 | headed “Worked well” | SKILL.md:21; RF:66; RA:5 | C-9 |
| R-20.a | 20 | A problem comes back: add a new entry | SKILL.md:22; SKILL.md:44; RF:70; RA:5 |  |
| R-20.b | 20 | that names the earlier one (“the B-012 pattern a second time”) | SKILL.md:22; RF:70; RA:5 | C-14 |
| R-21 | 20 | Repeats are the most useful signal. | SKILL.md:22; SKILL.md:52; RF:70; RA:5 |  |
| R-22.a | 24 | B-0NN | RF:49; RF:21 | C-9 |
| R-22.b | 24 | <short title in plain words> | RF:49 |  |
| R-22.c | 24 | (<date>) | RF:49 | C-1 |
| R-23.a | 25 | In the owner’s words: “<exact quote>” | RF:49; RF:60 | C-17 |
| R-23.b | 25 | (Part A, or wherever the owner said something about it) | RF:49; RF:60 |  |
| R-24.a | 26 | What happened: facts only | RF:49; RF:61; RA:27 |  |
| R-24.b | 26 | each with the record it comes from (pull request number, commit, file and line, decision number) | RF:49; RF:61; RA:100 | C-18 |
| R-25 | 27 | Effect: what it cost the owner or the work (time, an extra question, a risk). | RF:49 |  |
| R-26 | 27 | Write “not measured” if it was not. | RF:49; RF:52 |  |
| R-27 | 28 | Idea for Aegis: a concrete change to Aegis’s process, skills, roles or defaults. | RF:49 |  |
| R-28.a | 29 | Status: fixed for this project (and how) | RF:49 |  |
| R-28.b | 29 | and whether it is still open for Aegis itself | RF:49 |  |
| R-29.a | 32 | do not assume | RA:27; SKILL.md:72 |  |
| R-29.b | 32 | do not fabricate | RA:27; SKILL.md:72 |  |
| R-29.c | 32 | do not make up what you do not know | RA:27; SKILL.md:72 |  |
| R-30 | 35 | Check every statement against a record before saving it. | SKILL.md:45; RA:27 |  |
| R-31 | 35 | Write what only you saw as “as reported by the build session”. | SKILL.md:45; RA:27 |  |
| R-32 | 35 | Write what no record holds as “not recorded”. | SKILL.md:45; RA:27 |  |
| R-33 | 35 | Never fill a gap with a guess. | SKILL.md:45; RA:27; SKILL.md:102 |  |
| R-34 | 36 | Quote the owner only with words you can show. | SKILL.md:45; RA:39; SKILL.md:73 | C-17 |
| R-35.a | 36 | Otherwise write “exact wording was not kept” | SKILL.md:45; RA:39 |  |
| R-35.b | 36 | and summarise | SKILL.md:45; RA:39 |  |
| R-36.a | 37 | Add entries | SKILL.md:46 |  |
| R-36.b | 37 | never rewrite them | SKILL.md:46; RA:40; SKILL.md:74 | C-9, C-16, C-18 |
| R-37.a | 37 | A later correction goes beneath the entry | SKILL.md:46; RF:82; RA:40 | C-2 |
| R-37.b | 37 | with its own date | RF:82; SKILL.md:74 |  |
| R-38.a | 38 | Before a batch of entries is saved to the main line | SKILL.md:50; RA:41 | C-7 |
| R-38.b | 38 | a different agent | SKILL.md:50; RA:41 | C-3 |
| R-38.c | 38 | checks each statement against the records | SKILL.md:50; RA:41 |  |
| R-39 | 41 | ANONYMIZED COPY: kept in step with every change to the full log | SKILL.md:47; RF:89; RA:43; SKILL.md:75 | C-2, C-10 |
| R-40.a | 44 | Number owner-raised entries U-1, U-2 and so on | RF:21; RF:89 | C-9 |
| R-40.b | 44 | and the others A-1, A-2 and so on | RF:21; RF:89 | C-9 |
| R-41.a | 45 | Remove: the product’s name and what it does | RF:93; SKILL.md:75 |  |
| R-41.b | 45 | the owner’s name, accounts and words | RF:93; SKILL.md:75 | C-17 (owner words are summarised in the copy) |
| R-41.c | 45 | repository, file and decision names | RF:93; SKILL.md:75 |  |
| R-41.d | 45 | dates | RF:93; SKILL.md:75 | C-2 |
| R-41.e | 45 | prices and amounts | RF:93; SKILL.md:75 |  |
| R-41.f | 45 | devices and vendors | RF:93; SKILL.md:75 |  |
| R-42.a | 46 | Keep: the stage (discover, plan, build, validate, deliver) | RF:95 |  |
| R-42.b | 46 | a category (for example approvals, questions, accuracy, design, review and testing, parallel work, helpers and workspace, records, cost and platform, beginner experience) | RF:95 |  |
| R-42.c | 46 | the process problem | RF:95 |  |
| R-42.d | 46 | and the suggested improvement | RF:95 |  |
| R-43 | 46 | Add one line of context on the owner’s experience level. | RF:104; SKILL.md:47; SKILL.md:75 | Role A's copy says "not recorded" (`docs/aegis-feedback-anonymized.md:5`) |
| R-44 | 47 | It is never sent anywhere. | RF:91; SKILL.md:104; RA:43 |  |
| R-45 | 47 | Passing it on is the owner’s decision and action. | RF:91; SKILL.md:104; RA:43 |  |
| R-46.a | 53 | Count the owner’s own time at the keyboard | SKILL.md:49; RF:125 |  |
| R-46.b | 53 | worked out from the times of the owner’s messages | SKILL.md:49; RF:125; SKILL.md:86 |  |
| R-47.a | 53 | Use the owner’s local time zone (America/Los_Angeles) | SKILL.md:49; RA:47; SKILL.md:78 | C-1 |
| R-47.b | 53 | never use UTC | RA:47; SKILL.md:78; RF:125 | C-1 |
| R-48 | 54 | A gap of more than 30 minutes between two messages is a break and is not counted. | SKILL.md:49; RF:125 |  |
| R-49 | 54 | Shorter gaps are counted. | RF:125; SKILL.md:49 |  |
| R-50.a | 55 | Say how each figure was obtained: “measured” from message times | SKILL.md:49; RF:125 |  |
| R-50.b | 55 | or “estimated” from other evidence | SKILL.md:49; RF:125 |  |
| R-51 | 56 | If more than one chat works on the project, merge their message times into one timeline. | SKILL.md:49; RF:125 |  |
| R-52 | 56 | Never add them up. | RF:125; RA:47 |  |
| R-53 | 62 | The owner approves saving the tracker files above without being asked each time. | SKILL.md:43; SKILL.md:54; RA:69 | C-6 (ask once per session) |
| R-54.a | 62 | Save them by the project’s normal route (branch and pull request) | SKILL.md:50; RA:71 | C-7 |
| R-54.b | 62 | update the claude.ai Project copies in the same step | SKILL.md:50; RA:58; SKILL.md:66 | C-8 |
| R-54.c | 62 | so the two never drift | SKILL.md:50; SKILL.md:66 | C-8 |
| R-54.d | 62 | and tell the owner in one line afterwards | SKILL.md:50; SKILL.md:66 | C-5 |
| R-55 | 63 | This approval covers only the tracker files. | SKILL.md:56; RA:70 |  |
| R-56.a | 63 | Decisions … still go to the owner as usual | SKILL.md:56; SKILL.md:110; RA:70 |  |
| R-56.b | 63 | approvals | SKILL.md:56; SKILL.md:110; RA:70 |  |
| R-56.c | 63 | money | SKILL.md:56; SKILL.md:110; RA:70 |  |
| R-56.d | 63 | risk | SKILL.md:56; SKILL.md:110; RA:70 |  |
| R-56.e | 63 | accounts | SKILL.md:56; SKILL.md:110; RA:70 |  |
| R-56.f | 63 | and anything else the owner must see first | SKILL.md:56; SKILL.md:110; RA:70 |  |
| R-57.a | 64 | Save entries in batches | SKILL.md:50; RA:72 |  |
| R-57.b | 64 | with other records | SKILL.md:50; RA:72 | C-11 |
| R-57.c | 64 | not one change per entry | SKILL.md:50; RA:72 |  |
| R-58.a | 64 | Until a batch is saved, keep pending entries in a file | SKILL.md:46; SKILL.md:92; RA:73 | C-3, C-20 |
| R-58.b | 64 | never only in the chat: the chat can be shortened and lose them | SKILL.md:92; SKILL.md:109; RA:73 | C-20 |
| R-59 | 65 | Helpers do not write the logs. | SKILL.md:27; RA:82 | C-3 |
| R-60.a | 65 | They put what they noticed in their final report | SKILL.md:27; SKILL.md:35; RA:82 | C-3 |
| R-60.b | 65 | and you write the entries | SKILL.md:27; RA:76 | C-3 |
| R-61.a | 65 | Save every review report | SKILL.md:50; SKILL.md:80; RA:74 | C-12 |
| R-61.b | 65 | and its list of follow-ups | SKILL.md:50; SKILL.md:80; RA:74 | C-12 |
| R-61.c | 65 | into the repository or the pull request, never only in the chat | SKILL.md:50; SKILL.md:80; RA:74 | C-12 |
| R-62.a | 71 | No real names | SKILL.md:76; RA:87; RA:99 | C-17 |
| R-62.b | 71 | contact details | SKILL.md:76; RA:87; RA:100 |  |
| R-62.c | 71 | account details | SKILL.md:76; RA:87; RA:100 | C-18 |
| R-62.d | 71 | or other personal data in any tracker file | SKILL.md:76; RA:87; RA:99 | C-17 |
| R-63.a | 72 | No body or health figures | SKILL.md:76; RA:87 |  |
| R-63.b | 72 | photos | SKILL.md:76; RA:87 |  |
| R-63.c | 72 | or videos | SKILL.md:76; RA:87 |  |
| R-64 | 73 | Nothing about anyone under 18 beyond “the owner, as a parent”. | SKILL.md:76; RA:87 |  |
| R-65.a | 74 | No device names | SKILL.md:76; RA:87; RA:100 | C-18 |
| R-65.b | 74 | and no computer user names | SKILL.md:76; RA:87; RA:100 | C-18 |
| R-66 | 77 | WHEN THE OWNER ASKS “WHAT HAVE WE LEARNED?” | SKILL.md:24; SKILL.md:52; RA:5 |  |
| R-67.a | 80 | Read the whole log first | SKILL.md:52; RA:5 |  |
| R-67.b | 80 | do not summarise from memory | SKILL.md:52; RA:5 |  |
| R-68.a | 81 | Group the entries by theme | SKILL.md:52; SKILL.md:68; RA:5 |  |
| R-68.b | 81 | most frequent first | SKILL.md:52; SKILL.md:68; RA:5 |  |
| R-68.c | 81 | and give the entry numbers | SKILL.md:52; SKILL.md:68; RA:5 | C-14 |
| R-69.a | 82 | Say which are fixed for this project and which are still open for Aegis | SKILL.md:52; SKILL.md:68; RA:5 |  |
| R-69.b | 82 | and give the count of entries | SKILL.md:52; SKILL.md:68; RA:5 | C-16 (struck entries counted separately) |
| R-70.a | 85 | START: create or read the files | SKILL.md:42; SKILL.md:60; RA:5 | C-19 |
| R-70.b | 85 | tell the owner in two lines | SKILL.md:42; SKILL.md:60; RA:5 | C-4 |
| R-70.c | 85 | that tracking is on | SKILL.md:42; SKILL.md:60; RA:5 |  |
| R-70.d | 85 | and where it lives | SKILL.md:42; SKILL.md:60; RA:5 |  |
| R-70.e | 85 | then carry on with the work | SKILL.md:42; SKILL.md:60; RA:5 |  |
