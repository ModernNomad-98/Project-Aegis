# WS3 Stage C entry delta — v1

| Field | Value |
| --- | --- |
| Purpose | Record the four Stage C entry corrections **without editing the ACCEPTed plan or the packet** |
| Worktree | `C:\src\ws3-c1`, branch `ws3-stage-c1`, cut from `origin/main` at `d67eb1373c9f8d14af7e2a378f832bf7502951ce` |
| Plan of record | `_A/evidence/status/WS3-STAGE-A-PLAN.md`, rev 3, sha256 `0478d1f329235c07a5a29b09b2882dc9a7b4f97248e64707920c21ace35da147`, **ACCEPTED — not edited** |
| Prep pack | `_A/evidence/status/WS3-STAGE-C-PREP.md`, sha256 `a9310089eb6e7ef62ac0d512f53b8d14351df4f1f931fc4c2e06b81331d6019e` |
| Divergence settlement | `_A/evidence/status/WS3-DIVERGENCE-D-C1-F1.md`, sha256 `2ff309d2be5100e8d5f4b8b7be36bcea64398a931be8b5f0b536ea4660440f25` |
| Authority for C-4 correction | MONITOR comment 7521035668, relayed 2026-12-08: C-4 **DECLINED as a wording-only change** |
| Status | C-1, C-2 and C-3 are recorded as the exact plan-revision-4 edits. C-4 is recorded as a **declined wording change plus a design amendment proposal**; the required contract remains the guard's recorded four-pattern subset. The C2 addendum closes **B1** and **B2** and records the **D4** six-column split; §9.6 closes **B3** (third audit round); C-1…C-4 are unchanged by them |
| C2 addendum | §9 records the C2 implementation of `line_policy.py`, the blocking **B1** and **B2** corrections, and the **D4** expectation columns; §9.6 records the B3 correction; C-1…C-4 are unchanged by them |
| Not done here (phase C1) | No plan edit, no packet edit, no accepted-hash change, no port, no installer run, no push, no PR. The C2 addendum implements `line_policy.py`; the ACCEPTed plan and packet remain unedited |

**Markers.** ‡ = re-read from the worktree at `d67eb137` this phase. (p) = executed read-only probe against
the guard at `d67eb137`; probe inputs and outputs are reproduced in §5. Every other statement is a
citation to the plan, prep pack or divergence settlement.

---

## 1. C-1 — G11 wording: control characters are rejected in values, not "anywhere in the file"

| Field | Value |
| --- | --- |
| Plan location | L551, the G11 row of §5.3's grammar table |
| Class | wording; makes the parser contract implementable |
| Recorded at | `WS3-STAGE-B-ACCEPT.md:18`; prep §1.1 |
| Disposition | **Accepted as recorded**; to be applied as plan revision 4, not applied here |

**Current text (plan L551, the sentence to replace).**

```text
`render` refuses to produce them (naming the entry index and the code point); `parse` rejects them anywhere in the file. TAB is included
```

**Exact replacement (prep §1.1, verbatim).**

```text
`render` refuses to produce them (naming the entry index and the code point); `parse` rejects them in any value or directive line (the LF line terminator and column-1 comment lines are not values; G10 still rejects NUL anywhere, comments included). TAB is included
```

**Why.** G11's set is U+0000–U+001F, which contains U+000A. Every valid line file ends with
LF (G3), so "anywhere in the file" would make every valid file an error. The scoped wording
matches G4 (column-1 comments are not values) while keeping G10's NUL rule absolute.

**Test consequence.** `test_line_policy.py` must prove both directions: a TAB in a column-1
comment parses, and a TAB in an `allow-bash` value raises `LinePolicyError` with rule `G11`.
The same file asserts that NUL in a comment is still rejected by G10.

---

## 2. C-2 — T1's unknown-tool case is excluded from the guard column

| Field | Value |
| --- | --- |
| Plan locations | L1223-1225, L1226-1228, L1252 |
| Class | executability of A12; the guard and the ports cannot agree on tool-list membership |
| Recorded at | `WS3-STAGE-B-ACCEPT.md:19`; prep §1.2 |
| Disposition | **Accepted as recorded (exclusion form)**; to be applied as plan revision 4, not applied here |

**Defect.** The guard decides tool membership before any of the three rules
(`cli.py:742-747`: `denied_tools`, then `allowed_tools`). The ports have no tool lists —
that is DROPPED-006. The guard therefore denies `UnknownTool`, while the reference and both
ports allow it. A12 permits only `rule2-token-vs-text`, so the vector can never satisfy A12
if it keeps a guard column.

**Exact edits (prep §1.2, verbatim).**

1. L1223-1225 replacement:

```text
`guard` is absent — written `{"guard": {"n/a": "<reason>"}}` — only where the guard reads no line file (absent/malformed/BOM/CRLF cases) **or** the case is excluded from the guard column as a dropped-rule case (next paragraph). A4 still applies; A12 skips with the recorded reason.
```

2. L1226-1228 replacement:

```text
Cases that exercise a dropped rule (network basename, shell wrapper, glob, **tool-list membership** — `allowed_tools`/`denied_tools`, `cli.py:742-747`) are **out of the guard column**.
```

3. L1252 fragment replacement:

```text
a non-protected `Read`; an unknown tool (guard column excluded: tool-list membership is a DROPPED-006 field, so the guard denies a tool its `allowed_tools` omits while the ports have no tool list);
```

The fixture alternative (`allowed_tools` includes `UnknownTool`) is **not** chosen: it hides
the asymmetry the plan already documents at §5.2, and the exclusion is the recommended form.

**Vector consequence.** `p1-unknown-tool` carries
`expect.reference = expect.ps1 = expect.sh = allow`, `n/a` for the
`python`/`adapter`/`floor` columns, and the `guard_reason` "tool-list membership is
DROPPED-006".

---

## 3. C-3 — `read_bytes()` stays fatal; only the content checks are warn-and-continue

| Field | Value |
| --- | --- |
| Plan locations | L926-932, L934-940, L942-945, L1746-1748 |
| Class | behavioural claim; A6 depends on it |
| Recorded at | `WS3-STAGE-B-ACCEPT.md:20`; prep §1.3 |
| Disposition | **Accepted as recorded**; to be applied as plan revision 4, not applied here |

**Defect.** Today `install` probes the policy with `policy.read_bytes()` inside `try`
(`cli.py:409-418`), and `AdapterError` becomes `EXIT_FAIL` (`:830-832`). The plan's warning
path, read literally, would catch `_read_json_object`'s `OSError` branch and turn an
unreadable policy into a warning with exit 0 — a new fail-soft.

**Exact edits (prep §1.3, verbatim).**

1. L926-932 replacement:

```text
policy present → the same `read_bytes()` probe as today (`cli.py:405-414`), whose `OSError` stays fatal (`EXIT_FAIL`, exactly today's), then `_read_json_object` (`:145-163`: UTF-8-sig, duplicate-key rejection, object root) followed by the same checks as `_policy_problem`
```

2. L934-940 replacement:

```text
**Compatible behaviour, stated.** If the policy bytes are readable but those checks find a problem, or `render` raises `ProjectionError`, `install` **does not fail**:
```

3. L942-945 replacement:

```text
The install's writes to `.aegis/policy.json` and `.claude/settings.json` are exactly today's, and so is its treatment of an unreadable policy: the `read_bytes()` probe at `cli.py:405-414` still raises `AdapterError` and `install` exits `EXIT_FAIL`, leaving the JSON, the settings and any existing line file untouched. What is new is only that a **readable but invalid** policy now prints a warning and removes a stale line file instead of passing silently; it does not fail, because today it does not fail either. Install therefore validates no less and fails no more, does not newly validate V9/V10, and does not turn an install-able policy into a failure.
```

4. L1746-1748 replacement:

```text
The compatible behaviour is stated: a **readable but invalid** policy produces a warning, no line file, a removed stale file, an unchanged JSON/settings and exit 0; an **unreadable** policy still raises `AdapterError` and exits 1, as at `cli.py:405-414`. Install's writes are exactly today's, and its pass/fail is today's once the read is separated from the content checks; the phrase "validates exactly as today" is replaced by that definition.
```

**Residual to record with the edit.** On the unreadable path `install` exits 1 and **leaves
any existing line file in place**; removal belongs to the warning path, which is never entered.
That is bounded by `doctor`, which reports the policy failure **and**
`line policy: stale or unverifiable` — never OK.

**Test consequence.** The C-3 test cannot be written as a passing test until C3 (adapter) lands;
phase C1 records the vector expectation, not a runnable adapter test. This delta keeps the
correction explicit so C3 does not re-introduce the fail-soft.

---

## 4. C-4 — the `.env` family: corrected baseline and a proposed design amendment

### 4.1 Disposition

**C-4 is declined as a wording-only change.** The merged D4 table explicitly **drops three
members** of the proposed env-file family from the ports, and the Python defaults list **four
specific patterns only**; together they do **not** establish a blanket `.env*` prefix claim.
Recording that as a plan wording edit would have frozen a contract the merged table does not
support.

The following is therefore the binding baseline for Stage C PR-1:

1. **Baseline = the recorded subset** — the four env patterns in
   `DEFAULT_DENIED_PATHS` (`tools/aegis_guard/cli.py:81-95` ‡), not a blanket prefix.
2. **The 19 D-C1 cases are approved for comparison only.** They stay in the test data as
   probe rows; they are not the required port contract, and `dc1-18` in particular is **not**
   a T1 row.
3. **Built-in behaviour is distinguished from adapter-supplied policy** in every row.
4. **The required port uses the recorded subset.** The stronger family rule is a **design
   amendment for the design owner**, not part of PR-1.
5. This note is the amendment request; it is **not applied** here and the ACCEPT is untouched.

### 4.2 Three layers, three different env predicates

