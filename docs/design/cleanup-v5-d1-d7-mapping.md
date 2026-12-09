# Docker plan v2 decisions D1-D7 and how cleanup v5.1 resolves them

**Status:** mapping and evidence record for the v5.1 cleanup-permit revision on
draft #1329, including the comment-body half of R1 option C. It records the
owner's Docker/scratch plan v2 decisions from the 2026-12-09 review (monitor
comment 7560881823) and how this change resolves each. It grants no authority,
registers no hook and deletes no resource.

The implementation is [cleanup_guard.py](../../tools/resource_audit/cleanup_guard.py)
and [cleanup_hook.py](../../tools/resource_audit/cleanup_hook.py), documented in
[the resource_audit README](../../tools/resource_audit/README.md). The tests are
under [tools/resource_audit/tests](../../tools/resource_audit/tests). No live
Docker or Supabase call is made by this change or its tests.

| Decision | Plan v2 decision | How v5.1 resolves it | Evidence |
| --- | --- | --- | --- |
| D1 | Source library: use the external evidence ledger with one pointer. Consumer projects use their own state file. Preserve the existing lock and ownership protocol. | The permit-use ledger is an operational, append-only, hash-chained file at exactly `<checkout>/.aegis/cleanup-ledger.json`. Any `--ledger` that resolves to another file, or a canonical path whose target resolves outside the checkout, is denied; the guard and hook therefore cannot be moved to a fresh ledger to replay a permit. Reservation is serialized by an `O_CREAT|O_EXCL` lock file (`<ledger>.lock`): the replay check and the append both run while the lock is held, so a second process denies at the lock (or, after release, at the replay check) instead of racing the write. The Local resources section in `docs/project-state.md` stays the human cleanup ledger, and the source-library evidence ledger keeps its one pointer; the existing lock and ownership protocol is otherwise unchanged. | `resolve_checkout_ledger`, `ledger_lock`, `reserve_permit` and `read_ledger` in cleanup_guard.py; "One-use permit ledger" in the README; the containment, concurrent-lock and two-ledger-path tests in `test_cleanup_guard.py`. |
| D2 | Require an exception owner and review date. Expiry triggers review only; UNKNOWN resources stay retained. | The project-state template's label-only exceptions table now carries a required `Review date` column, and AGENTS.md requires the owner and review date for a label-only exception; the closeout reports both and treats a row missing its review date as UNKNOWN and retained. No code reads project-state, so this is a documented closeout check, not a machine gate. The permit `expiry` bounds execution authorization only: it never deletes, relabels or expires an exception, and an expired permit simply denies. `ALLOWED_STATUSES` is still only `owned`, so UNKNOWN is retained. | `Label-only exceptions` table in `project-orchestrator/references/project-state-template.md`; the label-only rule and cleanup-ledger list in AGENTS.md; `validate_permit` expiry check; `ALLOWED_STATUSES`. |
| D3 | Require all three labels on new volumes/networks where supported. A correctly named but unlabelable resource stays UNKNOWN. Document how identity survives same-name or same-path replacement; retain whenever identity cannot be proved. | All three labels (`aegis.project`, `aegis.item`, `aegis.owner`) are required for a deletable row, and volume rows classify exactly like containers. A volume's identity is its name plus labels and status; `replacement_errors` compares the identity hash between the pre-check read and the immediate pre-execution read and denies a changed volume. Network removal is not authorized (the hook scopes it, the guard still denies it), so networks are never touched here. **Scratch identity is deferred, not resolved:** the tool does not inventory scratch paths, prove their canonical containment or compare their identity before deletion; AGENTS.md states the manual/closeout obligation, and no code in this change enforces it. Scratch is retained whenever its identity cannot be proved. | `REQUIRED_LABELS`, `Resource.identity` and `replacement_errors` in cleanup_guard.py; `inventory_volume_replaced.json` and its test; "What v5.1 does not resolve" below. |
| D4 | Approve read-only inventory design, JSON output, prefix/item filters and fake-Docker fixture work in isolation. Defer live cleanup until a separate implementation review demonstrates F1-F11, same-name volume replacement, scratch path replacement and preservation of required evidence. | `inventory` and `audit` stay read-only and JSON. Permit v5.1 adds a **verified** issuer: at execution the guard and hook fetch the GitHub issue comment named by the permit (API `repos/<owner>/<repo>/issues/comments/<id>`), require the author to equal `issuer.login`, and require the comment's repository and HTML/issue URLs to be this project's `ModernNomad-98/Project-Aegis`; a missing, mismatched or unavailable fetch denies. Structural URL shape alone is no longer accepted. The fetched comment body must also contain exactly one canonical `AEGIS-CLEANUP-PERMIT` binding block naming the permit's `permit_id`, `target`, exact `resources` in the permit's order and `volumes`; a missing or empty body, a missing or duplicate block, a placeholder, an unparseable block and any mismatch deny before inventory. The block binds the comment to this exact operation but does not establish issuer identity separation: an allowlist of permitted issuers or a signed key remains the monitor's R1 decision. The one-use nonce, checkout binding and object-replacement check remain. Inventory tests inject a fake engine and fetcher; no test reaches Docker, Supabase or the network. Live cleanup remains deferred and unregistered, and this record claims no F1-F11 pass. | `verify_issuer`, `binding_errors`, `permit_binding_block` and `github_issuer_fetcher` in cleanup_guard.py; `IssuerVerificationCases`, `IssuerBindingCases` in `test_cleanup_guard.py` and `HookIssuerAndLedgerCases`, `HookIssuerBindingCases` in `test_cleanup_hook.py`; full `tools/resource_audit` suite; no registration. |
| D5 | Defer starter distribution to a separately reviewed re-pin. Keep it off the first beginner release's critical path. | No starter package file or pin is changed. The consumer re-pin stays a separate, later step after this draft merges, and this work stays off the first beginner release's critical path. | The change touches AGENTS.md's guard reference, the `.aegis` permit example and README, `tools/resource_audit`, its tests and this mapping; it changes no starter package file or pin. The PR body lists the re-pin as not in this change. |
| D6 | Select a unique Compose project per independent task/session, retaining the product prefix. Qualify fixed names separately. Reserve shared stacks for an explicit ownership handoff under the existing protocol. | Every target must match `<prefix>-<lane>[-<purpose>]`. `docker compose down` must name an explicit `--project-name` or `-p` and its resource list must equal the target inventory; a config/default or shared row denies. The guard never derives a Compose project from a directory or environment default. | `target_matches`; `_classify_compose`; `classify_resource` shared/default branch. |
| D7 | Retain completed but unmerged resources. Review at closeout or handoff; age alone grants no deletion authority. | A permit is execution authorization, not merge evidence, and is one-use. The guard has no age input and no path that turns age into deletion authority; the project-state cleanup ledger still requires the audit and merge evidence, so a completed-but-unmerged item retains its resources regardless of permit state. | The Local resources rule in AGENTS.md; `ai-closeout-reporter`; `Guard.run` has no age parameter. |

