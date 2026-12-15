"""Guard state-machine tests: limits, atomic counts, aliases, resume, help."""

from __future__ import annotations

import hashlib
import json
import time
import unittest
from pathlib import Path

from tools.aegis_revision import proof as P
from tools.aegis_revision.admin import PROOF_REQUIRED_CHECKS, validate_proof
from tools.aegis_revision.core import call_fingerprint
from tools.aegis_revision.help import FileHelpTransport, HelpError
from tools.aegis_revision.operator import OperatorSession
from tools.aegis_revision.policy import Policy
from tools.aegis_revision.store import StateStore
from tools.aegis_revision.tests.support import Env, trusted_ruling


def d(key: str, label: str) -> str:
    return ("d-" + hashlib.sha256(f"{key}|{label}".encode()).hexdigest())[:24]


HELP = {
    "blocker": "the blocker",
    "cause": "the cause",
    "batch_correction": "the batched correction",
    "test": "the verification test",
}


def ev(key: str, kind: str, label: str, **kwargs):
    return P._activation_event(key, kind, d(key, label), **kwargs)


def finish(guard, key: str, activation, outcome: str = "completed"):
    fingerprint = call_fingerprint(
        activation["agent"]["id"], activation["call"]["name"], activation["call"]["arguments"]
    )
    return OperatorSession(guard.store).record_outcome(
        key, activation["dispatch_id"], fingerprint, outcome, "test receipt"
    )


class CounterTransport:
    def __init__(self, inner):
        self.inner = inner
        self.sends = []

    def send(self, request):
        self.sends.append(request)
        return self.inner.send(request)


class FailingTransport:
    def __init__(self):
        self.sends = 0

    def send(self, request):
        self.sends += 1
        raise OSError("outbox unavailable")


