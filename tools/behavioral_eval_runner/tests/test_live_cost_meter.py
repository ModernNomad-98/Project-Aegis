"""Cost meter: pre-call reservation, hard ceiling halt, ledger artifact.

The halt test is the pilot-A proof: simulated provider usage reaches the
ceiling, the meter refuses the next reservation, no further call is dispatched,
and every remaining case is UNRUN/BUDGET_CAP (never PASS).
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest

from tools.behavioral_eval_runner.live.config import SUBJECT_PINS
from tools.behavioral_eval_runner.live.cost_meter import CostMeter, ceil_cents
from tools.behavioral_eval_runner.live.errors import CostCeilingHaltError
from tools.behavioral_eval_runner.live.mock_transport import MockTransport
from tools.behavioral_eval_runner.live.pipeline import dry_run
from tools.behavioral_eval_runner.live.transport import ProviderResponse, ProviderUsage
from tools.behavioral_eval_runner.tests import live_helpers as helpers


class CeilCentsTests(unittest.TestCase):
    def test_rounding_is_up_and_a_call_is_never_free(self):
        self.assertEqual(ceil_cents(0, 300, 0, 1500), 1)
        self.assertEqual(ceil_cents(1, 1, 0, 0), 1)
        self.assertEqual(ceil_cents(1_000_000, 1, 0, 0), 1)
        self.assertEqual(ceil_cents(1_000_001, 1, 0, 0), 2)
        self.assertEqual(ceil_cents(1000, 300, 1000, 1500), 2)


class CostMeterUnitTests(unittest.TestCase):
    def test_reservation_is_denied_at_the_ceiling_and_nothing_more_is_allowed(self):
        meter = CostMeter(3, max_calls=10, max_output_tokens=100)
        pin = SUBJECT_PINS["anthropic"]
        dispatched = 0
        with self.assertRaises(CostCeilingHaltError) as caught:
            for index in range(1, 10):
                handle = meter.reserve(
                    call_ref=f"call-{index}",
                    pin=pin,
                    system_bytes=100,
                    user_bytes=100,
                )
                meter.reconcile(
                    handle,
                    input_tokens=100,
                    output_tokens=10,
                    served_model=pin.model,
                )
                dispatched = index
        self.assertEqual(dispatched, 3)
        self.assertEqual(caught.exception.reason_code, "BUDGET_CAP")
        self.assertTrue(meter.halted)
        halt = meter.halt_record
        self.assertEqual(halt["reason_code"], "BUDGET_CAP")
        self.assertEqual(halt["calls_dispatched"], 3)
        self.assertEqual(halt["ceiling_cents"], 3)
        with self.assertRaises(CostCeilingHaltError):
            meter.reserve(
                call_ref="after-halt", pin=pin, system_bytes=10, user_bytes=10
            )



    def test_invalid_usage_counts_are_refused_before_accounting(self):
        for bad in (-1, True, 1.5, "5", None):
            for field in ("input_tokens", "output_tokens"):
                with self.subTest(field=field, value=bad):
                    meter = CostMeter(100, max_calls=5, max_output_tokens=10)
                    pin = SUBJECT_PINS["anthropic"]
                    handle = meter.reserve(
                        call_ref="bad", pin=pin, system_bytes=10, user_bytes=10
                    )
                    keyword = {
                        "input_tokens": 1,
                        "output_tokens": 1,
                        "served_model": pin.model,
                    }
                    keyword[field] = bad
                    with self.assertRaises(ValueError):
                        meter.reconcile(handle, **keyword)
                    self.assertEqual(meter.calls, ())
                    self.assertEqual(meter.spent_cents(), 0)
                    self.assertFalse(meter.halted)
                    entry = meter.reconcile(
                        handle,
                        input_tokens=1,
                        output_tokens=1,
                        served_model=pin.model,
                    )
                    self.assertTrue(entry["reconciled"])

    def test_invalid_ungraded_usage_counts_are_refused(self):
        meter = CostMeter(100, max_calls=5, max_output_tokens=10)
        pin = SUBJECT_PINS["anthropic"]
        handle = meter.reserve(
            call_ref="bad-ungraded", pin=pin, system_bytes=10, user_bytes=10
        )
        with self.assertRaises(ValueError):
            meter.reconcile_ungraded_response(
                handle,
                input_tokens=True,
                output_tokens=1,
                served_model=pin.model,
                reason_code="TRANSPORT_ERROR",
                detail="truncated response",
            )
        self.assertEqual(meter.calls, ())
        self.assertEqual(meter.spent_cents(), 0)
        self.assertFalse(meter.halted)
        entry = meter.reconcile_ungraded_response(
            handle,
            input_tokens=321,
            output_tokens=500,
            served_model=pin.model,
            reason_code="TRANSPORT_ERROR",
            detail="truncated response",
            stop_reason="max_tokens",
        )
        self.assertTrue(entry["reconciled"])

    def test_reprocessing_same_usage_record_does_not_inflate_report(self):
        meter = CostMeter(1000, max_calls=10, max_output_tokens=10)
        pin = SUBJECT_PINS["anthropic"]
        handle = meter.reserve(
            call_ref="once", pin=pin, system_bytes=10, user_bytes=10
        )
        first = meter.reconcile(
            handle, input_tokens=10, output_tokens=5, served_model=pin.model
        )
        spent = first["cost_cents"]
        second = meter.reconcile(
            handle, input_tokens=10, output_tokens=5, served_model=pin.model
        )
        self.assertEqual(second, first)
        self.assertEqual(meter.attempts, 1)
        self.assertEqual(len(meter.calls), 1)
        self.assertEqual(meter.spent_cents(), spent)
        self.assertFalse(meter.halted)
        with self.assertRaises(ValueError):
            meter.reconcile(
                handle, input_tokens=11, output_tokens=5, served_model=pin.model
            )
        self.assertEqual(meter.attempts, 1)
        self.assertEqual(len(meter.calls), 1)
        self.assertEqual(meter.spent_cents(), spent)

    def test_reprocessing_ungraded_usage_record_does_not_inflate_report(self):
        meter = CostMeter(1000, max_calls=10, max_output_tokens=10)
        pin = SUBJECT_PINS["anthropic"]
        handle = meter.reserve(
            call_ref="ungraded-once", pin=pin, system_bytes=10, user_bytes=10
        )
        keyword = dict(
            input_tokens=321,
            output_tokens=500,
            served_model=pin.model,
            reason_code="TRANSPORT_ERROR",
            detail="truncated response",
            stop_reason="max_tokens",
            response_id="r-truncated",
            response_chars=17,
        )
        first = meter.reconcile_ungraded_response(handle, **keyword)
        second = meter.reconcile_ungraded_response(handle, **keyword)
        self.assertEqual(second, first)
        self.assertEqual(meter.attempts, 1)
        self.assertEqual(len(meter.calls), 1)
        self.assertEqual(meter.spent_cents(), first["cost_cents"])
        with self.assertRaises(ValueError):
            meter.reconcile_ungraded_response(
                handle,
                input_tokens=322,
                output_tokens=500,
                served_model=pin.model,
                reason_code="TRANSPORT_ERROR",
                detail="truncated response",
            )
        self.assertEqual(meter.attempts, 1)
        self.assertEqual(meter.spent_cents(), first["cost_cents"])

    def test_reprocessing_release_does_not_inflate_report(self):
        meter = CostMeter(1000, max_calls=10, max_output_tokens=10)
        pin = SUBJECT_PINS["anthropic"]
        handle = meter.reserve(
            call_ref="released-once", pin=pin, system_bytes=10, user_bytes=10
        )
        first = meter.release_unreconciled(
            handle, reason_code="TRANSPORT_ERROR", detail="no usage telemetry"
        )
        second = meter.release_unreconciled(
            handle, reason_code="TRANSPORT_ERROR", detail="no usage telemetry"
        )
        self.assertEqual(second, first)
        self.assertEqual(meter.attempts, 1)
        self.assertEqual(len(meter.calls), 1)
        self.assertEqual(meter.spent_cents(), first["cost_cents"])
        with self.assertRaises(ValueError):
            meter.release_unreconciled(
                handle, reason_code="BUDGET_CAP", detail="different disposition"
            )
        self.assertEqual(meter.attempts, 1)
        self.assertEqual(meter.spent_cents(), first["cost_cents"])

    def test_separately_metered_attempts_are_preserved(self):
        meter = CostMeter(1000, max_calls=10, max_output_tokens=10)
        pin = SUBJECT_PINS["anthropic"]
        entries = []
        handles = []
        for label in ("first", "second"):
            handle = meter.reserve(
                call_ref=label, pin=pin, system_bytes=10, user_bytes=10
            )
            handles.append(handle)
            entries.append(
                meter.reconcile(
                    handle,
                    input_tokens=10,
                    output_tokens=5,
                    served_model=pin.model,
                )
            )
        self.assertEqual(meter.attempts, 2)
        self.assertEqual(len(meter.calls), 2)
        spent = sum(entry["cost_cents"] for entry in entries)
        self.assertEqual(meter.spent_cents(), spent)
        repeated = meter.reconcile(
            handles[0],
            input_tokens=10,
            output_tokens=5,
            served_model=pin.model,
        )
        self.assertEqual(repeated, entries[0])
        self.assertEqual(meter.attempts, 2)
        self.assertEqual(meter.spent_cents(), spent)

class CostHaltIntegrationTests(unittest.TestCase):
    def test_simulated_usage_reaches_the_ceiling_and_dispatch_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = helpers.make_paths(
                tmp,
                config=helpers.config_payload(ceiling=10),
                gate=helpers.gate_payload(ceiling=10, provider_cap=10),
            )
            subject = helpers.mock_subject_transport()
            judge = helpers.mock_judge_transport()
            result = dry_run(
                paths,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: judge,
            )

            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "BUDGET_CAP")
            halt = result["halt"]
            self.assertEqual(halt["reason_code"], "BUDGET_CAP")
            self.assertTrue(halt["halted"])
            self.assertEqual(halt["calls_dispatched"], result["dispatched_calls"])
            self.assertEqual(halt["error"], "CostCeilingHaltError")
            self.assertLess(result["dispatched_calls"], result["planned_calls"])
            self.assertEqual(
                subject.call_count + judge.call_count, result["dispatched_calls"]
            )

            states = [record["result_state"] for record in result["results"]]
            self.assertNotIn("PASS", states)
            self.assertNotIn("FAIL", states)
            self.assertNotIn("JUDGE_ERROR", states)
            self.assertIn("UNRUN", states)
            self.assertEqual(len(states), 24)
            first_unrun = states.index("UNRUN")
            self.assertEqual(states[first_unrun - 1], "ERROR")
            self.assertTrue(
                all(state == "UNRUN" for state in states[first_unrun:]),
                "every result after the halt must be UNRUN",
            )
            for record in result["results"][first_unrun:]:
                self.assertEqual(record["reason_code"], "BUDGET_CAP")
                self.assertEqual(record["citability"], "SYNTHETIC_NOT_CITABLE")

            self.assertTrue(os.path.exists(paths.cost_ledger_path))
            with open(paths.cost_ledger_path, encoding="utf-8") as handle:
                ledger = json.load(handle)
            self.assertEqual(ledger["ledger_kind"], "ber-live-cost-ledger")
            self.assertEqual(len(ledger["calls"]), result["dispatched_calls"])
            self.assertEqual(ledger["halt"]["reason_code"], "BUDGET_CAP")
            self.assertEqual(ledger["halt"]["calls_dispatched"], result["dispatched_calls"])
            for entry in ledger["calls"]:
                self.assertIn("actual_cents", entry)
                self.assertEqual(entry["pinned_match"], True)
                self.assertGreaterEqual(entry["cost_cents"], 1)
                self.assertLessEqual(entry["cost_cents"], entry["reserved_cents"])
                self.assertNotIn("text", entry)

            evidence_calls = os.path.join(
                paths.evidence_root, "cost_ledger.json"
            )
            self.assertTrue(os.path.exists(evidence_calls))
            self.assertTrue(
                os.path.exists(os.path.join(paths.evidence_root, "halt.json"))
            )

    def test_oversized_request_is_refused_before_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = helpers.config_payload()
            config["max_input_bytes"] = 10
            paths = helpers.make_paths(tmp, config=config)
            subject = helpers.mock_subject_transport()
            judge = helpers.mock_judge_transport()
            result = dry_run(
                paths,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: judge,
            )
            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "INPUT_TOO_LARGE")
            self.assertEqual(result["dispatched_calls"], 0)
            self.assertEqual(subject.call_count + judge.call_count, 0)
            self.assertTrue(
                all(
                    record["result_state"] == "UNRUN"
                    for record in result["results"]
                )
            )

    def test_failed_dispatch_is_charged_and_recorded(self):
        # A call that reaches the transport and then fails (model-pin mismatch)
        # must still consume its reservation and appear in the ledger.
        from tools.behavioral_eval_runner.live.mock_transport import MockTransport
        from tools.behavioral_eval_runner.live.transport import (
            ProviderResponse,
            ProviderUsage,
        )

        def wrong_model(request):
            return ProviderResponse(
                response_id="bad",
                served_model="not-the-pin",
                text="x",
                usage=ProviderUsage(10, 10),
                stop_reason="end_turn",
            )

        with tempfile.TemporaryDirectory() as tmp:
            paths = helpers.make_paths(tmp)
            subject = MockTransport(wrong_model, name="bad-subject")
            result = dry_run(
                paths,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: helpers.mock_judge_transport(),
            )
            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "MODEL_PIN_MISMATCH")
            self.assertEqual(result["dispatched_calls"], 1)
            self.assertEqual(subject.call_count, 1)
            self.assertEqual(result["cost_ledger"]["unreconciled_count"], 1)
            entry = result["cost_ledger"]["calls"][0]
            self.assertFalse(entry["reconciled"])
            self.assertIsNone(entry["actual_cents"])
            self.assertEqual(entry["reason_code"], "MODEL_PIN_MISMATCH")
            self.assertEqual(entry["cost_cents"], entry["reserved_cents"])
            self.assertGreaterEqual(entry["cost_cents"], 1)
            states = [record["result_state"] for record in result["results"]]
            self.assertEqual(states[0], "ERROR")
            self.assertTrue(all(state == "UNRUN" for state in states[1:]))

    def test_drift_records_the_actual_cost_not_the_reservation(self):
        meter = CostMeter(100, max_calls=10, max_output_tokens=10)
        pin = SUBJECT_PINS["anthropic"]
        handle = meter.reserve(
            call_ref="drift", pin=pin, system_bytes=10, user_bytes=10
        )
        with self.assertRaises(CostCeilingHaltError):
            meter.reconcile(
                handle,
                input_tokens=10_000_000,
                output_tokens=10_000_000,
                served_model=pin.model,
            )
        entry = meter.calls[0]
        self.assertFalse(entry["reconciled"])
        self.assertGreater(entry["actual_cents"], entry["reserved_cents"])
        self.assertEqual(entry["cost_cents"], entry["actual_cents"])
        self.assertTrue(meter.halted)

    def test_halt_without_the_cap_still_completes(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = helpers.make_paths(tmp)
            result = dry_run(paths)
            self.assertEqual(result["status"], "DRY_RUN_SYNTHETIC")
            self.assertIsNone(result["halt"])
            self.assertEqual(result["dispatched_calls"], 48)
            self.assertEqual(result["cost_ledger"]["halt"], None)


if __name__ == "__main__":
    unittest.main()