## What v5.1 does not resolve

- **Issuer identity separation remains the monitor's R1 decision.** The
  canonical comment-body binding proves that the fetched comment names this
  exact `permit_id`, target, resource list and volume policy, so a genuine
  comment cannot be reused for a different operation. It does not establish
  which accounts may issue a permit, and it verifies no signature: the
  verifier still trusts the permit's `issuer.login` as the authority when that
  account authored the comment. A permit file and a comment both controlled by
  the same untrusted account remain self-consistent. GitHub comment bodies are
  editable while the numeric comment ID is immutable; the binding is re-read at
  execution, but it binds the comment to the operation, not the operation to a
  separately trusted identity. Choosing and implementing an issuer allowlist or
  a signed key is the monitor's R1 decision; this change takes only the
  comment-body half (option C half).
- **Scratch identity is deferred.** The guard has no scratch inventory, canonical
  containment proof or scratch identity comparison. The AGENTS.md canonical-path
  rule remains a human and closeout obligation; no code in this change enforces
  it, and a scratch item whose identity cannot be proved is retained.
- Hook registration and `.claude/settings.json` remain the owner's path grant; this
  draft provides only the absolute-path example.
- Host execution of the hook is unverified. The checks in this change are local
  and fixture-based. The execution-time issuer fetch requires the host to reach
  `api.github.com`; offline execution denies by design.
- The one-use ledger is local and append-only with a hash chain. It detects an
  edited, reordered or removed row on the next read, but a user who can delete
  the whole file can reset it; the project cleanup ledger and the closeout
  review remain the independent record. A stale `.lock` file left by a crashed
  process denies until a human proves no cleanup is running and removes it; the
  guard never steals a lock automatically.
- The hook remains a command-text gate, not an operating-system sandbox. Its
  accepted bypass classes are listed in the resource_audit README.
- Network removal is not authorized by the guard, and CI discovery of the
  `tools/resource_audit` tests remains a separate follow-up.
