# Tracker file formats

This is the detail behind `aegis-feedback-tracker`. It holds the file list, the templates, the entry format and the lines that correct, move or strike an entry. Wording that comes from the owner's specification is kept as the owner wrote it; where this skill words a rule differently, `accuracy-privacy-and-saving.md` quotes the original beside it.

A file that does not exist is created at the session's first tracker write, from its template here, after its exact path and exact content were shown and the owner's answer for the session (or "track this problem" for that entry) covered the write. A file that exists is read, never replaced.

## The files

| File | What it holds | Written when |
| --- | --- | --- |
| `docs/aegis-feedback-log.md` | The full log. Part A is raised by the owner. Part B is noticed by the tracker writer or its helpers and not yet confirmed by the owner (the owner can move an entry to Part A or strike it). | Each entry, at the end of the log |
| `docs/aegis-feedback-anonymized.md` | The same entries with everything identifying removed. | In the same step as each log entry |
| `docs/time-log.md` | The owner's active working time. | At the end of a work block |
| `docs/owner-questions.md` | Every question put to the owner and the owner's answer, word for word, with the time, added as each happens. Decision records and the time log quote from this file. | As each answer arrives (Role A: at the next tracker round) |
| `docs/aegis-experience-journal.md` and `docs/aegis-experience-journal-anonymized.md` | An end-to-end account, only when the owner asks. It points to log entries by number and does not repeat them. | On request only |

The journal's anonymized copy has no file name in the owner's specification. The name above follows the log's own pattern; it is a naming choice, not a rewording.

If this chat is in a claude.ai Project, the owner's specification asks for a copy of each file there too. This skill cannot write to a Project and never says it did; it names the gap in the hand-over notice (see "Hand-over notice").

## Entry numbering

- **A new log:** every entry in the full log is numbered `B-0NN` in the order added (`B-001`, `B-002`, ...), whether it sits in Part A or Part B. Part A and Part B are sections, not number series. The tracker writer assigns the number at append time, after reading the last entry in the file. The anonymized copy numbers owner-raised entries `U-1`, `U-2` and so on, and the others `A-1`, `A-2` and so on.
- **An existing log keeps its own IDs.** The Project Aegis log uses `U-n` in Part A, `B-0NN` in Part B and `W-00N` in a separate Worked well section. Renumbering would change existing entries, so a new entry continues the scheme in use, and a dated line near the top records which scheme that is.

## The full log template

```
# Aegis feedback log

What this is: a running record of what slowed the owner down, confused them or cost a decision, plus what worked well. Part A is raised by the owner. Part B is noticed by the build session or its helpers and is not yet confirmed by the owner. It is a record, not an authority.

Owner experience level: <one line, or "not recorded">

Start: <date>. Dates are the owner's local date (<owner's time zone>) unless a record says otherwise.

Numbering in use: B-0NN for every entry; Part A and Part B are sections.

## Part A — raised by the owner

## Part B — noticed, not yet confirmed by the owner
```

## Entry format

The format is the owner's. Keep every entry short. A line with nothing to say is written "not recorded" or "not measured", never left blank and never guessed.

```
B-0NN — <short title in plain words> (<date>)
In the owner's words: "<exact quote>" (Part A, or wherever the owner said something about it)
What happened: facts only, each with the record it comes from (pull request number, commit, file and line, decision number)
Effect: what it cost the owner or the work (time, an extra question, a risk). Write "not measured" if it was not.
Idea for Aegis: a concrete change to Aegis's process, skills, roles or defaults.
Status: fixed for this project (and how), and whether it is still open for Aegis itself.
```

Field rules:

- **Title and date.** Plain words. The date is the owner's local date.
- **In the owner's words.** The exact quote only when the words can be shown (the chat record, the owner-questions file, a pull request comment). Otherwise write: exact wording was not kept, then summarise. If the owner said nothing about a Part B entry, write "not recorded". A personal detail inside a quote is removed and marked (see "Quotes that hold a personal detail").
- **What happened.** Facts only. Each fact carries the record it comes from, as a repository-relative identifier: pull request number, commit, repository path and line, decision ID. What only the writing agent saw is written "as reported by the build session". What no record holds is written "not recorded".
- **Effect.** What it cost the owner or the work. "Not measured" when it was not.
- **Idea for Aegis.** A concrete change; not a complaint.
- **Status.** Fixed for this project (and how), and whether the matter is still open for Aegis itself.

### A Worked well entry

Good practice is kept as a Part B entry. The heading is `B-0NN — Worked well: <short title in plain words> (<date>)`. The other lines follow the entry format; Effect says what the good practice saved, or "not measured"; Idea for Aegis says what default would keep it; Status says whether it is already a default.

### A repeat

A problem that comes back is a new entry that names the earlier one in its title or first line, for example "the B-012 pattern a second time", and its What happened line cites the new records. Repeats are the most useful signal; the earlier entry is not edited.

### Quotes that hold a personal detail

The owner's exact words and "no real names, contact details, account details or other personal data in any tracker file" can collide. Privacy wins: remove only the personal span, mark it `[personal detail removed]` and add `(quote shortened for privacy)` after the quote. The remaining words stay exact. If nothing usable is left, write: exact wording was not kept, and summarise.

## Corrections, moves and strikes

