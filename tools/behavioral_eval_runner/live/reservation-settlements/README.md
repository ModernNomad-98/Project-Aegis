# Reservation settlement records

This folder holds the committed, owner-attested records that close a kept
reservation. It holds no record yet.

## What a hold is

Before a paid call, `eval-run.yml` and `eval-smoke.yml` set aside the most the
run could cost. If the run ends without proving what it spent, that reservation
stays outstanding. This is a hold. Every later run of either workflow subtracts
all holds from its limit. A later run's own state never replaces a hold.

Only an `ATTESTED` record here closes a hold early. No script, artifact edit or
workflow run does.

## Releasing a hold

1. **Find it.** The cut-short run's log says "the reservation remains
   outstanding". Open its `ber-shared-allowance-state` artifact, or
   `ber-shared-allowance-state-job-1` if only that one exists.
2. **Find the real cost.** Take the provider's usage or billing record for the
   run's time window and subtract what the run's cost ledger already counted.
   The ledger's `outstanding_reservations` list names the calls in flight and
   the most each could cost.
3. **Write `<run id>.json` in this folder.** Use `PENDING` while gathering
   evidence; a draft releases nothing. Set `ATTESTED` with the owner's statement.
   If the real cost cannot be shown, leave the hold, or record the most it could
   have been and say so under `limitations`.
4. **Merge it.** This path is protected, so the protected-file check fails by
   design and the merge needs the owner's line for the exact commit.

From the next run on, the hold is replaced by the stated cost, which stays
counted for good. A dataset that was refused on resume because that run left no
readable ledger can be resumed again.

## Record format

Every field is required and no other field is allowed.

| Field | Value |
| --- | --- |
| `schema` | `ber-reservation-settlement/1.0.0` |
| `status` | `PENDING` or `ATTESTED` |
| `workflow` | `eval-run.yml` or `eval-smoke.yml` |
| `run_id` | The GitHub run id, as a string |
| `state_identity` | `identity` from the state file |
| `state_status` | `status` from the state file: `RESERVED` or `CANCELLED` |
| `held_cents` | `outstanding_reservations_cents` from the state file, above 0 |
| `uncounted_spend_cents` | Real cost not already counted in a ledger, smoke proof or registered run, from 0 to `held_cents` |
| `evidence_ref` | Where the cost evidence is; may be empty while `PENDING` |
| `attested_by`, `attested_on`, `attestation_ref` | The owner's statement; empty strings while `PENDING` |
| `limitations` | A list of strings; may be empty |

**Copy the state fields exactly.** An invalid record, two records for one run,
or an `ATTESTED` record that does not match its listed state makes both
workflows refuse every run until a second protected merge corrects it.

## Limits

- A hold that nobody settles still lapses when its state artifact expires: 90
  days for a trial, 14 for a smoke. A missing state reads as zero. A committed
  record does not lapse.
- While anything is held or a settled cost above zero is counted, job 2 of a
  two-job trial refuses if job 1 ran a case, because job 1's state records the
  reduced limit. A new dispatch continues from job 1's results.