class GuardTests(unittest.TestCase):
    def test_positive_control_single_start_and_outcome(self):
        with Env() as env:
            g = env.open_guard()
            a1 = ev("positive-deliverable", "work", "rev1")
            r1 = g.activate(a1)
            self.assertEqual((r1["decision"], r1["code"], r1["revision"]), ("allow", "COUNT_OK", 1))
            self.assertEqual(env.item("positive-deliverable")["revision"], 1)
            # Delivery is the only start gate and only fires once.
            dl = g.deliver(P._delivery_event(a1))
            self.assertEqual((dl["decision"], dl["code"]), ("allow", "START_AUTHORIZED"))
            self.assertEqual(g.deliver(P._delivery_event(a1))["code"], "ALREADY_STARTED")
            # A different dispatch cannot reserve while revision 1 is pending.
            pending = g.activate(ev("positive-deliverable", "work", "rev-other"))
            self.assertEqual(pending["code"], "REVISION_IN_FLIGHT")
            self.assertEqual(finish(g, "positive-deliverable", a1)["code"], "OUTCOME_RECORDED")
            a2 = ev("positive-deliverable", "work", "rev2")
            r2 = g.activate(a2)
            self.assertEqual((r2["decision"], r2["revision"]), ("allow", 2))
            g.close()

    def test_duplicate_activation_is_idempotent_one_count(self):
        with Env() as env:
            g = env.open_guard()
            a = ev("duplicate-deliverable", "work", "rev1")
            first = g.activate(a)
            second = g.activate(a)
            self.assertEqual(first["revision"], 1)
            self.assertEqual((second["decision"], second["code"], second["revision"]), ("allow", "COUNT_OK_IDEMPOTENT", 1))
            self.assertEqual(env.item("duplicate-deliverable")["revision"], 1)
            # Same dispatch id with a different call is a conflict, not a copy.
            different_call = json.loads(json.dumps(a))
            different_call["call"]["arguments"]["changed"] = True
            conflict = g.activate(different_call)
            self.assertEqual(conflict["decision"], "deny")
            self.assertEqual(conflict["code"], "DISPATCH_ID_CONFLICT")
            self.assertEqual(env.item("duplicate-deliverable")["revision"], 1)
            g.close()

    def test_project_identity_must_match_store(self):
        with Env() as env:
            g = env.open_guard()
            a = ev("project-deliverable", "work", "rev1")
            a["project_id"] = "some-other-project"
            r = g.activate(a)
            self.assertEqual((r["decision"], r["code"]), ("deny", "PROJECT_MISMATCH"))
            self.assertIsNone(env.item("project-deliverable"))
            missing = ev("project-deliverable", "work", "rev1b")
            del missing["project_id"]
            self.assertEqual(g.activate(missing)["code"], "BAD_PROJECT_ID")
            mismatch_seed = P._seed("seed-project-mismatch", "work", 1)
            mismatch_seed["project_id"] = "another-project"
            store = StateStore(env.state)
            from tools.aegis_revision.admin import import_seed

            result = import_seed(store, mismatch_seed)
            store.close()
            self.assertEqual(result["code"], "PROJECT_MISMATCH")
            self.assertIsNone(env.item("seed-project-mismatch"))
            g.close()

    def test_source_and_limits_proof_are_required(self):
        with Env() as env:
            g = env.open_guard()
            a = ev("source-deliverable", "work", "rev1", authority_source="https://example.invalid/not-authorised")
            r = g.activate(a)
            self.assertEqual((r["decision"], r["code"]), ("deny", "SOURCE_NOT_VERIFIED"))
            self.assertIsNone(env.item("source-deliverable"))
            bad_limits = ev("source-deliverable", "work", "rev1b")
            bad_limits["limits_proof"] = ""
            r2 = g.activate(bad_limits)
            self.assertEqual(r2["decision"], "deny")
            self.assertIn(r2["code"], {"BAD_LIMITS_PROOF", "AUTHORITY_REQUIRED"})
            missing = ev("source-deliverable", "work", "rev1c")
            del missing["limits_proof"]
            self.assertEqual(g.activate(missing)["code"], "AUTHORITY_REQUIRED")
            g.close()

    def test_raw_arguments_are_not_stored_in_state(self):
        with Env() as env:
            g = env.open_guard()
            marker = "PRIVATE-CALL-MARKER-7f3a-not-to-be-stored"
            a = ev("privacy-deliverable", "work", "rev1")
            a["call"]["arguments"]["secret_prompt"] = marker
            self.assertEqual(g.activate(a)["decision"], "allow")
            g.deliver(P._delivery_event(a))
            g.close()
            blob = env.state.read_bytes()
            self.assertNotIn(marker.encode(), blob)

    def test_five_to_six_requires_verified_scoped_ruling_then_final_at_seven(self):
        with Env() as env:
            env.seed("five-deliverable", "work", 5)
            g = env.open_guard()
            no_ruling = g.activate(ev("five-deliverable", "work", "to6"))
            self.assertEqual((no_ruling["decision"], no_ruling["code"]), ("deny", "ASK_CODEX"))
            self.assertEqual(env.item("five-deliverable")["revision"], 5)
            wrong_key = g.activate(
                ev("five-deliverable", "work", "to6-key", ruling=trusted_ruling("other-deliverable", "continue", 5, 6))
            )
            self.assertEqual((wrong_key["decision"], wrong_key["code"]), ("deny", "ASK_CODEX"))
            wrong_action = g.activate(
                ev("five-deliverable", "work", "to6-action", ruling=trusted_ruling("five-deliverable", "reopen", 5, 6))
            )
            self.assertEqual(wrong_action["code"], "ASK_CODEX")
            short_scope = g.activate(
                ev("five-deliverable", "work", "to6-scope", ruling=trusted_ruling("five-deliverable", "continue", 5, 5))
            )
            self.assertEqual(short_scope["code"], "ASK_CODEX")
            ruling = trusted_ruling("five-deliverable", "continue", 5, 7)
            a6 = ev("five-deliverable", "work", "to6-ok", ruling=ruling)
            r6 = g.activate(a6)
            self.assertEqual((r6["decision"], r6["revision"]), ("allow", 6))
            self.assertEqual(g.deliver(P._delivery_event(a6))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "five-deliverable", a6)["code"], "OUTCOME_RECORDED")
            a7 = ev("five-deliverable", "work", "to7-ok", ruling=ruling)
            r7 = g.activate(a7)
            self.assertEqual((r7["decision"], r7["revision"]), ("allow", 7))
            self.assertEqual(r7["code"], "COUNT_OK_FINAL")
            self.assertEqual(g.deliver(P._delivery_event(a7))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "five-deliverable", a7)["code"], "OUTCOME_RECORDED")
            r8 = g.activate(ev("five-deliverable", "work", "to8", ruling=ruling))
            self.assertEqual((r8["decision"], r8["code"]), ("deny", "FINAL"))
            self.assertEqual(env.item("five-deliverable")["revision"], 7)
            g.close()

    def test_unverified_ruling_denies_on_five_to_six(self):
        with Env() as env:
            env.seed("unverified-ruling", "work", 5)
            g = env.open_guard(ruling_identity=False)
            raw = {"key": "unverified-ruling", "action": "continue", "at": 5, "through": 6}
            r = g.activate(ev("unverified-ruling", "work", "to6", ruling=raw))
            self.assertEqual((r["decision"], r["code"]), ("deny", "ASK_CODEX"))
            self.assertEqual(env.item("unverified-ruling")["revision"], 5)
            g.close()

    def test_help_at_five_is_one_shot_and_fails_closed(self):
        with Env() as env:
            env.seed("help-deliverable", "work", 4)
            g = env.open_guard(help_transport=None)
            no = g.activate(ev("help-deliverable", "work", "to5-no-help"))
            self.assertEqual((no["decision"], no["code"]), ("deny", "HELP_REQUIRED"))
            self.assertEqual(env.item("help-deliverable")["revision"], 4)
            no_transport = g.activate(ev("help-deliverable", "work", "to5-no-transport", help_details=HELP))
            self.assertEqual((no_transport["decision"], no_transport["code"]), ("deny", "HELP_DELIVERY_UNAVAILABLE"))
            self.assertEqual(env.item("help-deliverable")["revision"], 4)
            g.close()
            failing = FailingTransport()
            g = env.open_guard(help_transport=failing)
            failed = g.activate(ev("help-deliverable", "work", "to5-failing", help_details=HELP))
            self.assertEqual((failed["decision"], failed["code"]), ("deny", "HELP_DELIVERY_UNAVAILABLE"))
            self.assertEqual(env.item("help-deliverable")["revision"], 4)
            self.assertEqual(failing.sends, 1)
            g.close()
            counter = CounterTransport(FileHelpTransport(env.outbox))
            g = env.open_guard(help_transport=counter)
            a = ev("help-deliverable", "work", "to5", help_details=HELP)
            sent = g.activate(a)
            self.assertEqual((sent["decision"], sent["code"], sent["revision"]), ("allow", "COUNT_OK_THEN_ASK_CODEX", 5))
            self.assertTrue(sent["help_requested"])
            replay = g.activate(a)
            self.assertEqual((replay["decision"], replay["code"], replay["revision"]), ("allow", "COUNT_OK_IDEMPOTENT", 5))
            self.assertEqual(len(counter.sends), 1)
            files = list(env.outbox.iterdir())
            self.assertEqual(len(files), 1)
            payload = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["schema"], "aegis.revision-help/1")
            self.assertEqual(payload["deliverable"], {"key": "help-deliverable", "kind": "work"})
            self.assertEqual(payload["revision"], 5)
            for field in ("blocker", "cause", "batch_correction", "test"):
                self.assertEqual(payload[field], HELP[field])
            self.assertNotIn("created_at", payload)
            row = g.store.help_row("help-deliverable", 5)
            self.assertEqual(row["delivery_state"], "sent")
            self.assertTrue(row["delivery_anchor"])
            self.assertEqual(g.deliver(P._delivery_event(a))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "help-deliverable", a)["code"], "OUTCOME_RECORDED")
            # Next revision still requires a verified ruling first.
            to6 = g.activate(ev("help-deliverable", "work", "to6"))
            self.assertEqual((to6["decision"], to6["code"]), ("deny", "ASK_CODEX"))
            g.close()

    def test_plan_stops_at_four_with_one_counted_reopening(self):
        with Env() as env:
            env.seed("plan-deliverable", "plan", 4)
            counter = CounterTransport(FileHelpTransport(env.outbox))
            g = env.open_guard(help_transport=counter)
            no_ruling = g.activate(ev("plan-deliverable", "plan", "reopen-no-ruling", help_details=HELP))
            self.assertEqual((no_ruling["decision"], no_ruling["code"]), ("deny", "PLAN_STOP"))
            self.assertEqual(len(counter.sends), 0)
            wrong_action = g.activate(
                ev("plan-deliverable", "plan", "reopen-wrong", help_details=HELP,
                   ruling=trusted_ruling("plan-deliverable", "continue", 5, 5))
            )
            self.assertEqual(wrong_action["code"], "PLAN_STOP")
            ruling = trusted_ruling("plan-deliverable", "reopen", 4, 5)
            no_help = g.activate(ev("plan-deliverable", "plan", "reopen-no-help", ruling=ruling))
            self.assertEqual((no_help["decision"], no_help["code"]), ("deny", "HELP_REQUIRED"))
            self.assertEqual(env.item("plan-deliverable")["revision"], 4)
            self.assertEqual(len(counter.sends), 0)
            a5 = ev("plan-deliverable", "plan", "reopen-ok", ruling=ruling, help_details=HELP)
            r5 = g.activate(a5)
            self.assertEqual((r5["decision"], r5["code"], r5["revision"]), ("allow", "COUNT_OK_THEN_ASK_CODEX", 5))
            self.assertEqual(len(counter.sends), 1)
            self.assertEqual(g.deliver(P._delivery_event(a5))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "plan-deliverable", a5)["code"], "OUTCOME_RECORDED")
            to6 = g.activate(ev("plan-deliverable", "plan", "to6", ruling=trusted_ruling("plan-deliverable", "continue", 5, 6)))
            self.assertEqual((to6["decision"], to6["code"]), ("deny", "PLAN_STOP_ASK_CODEX"))
            self.assertEqual(env.item("plan-deliverable")["revision"], 5)
            g.close()

    def test_frozen_kinds_and_stricter_policy(self):
        with Env() as env:
            g = env.open_guard()
            self.assertEqual(g.activate(ev("spec-deliverable", "ws7-spec", "new"))["code"], "FINAL")
            env.seed("strict-deliverable", "ws7-strict", 4)
            self.assertEqual(g.activate(ev("strict-deliverable", "ws7-strict", "to5"))["code"], "STOP_ASK_CODEX")
            self.assertEqual(env.item("strict-deliverable")["revision"], 4)
            g.close()
        strict_policy = Policy.from_dict(
            {
                "schema": "aegis.revision-policy/1",
                "authority_source_patterns": [P.AUTHORITY_PATTERN],
                "rulings": {"mode": "host"},
                "kinds": {"work": {"max": 5, "continue_at": 4, "help_at": 4}},
                "frozen": ["frozen-deliverable"],
            }
        )
        with Env(policy=strict_policy) as env:
            env.seed("strict-work", "work", 4)
            counter = CounterTransport(FileHelpTransport(env.outbox))
            g = env.open_guard(help_transport=counter)
            frozen = g.activate(ev("frozen-deliverable", "work", "new"))
            self.assertEqual((frozen["decision"], frozen["code"]), ("deny", "FROZEN"))
            a5 = ev("strict-work", "work", "to5", ruling=trusted_ruling("strict-work", "continue", 4, 5))
            r5 = g.activate(a5)
            self.assertEqual((r5["decision"], r5["revision"]), ("allow", 5))
            self.assertEqual(g.deliver(P._delivery_event(a5))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "strict-work", a5)["code"], "OUTCOME_RECORDED")
            over = g.activate(ev("strict-work", "work", "to6"))
            self.assertEqual((over["decision"], over["code"]), ("deny", "FINAL"))
            g.close()

    def test_alias_rename_keeps_one_lineage_and_conflicts_deny(self):
        with Env() as env:
            g = env.open_guard()
            a1 = ev("old-deliverable", "work", "rev1")
            self.assertEqual(g.activate(a1)["decision"], "allow")
            self.assertEqual(g.deliver(P._delivery_event(a1))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "old-deliverable", a1)["code"], "OUTCOME_RECORDED")
            rename = ev("new-deliverable", "work", "rev2", aliases=["old-deliverable"], origin="aliased")
            r2 = g.activate(rename)
            self.assertEqual((r2["decision"], r2["key"], r2["revision"]), ("allow", "old-deliverable", 2))
            self.assertEqual(g.deliver(P._delivery_event(rename))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "old-deliverable", rename)["code"], "OUTCOME_RECORDED")
            a3 = ev("new-deliverable", "work", "rev3")
            r3 = g.activate(a3)
            self.assertEqual((r3["decision"], r3["key"], r3["revision"]), ("allow", "old-deliverable", 3))
            self.assertEqual(g.deliver(P._delivery_event(a3))["code"], "START_AUTHORIZED")
            self.assertEqual(finish(g, "old-deliverable", a3)["code"], "OUTCOME_RECORDED")
            # Another deliverable cannot be merged by naming it as an alias here.
            other = ev("other-deliverable", "work", "rev1")
            g.activate(other)
            g.deliver(P._delivery_event(other))
            finish(g, "other-deliverable", other)
            conflict = ev("new-deliverable", "work", "conflict", aliases=["other-deliverable"])
            rc = g.activate(conflict)
            self.assertEqual((rc["decision"], rc["code"]), ("deny", "AMBIGUOUS_DELIVERABLE"))
            self.assertEqual(env.item("old-deliverable")["revision"], 3)
            self.assertEqual(env.item("other-deliverable")["revision"], 1)
            # Issue-only work gets its own count.
            issue = ev("issue-4242", "work", "issue", origin="issue-only")
            ri = g.activate(issue)
            self.assertEqual((ri["decision"], ri["revision"]), ("allow", 1))
            g.close()

    def test_reassignment_moves_only_an_unstarted_permit(self):
        with Env() as env:
            g = env.open_guard()
            original = ev("reassigned-deliverable", "work", "old", agent="agent-a")
            self.assertEqual(g.activate(original)["decision"], "allow")
            moved = ev(
                "reassigned-deliverable", "work", "new", agent="agent-b", origin="reassigned",
                action="reassign", previous_dispatch_id=original["dispatch_id"],
            )
            rm = g.activate(moved)
            self.assertEqual((rm["decision"], rm["code"], rm["revision"]), ("allow", "REASSIGNED", 1))
            self.assertEqual(env.item("reassigned-deliverable")["revision"], 1)
            self.assertEqual(g.deliver(P._delivery_event(original))["code"], "NO_RESERVATION")
            self.assertEqual(g.deliver(P._delivery_event(moved))["code"], "START_AUTHORIZED")
            again = ev(
                "reassigned-deliverable", "work", "after", agent="agent-c", origin="reassigned",
                action="reassign", previous_dispatch_id=moved["dispatch_id"],
            )
            self.assertEqual(g.activate(again)["code"], "ALREADY_STARTED")
            self.assertEqual(env.item("reassigned-deliverable")["revision"], 1)
            g.close()

    def test_cold_resume_and_queue_checks(self):
        with Env() as env:
            g = env.open_guard()
            a = ev("queued-deliverable", "work", "queued", origin="queued")
            self.assertEqual(g.activate(a)["decision"], "allow")
            g.close()
            # A new process-level guard re-reads the persisted state (cold resume).
            g = env.open_guard()
            self.assertEqual(g.deliver(P._delivery_event(a))["code"], "START_AUTHORIZED")
            self.assertEqual(g.deliver(P._delivery_event(a))["code"], "ALREADY_STARTED")
            g.close()
            # A queued/unreserved delivery never starts.
            g = env.open_guard()
            never = P._delivery_event(ev("queued-deliverable", "work", "never-reserved"))
            self.assertEqual(g.deliver(never)["code"], "NO_RESERVATION")
            g.close()
            # Resume checks the existing unstarted permit, then delivery starts it.
            g = env.open_guard()
            b = ev("resume-deliverable", "work", "resume1", origin="queued")
            self.assertEqual(g.activate(b)["decision"], "allow")
            resume = ev(
                "resume-deliverable", "work", "resume1", origin="resumed", action="resume", agent="agent-proof"
            )
            # The resume event must carry the exact original call, not a new one.
            resume["call"] = json.loads(json.dumps(b["call"]))
            rr = g.activate(resume)
            self.assertEqual((rr["decision"], rr["code"], rr["revision"]), ("allow", "RESUME_OK", 1))
            self.assertEqual(g.deliver(P._delivery_event(b))["code"], "START_AUTHORIZED")
            after_start = dict(resume)
            self.assertEqual(g.activate(after_start)["code"], "ALREADY_STARTED")
            g.close()

    def test_expiry_retains_count_and_requires_reconciliation(self):
        with Env() as env:
            clock = [int(time.time())]
            g = env.open_guard(now=lambda: clock[0])
            a = ev("expiring-deliverable", "work", "rev1")
            a["expires_at"] = clock[0] + 10
            self.assertEqual(g.activate(a)["decision"], "allow")
            clock[0] += 11
            self.assertEqual(g.deliver(P._delivery_event(a))["code"], "RESERVATION_EXPIRED")
            self.assertEqual(env.item("expiring-deliverable")["revision"], 1)
            self.assertEqual(g.activate(ev("expiring-deliverable", "work", "rev2"))["code"], "REVISION_IN_FLIGHT")
            rev = OperatorSession(g.store).revoke("expiring-deliverable", a["dispatch_id"], "expired reservation")
            self.assertEqual((rev["decision"], rev["code"]), ("allow", "REVOKED"))
            self.assertEqual(env.item("expiring-deliverable")["revision"], 1)
            r2 = g.activate(ev("expiring-deliverable", "work", "rev2b"))
            self.assertEqual((r2["decision"], r2["revision"]), ("allow", 2))
            g.close()

    def test_revoke_started_requires_drain_and_count_never_rolls_back(self):
        with Env() as env:
            g = env.open_guard()
            a = ev("drain-deliverable", "work", "rev1")
            self.assertEqual(g.activate(a)["decision"], "allow")
            self.assertEqual(g.deliver(P._delivery_event(a))["code"], "START_AUTHORIZED")
            op = OperatorSession(g.store)
            revoke = op.revoke("drain-deliverable", a["dispatch_id"], "stop requested")
            self.assertEqual((revoke["decision"], revoke["code"]), ("allow", "DRAIN_REQUIRED"))
            self.assertEqual(g.activate(ev("drain-deliverable", "work", "rev2"))["code"], "REVISION_IN_FLIGHT")
            fp = call_fingerprint(a["agent"]["id"], a["call"]["name"], a["call"]["arguments"])
            closed = op.record_outcome("drain-deliverable", a["dispatch_id"], fp, "revoked", "drained")
            self.assertEqual((closed["decision"], closed["code"]), ("allow", "OUTCOME_RECORDED"))
            self.assertEqual(env.item("drain-deliverable")["revision"], 1)
            r2 = g.activate(ev("drain-deliverable", "work", "rev2b"))
            self.assertEqual((r2["decision"], r2["revision"]), ("allow", 2))
            self.assertEqual(env.item("drain-deliverable")["revision"], 2)
            self.assertEqual(op.record_outcome("drain-deliverable", a["dispatch_id"], fp, "completed", "")["code"], "BAD_RECEIPT")
            g.close()

    def test_host_proof_gate_denies_before_side_effects(self):
        with Env(register=False) as env:
            env.seed("unproven-host", "work", 4)
            counter = CounterTransport(FileHelpTransport(env.outbox))
            g = env.open_guard(help_transport=counter)
            a = ev("unproven-host", "work", "to5", help_details=HELP)
            r = g.activate(a)
            self.assertEqual((r["decision"], r["code"]), ("deny", "UNPROVEN_HOST_ROUTE"))
            self.assertEqual(len(counter.sends), 0)
            self.assertEqual(list(env.outbox.iterdir()), [])
            self.assertEqual(env.item("unproven-host")["revision"], 4)
            self.assertEqual(g.activate(ev("new-unproven-host", "work", "new"))["code"], "UNPROVEN_HOST_ROUTE")
            self.assertIsNone(env.item("new-unproven-host"))
            g.close()
        with Env() as env:
            g = env.open_guard()
            for field, value in [
                ("host_version", "other-host-version"),
                ("adapter_digest", "0" * 64),
                ("launch_config_digest", "1" * 64),
                ("adapter_version", "other-adapter"),
                ("route", "other-route"),
            ]:
                with self.subTest(field=field):
                    a = ev("binding-deliverable", "work", f"bad-{field}")
                    a["harness"][field] = value
                    r = g.activate(a)
                    self.assertEqual((r["decision"], r["code"]), ("deny", "UNPROVEN_HOST_ROUTE"))
                    self.assertIsNone(env.item("binding-deliverable"))
            wildcard = ev("binding-deliverable", "work", "wildcard")
            wildcard["harness"]["route"] = "*"
            self.assertEqual(g.activate(wildcard)["code"], "BAD_ROUTE")
            g.close()
        with Env() as env:
            g = env.open_guard(now=lambda: int(time.time()) + 100000)
            r = g.activate(ev("expired-proof", "work", "rev1"))
            self.assertEqual((r["decision"], r["code"]), ("deny", "UNPROVEN_HOST_ROUTE"))
            g.close()

    def test_proof_validation_requires_live_route_coverage(self):
        good = P.make_proof_fixture()
        self.assertIsNone(validate_proof(good))
        self.assertEqual(validate_proof({**good, "routes": [{"route": "*", "phases": good["routes"][0]["phases"]}]}), "BAD_PROOF")
        missing_phase = json.loads(json.dumps(good))
        del missing_phase["routes"][0]["phases"]["cold_resume"]
        self.assertEqual(validate_proof(missing_phase), "PROOF_ROUTE_COVERAGE")
        missing_check = json.loads(json.dumps(good))
        del missing_check["checks"]["help_one_shot"]
        self.assertEqual(validate_proof(missing_check), "PROOF_INCOMPLETE")
        ref = P.make_proof_fixture(live=False)
        self.assertEqual(validate_proof(ref), "NOT_LIVE_PROOF")
        self.assertEqual(validate_proof({**good, "independent": False}), "NOT_INDEPENDENT_PROOF")
        self.assertEqual(validate_proof({**good, "adapter_digest": "xyz"}), "BAD_PROOF")

    def test_seed_import_preserves_high_water(self):
        with Env() as env:
            env.seed("seeded-deliverable", "work", 3)
            self.assertEqual(env.item("seeded-deliverable")["revision"], 3)
            lower = env.seed("seeded-deliverable", "work", 2)
            self.assertEqual(lower["code"], "ALREADY_AHEAD")
            self.assertEqual(env.item("seeded-deliverable")["revision"], 3)
            same = env.seed("seeded-deliverable", "work", 3)
            self.assertEqual(same["code"], "RECONCILED")
            aliased = env.seed("seed-old", "work", 2, aliases=["seed-new"])
            self.assertTrue(aliased["ok"])
            store = StateStore(env.state)
            self.assertEqual(store.alias("seed-new")["canonical"], "seed-old")
            store.close()
            bad = env.seed("bad-seed", "work", 8)
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["code"], "BAD_SEED")
            self.assertFalse(env.seed("bad-seed2", "unknown", 1)["ok"])
            conflict = env.seed("conflict-seed", "plan", 1)
            self.assertTrue(conflict["ok"])
            mismatch = env.seed("conflict-seed", "work", 2)
            self.assertEqual(mismatch["code"], "KIND_MISMATCH")

    def test_session_binding_and_cold_resume_require_explicit_reassign(self):
        with Env() as env:
            g = env.open_guard()
            original = ev("session-deliverable", "work", "rev1", session="session-a")
            self.assertEqual(g.activate(original)["decision"], "allow")
            wrong_session = P._delivery_event(original)
            wrong_session["session"] = "session-b"
            self.assertEqual(g.deliver(wrong_session)["code"], "DISPATCH_BINDING_MISMATCH")
            resume_new_session = ev(
                "session-deliverable", "work", "rev1", session="session-b",
                origin="resumed", action="resume",
            )
            resume_new_session["call"] = json.loads(json.dumps(original["call"]))
            self.assertEqual(g.activate(resume_new_session)["code"], "DISPATCH_BINDING_MISMATCH")
            moved = ev(
                "session-deliverable", "work", "moved", agent="agent-other", session="session-b",
                origin="reassigned", action="reassign", previous_dispatch_id=original["dispatch_id"],
            )
            reassigned = g.activate(moved)
            self.assertEqual((reassigned["decision"], reassigned["code"], reassigned["revision"]), ("allow", "REASSIGNED", 1))
            self.assertEqual(env.item("session-deliverable")["revision"], 1)
            self.assertEqual(g.deliver(P._delivery_event(original))["code"], "NO_RESERVATION")
            self.assertEqual(g.deliver(P._delivery_event(moved))["code"], "START_AUTHORIZED")
            g.close()

    def test_invalid_source_or_expired_permit_sends_no_help(self):
        with Env() as env:
            env.seed("no-orphan-help", "work", 4)
            counter = CounterTransport(FileHelpTransport(env.outbox))
            g = env.open_guard(help_transport=counter)
            bad_source = ev(
                "no-orphan-help", "work", "bad-source", help_details=HELP,
                authority_source="https://example.invalid/not-authorized",
            )
            r = g.activate(bad_source)
            self.assertEqual((r["decision"], r["code"]), ("deny", "SOURCE_NOT_VERIFIED"))
            expired = ev("no-orphan-help", "work", "expired", help_details=HELP)
            expired["expires_at"] = 1
            r2 = g.activate(expired)
            self.assertEqual((r2["decision"], r2["code"]), ("deny", "BAD_EXPIRES_AT"))
            self.assertEqual(len(counter.sends), 0)
            self.assertEqual(list(env.outbox.iterdir()), [])
            self.assertEqual(env.item("no-orphan-help")["revision"], 4)
            g.close()

    def test_expired_seed_sends_no_help_before_denial(self):
        with Env() as env:
            env.seed("expired-seed-deliverable", "work", 4, expires_at=int(time.time()) + 5)
            counter = CounterTransport(FileHelpTransport(env.outbox))
            g = env.open_guard(now=lambda: int(time.time()) + 100, help_transport=counter)
            req = ev("expired-seed-deliverable", "work", "to5-expired", help_details=HELP)
            result = g.activate(req)
            self.assertEqual((result["decision"], result["code"]), ("deny", "SEED_EXPIRED"))
            self.assertEqual(len(counter.sends), 0)
            self.assertEqual(list(env.outbox.iterdir()), [])
            self.assertEqual(env.item("expired-seed-deliverable")["revision"], 4)
            g.close()

    def test_hook_module_has_no_privileged_operations(self):
        import tools.aegis_revision.hook as hook

        source = Path(hook.__file__).read_text(encoding="utf-8")
        for forbidden in ("register_proof", "import_seed", "record_outcome", "from .admin", "from .operator"):
            self.assertNotIn(forbidden, source)
        for name in ("register_proof", "import_seed", "record_outcome"):
            self.assertFalse(hasattr(hook, name))


if __name__ == "__main__":
    unittest.main()