An entry is never rewritten. Each of these is one new dated line placed directly beneath the entry it concerns; the entry's own text stays as it was.

- **Correction:** `Correction (<date>): <what was wrong> - <the corrected statement and its record>.`
- **Move to Part A:** the owner asks for an entry noticed in Part B to be raised as theirs. Add a new Part A entry with the next number that quotes the owner and names the entry it comes from, and add beneath the old entry: `Moved to Part A as <new ID> by the owner on <date>.`
- **Strike:** `Struck by the owner on <date>: "<owner's words>".` The struck entry's text stays. "What have we learned?" counts struck entries separately and leaves them out of the themes.
- **Anonymized ID:** after an entry is mirrored, add beneath it: `Anonymized as <U-n or A-n> (<date>).` That lets "kept in step" be checked.

The anonymized copy gets the same move and strike lines without dates.

## The anonymized copy

It is kept in step with every change to the full log. It is never sent anywhere; passing it on is the owner's decision and action.

Remove: the product's name and what it does; the owner's name, accounts and words; repository, file and decision names; dates; prices and amounts; devices and vendors.

Keep: the stage (discover, plan, build, validate, deliver), a category (for example approvals, questions, accuracy, design, review and testing, parallel work, helpers and workspace, records, cost and platform, beginner experience), the process problem and the suggested improvement. Add one line of context on the owner's experience level.

Owner quotes are summarised in the copy, not reproduced.

```
# Feedback log — anonymized

Anonymized copy of the feedback log. Identifying details are removed. It is never sent anywhere; passing it on is the owner's decision and action.

Owner experience level: <one line of context, or "not recorded">

## Owner-raised

### U-1 — <short title in plain words>
Stage: <discover | plan | build | validate | deliver>. Category: <category>.
What happened: <the process problem, with nothing identifying>
Effect: <what it cost, or "not measured">
Idea: <the suggested improvement>
Status: <fixed for the project or not; open as a default or not>

## Noticed

### A-1 — <short title in plain words>
Stage: <stage>. Category: <category>.
What happened: <the process problem, with nothing identifying>
Effect: <what it cost, or "not measured">
Idea: <the suggested improvement>
Status: <fixed for the project or not; open as a default or not>
```

## The time log

The owner's own time at the keyboard, worked out from the times of the owner's messages, in the owner's local time zone; never UTC alone. A gap of more than 30 minutes between two messages is a break and is not counted. Shorter gaps are counted. Each figure says how it was obtained: "measured" from message times, or "estimated" from other evidence. If more than one chat works on the project, merge their message times into one timeline. Never add the chats up.

```
# Owner time log

Method: owner time is counted from the times of the owner's messages, in the owner's local time zone (<owner's time zone>). A gap of more than 30 minutes between messages is a break and is not counted; shorter gaps are counted. If more than one chat works on the project, the message times are merged into one timeline and never added up.

| Date | Chats merged | Active time | Basis | Note |
| --- | --- | --- | --- | --- |
| <date> | <chats> | <hours and minutes, or "not derivable"> | <measured from message times, or estimated from <evidence>> | <what was counted> |
```

When the host does not expose message times, the row says "not derivable"; no figure is invented. An existing time log keeps its own columns. A later correction is a new row carrying its own date.

## The owner-questions record

Every question put to the owner and the owner's answer, word for word, with the time, added as each happens. It is a record, not an authority: decisions and grants live in their own records.

```
# Owner questions and answers

| # | Date | Question (short form) | Answer (verbatim) | Time |
| --- | --- | --- | --- | --- |
| Q-1 | <date> | <the question, in short form> | "<the owner's words>" | <local time with offset, or "not recorded"> |
```

A new row is added at the end of the table. An answer that holds a personal detail follows "Quotes that hold a personal detail".

## The "For the tracker" list

A delegated agent that notices something does not write any tracker file. It ends its final report (and its stage record, where the stage writes one) with this list; the coordinator hands the lists to the tracker writer.

```
For the tracker (<agent and stage>):
- <suggested type: Part B | Worked well | Repeat of <entry ID>> - <one line, plain words> - record: <pull request number, commit, path and line, decision ID, or "not recorded"> - owner's words: <exact quote, or "exact wording was not kept">
```

An empty list is written "For the tracker: nothing noticed".

## The experience journal and its anonymized copy

Created only when the owner asks for an end-to-end account. It points to log entries by number and does not repeat them.

```
# Aegis experience journal

An end-to-end account of the project, written at the owner's request. It points to log entries by number and does not repeat them.

## Discover
Account: <a few plain sentences>
Log entries: <entry IDs, each with a one-line description>

## Plan

## Build

## Validate

## Deliver
```

The anonymized copy (`docs/aegis-experience-journal-anonymized.md`) has the same stage sections, points to entries by their anonymized IDs (`U-n`, `A-n`), and carries nothing from the anonymized copy's remove list.

## Hand-over notice

One line to the owner when pending entries are handed to the delivery route:

`Handed over <count> pending entries (<ID and one-line description for each>) to the delivery route; they are held in <path or tracker working tree>.`

Add, where it applies: `Project copy not kept in step: <reason>.` The reason is, for example, that no Project tool is available in this session or that the owner has not approved writing to it. The owner keeps the copies in step.

If entries are pending and cannot be handed over, say instead: `<count> entries are pending in <where> and are not saved.`
