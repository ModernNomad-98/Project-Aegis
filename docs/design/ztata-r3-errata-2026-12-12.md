# ZTAA r3 errata — F12, F13 and F14

| Field | Value |
| --- | --- |
| Record | ZTAA-R3-ERRATA-2026-12-12 |
| Subject | `SA-ZTAA-2026-12-12-R3.md` — **104,610 B / 966 lines**, sha256 `dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`; **unchanged and hash-pinned** |
| Base | `origin/main` `37df3d7e3cb44f63a1f4028ea87b06232d511a05`, 2026-12-12 18:50:45 -0800 |
| Findings corrected | `F12`, `F13` and `F14` from the Stage B re-audit `SB-ZTAA-2026-12-12-R3.md` (47,879 B, sha256 `a7639c13974a7bfcabfdefe75be456474ced741baf737da9faa2128f002e8f3c`, verdict **ACCEPT** on r3) |
| F13 authority | Monitor ruling, issue #1352 [comment 7668161318](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7668161318), 2026-12-12 23:25 PST: **add the duplicate-check citations to the inventory and retain AZ-8** |
| Authored by | DeepSeek V4 Flash — DeepSeek Harness subagent, agent `zt-wp1`, configured route `deepseek-flash`; the serving model is **not independently observable** from inside this session |
| Written | 2026-12-12, America/Los_Angeles |
| Scope | Errata only. No r3 edit, no implementation, no page drafted, no host session, no formal ZTAA/product measurement, no ledger change, no paid external call, no merge; only read-only file identity checks were performed. **No ZTAA compliance is claimed.** |
| Working record | `<controlled-record-area>\_A\status\WP1-ZTAA-R3-ERRATA-RECORD-2026-12-12.md`, outside this repository in the owner's controlled record area; it carries this file's bytes and sha256 |