| Layer | Source (at `d67eb137` ‡) | Env entries | When it applies |
| --- | --- | --- | --- |
| Built-in floor | `aegis_guard/cli.py:81-95` `DEFAULT_DENIED_PATHS` | `**/.env`, `**/.env.*`, `**/.envrc`, `**/.envrc.*` (four) | Unconditionally; `patterns = DEFAULT_DENIED_PATHS + policy.denied_paths` (`:714`) |
| Adapter-shipped policy | `aegis_claude/cli.py:76-92` `DEFAULT_POLICY["denied_paths"]` | `**/.env*`, `**/.envrc*` plus 13 other entries (15 total) | Only when that policy file is the one installed; it is policy **data**, appended to the floor |
| Line-file constant | plan §5.1 L472 | `protect-path .env` | The port; must reproduce the recorded subset (layer 1) on the final component |

The floor and the adapter policy are not the same predicate. With `denied_paths: []` the
guard denies the four subset families and allows `.envfoo`; with the adapter default it also
denies `.envfoo` (p; §5). A port that encoded the adapter glob would be reproducing
**adapter-supplied policy**, not the built-in rule the line file names.

### 4.3 The recorded subset, exactly

For `protect-path .env`, matching is on the **final path component**, case-insensitively:

```text
deny  final component == ".env"
deny  final component starts with ".env."
deny  final component == ".envrc"
deny  final component starts with ".envrc."
allow everything else
```

Consequences, all derived from those four patterns:

| input | required port (subset) | note |
| --- | --- | --- |
| `.env` | deny | `**/.env` |
| `.env.local` | deny | `**/.env.*` |
| `.env.production` | deny | `**/.env.*` |
| `.env.example` | deny | `**/.env.*` |
| `config/.env` | deny | `**/` = any depth |
| `.envrc` | deny | `**/.envrc` |
| `.envrc.local` | deny | `**/.envrc.*` |
| `.env.` | deny | `[^/]*` permits the empty suffix |
| `.envfoo` | **allow** | not `.env`, not `.env.`, not `.envrc` |
| `.envrcx` | **allow** | not `.envrc`, not `.envrc.` |
| `ENV` | allow | leading dot is literal |
| `.env/foo` | **allow** | final component is `foo`; the guard's `.env` pattern is also final-component |

This is the corrected reading. The earlier settlement's sentence "the enforced answer is the
family" conjoined the floor and the adapter glob; under the MONITOR correction the **required
port contract** is the four-pattern subset, and the family remains a proposal.

C2 pins this table as explicit oracle rows (`ENV_SUBSET_ROWS` in `test_line_policy.py`),
including the `.envrcx` allow row that N6 asks for; the unused `ENV_SUBSET_DENY` /
`ENV_SUBSET_ALLOW` constants are gone. **NB-02** adds the adapter comparison value
to every row: `.envrcx` is port-allow / adapter-deny (the shipped `**/.envrc*`),
the same fail-open direction as `.envfoo`.

### 4.4 The 19 D-C1 rows — comparison-only probe set, corrected

