# Automatic revision enforcement — implementation record and plan

**Authority:** MONITOR 7746478850 (owner order of 2026-12-15) and linked
MONITOR records 7742445271, 7742581361, 7742766606.
**Worktree:** `rev-enf-impl-20261215`, base
`ca2502525ac3f5d5894c82cb56dbc161851570ae`.
**Status:** R1 framework implementation committed locally (e7872c44) and R2
review-response/integration changes in progress; not merged, not pushed, no
host live-proven, no host hook installed. Independent conformance and
host-runtime review are in progress.

## The enforcement build's own count

| Field | Value |
| --- | --- |
| Stable key | `aegis-automatic-revision-enforcement` |
| Kind | `work` |
| Count at R1 | 1 (`e7872c44b0e11585d6c92c0e3867d97b24197dca`) |
| Count at R2 | 2 (review-response changes: session binding, preflight ordering, seed call-hash/expiry provenance, proof-check evidence, executable subprocess-supervisor adapter, contract consistency; plus integration follow-ups in this revision) |
| Next action | independent review/conformance findings and any counted follow-up revision |

The host operator imports verified counts with the operator CLI; this file is
the build's own record, not a substitute for the host-owned store. The seed is
`aegis-automatic-revision-enforcement-seed.json` in this directory. A future
revision of this deliverable is a counted revision through the supervisor; the
count is never reset or renumbered.

## Plan (R1 and integration)

1. **Shared rule.** Put the owner's revision-enforcement rule in `AGENTS.md`
   (canonical text in `tools/aegis_revision/shared-rule.md`). Preserve every
   existing round, candidate, plan-audit and time limit; add no approval loop.
2. **Core state machine.** `tools/aegis_revision`:
   - activation reserves one count atomically under `BEGIN IMMEDIATE` across
     sessions/branches/worktrees/clones (one state store per canonical
     project, outside every checkout);
   - delivery is the only start gate, checked again for existing agents, queued
     work and cold resume;
   - reassignment transfers only an unstarted permit; no count change;
   - revision 5 for work requires one delivered one-shot help request; 6/7
     require a verified scoped ruling; 7 is final; plan 4→5 requires a verified
     reopen ruling and plan 5 is final; strict stops above 4; spec frozen;
   - missing/expired/unproven host, missing state, malformed state and every
     error fail closed; denial consumes no count; allowed reservation is never
     rolled back;
   - immutable log/audit/rulings, lineage triggers, outcome reconciliation and
     revoke/drain.
3. **Host contract and adapters.** `tools/aegis_revision/CONTRACT.md` fixes
   the event/decision shape, the full host binding (host runtime version,
   adapter version+digest, launch configuration digest, route), covered routes,
   operator vs agent-callable separation and proof bootstrap. The
   agent-callable hook cannot register proof, import counts, record outcomes or
   verify host-mode rulings. DSH 0.2.2-rc.5 is UNVERIFIED / NOT INSTALLED; no
   host route is live-proven.
4. **Proof.** Reference proof harness drives the real guard and real hook
   (restart and concurrent duplicate checks run in separate processes). It is
   explicitly `live_proof: false` and registration rejects it. Real hosts
   require independent live proof for the exact route bindings: denied 5→6 and
   7→8 with zero starts, positive control, restart, concurrent duplicates with
   one start, missing guard/state denial, plan reopen/stop and one-shot help.
5. **Installation, upgrades, standalone skills.** Repository-local
   `install`/`upgrade`/`doctor` writes the rule block, policy, manifest and a
   guard copy only inside the target repository; it creates no state and no
   hook. A host must use a host-owned digest-pinned guard/config copy. The
   standalone `automatic-revision-enforcement` skill and starter/upgrade
   documentation are the remaining integration step after R1 review.
6. **Conformance.** Independent tester derives cases from the MONITOR text and
   the contract, not from the implementation tests. Findings are fixed as
   counted revisions with tests.
7. **No global install or authority change.** No global host install, no
   protected-path/gate/publication/merge change, no #1352 post.

## Verification commands (R1)

```text
python -B -m unittest discover -s tools/aegis_revision/tests -p "test_*.py" -v
python -B -m tools.aegis_revision proof --out <temp-proof.json>
```

R1 evidence: local suite ran 50 tests, all passing; reference proof overall
pass with ten checks true and `live_proof: false`. R2 runs the expanded suite
(adapter plus session/preflight/seed tests) and the reference proof adds the
resume/reassignment check.

## Not checked / not claimed

- No actual host runtime (including DSH) has been live-proven or installed.
- Starter-package pin update and standalone skill packaging are not in R1;
  they are follow-up work and must not be claimed until committed and tested.
- Consumer host wiring is operator work and remains unverified.
- Same-OS-user operator/agent separation needs host ACL/credential controls
  outside this repository.