**Record access.** The records named in this page — r3, r2, the Stage B audit and this page's working record — are held outside this repository by the owner in the controlled record area labelled `<controlled-record-area>` and are not copied into this change. The owner makes them available to the reviewer on request. The independent SD-F reviewer verified r3's digest (`dfaf85ed…e473`) against the held record ([comment 7679123273](https://github.com/ModernNomad-98/Project-Aegis/pull/1378#issuecomment-7679123273)).

## 1. Read this with r3: r3 is unchanged and hash-pinned

**r3 is unchanged and hash-pinned.** This errata does not edit, re-cut, re-seal or supersede
`SA-ZTAA-2026-12-12-R3.md`. That file is **104,610 bytes over 966 lines**, sha256
`dfaf85eddbca4652dfaa09ca08716a37908ed10efdaebc8e2553057a8d53e473`. It lives outside this repository in the owner's controlled record area at
`<controlled-record-area>\_A\status\SA-ZTAA-2026-12-12-R3.md`, is not part of this change, and no byte of it is
modified. The Stage B ACCEPT is bound to that digest and remains bound to it; this page creates no new revision and
no new digest.

**This errata is the only correction path.** Read r3 and this page together. Where this page gives corrected text
for F12, F13 or F14, that text governs; **every other word of r3 stands.** No new revision of r3 exists, no re-ACCEPT
is claimed for this page, and no stage verdict is issued here — this is a correction record, not a review.

**A future re-cut would be a new revision, and is not done here.** If r3 is ever re-cut, that revision needs its own
seal, byte count and digest, a fresh Stage B binding, and approval of the revision actually named. This errata avoids
that by correcting the pinned revision by reference, so no edit is needed and the ACCEPT's binding stays intact.

## 2. F13 — AZ-8's duplicate-check citations: add them to the inventory, retain AZ-8

### 2.1 What r3 requires today (the defect)

AZ-8 is a page requirement. Its two forms in r3 — the JSON row in §11 and the table row in §12 — agree:

| AZ-8 field | r3 value | r3 anchor |
| --- | --- | --- |
| `requirements` | `["E1"]` (JSON); `E1` (table) | L841; L867 |
| `kind` | `fail-before` | L841; L867 |
| criterion | "The duplicate check cites the #1345 pilot, its r2 design-only ACCEPT comment, the #910 review lane, and the four other work areas by path or name." | L841; L867 |
| closure | `git grep -c -F '7642317241'; git grep -c -F 'issues/1345'; git grep -c -F 'issues/910'; git grep -c -F 'aegis-enforcement'; git grep -c -F 'resource_audit'; git grep -c -F 'behavioral_eval_runner'; git grep -c -F 'consumer-readiness'` | L841; L867 |

The inventory AZ-8 depends on is §3.1's content list, in the paragraph that opens "**The page also carries the text
the acceptance rows test (F11).**" (L362–L370). It specifies clauses (d), (e), (f) and (g) only:

- (d) the two applicability subsections and their four statuses (AZ-5);
- (e) the sentence "No ZTAA compliance is claimed" (AZ-6);
- (f) the optional-integration baseline sentences and "adds no approval step" (AZ-7);
- (g) the six-measure state table with the M1/M5/M6 slots, the three "no pilot slot" measures and the
  `7638965624` citation (AZ-9).

**No clause requires a duplicate-check section.** §3.3's E1 row (L413) and §5.1's Deliverables row (L637) repeat the
same "(d)–(g)" description. A page built exactly to this inventory therefore does not carry the seven citations
AZ-8's closure greps, so it would **fail AZ-8 at Stage D**; alternatively AZ-8 would appear to pass only by testing the
record while being tagged as a page requirement.

That is F13. The Stage B audit records it as non-blocking and names the two possible repairs: "make it a record row
(own requirement tag, closures scoped to `SA-ZTAA-2026-12-12-R3.md` like AZ-10), or add the seven citations to §3.1's
E1 inventory" (`SB-ZTAA-2026-12-12-R3.md` §9.1, F13).

### 2.2 The ruling: add, and retain

The monitor ruled between those two repairs on 2026-12-12 at 23:25 PST ([comment
7668161318](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7668161318)):

> For F13, **add the duplicate-check citations to the inventory** and retain AZ-8.

So the chosen repair is the **additive** one. AZ-8 is **not** retagged, not renumbered and not moved to the record;
the page inventory gains the requirement that makes the existing tag true.

### 2.3 The exact added requirement — clause (h)

Add this clause to §3.1's inventory, as its final numbered clause:

```text
(h) a duplicate-check section that cites the #1345 controlled pilot (`issues/1345`), that pilot's r2
design-only ACCEPT comment (`7642317241`), the #910 review lane (`issues/910`), and the four other work
areas by path — `aegis-enforcement`, `resource_audit`, `behavioral_eval_runner` and
`consumer-readiness` — using the exact tokens AZ-8's closure greps (AZ-8).
```

The seven backticked strings are exactly the seven literal strings AZ-8's closure greps: `issues/1345`,
`7642317241`, `issues/910`, `aegis-enforcement`, `resource_audit`, `behavioral_eval_runner` and
`consumer-readiness`. A page carrying all seven satisfies AZ-8's closure at the candidate revision.

### 2.4 Where it goes, and the corrected paragraph

**Location.** §3.1, "D1 — a ZTAA practice crosswalk and routing guide" (r3 L354), **second paragraph** — the one that
opens "**The page also carries the text the acceptance rows test (F11).**" (L362) and ends "never requires." (L370).
Insert clause (h) **after clause (g)** and **before** the final sentence "Without this clause the rows would test page
text the file inventory never requires."

**The corrected paragraph, in full.** This is the corrected reading of r3 L362–L370. Line wrapping is not significant; the wording is.

```text
**The page also carries the text the acceptance rows test (F11, F13).** The file inventory is not just
the table: (d) an applicability section with two subsections, "Designing agent-enabled products" and
"Aegis's own coding-agent host", each carrying the four statuses design / implemented / tested in
scope / unsupported or unrun (AZ-5); (e) the sentence "No ZTAA compliance is claimed" (AZ-6); (f)
the baseline sentences naming identity provider, federation, JIT/PAM and external telemetry as
optional, risk-driven integrations, and the sentence "adds no approval step" (AZ-7); (g) the
six-measure state table with the M1/M5/M6 slots, the three "no pilot slot" measures and the
`7638965624` citation (AZ-9); and (h) a duplicate-check section that cites the #1345 controlled
pilot (`issues/1345`), that pilot's r2 design-only ACCEPT comment (`7642317241`), the #910 review
lane (`issues/910`), and the four other work areas by path — `aegis-enforcement`, `resource_audit`,
`behavioral_eval_runner` and `consumer-readiness` — using the exact tokens AZ-8's closure greps
(AZ-8). Without this clause the rows would test page text the file inventory never requires.
```

**The minimal difference from r3.** Three changes, no others:

1. The lead-in label `(F11)` would become `(F11, F13)`, so the clause's traceability matches what it now carries.
2. The list's final joiner `; and (g)` would become `; (g)`, because (g) is no longer last.
3. `; and (h) … (AZ-8)` would be inserted after `(AZ-9)` and before `. Without this clause`.

Clause (h) is the only **added requirement**. Nothing in (d)–(g) is reworded, weakened or removed.

### 2.5 AZ-8 is retained, not retagged

- AZ-8's `requirements` stays `["E1"]`; its `kind` stays `fail-before`; its criterion and its seven-token closure
  are unchanged; its ID stays AZ-8.
- The tag is now true for a page built to §3.1(d)–(h); r3 itself is unchanged. The page inventory requires the
  citations the row tests, so such a page can satisfy AZ-8 at Stage D instead of failing it.
- **Residual recorded, not silently rewritten:** AZ-8's closure names no path and no revision (F13's second half). The
  ruling retains AZ-8 unchanged, so this errata does not edit the row. When r3 is next re-cut, add the path to the
  closure; today it is a recorded follow-up, not a row change.
- **Stage D execution rule — page-scoped per-token greps (binding for this closure until r3 is re-cut):** do not run the closure as one repo-wide
  command. Run each of the seven greps separately, page-scoped to the crosswalk page at the candidate head, for
  example `git grep -c -F '<token>' -- docs/zero-trust-agent-architecture-crosswalk.md`, once for each of the
  tokens `issues/1345`, `7642317241`, `issues/910`, `aegis-enforcement`, `resource_audit`,
  `behavioral_eval_runner` and `consumer-readiness`. Each command must count exactly one matching line in that
  page; a missing page (git grep exit 1), a zero count, or a count other than 1 is FAIL. The page scope excludes
  this errata file: a repo-wide grep, or any run that includes this errata, is not a pass. At `b3e5c88` the page is
  absent, so all seven commands exit 1 and the closure is not a pass; §5 row 17 records that negative control.
- No other acceptance row changes. In particular AZ-10 and AZ-12 keep their record-scoped closures.

### 2.6 Consequential readings elsewhere in r3

Three forward-looking descriptions of E1 say "(d)–(g)". After this errata they read "(d)–(h)":

| r3 location | Current | Corrected |
| --- | --- | --- |
| §3.3 E1 row, L413 | "the §3.1(d)–(g) applicability, non-claim, baseline and measurement text" | "the §3.1(d)–(h) applicability, non-claim, baseline, measurement and duplicate-check text" |
| §5.1 Deliverables row, L637 | same "(d)–(g)" phrase | "(d)–(h)", with "duplicate-check" added to the list |
| §5.2 Artifact cost, L658 | "including the §3.1(d)–(g) text" | "including the §3.1(d)–(h) text" |

**One occurrence deliberately does not change:** §14's F11 fold-log row (L935) says "§3.1 adds clauses (d)–(g)". That
row records what F11 added when r3 was written; it is historical, not a forward description of E1. Rewriting it would
falsify the fold log. Leave it as "(d)–(g)". These are the only four occurrences of "(d)–(g)" in r3.

### 2.7 What a page author must now carry

A page built to the corrected inventory carries a duplicate-check section naming all seven tokens above. The section
may restate or cite the duplicate check that r3 already records in §6; it adds no new evidence obligation beyond
citing that work. It must not claim ZTAA compliance, must not reopen the #1345 pilot's verdict, and must not convert
"cites" into "is accepted by" — the citations are routing evidence, not approvals.

## 3. F12 — two cited figures in r3's header and fold log

F12 is a record-keeping defect in r3, not a defect in the reconciliation's reasoning. Both figures are corrected here
and neither changes a conclusion.

### 3.1 F12(a) — r2 is 78,147 B, not 78,127 B

r3 states the superseded r2's size as **78,127 B** in exactly two places:

| Location | Current r3 text | Corrected text |
| --- | --- | --- |
| Header, L6 | "Supersedes r2 (`SA-ZTAA-2026-12-12-R2.md`, 78,127 B, sha256 `1ac858b5…508c7`)" | "…, **78,147 B**, sha256 `1ac858b5…508c7`" |
| §14, L923 | "Bound to r2 `1ac858b5…508c7` (78,127 B)" | "Bound to r2 `1ac858b5…508c7` (**78,147 B**)" |

**Evidence.** The sealed r2 file `SA-ZTAA-2026-12-12-R2.md` measures **78,147 bytes** and hashes to
`1ac858b514cf8eeeaa0772c09dde966feadaa6e3ed05565b79fe9d1c88c508c7`. The 78,127-byte artifact is a different file —
the draft `_A\status\zt-ztaa-r2-2026-12-12\r2_with_rows.md` — which hashes to
`54fe2cbb2f454f116ea0269ca53475bf43da9869a08899c5f0fc8b9fc837e0f5`. r3's header therefore pairs one artifact's byte
count with a different artifact's hash; the hash is right and only the byte count is wrong. Change **one number in
each of the two places**; nothing else changes.

### 3.2 F12(b) — "establishes baselines" occurs once in r2, not twice

r3's §14 F9 evidence cell (L933) ends:

> `grep -c -F 'establishes baselines'` over the body (§1–§12) on r3 = **0**; the phrase survives only in this
> fold-log row as the finding's quoted label. r2 had **2** occurrences (L544, L611).

**Corrected final sentence:**

> … r2 had **1** occurrence (L611), plus the inverted phrasing at L544 ("the three baselines it establishes").

**Evidence.** `Select-String -Path SA-ZTAA-2026-12-12-R2.md -Pattern 'establishes baselines'` returns exactly one hit,
at L611: "The pilot establishes baselines for **three** of the …". L544 does not contain that phrase; it contains the
inverted wording "the three baselines it establishes (M1, M5, M6)". F9's conclusion is unaffected and remains correct:
r3's body (§1–§12) contains **0** occurrences, and the only occurrence in the whole r3 file is the fold-log row that
quotes the old finding (L933).

## 4. F14 — three citation instances that do not resolve under their natural reading

F14 is cosmetic: no claim depends on these citations. Each is corrected to the artifact that actually carries the
cited text.

### 4.1 N6's bare README reference (two instances: the implied path and its line range)

r3's §2.5 N6 cell (L322) reads:

> `tools/aegis_guard/cli.py` evaluates tool, arguments, paths and policy — no authenticator, no token, no principal
> (README §"What the check does", L31–L57)

Read naturally beside `tools/aegis_guard/cli.py`, "README" resolves to `tools/aegis_guard/README.md`. That file exists
but has **no** section titled "What the check does"; its headings are "## Exit contract" at L36 and "## Policy:
`aegis.policy/1`" at L57, so its L31–L57 falls in different sections. The cited section exists only in
**`docs/aegis-enforcement/README.md`**, where "## What the check does" is the heading at **L31** and the next heading,
"## Exit contract", is at **L59** — so L31–L57 falls within that section.

**Corrected N6 row (only the citation changes):**

```text
| N6 | Caller identity at the point of action | `tools/aegis_guard/cli.py` evaluates tool, arguments, paths and policy — no authenticator, no token, no principal (`docs/aegis-enforcement/README.md` §"What the check does", L31–L57) |
```

`tools/aegis_guard/cli.py` itself exists at the base, so the cell's other citation is sound and stays.

### 4.2 §4.5.2's ZT-5 row — a status token, not a finding ID

r3's §4.5.2 ZT-5 limitation (L538) ends:

> no classification or runtime record of what the model saw was found by search (crosswalk **F7**); local logs are
> not a durable audit store.

**F7 is a Stage B finding ID, not one of §1.3's closed status tokens.** The crosswalk's ZT-5 row carries the status
token **`not-built`** (r3 §1.2 ZT-5: "**not-built**: data classification, labelling, DLP, residency; no runtime record
of what a model actually saw was **found by search** (§2.5, F7)"). The parenthetical can keep F7 as provenance, but the
status must be named by its token.

**Corrected fragment:**

> no classification or runtime record of what the model saw was found by search (crosswalk ZT-5 **not-built**; §2.5
> F7); local logs are not a durable audit store.

### 4.3 The count: three citation instances corrected, with a possible fourth unresolved

The Stage B audit records F14 as "two citations that do not resolve under their natural reading", with bullets (a) and
(b). The monitor's 22:14 PST summary ([comment 7667279822](https://github.com/ModernNomad-98/Project-Aegis/issues/1352#issuecomment-7667279822))
describes "three citations". This errata counts the three citation instances as: (i) the README **path** the N6 cell's
bare word implies, (ii) the **section and line range** that belongs to that path and not to `tools/aegis_guard/README.md`,
and (iii) the **F7 token** used where a status token belongs. The mapping is (i) and (ii) are F14(a); (iii) is F14(b).
Instance (ii) is resolved by reattaching the existing range to the corrected path, not by changing the range. All three
are corrected above. If a fourth citation was
intended, the finding text does not identify it; it is recorded here as **unresolved and not invented**, for the
reviewer to name rather than for this record to guess.

## 5. Evidence log

Every figure above was re-measured this turn at the base revision; commands were read-only.

| # | What was checked | Command (PowerShell, from the worktree at `37df3d7e`) | Observed |
| --- | --- | --- | --- |
| 1 | r3 identity | `(Get-Item '<controlled-record-area>\_A\status\SA-ZTAA-2026-12-12-R3.md').Length`; `(Get-FileHash -Algorithm SHA256 <same>).Hash`; `(Get-Content <same>).Count` | `104610`; `dfaf85ed…e473`; `966` |
| 2 | r2 identity | `(Get-Item '…\SA-ZTAA-2026-12-12-R2.md').Length`; `(Get-FileHash -Algorithm SHA256 <same>).Hash` | `78147`; `1ac858b5…508c7` |
| 3 | Wrong byte count locations | `Select-String -Path <r3> -SimpleMatch '78,127 B'` | L6, L923 only |
| 4 | The 78,127-byte artifact | `(Get-Item '…\zt-ztaa-r2-2026-12-12\r2_with_rows.md').Length`; `(Get-FileHash <same>).Hash` | `78127`; `54fe2cbb…e0f5` |
| 5 | r2 phrase count | `(Select-String -Path <r2> -Pattern 'establishes baselines' -AllMatches).Matches.Count` | `1`, at L611 |
| 6 | r2 L544 wording | `(Get-Content <r2>)[543]` | "…the three baselines it establishes (M1, M5, M6)…" |
| 7 | r3 phrase count | `Select-String -Path <r3> -SimpleMatch 'establishes baselines'` | L933 only (the fold-log row) |
| 8 | §3.1 content list | `Select-String -Path <r3> -SimpleMatch 'The page also carries the text the acceptance rows test'` | L362; list runs to L370 |
| 9 | AZ-8 rows | `Select-String -Path <r3> -SimpleMatch '"id":"AZ-8"'`; `… -Pattern '\x7C AZ-8 \x7C'` | L841 (JSON); L867 and L884 (table row and its digest row) |
| 10 | N6 cell | `Select-String -Path <r3> -Pattern '\x7C N6 \x7C Caller identity'` | L322 |
| 11 | ZT-5 example row | `Select-String -Path <r3> -Pattern '\x7C ZT-5 Data \x7C'` | L538 |
| 12 | "(d)–(g)" occurrences | `Select-String -Path <r3> -SimpleMatch '(d)–(g)'` | L413, L637, L658, L935 |
| 13 | Cited README section | `git grep -n '^## ' 37df3d7e -- docs/aegis-enforcement/README.md` | 10 headings; "## What the check does" L31; "## Exit contract" L59 |
| 14 | Implied README has no such section | `git grep -n '^## ' 37df3d7e -- tools/aegis_guard/README.md` | 7 headings; "## Exit contract" L36; "## Policy: `aegis.policy/1`" L57 |
| 15 | All three cited paths exist | `git cat-file -e origin/main:tools/aegis_guard/cli.py`; `…:tools/aegis_guard/README.md`; `…:docs/aegis-enforcement/README.md` | all exit 0 |
| 16 | This page is not a protected path | `$p=[regex]::Match((Get-Content .github/workflows/validate-skills.yml -Raw),"gate_pattern='([^']+)'").Groups[1].Value; $p.Length; foreach($s in @('docs/design/ztata-r3-errata-2026-12-12.md','scripts/validate-skills.py','.claude/settings.json')){ [regex]::IsMatch($s,$p) }` | `371`; page `False`; controls `scripts/validate-skills.py` `True`, `.claude/settings.json` `True` |
| 17 | AZ-8 scoped closure negative control | `git grep -c -F '<token>' b3e5c88 -- docs/zero-trust-agent-architecture-crosswalk.md`, once for each of the seven tokens | all seven: no output, exit `1` — page absent, so **not a pass**; the errata is excluded by the page scope |

## 6. What this errata does not do, and does not claim

- It does not edit r3. r3's bytes and sha256 are unchanged; the file is outside this repository and is not in this
  change.
- It does not create a new revision, a new digest or a new ACCEPT. No stage verdict is issued here.
- It does not implement the crosswalk page, the doctrine pointer or the index line. No page is drafted.
- It does not retag AZ-8, renumber any row, or rewrite any closure.
- It does not add a gate, check, schema, registry, skill, service, vault, pillar or approval step.
- It does not run a host session, a measurement, a ledger change or a paid external call.
- It does not claim ZTAA compliance, certification or maturity for Aegis or for any product.
- It does not resolve the residual in §2.5 (AZ-8's pathless closure) or the count question in §4.3; both are recorded
  as follow-ups for the reviewer, not silently closed.

**End of errata.** Authored by DeepSeek V4 Flash (DeepSeek Harness subagent, agent `zt-wp1`, configured route
`deepseek-flash`; serving model not independently observable) on 2026-12-12. No ZTAA compliance is claimed. No
sign-off trailer is added by this change; the owner signs.