Columns: **required** = what a correct port must answer under the recorded subset;
**literal** = the wrong port that reads `protect-path .env` as the literal file (for
`dc1-17`, the wrong port narrowed to the adapter's two settings names); **family** = the
proposed `.env*` amendment (not required); **floor** / **adapter** = the guard's actual
answers with `denied_paths: []` and with the shipped `DEFAULT_POLICY` respectively (p);
**T1** = may the row sit in T1's guard column.

| id | tool | path | required | literal | family | floor | adapter | T1? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `dc1-01` | Read | `.env` | deny | deny | deny | deny | deny | yes |
| `dc1-02` | Read | `.env.local` | deny | **allow** | deny | deny | deny | yes |
| `dc1-03` | Edit | `.env.production` | deny | **allow** | deny | deny | deny | yes |
| `dc1-04` | Read | `config/.env` | deny | deny | deny | deny | deny | yes |
| `dc1-05` | Read | `nested/.env` | deny | deny | deny | deny | deny | yes |
| `dc1-06` | Read | `.envrc` | deny | **allow** | deny | deny | deny | yes |
| `dc1-07` | Write | `.envrc.local` | deny | **allow** | deny | deny | deny | yes |
| `dc1-08` | Read | `.env.example` | deny | **allow** | deny | deny | deny | yes |
| `dc1-09` | Read | `ENV` | allow | allow | allow | allow | allow | yes |
| `dc1-10` | Read | `.aegis/policy.json` | deny | deny | deny | **allow** | deny | yes |
| `dc1-11` | Read | `sub/.aegis/policy.json` | deny | deny | deny | **allow** | deny | yes |
| `dc1-12` | Read | `sub/.aegis/deep/x.json` | deny | deny | deny | **allow** | deny | yes |
| `dc1-13` | Read | `aegis/policy.json` | allow | allow | allow | allow | allow | yes |
| `dc1-14` | Edit | `.claude/settings.local.json` | deny | deny | deny | **allow** | deny | yes |
| `dc1-15` | Edit | `sub/.claude/settings.local.json` | deny | deny | deny | **allow** | deny | yes |
| `dc1-16` | Write | `.claude/settings.json` | deny | deny | deny | **allow** | deny | yes |
| `dc1-17` | Edit | `.claude/settings.foo.json` | **deny** | allow | deny | allow | allow | **no** |
| `dc1-18` | Read | `.envfoo` | **allow** | allow | **deny** | allow | **deny** | **no** |
| `dc1-19` | Read | `docs/inside.md` | allow | allow | allow | allow | allow | yes |

**What the table proves.**

- `dc1-02/03/06/07/08` are the literal-reading fail-open detectors; the quoted baseline
  requires all five to deny.
- `dc1-10/11/12` show that `.aegis/` protection is **adapter policy plus identity
  protection**, not a built-in env-style floor: with `denied_paths: []` the floor allows
  `sub/.aegis/**`; the adapter's `**/.aegis/**` denies it. The line-file constant must deny
  at any depth regardless of which policy layer is installed. (Separately,
  `_path_problem` denies the target when it *is* the policy file — `cli.py:704-708` — which
  only triggers when the policy path is the target; the probe policy lives outside the repo.)
- `dc1-14/15/16` show the same layering for `.claude/settings*`: the floor allows them; the
  adapter's two exact names deny the two shipped names; the line-file glob is one name
  broader (`dc1-17`).
- `dc1-17` is the **settings-path difference**: the port denies
  `.claude/settings.foo.json`, the guard allows it. The port is stricter (fail-closed), but
  A12 has no divergence class for it, so it stays out of T1 and is tested port-only.
- `dc1-18` is the **subset-versus-adapter-prefix difference**: the required port allows
  `.envfoo` (matching the guard's built-in floor exactly), while the shipped adapter policy
  denies it via `**/.env*`. This runs in the **fail-open** direction relative to the shipped
  default, so it must not enter T1's guard column. The family amendment below would close it
  by changing the port contract, not the policy.

Counts: 19 rows; 17 T1-eligible; 2 port-only. The required column equals the family column on
18 of 19 rows and differs only at `dc1-18`; the required column equals the literal column on
13 of 19, differing at `dc1-02/03/06/07/08` (fail-open) and `dc1-17` (settings).

### 4.5 Amendment proposal (design owner; not PR-1)

**Proposal C-4-A.** Change `protect-path .env` from the recorded subset to the **final-component
prefix `.env*`** — deny any final component that begins with `.env`, case-insensitively.
This would deny `.envfoo`, `.envrcx` and every other `.env…` name, matching the adapter's
shipped `**/.env*` policy and closing `dc1-18`.

| Field | Value |
| --- | --- |
| Status | **PROPOSED — pending design-owner approval**; not authorised, not implemented in PR-1 |
| Why it is a design amendment | The line file's constants are frozen by `/1`; widening `.env` changes the meaning of those bytes for every consumer, so it is a versioned contract decision, not a wording edit |
| Effect on this phase | None: C1 tests assert the **subset**; the family answers are carried only as comparison data |
| If declined | `dc1-18` remains a recorded port/guard difference in the fail-open direction; the port still matches the built-in floor and is documented as such |
| If approved | Requires its own decision record, a delta re-bind, and a new version token if the same bytes are to mean something different |

The three dropped family members from the merged D4 table are **not** re-added by this
proposal; the proposal is deliberately narrower than the earlier blanket-reading text.

---

## 5. F-1 — the allow-listed `git merge` divergence stands

F-1 is unchanged and remains an explicit divergence row. `GIT_SUBCOMMANDS = {push, fetch,
clone}` (`cli.py:56` ‡) omits `merge`, so the guard allows an allow-listed `git merge`
while the port must deny it (rule 3 is fixed by the version token). No guard edit is made:
`cli.py` is frozen for PR-1 by A11.

| id | command (allow-listed?) | guard floor | guard adapter | correct port | allow-list-only wrong port | T1? |
| --- | --- | --- | --- | --- | --- | --- |
| `f1-01` | `git merge main` (no) | deny | deny | deny | deny | yes `r3-merge-unlisted` |
| `f1-02` | `git merge main` (yes) | **allow** | **allow** | **deny** | allow | **no** |
| `f1-03` | `git merge --no-ff topic` (yes) | **allow** | **allow** | **deny** | allow | **no** |
| `f1-04` | `git push origin main` (yes) | deny | deny | deny | **allow** | yes |
| `f1-05` | `git push` (no) | deny | deny | deny | deny | yes |
| `f1-06` | `git status` (yes) | allow | allow | allow | allow | yes |

`f1-02`/`f1-03` are the divergence rows (guard allows, port denies); `f1-04` proves rule 3
is not data (an allow-list-only port fails open on `git push`, while the correct port denies).
`f1-01`, `f1-04`, `f1-05` and `f1-06` remain T1 rows. The port README must state: "the
port denies merge even where the guard's allow-list predicate would permit it; the port is
stricter, hence fail-closed."

The **settings-path difference** from §4.4 is recorded in the same register: the port's
`.claude/settings*.json` is one name broader than the adapter's two exact names. It is
port-stricter, not a guard gap, and is likewise outside T1's guard column.

### 5.1 Divergence register (all items outside T1's guard column)

| item | implementations | direction | disposition |
| --- | --- | --- | --- |
| `dc1-17` `.claude/settings.foo.json` | port deny / guard allow | port stricter | port-only vector; README sentence |
| `dc1-18` `.envfoo` | required port allow / adapter guard deny | port narrower (fail-open vs shipped default) | comparison row; family amendment proposal C-4-A |
| `f1-02`/`f1-03` allow-listed merge | port deny / guard allow | port stricter | divergence row; README sentence |
| B1 `.env `, `.claude/settings.local.json `, `.env::$DATA` | oracle deny = guard deny since C2 | **closed** | normalization rows in `TestWindowsPathNormalization`; not vectors, because all implementations agree |
| B2 `.claude/agents/../settings.local.json` | oracle deny = guard deny since C2 | **closed** | lexical `..` collapse in `_target_parts`; T1 vector `p1-traversal-settings` and `TestTraversalCollapse` |
| B3 `.claude/..../../settings.json` (and the four sibling reproducers) | oracle deny = guard deny since B3 | **closed** | ambiguous components are rejected, not dropped/collapsed, in `_target_parts`; T1 vector `p1-ambiguous-component` (six columns deny) and `TestAmbiguousComponentRejection` |
| F8 invalid UTF-8: obsolete five-byte `F8 88 80 80 80`, overlong `E0 80 80`, surrogate `ED A0 80` | oracle deny = ps1 deny; sh was an allow when `iconv` was absent or lax | **sh fail-open, now closed** | strict `utf8_valid()` byte state machine over `od` replaces the optional, non-strict `iconv` gate; T3 vectors `d23`–`d25`, payload test `h18`, and `TestUtf8Validation` pin valid and invalid forms |
| rule-3 unparseable: `git push '` and `git push "` | oracle allow / port deny | **port stricter (fail-closed)** | **deliberate over-deny**: `shlex.split(posix=False)` raises on the unterminated quote, so the oracle skips rule 3 and allows the allow-listed text; both ports deny with `fixed rule could not be checked safely`. Pinned by `test_ps1_unparseable_command_fails_closed`, which asserts **both** answers; §11.3 |
| `dx1` `.claude/SETTIN~1.JSO` | oracle allow / guard deny | **declared** (oracle blind) | §5.3; UNRUN in the 94-record portable matrix; host ports executed by `test_ports_native.py` |
| `dx2` junction `docs_claude/settings.local.json` | oracle allow / guard deny | **declared** (oracle blind) | §5.3; UNRUN in the 94-record portable matrix; host ports executed by `test_ports_native.py` |
| `ads-settings-local` `.claude/settings.local.json:zone` | oracle deny / guard adapter deny on Windows, **allow on POSIX** / port deny | **closed on Windows**; on POSIX the adapter allows an ordinary colon filename while the oracle and ports over-deny | registered 2026-12-12; the adapter folds an ADS only on Windows (`_stream_folded_path`); guard floor allows; §11.6 #29 |
| `ads-settings-foo` `.claude/settings.foo.json:zone` | oracle deny / guard adapter allow / port deny | **port stricter** (`dc1-17`) on both hosts | registered 2026-12-12; same class as `dc1-17`; §11.6 #29 |

### 5.2 Dropped-rule and guard-only divergences — documented, not vectored

These are **not** line-policy vectors and **not** T1 rows: with the command allow-listed the
guard denies, while the oracle allows, because the guard also enforces rules that PR-1 drops.
They are recorded so a port is not certified by this oracle alone and mistaken for the guard.

| item | guard rule (at `d67eb137` ‡) | oracle rules 1-3 | direction | why it is outside PR-1's rule set |
| --- | --- | --- | --- | --- |
| `git fetch`, `git clone` | network rule: `GIT_SUBCOMMANDS` includes both (`cli.py:56`, `:589-592`) | allow | guard stricter | the version token fixes `git push` plus the F-1 `merge` gap; fetch/clone are the guard's network family, a dropped rule |
| `npm publish` | `NPM_SUBCOMMANDS` (`cli.py:57`, `:593-596`) | allow | guard stricter | network family; the line file has no network directive |
| `pip install` | `PIP_SUBCOMMANDS` (`cli.py:58`, `:597-600`) | allow | guard stricter | network family; dropped |
| `curl` | `NETWORK_BASENAMES` (`cli.py:41-51`, `:586-587`) | allow | guard stricter | network family; dropped |
| `sh -c` | shell wrapper (`cli.py:60-61`, `:535-544`, `:642-644`) | allow | guard stricter | shell-wrapper scanning is command safety, not one of the three 2.1 rules |
| `ls; rm` | shell markers (`cli.py:62-74`, `:632-635`) | allow | guard stricter | shell chaining/substitution is command safety, not one of the three |
| `Grep {}` | per-tool path requirement (`cli.py:97`, `PATH_REQUIRED_TOOLS`) | allow (no `path` key, so rule 1 does nothing) | guard stricter | per-tool argument validation is not one of the three 2.1 rules |
| `..` to an **unprotected** target (e.g. `docs/../README.md`) | traversal check (`cli.py:391-392`, `:701-702`) | allow | guard stricter | traversal to a **protected** target is rule 1 and is collapsed (B2); the remaining case is the guard's containment rule, not one of the three 2.1 rules |
| `\\server\share\notes.txt` (UNC) | `_is_unc_or_device` (`cli.py:395-407`, `:699-700`) | allow | guard stricter | the UNC namespace is host-resolution policy, not rule 1 |
| device names (`CON`, `NUL`, `COM1`…) | `DEVICE_NAMES` (`cli.py:122`), `_is_unc_or_device` (`cli.py:395-407`) | allow | guard stricter | the device namespace is host-resolution policy, not rule 1 |
| `C:notes.txt` | drive-relative check (`cli.py:399-400`) | allow | guard stricter | Windows drive-relative resolution needs host I/O; rule 1 is component matching only |

All eleven rows were reproduced at `d67eb137` with the command allow-listed and
`denied_paths: []`: the guard exits 10 with the reason cited, the oracle allows each. They are
**documented-not-vectored** — T1 admits only the `rule2-token-vs-text` divergence, and a port
that implemented these would be enforcing dropped rules outside PR-1.

### 5.3 B1 declared divergences — names the oracle cannot resolve without I/O

`decide` performs no file I/O by contract, so it cannot see an NTFS 8.3 short name or a
symlink/junction. The guard resolves the target (`_resolve_target`/`_path_identity`,
`cli.py:656-718`) and denies. This is a **DECLARED divergence**: the oracle does not invent a
resolution it cannot perform.

| id | input | oracle | guard (adapter policy) | port | status |
| --- | --- | --- | --- | --- | --- |
| `dx1-short-name` | `.claude/SETTIN~1.JSO` (8.3 name of `settings.local.json`) | allow | deny (exit 10) | UNRUN | declared: the oracle cannot see the short name |
| `dx2-junction` | `docs_claude/settings.local.json`, where `docs_claude` is a junction to `.claude` | allow | deny (exit 10) | UNRUN | declared: the oracle cannot see the junction |

Both records live in `test_ports.py::DECLARED_DIVERGENCE_VECTORS`, outside the 78 conformance
vectors, with `execution = "unrun"` and the reason string; both are excluded from T1.

**Binding note for the ports.** The ports must rely on the host shell's resolution
(realpath/stat) and deny these themselves: a port certified against this oracle alone would
allow both.

**Native execution (2026-12-12) — historical; superseded by the R3 class fix.**
`tools/aegis_guard/tests/test_ports_native.py` executes both ports against the
real NTFS names on Windows: the 8.3 alias and the junction each deny with the
protected-path reason. The sh port expands a short spelling through
`cygpath -w -l` before `realpath`, because MSYS `realpath` preserves the short
spelling; the matrix records stay UNRUN because the oracle performs no I/O by
contract (§11.6).

The shape matcher described in the R2 paragraphs below no longer exists. The
R3 class fix removed the 8.3-shaped component branch, the expansion selected
by shape, the 8.3-shaped re-check and the accepted over-deny of a real
8.3-shaped long name such as `abc~1.txt`. The current Windows resolution
contract is in R3 (§11.6) and the correction ledger is §11.7. The R2 citations
to a detection-tool test for missing/failing `awk` are removed: no such test
exists in this tree, and no test makes `tr` or `awk` fail (UNTESTED).

---

## 6. What the test files encode (phase C1 data; C2 additions marked)

> **Superseded by §11.4.** The vector totals in this section are the phase-C1
> figures; §11.4 records the values measured at `8be528da`. The text below is
> retained as history.

| File | Contents | Fail-before |
| --- | --- | --- |
| `tools/aegis_guard/tests/test_line_policy.py` | G1–G11 parser cases, T3 file-level fail-closed cases, C-1 comment/value split, render shape/round trip/mutation/totality, D-C1 probe metadata and oracle rows, F-1 oracle rows, digest, import isolation, **B1 Windows-folded matching (three deny reproducers, three allow controls), B2 traversal collapse (five deny reproducers + the `docs/../README.md` allow control, all three path keys), B3 ambiguous-component rejection (the five audit reproducers across all three path keys, the typed `PathArgumentError`, the accepted over-deny, and the two allow controls), N1 typed path error, N2/N3 render domain, N6/NB-02 `ENV_SUBSET_ROWS` with the `.envrcx` allow and adapter-deny values** | `ModuleNotFoundError` for `tools.aegis_guard.line_policy`; per-test skip with the exact reason |
| `tools/aegis_guard/tests/test_line_policy_pair.py` | T2.1 round trip, T2.2 byte shape, T2.3 six mutations, T2.4 projection partiality | same |
| `tools/aegis_guard/tests/test_ports.py` | 53 T1/T2/T3 vector records + 19 D-C1 + 6 F-1 = 78 records; six explicit expectation columns `python/adapter/floor/reference/ps1/sh`; reference oracle runner; port/guard runner skeletons; **2 B1 declared-divergence records (`dx1`/`dx2`, UNRUN for the ports, outside the 78)** | reference: module absent; ports: scripts absent; runner reports UNRUN, never a pass |

Counts used by the data-integrity tests: 26 rule vectors + 22 file-level + 5 projection =
53 base records; 19 D-C1 comparison rows; 6 F-1 rows; **78 total**. T1 guard-column
invocations: 25 from the base set, plus 17 D-C1 T1 rows and 4 F-1 T1 rows = **46**. The
2 B1 declared-divergence records of §5.3 are outside the 78 and outside T1. The
added records are the B2 traversal vector `p1-traversal-settings` and the B3
ambiguous-component vector `p1-ambiguous-component` (all six columns deny).

**The six expectation columns and which one is AUTHORITATIVE.** Every decision record
carries exactly these keys:

| column | what it records | authority for PR-1 |
| --- | --- | --- |
| `expect.python` | the Python guard (`tools.aegis_guard check`) on the vector's policy fixture | comparison data |
| `expect.adapter` | the Python guard on the adapter-shipped `DEFAULT_POLICY` | comparison data |
| `expect.floor` | the Python guard on the built-in floor (`denied_paths: []`) | comparison data |
| `expect.reference` | the line-policy oracle (`line_policy.decide`) | **AUTHORITATIVE** |
| `expect.ps1` | the PowerShell port | **AUTHORITATIVE** |
| `expect.sh` | the `sh` port | **AUTHORITATIVE** |

**AUTHORITATIVE for PR-1: the port expectation — `expect.reference`, `expect.ps1`
and `expect.sh`. The guard, adapter and floor columns are comparison data.** The three
base rows whose answers differ are recorded with their true values: `p1-write-aegis`,
`p1-edit-settings-local` and `p1-read-nested-aegis` each have
`python=deny, adapter=deny, floor=allow, reference=deny, ps1=deny, sh=deny`.

The vector data also distinguishes:

- `literal` and `family` comparison columns on D-C1 rows — present as data, not asserted
  as the contract;
- `t1` eligibility, and a `divergence`/amendment note on the three non-T1 items.

---

## 7. Reproduction (read-only guard probe)

The §4.4 floor/adapter columns were produced with a temporary repo and two valid policy
files: `denied_paths: []` (floor) and the adapter's 15-entry `DEFAULT_POLICY` list, then
`python -P -m tools.aegis_guard check --policy <temp> --repo <temp> --tool <tool>
--args-json <json> --cwd <temp>` with `PYTHONPATH` = the worktree root. Decisions matched
the table (exit 0 allow / 10 deny); no worktree file was written. The runner skeleton in
`test_ports.py` encodes the same invocation contract (F-2: `PYTHONPATH` and checkout-root
`cwd`), so the C5 runner inherits a working recipe.

---

## 8. Identity and non-actions

| Item | Value |
| --- | --- |
| Worktree HEAD before writes | `d67eb1373c9f8d14af7e2a378f832bf7502951ce` |
| `git status --porcelain` before writes | empty |
| Plan edited? | **No** — `WS3-STAGE-A-PLAN.md` remains at sha256 `0478d1f3…` |
| Packet edited? | **No** |
| `line_policy.py` implemented? | **No in C1** — phase C1 is tests first. **Yes in C2** — §9 records the module, the B1/B2 corrections and the D4 columns |
| Ports / installer / push / PR | **Not run / not created** |

---

## 9. C2 addendum — B1/B2 corrections, the D4 columns and the module under test

Phase C2 implements `tools/aegis_guard/line_policy.py` and closes the blocking findings
**B1** and **B2** from the adversarial audit, and records the **D4** column split. No frozen
file was edited: `tools/aegis_guard/cli.py`,
`tools/aegis_guard/policy.schema.json` and `tools/aegis_guard/tests/test_aegis_guard.py` are
unchanged (A11).

### 9.1 B1 — rule 1 compares the Windows-folded target, not the raw string

`_target_parts` now normalizes before matching, with **no I/O**:

1. every component drops trailing U+0020 and U+002E (Windows ignores both in a name);
2. the final component is cut at the first `:` that is not a drive letter, so an NTFS
   alternate data stream matches its base file;
3. the result is case-folded as before.

The audit's exact reproducers now deny in the oracle: `.env `, `.claude/settings.local.json `,
`.env::$DATA`. The negative controls still allow: `ENV`, `.envfoo`, `aegis/policy.json`.
They are pinned in `test_line_policy.py::TestWindowsPathNormalization`.

The residue is deliberately not resolved: no test invents 8.3/symlink resolution; the two
names are recorded in §5.3 as a declared divergence, and the port-only vectors stay UNRUN.
The fold is applied on every host (the guard's contract is Windows-first), so on a POSIX host
a literal `:name` file is matched to its base: the oracle is stricter, in the fail-closed
direction.

### 9.2 B2 — `..` is collapsed lexically before rule 1 matching

`_target_parts` now pops the preceding component for every `..` before
`_protected_pattern` runs, and drops a `..` that would escape the root. That is the
target the guard's `relpath` produces after resolution, computed without the I/O. The
re-audit's input `.claude/agents/../settings.local.json` therefore resolves to
`.claude/settings.local.json` and denies; `.claude/agents/` exists in the worktree, so
the fail-open needed no setup.

The exact reproducers are pinned in `TestTraversalCollapse`:
`.claude/agents/../settings.local.json`, `.aegis/x/../policy.json`, `a/../../.env`,
`./.env` and `.claude/./settings.local.json` deny; the legitimate
`docs/../README.md` control still allows. The same class covers all three path keys
(`file_path`, `notebook_path`, `path`) and a `..` that escapes the root. The T1
vector `p1-traversal-settings` records `expect.reference = expect.ps1 = expect.sh =
deny` and `expect.adapter = deny` (the guard's traversal check also denies it).

Residue: the collapse is lexical, not a filesystem resolution, so 8.3 names and
symlink/junction resolution remain the §5.3 declared divergence. A `..` that escapes
the root is dropped, not followed; for an **unprotected** target the guard is still
stricter (the amended §5.2 row), which is outside PR-1's three kept rules.

### 9.3 D4 — the six expectation columns

The base T1 rows previously carried one `guard` cell and a `guard_builtin` that was
`None` on all 24 rows. The three rows where the adapter policy and the built-in floor
really differ — `p1-write-aegis`, `p1-edit-settings-local` and
`p1-read-nested-aegis` — therefore recorded only the adapter answer. Every decision
record now carries the six explicit columns described in §6, with the three rows'
true values: `python=deny, adapter=deny, floor=allow` (and the port columns deny).
The guard runner now executes the floor column on every base row, not only on D-C1/F-1,
so the recorded values are verified rather than inferred.

**AUTHORITATIVE for PR-1 is the port expectation: `expect.reference`, `expect.ps1`
and `expect.sh`. `expect.python`, `expect.adapter` and `expect.floor` are
comparison data.** On the T1 base rows the policy fixture is adapter-shaped, so
`expect.python` and `expect.adapter` are the same run and must agree; the floor is the
column that separates the two policies.

### 9.4 N1-N3 and N6

| item | disposition |
| --- | --- |
| N1 C0/NUL in a path value | typed `PathArgumentError` (a `ValueError`), never an allow; mirrors the guard's refusal at `cli.py:697-698` |
| N2 empty `render` entry | `ProjectionError(index, None, "is empty")`; the docstring now names G6 as well as G11 |
| N3 non-str `render` entry | `ProjectionError(index, None, "is not a string")` |
| N6 env rows | the dead `ENV_SUBSET_DENY`/`ENV_SUBSET_ALLOW` constants are replaced by explicit `ENV_SUBSET_ROWS`, including the `.envrcx` allow row |
| NB-02 `.envrcx` adapter value | each `ENV_SUBSET_ROWS` row now records the adapter answer; `.envrcx` is port-allow / adapter-deny, matching the shipped `**/.envrc*` |

`ProjectionError` keeps its `(entry_index, codepoint)` attributes; `codepoint` is `None`
when the refusal is not about a code point.

### 9.5 C2 identity and run evidence

These are the C2 values, frozen as the B1/B2 record. §9.6 carries the values after
the B3 correction; §9.5 is not rewritten.

| Item | Value |
| --- | --- |
| Module | `tools/aegis_guard/line_policy.py` — 18,977 B; sha256 `9661b2121a670f6ab473b281eabc9aa42b81f2469c18922cb2a227bd5974b331` |
| `test_line_policy.py` | 104 tests, OK |
| `test_line_policy_pair.py` | 29 tests, OK |
| `test_ports.py` | 33 tests, OK (skipped=145) |
| Full suite (`python -m unittest discover -s tools/aegis_guard/tests -v`) | 259 tests, OK (skipped=145) |
| Frozen files | untouched |

### 9.6 B3 — an ambiguous component is rejected, not dropped or collapsed

Third audit round. `_target_parts` used to drop any component whose
`rstrip(" .")` was empty **before** the `..` handling, and to collapse any
component whose `rstrip(" ")` was `..`. Both were wrong. For
`.claude/..../../settings.json` the dot-only component was dropped, then the
following `..` popped the kept `.claude`, leaving `['settings.json']`; the
oracle allowed a target the guard denies (`path traversal rejected`). The same
collapse turned a literal `.. ` directory on POSIX into parent navigation.

The fix is string-only — no I/O is added — and fail-closed:

1. **Only exactly `..` is collapsed.** `.. `, `...`, `....` and `" "` are not
   parent navigation.
2. **Every other component whose Windows fold is empty or `..` is rejected with
   the typed `PathArgumentError`** (now carrying the offending `component`), and
   `decide` turns that rejection into a **deny**, never an allow. The C0/NUL
   rejection keeps raising out of `decide` as N1 requires; only the component
   rejection is converted to a deny, because the guard denies these targets.
3. The accepted consequence: a dot-only component with no following `..`
   (`.claude/..../settings.json`) now over-denies. Fail-closed is preferred to
   guessing which file the path names.

Pinned in `test_line_policy.py::TestAmbiguousComponentRejection`: the five audit
reproducers deny for all three path keys; the internal rejection is a
`PathArgumentError` with the raw component; the accepted over-deny is recorded;
and the controls `docs/../README.md` and
`.claude/agents/../../settings.local.json` (repo-root settings, not protected)
still allow. The T1 vector `p1-ambiguous-component` records
`python=adapter=floor=reference=ps1=sh=deny`; the guard's traversal check denies
it too, so the six-column record is consistent.

### 9.7 B3 identity and run evidence

> **Superseded by §11.4.** The sizes, hashes and test counts in this table are
> the C2 figures; §11.4 records the values measured at `8be528da`, and §11.5
> records the post-correction hashes of the module and its main test file.

| Item | Value |
| --- | --- |
| Module | `tools/aegis_guard/line_policy.py` — 21,256 B; sha256 `87b90a46f51ea621d6742ef3dabaf7f1fca32d6cf1f9280318d46e0726e4e4b7` |
| `test_line_policy.py` | 48,975 B; sha256 `a70f1de04067881ae18f71643e3aaeafa1a44b0ef5657181437d5620f9a34582`; 109 tests, OK |
| `test_line_policy_pair.py` | 11,635 B; sha256 `44c39bc2f52f6ffb140e42d7053520967a04092cc5840a5f8cf1c1077fe33b22`; 29 tests, OK |
| `test_ports.py` | 53,244 B; sha256 `27cfe29794cd21750cab8aa6fd7067f837764f19dae743cf35bb6ed947946ee9`; 34 tests, OK (skipped=147) |
| Full suite (`python -m unittest discover -s tools/aegis_guard/tests`) | 265 tests, OK (skipped=147) |
| Vector set | 26 rule + 22 file-level + 5 projection = 53 base; 19 D-C1; 6 F-1; **78 total**; 46 T1 guard-column invocations |
| Frozen files | untouched (`tools/aegis_guard/cli.py`, `tools/aegis_guard/policy.schema.json`, `tools/aegis_guard/tests/test_aegis_guard.py`) |

---

## 10. C4/C5 port audit fixes (REVISE round, 2026-12-08)

The adversarial audit of the two hook ports returned **REVISE** with three
blocking defects. This section records the fixes and their vectors. No frozen
file was edited, and the reference oracle (`tools/aegis_guard/line_policy.py`)
is unchanged.

The **vector region** used for the hash below is `test_ports.py` from the
`# --- Group A: rule 2` marker through the
`ALL_VECTORS = BASE_VECTORS + DC1_VECTORS + F1_VECTORS` line, LF-joined with no
trailing LF, UTF-8.

### 10.1 B1 - rule 3 fails closed when a command cannot be tokenised

The ps1 `Get-FixedGitSubcommand` treated a `'` or `"` anywhere in the command
as a quote opener and returned "no fixed subcommand" on an unbalanced quote
(and ignored backslash escapes). Rule 3 was then skipped and rule 2 could
allow the command. The oracle's `shlex.split(posix=False)` does not open a
quote inside a word and does not abort on the four reproducers, so the oracle
denied while the port allowed.

`Split-CommandTokens` now implements a shell-like tokeniser: both quote styles;
backslash escapes outside quotes; POSIX-limited escapes inside double quotes
(`"`, `\`, `$`, backtick); single quotes literal. It returns
`{ok, reason, tokens}`. An unbalanced quote or a trailing backslash returns
`ok = $false`, and the caller denies with a decision object and exit 2:
`fixed rule could not be checked safely: <reason>`. Rule 2 is never reached on
that path. The four reproducers are vectors, all six columns deny:

| vector | command |
| --- | --- |
| `r3-push-backslash-single` | `git push \'` |
| `r3-push-apostrophe` | `git push it's` |
| `r3-push-backslash-double` | `git push \"` |
| `r3-merge-backslash-single` | `git merge \'` |

The first, third and fourth deny by rule 3; the apostrophe case has no consistent
reading for this tokeniser and denies fail-closed with the clear reason. A
fifth, genuinely unparseable `git push '` is pinned outside the vector tables
by `TestPortConformance.test_ps1_unparseable_command_fails_closed`, which
asserts a deny decision containing "could not be checked safely".

### 10.2 B2 - `casefold`, not `ToLowerInvariant`

The protected-path fold now calls `ConvertTo-CaseFold`. The table covers every
Unicode `CaseFolding` mapping whose output is entirely ASCII, because those are
the only mappings that can change a match against the ASCII protected
constants:

| code points | fold |
| --- | --- |
| U+00DF, U+1E9E | `ss` |
| U+017F | `s` |
| U+FB00 / U+FB01 / U+FB02 / U+FB03 / U+FB04 / U+FB05 / U+FB06 | `ff` / `fi` / `fl` / `ffi` / `ffl` / `st` / `st` |

Every other differing mapping (for example U+0130 or the Greek iota forms)
produces a non-ASCII code point or an ASCII letter followed by a combining
mark, which cannot make a component equal to, or match, an ASCII protected
name. The table is therefore complete for this comparison, not a
general-purpose Unicode casefold. Vector `p1-casefold-long-s`
(`.aegi\u017F/policy.json`) denies in all six columns; the previously
allowed `.claude/settingß.json` (folded `settingss.json`, matched by
`settings*.json`) also denies.

The audit finding was ps1-only. The sh port applies the same ASCII-producing
table after its `LC_ALL=C tr` fold, because the shared six-column vector must
be conformance-clean for both ports; its B2 answer was also allow-where-oracle-denies.

### 10.3 B3 - the sh port preserves trailing newlines

`value=$(printf '%b' "$esc")` lost every trailing LF to command substitution, so
a command ending in LF compared equal to one without it. The decode now appends
a non-LF sentinel before the substitution and removes exactly that sentinel:
`cmp=$(printf '%b.' "$esc"); value=${cmp%.}`. Vector `r2-trailing-newline`
(`allow-bash ls` with command `"ls\n"`) denies in all six columns; a
two-newline command was also probed and denies.

### 10.4 Duplicate JSON keys: last occurrence wins (pinned)

Both ports take the last occurrence of a duplicate key. In ps1,
`ConvertFrom-Json -AsHashtable` replaces the earlier value. In sh, the JSON
`awk` parser assigns `K[path]`/`V[path]` again on the later occurrence.
Vector `r2-duplicate-json-key` repeats `tool_input.command` (`rm -rf build`
then `ls`) in a raw payload and expects allow; first-wins would deny the
unlisted command. It uses the new optional `payload_hex` record field in the
port runner; every other decision vector keeps the generated payload. Raw-byte
payloads are therefore a pinned part of the runner surface, not an accident of
`json.dumps`.

### 10.5 `_run_one_port` did not assert an empty stderr

`_run_one_port` asserted the stdout JSON shape, exit code, decision and
`policy_sha256`, but an allow/deny case that also wrote stderr would still
pass. It now asserts `completed.stderr == b""` for every allow/deny vector;
the error cases keep their exactly-one-JSON-line stderr assertion. This is a
runner assertion only and did not change any vector expectation.

### 10.6 Git availability

No git-availability dependency check was added. There is no dispatcher shim in
either port worktree: the only dispatcher is `_run_one_port`, and neither it
nor either port invokes `git`. Rule 3 is a text match on the command, and the
runner creates a plain temporary directory, not a git repository. A
`git`-on-PATH gate would mark the rule-3 vectors UNRUN for a dependency they
do not use. The runner's real external dependencies are `pwsh` and `sh`, and
those are already gated per implementation.

### 10.7 Counts, hashes and re-audit

> **Superseded by §11.4.** This table records the previous 85-vector round;
> §11.4 records the values measured at `8be528da`.

| Item | Value |
| --- | --- |
| Vectors | 33 rule + 22 file-level + 5 projection = 60 base; 19 D-C1; 6 F-1; **85 total**; 52 T1 guard-column invocations; 57 adapter and 57 floor invocations |
| ps1 port | 26,621 B; sha256 `9cceda8af006dcb1b326ce88019079570bb31a1933b87589785c0c5d19205add` |
| sh port | 25,228 B; sha256 `95e387ccb23ca2799c02da2027f76866a81bf0d270a99e9c1968e376c9e9b309` |
| test_ports.py (both worktrees) | 64,230 B; sha256 `2f79713c21ff948f8a672be8735cee3038b6c0a993961312c3773486d993e90c` |
| vector region, before | 17,350 B; sha256 `97cd9025f347dbcbf89c6f72ced314ee2adb2295b4fdf2cba92b3d164545e006` |
| vector region, after | 20,210 B; sha256 `3e79efc5038c9e70d0987406f1a163f9c595359610d871afdffd6866fc2b64d3` |
| Full suite (`python -m unittest discover -s tools/aegis_guard/tests`) | 267 tests OK (skipped=3) — the whole-repo suite, **not** the ps1 port suite; `test_ports.py` alone runs 36 tests. Port matrix 79 PASS / 0 FAIL / 1 UNRUN (`d03-unreadable`, ACL-generated) / 5 N/A for that 85-vector round |
| sh suite | **UNRUN** - no `sh` on PATH; `sh -n` passes. Targeted manual probes with Git Bash (not the suite) confirmed the B2/B3/duplicate-key decisions |
| Reference oracle | unchanged |

**A re-audit is required.** The vector region changed from
`97cd9025...` (17,350 B) to `3e79efc5...` (20,210 B), so the ports and the
vector set are a new audited object. The `test_ports.py` hash in §9.7
(`27cfe297...`) was already stale before this round (the file was 60,139 B),
so the values above supersede it. No commit and no push were made.

---

## 11. B1-R1/R2 second port re-audit fixes (2026-12-08)

The re-audit of `9cceda8a` / `95e387cc` / `2f79713c` returned two blocking
B1 findings. This section records the fixes; no frozen file was edited and the
reference oracle (`tools/aegis_guard/line_policy.py`) is unchanged. The counts
and matrix in §10.7 describe the previous 85-vector round and are superseded by
§11.4.

### 11.1 B1-R1 - rule 3 tokenisation matches shlex(posix=False)

The old ps1 tokeniser only flushed a token on whitespace, so a quoted run
concatenated with the adjacent word: `"git"push` was one token `gitpush` and
rule 3 was skipped. The oracle's `shlex.split(posix=False)` ends a token at
the closing quote. Both ports now implement that reading:

* space, tab, CR and LF separate tokens;
* a quote opens a quoted token only when it is the token's first character;
  the matching quote is part of the token and ends it, so `"git"push` is
  `"git"` + `push`, `"git""push"` is `"git"` + `"push"`, and
  `"git  "merge` is `"git  "` + `merge`;
* a quote after the first character is literal, and a backslash is an ordinary
  character (non-POSIX shlex does not process escapes);
* the whole command is tokenised before rule 3 is read; an unterminated quote
  has no reading and is denied fail-closed with
  `fixed rule could not be checked safely: unbalanced <single|double> quote`,
  never skipped.

The token basename also reproduces the oracle's two-step projection
(`_strip_surrounding_quotes` then `_token_basename`), including Python
`str.strip()` whitespace: the sh port trims the Unicode whitespace byte
sequences explicitly because it runs under `LC_ALL=C`.

### 11.2 Reproducers, fuzz and over-deny accounting

The auditor's five reproducers, with the exact text allow-listed (before =
`9cceda8a` / `95e387cc`):

| command | oracle | ps1 before | ps1 after | sh before | sh after |
| --- | --- | --- | --- | --- | --- |
| `"git"push` | deny | allow (exit 0) | deny | allow (exit 0) | deny |
| `'git'push` | deny | allow | deny | allow | deny |
| `"git"merge main` | deny | allow | deny | allow | deny |
| `"git""push"` | deny | allow | deny | allow | deny |
| `"git  "merge  main` | deny | allow | deny | allow | deny |

All five are now T1 group-C vectors (`r3-quoted-run-push`,
`r3-single-quoted-run-push`, `r3-quoted-run-merge`,
`r3-adjacent-quoted-push`, `r3-quoted-gap-merge`), six columns deny.

Verification harness (temporary, not committed): 130 quote/backslash cases
(the 37 hand-built forms plus 93 deterministic random strings), 12
Unicode-whitespace edge cases, and 7 unterminated-quote cases, each run
against the oracle and both ports (ps1 under `pwsh`; sh under Git Bash):

| set | cases | oracle deny | ps1 oracle-deny/port-allow | sh oracle-deny/port-allow |
| --- | --- | --- | --- | --- |
| quote/backslash fuzz | 130 | 23 | **0** | **0** |
| Unicode whitespace | 12 | 11 | **0** | **0** |
| unterminated quotes | 7 | 6 oracle allow / 1 deny | **0** | **0** |

On the fuzz set both ports also recorded 28 oracle-allow/port-deny answers;
all 28 are commands `shlex.split(posix=False)` rejects (unbalanced quote), so
they are the deliberate fail-closed over-deny of 11.3, not a new divergence.
There were 0 unexpected over-denies and 0 port errors. The seventh
unterminated-quote case, `git push it's`, denies in all three because the
apostrophe is literal under shlex.

### 11.3 B1-R2 - the fail-closed divergence is registered and pinned

`git push '` and `git push "` are **oracle allow / port deny**: shlex raises,
the oracle skips rule 3 and rule 2 allows the exact text, while both ports deny
fail-closed. The two reproducers are now in the §5.1 register under
"rule-3 unparseable: oracle allow / port deny", and
`TestPortConformance.test_ps1_unparseable_command_fails_closed` asserts BOTH
answers for each: the oracle decision is `allow` and the ps1 decision is
`deny` with `could not be checked safely` in the reason. CI can therefore see
the deliberate over-deny instead of silently losing it. §10.1's note that the
apostrophe vector needed the fail-closed path is superseded: an apostrophe
inside a token is literal under shlex, so `r3-push-apostrophe` denies by
rule 3, and the fail-closed path is reached only by an unterminated quote.

### 11.4 Counts, hashes and re-audit

Measured at `8be528da86e5b1aa221467fb551ba7f8270ea51d` (2026-12-09):

| Item | Value |
| --- | --- |
| Vectors | 39 rule + 25 file-level + 5 projection = 69 base; 19 D-C1; 6 F-1; **94 total**; 58 T1 guard-column invocations; 63 adapter and 63 floor invocations |
| ps1 port | `aegis_guard.ps1` - 37,736 B; sha256 `b336f28ecee61f9ec2d4e5552fe1d8d4c569533eebd011a32240c6d491de1cb8` |
| sh port | `aegis_guard.sh` - 44,546 B; sha256 `1f1b675fea5d1214a594c1c4d67c1faebcee962ea9869e8664f4c93f8eba73dc` |
| test_ports.py (both worktrees) | 68,479 B; sha256 `517d7d62d5ad637d8bbe4ba0c5e7510b44580815db649fb2efa45cc9fa3db1ec` |
| vector region | 22,900 B; sha256 `e7e0c8c31f820bba22dff1402ee7da734ddb67867ae3f0edaac5e1fe84a07376` |
| ps1 suite | `test_ports.py` 36 tests OK (skipped=3); port matrix 88 PASS / 0 FAIL / 1 UNRUN (`d03-unreadable`, ACL-generated) / 5 N/A |
| Full suite | `python -m unittest discover -s tools/aegis_guard/tests`: **317 tests OK** (skipped=28); `test_ports.py` alone runs 36 |
| sh suite | **UNRUN** on this host - no `sh` on PATH; `sh -n` passes under Git Bash. The sh matrix records 0 PASS / 0 FAIL / 89 UNRUN / 5 N/A, and `d03-unreadable` remains UNRUN (ACL-generated); the fuzz and reproducer probes are in 11.2 |
| Reference oracle | unchanged |

**A re-audit is required.** Both ports changed (`60ef4b51` -> `b336f28e`,
`a05a3dc0` -> `1f1b675f`) and the vector region changed (`f39c1133` ->
`e7e0c8c3`), so the ports and the vector set are a new audited object. The
measurements are taken at committed head `8be528da`; this correction is
committed locally and no push was made.

### 11.5 Correction note (2026-12-09)

This revision answers the PR #1327 review finding 5 of 13 on the stale counts.
§11.4 now carries the values measured at
`8be528da86e5b1aa221467fb551ba7f8270ea51d`; §6, §9.7 and §10.7 keep their
historical figures and carry a **superseded by §11.4** pointer instead of being
rewritten. No accepted plan meaning changed.

The same correction appends the missing final LF to
`tools/aegis_guard/line_policy.py`, `tools/aegis_guard/tests/test_line_policy.py`
and `tools/aegis_guard/tests/test_ports.py`; each previously ended at byte
`0x29`, and no other content changed. The post-correction sizes and hashes are:

| File | Size | sha256 |
| --- | --- | --- |
| `tools/aegis_guard/line_policy.py` | 21,257 B | `d709402f3d5a46f1a97e17d0f6fa9011b9af788c399626b3726cff96c7d2906d` |
| `tools/aegis_guard/tests/test_line_policy.py` | 48,976 B | `43bb7e90a0e5b659341746c12921b10e3add76a39b60df296be84a84adc67bb8` |
| `tools/aegis_guard/tests/test_ports.py` | 68,480 B | `a46f7afd5f7dee50e5f8e5152d4c5fcd3ed3d7537032e3c9983ba0b61814b0ec` |

The §11.4 `test_ports.py` row is the pre-correction measurement at `8be528da`
(68,479 B, `517d7d62...`); the row above is the committed file. The final LF is
outside the vector region, so that region's 22,900 B / `e7e0c8c3...` is
unchanged.

### 11.6 P2 native/platform close-out (2026-12-12)

Audited at base `d61a9777bf174917d5971e29aeef8ba51cf70b35` on branch `p2-native`.
**No push, merge, network publication or spend was made.** The work is a local
candidate revised after independent review; the only executions are the local
Windows and WSL test runs recorded below. This revision answers B1-B3 of the
independent P2 native review (2026-12-12).

**R2 repair (2026-12-12) and revision labels.** Exact-head review
`6318343397` reviewed `33e1ed47`; the R2 candidate fixes its findings 1-8 and
10-11, and answers finding 9 through the matcher-text and residual corrections.
Every run below carries the revision it executed: `33e1ed47` (the reviewed
head, before R2) or `R2 candidate` (this repair). The R2 candidate's exact
head and tree are recorded in `_A/status/C-1361-R2-2026-12-12.md`; this file is
inside that commit, so it cannot carry the commit's own object ID.

| ID | Finding | Disposition at this head | Evidence |
| --- | --- | --- | --- |
| 28 | `dx1`/`dx2` record `floor = n/a` and ports UNRUN, while §5.3 requires the ports to deny | **FIXED (data + native proof).** `floor` is now `allow` for both records: the adapter guard denies, the built-in secrets-only floor allows. The ports are executed against the real names by `test_ports_native.py`; the declared-divergence records keep `ps1/sh = UNRUN` because the oracle performs no I/O by contract, while the separate 94-record portable matrix is described below. Review 6317025295 finding 4 (the floor value was data-only) is answered by `TestVectorContract::test_declared_divergence_floor_column_is_measured`, which executes `_run_guard(adapter=False)` for both dx records and asserts the recorded `allow` | the Windows native suite (9 tests OK with Git `sh` at `33e1ed47`; 11 tests OK at R2) exercises both; `TestVectorContract` is 21 tests OK at both revisions |
| 29 | `.claude/settings.local.json:zone` and `.claude/settings.foo.json:zone` are port-stricter zones, unregistered | **REGISTERED, one correction; the adapter answer is host-specific.** On Windows: local ADS = oracle deny / guard adapter **deny** / floor allow / ps1 and sh deny, so it is **not** port-stricter than the adapter guard (the finding named it as if it were); foo ADS = oracle deny / guard adapter **allow** / floor allow / ps1 and sh deny, which is the `dc1-17` class. On POSIX the adapter deliberately does not fold an ADS, so both spellings answer allow; the oracle and sh port still deny. `TestSettingsAdsNames` asserts the platform-specific answer rather than a Windows answer on POSIX | covered by the native-suite rows in the table below (Windows 9 tests OK with Git `sh` at `33e1ed47`, 11 tests OK at R2; WSL full guard suite 344 tests OK, skipped=31 at `33e1ed47` and 346 tests OK, skipped=31 at R2, includes the POSIX ADS assertions) |
| 32 | Native-host 8.3 / junction / ACL evidence open | **CLOSED on a non-elevated Windows host; qualified on an elevated administrator token.** 8.3: ps1 deny, sh deny (before the sh fix below, sh **allowed** the alias — a real fail-open). Junction: ps1 deny, sh deny. ACL: on a non-elevated token an `icacls` deny of read data (`(RD)`) on the line file blocks the read; ps1 exits 2 with `line policy unreadable`, sh exits 2 with the typed `cannot create private line-policy spool` (same fail-closed class, different wording). On an elevated administrator token — the GitHub `windows-latest` runner — Cygwin enables `SeBackupPrivilege` at sh startup, and `FILE_OPEN_FOR_BACKUP_INTENT` opens the denied line file, so the sh read succeeds; the test probes each interpreter's own read path and records that port as a named UNRUN there, while ps1 still asserts the deny because .NET does not use backup intent | `test_acl_unreadable_line_file_is_a_typed_error`; the local Windows native suite with Git `sh` is 9 tests OK at `33e1ed47` and 11 tests OK at R2 on a non-elevated token, and CI run 48991459795 job 150686821821 is the before state (sh exit 0 / allow); ACL deny removed with `icacls /remove:d`, read back byte-identical to the rendered fixture with the length compared to `len(self.original_lines)` (review 6317025295 finding 5) |
| 63 | WS3 Windows sh port 20/84; fix in flight | **FIXED, in main before this lane.** `4581d208` (2026-12-08, ancestor of HEAD) converts `--lines`/`--repo` to the POSIX form for `sh` on Windows; the port also hashes through stdin, so the old backslash form now decides too. Probes at HEAD: forward-slash argv deny exit 2; backslash argv deny exit 2; `sh -n` exit 0. The full 94-record portable sh matrix (`ALL_VECTORS`) was **not** re-run on Windows here (UNRUN); its 88 host-applicable rows are 88/88 PASS on WSL at both revisions (the remaining records are 1 platform-conditional UNRUN and 5 projection N/A) | `git merge-base --is-ancestor 4581d208 HEAD` = true; `test_ports.py::_port_path`; `aegis_guard.sh` sha256-stdin block at the line-policy read |

**Historical sh 8.3 fix (R2; superseded by R3).** Before R3, MSYS
`realpath -e` preserved an 8.3 short spelling, so `.claude/SETTIN~1.JSO` was
compared literally and allowed. The R2 change selected `cygpath` expansion only
for an 8.3-shaped component and re-checked the expanded result for an
8.3-shaped component. R3 removed both mechanisms: at this head the sh port
converts the deepest existing prefix for every path with `RP_WINDOWS_HOST=1`
and uses the short/long round trip as its proof. Before/after for that
historical branch:
sh `allow` exit 0 -> `deny` exit 2; with a simulated expansion failure
sh `allow` exit 0 -> `deny` exit 2 (review 6317025295 finding 1).

**R2 corrections (review 6318343397) — historical; superseded by R3.** The R2
shape matcher's tail alphabet was `[0-9A-Za-z]+`, not `[0-9]+`, so
`SETTIN~A.JSO` and `SETTIN~A1.JSO` took the expansion branch
(`test_8dot3_letter_tail_is_denied`). R2 also described a detection pipeline
that checked `tr` and `awk` with `command -v`, and cited a test for `awk`
exit 2 and 127. That pipeline and that test do not exist in this tree; the
citation is removed. The current sh path requires `awk` for spelling
normalization and uses `tr` in the tilde-branch proof and elsewhere, but no
test makes `tr` or `awk` missing or failing (UNTESTED). The wider tail also
caught a real long name shaped like `abc~1.txt`; R3 removed that shape-based
over-deny, and no test checks `abc~1.txt` (UNTESTED).

**R3 class fix (2026-12-13, `fix/ws3-alias-fail-closed-20261213`;
present at the 2026-12-14 repair head `045fa809`).** The shape matcher
described above is superseded. Finding 7690004649 proved a class of real NTFS
aliases outside that grammar in two shapes: a tilde in the 1-3 character short
extension (ENV~1.~~X, ENVRC~1.A~B) and a second tilde in the short base
(ENVX~~~1.Z, ENVA~B~1.C). The shape regex is removed. The current resolution
contract is **not** "every path component on both ports":

- **sh (when `RP_WINDOWS_HOST=1`: MINGW/MSYS/CYGWIN `uname`, `OS=Windows_NT`,
  or a `cygpath` utility).** `rp_normalize_spelling` requires `awk` and
  normalizes the request spelling. `rp_expand_long` walks up to the deepest
  existing prefix (or symlink), calls `cygpath -w -l` for that prefix, rejects a
  `cygpath` result equal to its input, proves the returned spelling with a
  short/long round trip (`cygpath -w -s` then `cygpath -w -l`, case-folded
  compare) **only when that returned spelling contains `~`**, converts back
  with `cygpath -u`, and appends the missing suffix. `realpath` then resolves
  the result. A missing or failing `cygpath`, an unchanged result or a failed
  tilde proof is a typed resolve error. The suffix is appended; it is not
  converted or proven component by component.
- **ps1 (Windows).** `Resolve-HostPath` walks components and resolves reparse
  points. `ConvertTo-ProvenLongPath` converts each existing component through
  `GetLongPathNameW` and proves each with a `GetShortPathNameW` /
  `GetLongPathNameW` fixed point, stopping at the first missing component and
  appending the remainder. A conversion or proof failure is a typed resolve
  error. The ps1 conversion/proof failure branch has no test (UNTESTED).
- **POSIX host.** Neither port takes the Windows long-name branch; the request
  spelling is resolved through `realpath` / `GetFullPath`.

Tests at this head: `test_dotenv_alias_shape_class_is_denied_by_both_ports`
(12 real aliases, both ports), `test_8dot3_short_name_is_denied_by_both_ports`,
`test_junction_is_denied_by_both_ports` and
`test_long_tilde_name_is_expanded_not_guessed_from_shape` (uses
`archive~2024.txt` on both ports and a failing cygpath on sh). The sh-only
`test_8dot3_expansion_failure_fails_closed` drives a failing cygpath, a failed
`-s` proof (on `archive~2024.txt`), an unchanged cygpath and a proof echo
through a fake cygpath. `test_8dot3_letter_tail_is_denied` is sh-only and
synthetic: a fake cygpath maps hypothetical `SETTIN~A.JSO` /
`SETTIN~A1.JSO` spellings to the real settings file. No real letter-tail alias
test exists (UNTESTED). The exact names `notes~2024.txt` and
`build~final.txt` have no test (UNTESTED; only `archive~2024.txt` is tested),
and a real long name `abc~1.txt` has no test (UNTESTED). Missing `cygpath`,
missing/failing `tr` or `awk`, the ps1 conversion/proof failure branch and
missing-tail conversion have no tests (UNTESTED). Evidence:
`_A/status/WS3-ALIAS-FIX-2026-12-13.md` is an external record, not an in-tree
test.

**Tests run (measured; every row names the revision that executed).**

| Command | Revision | Result |
| --- | --- | --- |
| `python -m unittest tools.aegis_guard.tests.test_ports.TestVectorContract` (Windows) | `33e1ed47` | 21 tests OK (0.643 s) |
| the same | R2 candidate | 21 tests OK (0.523 s) |
| `python -m unittest tools.aegis_guard.tests.test_ports_native -v` (Windows, Git `sh` on PATH) | `33e1ed47` | 9 tests OK, skipped=3 (813.9 s); the 3 UNRUNs are the fake-cygpath shadow cases that `Git\bin\sh` could not simulate |
| the same | R2 candidate | 11 tests OK, skipped=0 (629.7 s, final tree); includes both new 8.3 tests and the ACL case |
| `python -m unittest tools.aegis_guard.tests.test_ports.TestPortConformance.test_sh_vectors` (Windows) | R2 candidate | **UNRUN**: started, but no summary after ~20 minutes; stopped. The Windows sh port is covered by the 11-test native suite and the WSL 88/88 matrix |
| `python3 -m unittest discover -s tools/aegis_guard/tests` (WSL2 Ubuntu 24.04) | `33e1ed47` | 344 tests OK, skipped=31 (77.6 s) |
| the same | R2 candidate | 346 tests OK, skipped=31 (56.3 s, final tree) |
| `python3 -m unittest tools.aegis_guard.tests.test_ports.TestPortConformance.test_sh_vectors` (WSL2) | `33e1ed47` | 88/88 PASS, 1 UNRUN (`d03-unreadable`), 5 N/A (23.7 s) |
| the same | R2 candidate | 88/88 PASS, 1 UNRUN, 5 N/A (14.3 s) |
| `sh -n tools/aegis_hooks/aegis_guard.sh` (Git for Windows `sh`) | R2 candidate | exit 0 |
| Full guard suite on Windows, and the 94-record Windows port matrix | R2 candidate | **UNRUN**: not completed locally; CI owns the full suite. The 94-record phrase names `ALL_VECTORS`; the host port matrix is the 88 host-applicable rows above |

**Red-before / green-after for the R2 tests.** The red runs restored the guard
byte-for-byte from `33e1ed47` and kept the R2 tests in place; the green run used
the R2 guard.

| Test | At `33e1ed47` (red) | At R2 candidate (green) | Evidence |
| --- | --- | --- | --- |
| `test_8dot3_letter_tail_is_denied` | 2 subtest failures, both `exit=0` / allow for `SETTIN~A.JSO` and `SETTIN~A1.JSO` | 2 subtests pass (deny) | `_A/status/_c1361r2_red_before.log`, `_c1361r2_green_new.log` |

The R2 record also had a row for a detection-tool failure test (missing/failing
`awk`); no such test exists in this tree, and the row is removed.

**Review response (rev2).** B1: `TestSettingsAdsNames` now asserts the adapter answer
for the host that owns the namespace (Windows deny/allow, POSIX allow/allow because the
adapter does not fold an ADS) while the `sh` port denial still runs on POSIX; the WSL
guard suite is green. B2: the ACL case denies read data only (`(RD)`), restores with
`icacls /remove:d`, and asserts a byte-identical 95 B read-back; the unsupported
"apply/restore read back 95 B" claim and the unchecked cleanup are gone. B3:
`_require_interpreter` skips each implementation with a named UNRUN reason, matching
`_run_one_port`; the native suite is green both with and without Git `sh` on PATH.

**Rev3 (CI red fix, 2026-12-12).** GitHub run 48991459795's
`local-tool-tests-windows` job (150686821821) failed at `3f1788e1` on
`windows-latest`: `test_acl_unreadable_line_file_is_a_typed_error
(implementation='sh')` returned exit 0 / allow. The test's own pre-check only
proved that the native Python process was denied. Root cause: Cygwin's
`set_cygwin_privileges` (`winsup/cygwin/sec_helper.cc:510-517` in the Cygwin
source) enables `SE_BACKUP_PRIVILEGE` at process startup when the token is an
elevated administrator token, and `FILE_OPEN_FOR_BACKUP_INTENT` then opens a
file whose DACL denies read data. The test now probes the interpreter's own
read path before asserting: when the deny does not block that interpreter it
records a named UNRUN (naming the backup-privilege cause for sh), so an
ineffective deny can never be a false pass; ps1 still asserts the deny because
.NET does not use backup intent. This is a test-evidence correction, not a port
change: the sh port still fails closed whenever its own read of the line file
fails. The local Windows runs are on a non-elevated token and remain green; the
elevated branch was verified by a forced-bypass simulation (sh subtest UNRUN,
ps1 still asserts) and by the CI red it answers.

**Files and hashes after the change.**

| File | Size | sha256 |
| --- | ---: | --- |
| `tools/aegis_hooks/aegis_guard.sh` | 49,622 B | `e3a0853b43e15c55585221d62ba8a44f69058919d7e1ae3764a7251a63461b43` |
| `tools/aegis_guard/tests/test_ports.py` | 69,378 B | `a6f144c7659930f1d220be47f4fdb6bb61e6edb4f2fa4b3bb83e9054f2732db1` |
| `tools/aegis_guard/tests/test_ports_native.py` | 36,002 B | `fe285036a92b2356205eb06bb57c2e9c00035d8972ec48ff26dd3de14e417bca` |

**Residuals.** (1) The sh ACL path reports a distinct typed error (spool creation) rather
than `line policy unreadable`; it is fail-closed and is recorded, not changed. (2) The
94-record portable matrix is UNRUN locally on Windows as stated; the WSL host matrix is
88/88. (3) When `RP_WINDOWS_HOST=1` the sh port's `cygpath` conversion is mandatory:
missing, failing or unchanged `cygpath`, or a failed tilde proof, is a typed
resolve error in code. No test removes `cygpath`, tests its absence, or makes
`tr`/`awk` missing or failing; the existing failure tests use a targeted fake
`cygpath` built from the real one (UNTESTED for absence). The current sh path
has no 8.3-shaped-component re-check; its proof is the tilde-branch short/long
round trip (see R3). A pure POSIX host takes neither the Windows expansion nor
that proof. WSL on NTFS **does** expose 8.3 aliases: the independent WSL
validator (comment 7703573456) measured 10 of 12 protected alias spellings
allowed by the sh port on DrvFs at 28fa649d and 045fa809, because the sh port
classifies WSL as POSIX; WSL/NTFS support is not claimed. (4) No issue was
created for the corrected #29 row; the owner's issue-creation permission is not
recorded.
(5) **`abc~1.txt` — shape-based over-deny removed; untested.** The shape
matcher that denied a real long name shaped like `abc~1.txt` is gone. The R3
contract passes a genuine long spelling through when the host proves it as a
short/long fixed point; it does not decide by spelling shape. No test checks
`abc~1.txt` (UNTESTED).
(6) **`command -v cygpath` host heuristic.** A non-Windows POSIX host that ships
a `cygpath` utility is classified `RP_WINDOWS_HOST=1` and takes the Windows
long-name branch for every path. The heuristic is bounded by the explicit
`OS=Windows_NT`, MINGW/MSYS/CYGWIN `uname` and the utility check. No test
constructs a POSIX host with a `cygpath` utility (UNTESTED).
(7) **Synthetic letter-tail evidence.** Windows does not deterministically generate
a letter-tail alias for a chosen file, so `test_8dot3_letter_tail_is_denied` maps
the hypothetical spellings through a fake `cygpath`. It exercises the expansion
path on those inputs, not a real NTFS letter-tail alias; no real letter-tail
alias test exists (UNTESTED). The real `~1` alias remains covered by
`test_8dot3_short_name_is_denied_by_both_ports`. The test's fake helper caused a
`TypeError` at 28fa649d; the 045fa809 repair head corrected the helper. No
execution of this test at 045fa809 is claimed by this document.
(8) **Windows host-port matrix.** The Windows `test_sh_vectors` run did not finish
locally (UNRUN); the Windows sh port is exercised by the 11-test native suite, and
the full 88-row host matrix is green on WSL.

### 11.7 Documentation corrections (2026-12-14)

Independent docs review 7703632635 (§5) enumerated 20 claims with no supporting
test. Each item below is either corrected in the text above or marked UNTESTED.
Locations use the review's original line references; G is
`tools/aegis_guard/README.md` and H is `tools/aegis_hooks/README.md`.
UNTESTED means no test in the tree at the 045fa809 repair head exercises the
stated behaviour.

1. **D:936-938 — "every path component" is expanded and proven unconditionally
   on both ports.** Corrected: sh expands only the deepest existing prefix (then
   appends the suffix); ps1 converts and proves existing components until the
   first missing one and appends the rest. No test covers a missing tail
   (UNTESTED).
2. **D:938-940 — fixed-point proof on both ports.** Corrected: ps1 proves each
   existing component with `GetShortPathNameW`/`GetLongPathNameW`; the sh
   short/long proof runs only when the converted spelling contains `~`. The ps1
   conversion/proof failure path is UNTESTED.
3. **D:942-943 — named long names `notes~2024.txt` and `build~final.txt`.**
   Corrected: only `archive~2024.txt` is tested (both ports); the two named
   examples are UNTESTED.
4. **D:407-408, 921-925 — a test covering missing/failing `awk` (exit 2 and
   127).** Corrected: no such test exists in the tree and the citations were
   removed. No test makes `tr` or `awk` missing or failing (UNTESTED).
5. **D:908-911, 1009-1012 — missing `cygpath` fails closed.** Corrected: the
   code fails closed for missing, failing or unchanged `cygpath`, but no test
   removes or omits `cygpath`; the existing failure tests use a targeted fake
   `cygpath` built from the real one (UNTESTED for absence).
6. **D:1013-1014 — WSL on NTFS does not expose 8.3 aliases.** Corrected: DrvFs
   does expose them. The independent WSL validator (comment 7703573456) measured
   10 of 12 protected alias spellings allowed by the sh port on DrvFs at
   28fa649d and 045fa809 because WSL is classified POSIX; WSL/NTFS support is
   not claimed.
7. **D:1016-1023 — accepted over-deny of a real 8.3-shaped long name.** Corrected:
   the shape matcher and that over-deny are gone; no test checks `abc~1.txt`
   (UNTESTED).
8. **D:1024-1029 — `cygpath` host heuristic on a POSIX host.** Corrected: the
   code still classifies on `command -v cygpath`; no test constructs a POSIX
   host with a `cygpath` utility (UNTESTED).
9. **D:1030-1034 — synthetic letter-tail aliases.** Corrected:
   `test_8dot3_letter_tail_is_denied` is synthetic through a fake `cygpath`; no
   real letter-tail alias test exists (UNTESTED). The helper `TypeError` at
   28fa649d was corrected at 045fa809.
10. **H:50 — "tested under `dash`".** Corrected: no test in the tree invokes
    `dash` by name, and no `dash` result is claimed.
11. **H:55-60 — "only the `realpath` fallback is covered by a wrapper test".**
    Corrected: no wrapper test selects the non-GNU `REALPATH_GNU=0` branch; the
    fake `realpath` wrappers satisfy the GNU `-e`/`-m` probes. The BSD/macOS
    fallbacks are UNTESTED.
12. **H:28-34, 194-196 — absent `pwsh` named failure and no PowerShell 5.1
    fallback.** Corrected: no test runs an absent `pwsh` or Windows PowerShell
    5.1; the version-gate tests cover only the 7.0-7.3 boundaries. Both are
    UNTESTED.
13. **H:80-82 — absent/null/empty `cwd` defaults to `--repo`; relative
    `cwd` resolves against the repo.** Corrected: a relative `cwd` is exercised
    by `test_backslash_cwd_components_are_normalized`; no test omits `cwd` or
    passes null/empty (UNTESTED).
14. **H:114-117 — registration fails with a named command-not-found error.**
    Corrected: this is host-launcher behaviour and no test in this tree exercises
    it (UNTESTED).
15. **H:213-216 — line-file snapshot/stale behaviour.** Corrected: no test edits
    the JSON policy or leaves a stale line file (UNTESTED).
16. **H:188-190 — native per-port write denials.** Corrected: already declared not
    in this delivery; UNTESTED.
17. **H:179-184 — custom policy `denied_paths` additions are not ported.**
    Corrected: the ports read no JSON; source-confirmed, and no port test loads a
    custom JSON policy (UNTESTED).
18. **G:180-181 — a bare `<name>` floor entry matches any path component.**
    Corrected: the current 13-entry floor has no bare entry and no test
    constructs one (UNTESTED).
19. **G:180-182 — any other floor form is a named error.** Corrected: only
    `**/a/b/c` is tested (`test_unsupported_floor_entry_blocks`), plus the
    missing-file test; empty, uppercase, interior-CR, unreadable-floor and other
    malformed forms are UNTESTED.
20. **G:95 — a new entry is enforced everywhere.** Corrected: the three layers
    read the same file and the current 13 entries are exercised; no test adds an
    entry and verifies all three, and the JSON guard accepts whitespace-free
    patterns the ports refuse. Adding an entry and proving all three layers is
    UNTESTED.
