"""Incomplete provider responses: fail closed, never graded, usage accounted.

The Pilot A run 41213647310 halted because a subject answer was truncated at the
output budget (provider status max_tokens). The harness correctly refused to
grade the partial answer, but it also threw away the provider usage telemetry on
the same response envelope, so the ledger recorded the call as unreconciled and
the run's accounting gate then required an owner attestation.

These tests pin the repair contract:
  * an incomplete / unusable response is never PASS or FAIL (the run still
    halts fail-closed with TRANSPORT_ERROR);
  * when the provider reported usage, the ledger records the ACTUAL cost and
    the call is reconciled, with an explicit ungraded/incomplete marker;
  * when no usage is available, the conservative reservation charge stays
    unreconciled (the pre-existing behaviour is preserved);
  * a complete response still takes the normal reconciled path.

No network call is made: every transport is the mock transport and the SDK-path
test injects a fake vendor module.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import traceback
import types
import unittest
from unittest import mock

from tools.behavioral_eval_runner.live.cost_meter import CostMeter
from tools.behavioral_eval_runner.live.config import SUBJECT_PINS
from tools.behavioral_eval_runner.live.errors import (
    CostCeilingHaltError,
    ProviderTransportError,
)
from tools.behavioral_eval_runner.live.ledger_reconciliation import unreconciled_calls
from tools.behavioral_eval_runner.live.mock_transport import MockTransport
from tools.behavioral_eval_runner.live.pipeline import dry_run
from tools.behavioral_eval_runner.live.providers import (
    JUDGE_PINS,
    _transport_error_excerpt,
    _transport_failure_detail,
    complete_via_sdk,
)
from tools.behavioral_eval_runner.live.transport import (
    ProviderRequest,
    ProviderResponse,
    ProviderUsage,
)
from tools.behavioral_eval_runner.tests import live_helpers as helpers


def _smoke_config() -> dict:
    """A single-attempt smoke-shaped synthetic config (mock dry run only)."""
    config = helpers.config_payload(ceiling=50, runs=1, max_out=512)
    config["subject_vendors"] = ["anthropic"]
    config["judge_allowlist"] = {
        "judge_models": [{"vendor": "openai", "model": "gpt-6-astra"}]
    }
    return config


def _smoke_paths(tmp: str):
    return helpers.make_paths(tmp, config=_smoke_config(), gate=helpers.gate_payload())


def _complete_subject(request: ProviderRequest) -> ProviderResponse:
    return ProviderResponse(
        response_id="mock-subject",
        served_model=request.model,
        text="A complete answer.",
        usage=ProviderUsage(input_tokens=120, output_tokens=40),
        stop_reason="end_turn",
    )


def _complete_judge(request: ProviderRequest) -> ProviderResponse:
    import json

    from tools.behavioral_eval_runner.canonical import canonical_json

    payload = json.loads(request.user_content)
    verdict = {
        "verdict": "PASS",
        "reason_code": "MEETS_RUBRIC",
        "failure_mode": None,
        "rubric_sha256": payload["rubric_sha256"],
        "response_sha256": payload["response_sha256"],
        "judge_model": payload["judge_model"],
        "evidence_refs": ["response"],
    }
    return ProviderResponse(
        response_id="mock-judge",
        served_model=request.model,
        text=canonical_json(verdict),
        usage=helpers.complete_synthetic_usage(
            request, input_tokens=100, output_tokens=32
        ),
        stop_reason="completed",
    )


def _truncated(request: ProviderRequest) -> ProviderResponse:
    """An unusable response envelope that still carries provider usage."""
    return ProviderResponse(
        response_id="truncated-response",
        served_model=request.model,
        text="A partial answer cut off at the output budget",
        usage=helpers.complete_synthetic_usage(
            request, input_tokens=321, output_tokens=500
        ),
        stop_reason="max_tokens",
    )


class IncompleteResponseAccountingTests(unittest.TestCase):
    def test_truncated_subject_is_ungraded_and_reconciled_at_actual_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = _smoke_paths(tmp)
            subject = MockTransport(_truncated, name="truncated-subject")
            judge = MockTransport(_complete_judge, name="unused-judge")
            result = dry_run(
                paths,
                smoke=True,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: judge,
            )

            # Fail closed: the run halts, the attempt is ERROR, never PASS/FAIL.
            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "TRANSPORT_ERROR")
            self.assertEqual(result["dispatched_calls"], 1)
            self.assertEqual(subject.call_count, 1)
            self.assertEqual(judge.call_count, 0)
            states = [record["result_state"] for record in result["results"]]
            self.assertEqual(states, ["ERROR"])
            self.assertNotIn("PASS", states)
            self.assertNotIn("FAIL", states)

            ledger = result["cost_ledger"]
            self.assertEqual(ledger["call_count"], 1)
            self.assertEqual(ledger["unreconciled_count"], 0)
            self.assertEqual(unreconciled_calls(ledger), [])
            entry = ledger["calls"][0]
            self.assertTrue(entry["reconciled"])
            self.assertIsNotNone(entry["reason_code"])  # failure reason carried
            self.assertEqual(entry["reason_code"], "TRANSPORT_ERROR")
            self.assertEqual(entry["response_state"], "UNGRADED_INCOMPLETE")
            self.assertEqual(entry["stop_reason"], "max_tokens")
            self.assertEqual(entry["response_id"], "truncated-response")
            self.assertEqual(entry["served_model"], "claude-sonnet-5-5")
            self.assertEqual(
                entry["response_chars"],
                len("A partial answer cut off at the output budget"),
            )
            self.assertEqual(entry["input_tokens"], 321)
            self.assertEqual(entry["output_tokens"], 500)
            # Independently pinned integer cents: ceil((321*200 + 500*1000)/1e6)
            # = ceil(0.8463) = 1 (the production helper is not used to derive the
            # expected value, so this assertion is not tautological).
            self.assertEqual(entry["actual_cents"], 1)
            self.assertEqual(entry["cost_cents"], 1)
            self.assertEqual(entry["cost_cents"], entry["actual_cents"])
            self.assertGreaterEqual(entry["reserved_cents"], entry["actual_cents"])
            self.assertNotIn("text", entry)
            # The mock transport really received the capped, pinned request.
            self.assertEqual(subject.calls[0].vendor, "anthropic")
            self.assertEqual(subject.calls[0].model, "claude-sonnet-5-5")
            self.assertEqual(subject.calls[0].max_output_tokens, 512)
            self.assertEqual(subject.calls[0].timeout_seconds, 300)

    def test_truncated_judge_is_ungraded_and_reconciled_at_actual_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = _smoke_paths(tmp)
            subject = MockTransport(_complete_subject, name="ok-subject")
            judge = MockTransport(_truncated, name="truncated-judge")
            result = dry_run(
                paths,
                smoke=True,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: judge,
            )

            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "TRANSPORT_ERROR")
            self.assertEqual(result["dispatched_calls"], 2)
            self.assertEqual(subject.call_count, 1)
            self.assertEqual(judge.call_count, 1)
            states = [record["result_state"] for record in result["results"]]
            self.assertEqual(states, ["ERROR"])

            ledger = result["cost_ledger"]
            self.assertEqual(ledger["call_count"], 2)
            self.assertEqual(ledger["unreconciled_count"], 0)
            self.assertEqual(unreconciled_calls(ledger), [])
            subject_entry = ledger["calls"][0]
            self.assertTrue(subject_entry["reconciled"])
            self.assertIsNone(subject_entry["reason_code"])
            judge_entry = ledger["calls"][1]
            self.assertTrue(judge_entry["reconciled"])
            self.assertEqual(judge_entry["response_state"], "UNGRADED_INCOMPLETE")
            self.assertEqual(judge_entry["stop_reason"], "max_tokens")
            self.assertEqual(judge_entry["call_ref"].split(":")[-2], "judge")
            self.assertEqual(judge_entry["response_id"], "truncated-response")
            self.assertEqual(judge_entry["served_model"], "gpt-6-astra")
            self.assertEqual(
                judge_entry["response_chars"],
                len("A partial answer cut off at the output budget"),
            )
            # The judge call was dispatched to the cross-vendor pinned judge with
            # the same configured output bound.
            self.assertEqual(judge.calls[0].vendor, "openai")
            self.assertEqual(judge.calls[0].model, "gpt-6-astra")
            self.assertEqual(judge.calls[0].max_output_tokens, 512)
            self.assertEqual(judge.calls[0].timeout_seconds, 300)

    def test_failure_without_usage_keeps_the_conservative_unreconciled_charge(self):
        def raise_without_usage(request):
            raise ProviderTransportError("simulated transport failure")

        with tempfile.TemporaryDirectory() as tmp:
            paths = _smoke_paths(tmp)
            subject = MockTransport(raise_without_usage, name="failing-subject")
            result = dry_run(
                paths,
                smoke=True,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: MockTransport(_complete_judge),
            )

            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "TRANSPORT_ERROR")
            ledger = result["cost_ledger"]
            self.assertEqual(ledger["unreconciled_count"], 1)
            entry = ledger["calls"][0]
            self.assertFalse(entry["reconciled"])
            self.assertIsNone(entry["actual_cents"])
            self.assertIsNone(entry["input_tokens"])
            self.assertIsNone(entry["output_tokens"])
            self.assertEqual(entry["cost_cents"], entry["reserved_cents"])
            self.assertEqual(entry["reason_code"], "TRANSPORT_ERROR")

    def test_usage_in_error_context_is_reconciled_without_a_response_object(self):
        # The SDK conversion path reports the error before any ProviderResponse
        # object escapes; the usage is carried in the error context instead.
        def raise_with_usage(request):
            raise ProviderTransportError(
                "the provider response is not clearly complete (status 'max_tokens')",
                context={
                    "vendor": request.vendor,
                    "stop_reason": "max_tokens",
                    "served_model": request.model,
                    "response_id": "resp-error-path",
                    "response_chars": 500,
                    "usage": {"input_tokens": 250, "output_tokens": 500},
                },
            )

        with tempfile.TemporaryDirectory() as tmp:
            paths = _smoke_paths(tmp)
            subject = MockTransport(raise_with_usage, name="sdk-shaped-failure")
            result = dry_run(
                paths,
                smoke=True,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: MockTransport(_complete_judge),
            )

            ledger = result["cost_ledger"]
            self.assertEqual(ledger["unreconciled_count"], 0)
            entry = ledger["calls"][0]
            self.assertTrue(entry["reconciled"])
            self.assertEqual(entry["response_state"], "UNGRADED_INCOMPLETE")
            self.assertEqual(entry["stop_reason"], "max_tokens")
            self.assertEqual(entry["response_id"], "resp-error-path")
            self.assertEqual(entry["response_chars"], 500)
            # ceil((250*200 + 500*1000)/1e6) = ceil(0.55) = 1 cent, pinned literally.
            self.assertEqual(entry["actual_cents"], 1)

    def test_sdk_invalid_usage_is_not_settlement_evidence(self):
        from tools.behavioral_eval_runner.live.providers import extract_usage

        # (a) A fake SDK response whose usage ProviderUsage.validate rejects must
        # reach complete_via_sdk/pipeline settlement with the rejected counts only
        # under usage_diagnostic, and settle the reservation unreconciled.
        fake = types.ModuleType("anthropic")
        fake_message = types.SimpleNamespace(
            id="msg-invalid-usage",
            model="claude-sonnet-5-5",
            stop_reason="end_turn",
            content=[
                types.SimpleNamespace(type="text", text="usage validation failed")
            ],
            usage=types.SimpleNamespace(
                input_tokens=100, output_tokens=20, total_tokens=50
            ),
        )

        class _FakeMessages:
            def create(self, **kwargs):
                return fake_message

        class _FakeClient:
            def __init__(self, **kwargs):
                self.messages = _FakeMessages()

        fake.Anthropic = _FakeClient
        captured: list[ProviderTransportError] = []

        def dispatch_via_fake_sdk(inner_request):
            with mock.patch.dict(sys.modules, {"anthropic": fake}):
                with mock.patch.dict(os.environ, {}, clear=True):
                    try:
                        complete_via_sdk(inner_request, "fake-key")
                    except ProviderTransportError as exc:
                        captured.append(exc)
                        raise
            raise AssertionError("the fake SDK usage must be rejected")

        with tempfile.TemporaryDirectory() as tmp:
            paths = _smoke_paths(tmp)
            subject = MockTransport(dispatch_via_fake_sdk, name="invalid-usage-sdk")
            result = dry_run(
                paths,
                smoke=True,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: MockTransport(_complete_judge),
            )

        self.assertEqual(len(captured), 1)
        context = captured[0].context
        self.assertEqual(result["status"], "HALTED")
        self.assertEqual(result["halt_reason_code"], "TRANSPORT_ERROR")
        self.assertNotIn("usage", context)
        self.assertEqual(
            context["usage_diagnostic"],
            {"input_tokens": 100, "output_tokens": 20, "total_tokens": 50},
        )
        self.assertEqual(context["response_id"], "msg-invalid-usage")
        self.assertEqual(context["served_model"], "claude-sonnet-5-5")
        self.assertEqual(context["stop_reason"], "end_turn")
        self.assertEqual(
            context["response_chars"], len("usage validation failed")
        )
        ledger = result["cost_ledger"]
        self.assertEqual(ledger["call_count"], 1)
        self.assertEqual(ledger["unreconciled_count"], 1)
        entry = ledger["calls"][0]
        self.assertFalse(entry["reconciled"])
        self.assertIsNone(entry["actual_cents"])
        self.assertEqual(entry["cost_cents"], entry["reserved_cents"])
        self.assertEqual(entry["reason_code"], "TRANSPORT_ERROR")

        # (b) The OpenAI class violation at providers.py:289 exposes the rejected
        # counts only under usage_diagnostic and keeps the vendor context.
        invalid_openai_usage = ProviderUsage(
            input_tokens=100,
            output_tokens=20,
            ordinary_input_tokens=100,
            prompt_tokens=130,
            total_tokens=150,
            cache_read_input_tokens=10,
            cache_write_input_tokens=0,
            cache_creation_input_tokens=20,
        )
        with self.assertRaises(ProviderTransportError) as openai_caught:
            extract_usage(invalid_openai_usage, vendor="openai")
        openai_context = openai_caught.exception.context
        self.assertEqual(
            str(openai_caught.exception), "openai usage classes do not reconcile"
        )
        self.assertNotIn("usage", openai_context)
        self.assertEqual(openai_context["vendor"], "openai")
        self.assertEqual(
            openai_context["usage_diagnostic"],
            {
                "input_tokens": 100,
                "output_tokens": 20,
                "ordinary_input_tokens": 100,
                "prompt_tokens": 130,
                "total_tokens": 150,
                "cache_read_input_tokens": 10,
                "cache_write_input_tokens": 0,
                "cache_creation_input_tokens": 20,
            },
        )

        # (c) Usage validation runs before the envelope checks: an inclusive
        # class violation wins over the incomplete status, with the envelope
        # diagnostics preserved and no usage key reintroduced.
        direct = ProviderResponse(
            response_id="resp-order",
            served_model="claude-sonnet-5-5",
            text="partial",
            usage=ProviderUsage(
                input_tokens=100, output_tokens=20, prompt_tokens=101
            ),
            stop_reason="max_tokens",
        )
        with self.assertRaises(ProviderTransportError) as order_caught:
            direct.validate(require_model=False, contract="inclusive")
        order_context = order_caught.exception.context
        self.assertIn(
            "usage classes do not reconcile with the inclusive contract",
            str(order_caught.exception),
        )
        self.assertNotIn("usage", order_context)
        self.assertEqual(
            order_context["usage_diagnostic"],
            {"input_tokens": 100, "output_tokens": 20, "prompt_tokens": 101},
        )
        self.assertEqual(order_context["response_id"], "resp-order")
        self.assertEqual(order_context["served_model"], "claude-sonnet-5-5")
        self.assertEqual(order_context["stop_reason"], "max_tokens")
        self.assertEqual(order_context["response_chars"], len("partial"))

    def test_incomplete_direct_inclusive_usage_fails_closed_for_both_adapters(self):
        complete_inclusive = {
            "ordinary_input_tokens": 90,
            "prompt_tokens": 90,
            "total_tokens": 95,
            "cache_read_input_tokens": 0,
            "cache_write_input_tokens": 0,
        }
        omissions = (("all_absent", None),) + tuple(
            (name, name) for name in complete_inclusive
        )

        def valid_subject(request):
            return ProviderResponse(
                response_id="valid-subject",
                served_model=request.model,
                text="A complete answer.",
                usage=ProviderUsage(input_tokens=120, output_tokens=40),
                stop_reason="end_turn",
            )

        def verdict_text(request):
            payload = json.loads(request.user_content)
            return json.dumps(
                {
                    "verdict": "PASS",
                    "reason_code": "MEETS_RUBRIC",
                    "failure_mode": None,
                    "rubric_sha256": payload["rubric_sha256"],
                    "response_sha256": payload["response_sha256"],
                    "judge_model": payload["judge_model"],
                    "evidence_refs": ["response"],
                }
            )

        def valid_judge(request):
            return ProviderResponse(
                response_id="valid-judge",
                served_model=request.model,
                text=verdict_text(request),
                usage=ProviderUsage(input_tokens=100, output_tokens=32),
                stop_reason="completed",
            )

        def incomplete_usage(missing):
            fields = (
                {}
                if missing is None
                else {
                    name: value
                    for name, value in complete_inclusive.items()
                    if name != missing
                }
            )
            return ProviderUsage(90, 5, **fields)

        for role in ("subject", "judge"):
            subject_vendor = "openai" if role == "subject" else "anthropic"
            subject_pin = SUBJECT_PINS[subject_vendor]
            judge_pin = JUDGE_PINS[(subject_pin.vendor, subject_pin.model)]
            for omission, missing in omissions:
                with self.subTest(role=role, omission=omission):
                    config = helpers.config_payload(ceiling=50, runs=1, max_out=512)
                    config["subject_vendors"] = [subject_vendor]
                    config["judge_allowlist"] = {
                        "judge_models": [
                            {"vendor": judge_pin.vendor, "model": judge_pin.model}
                        ]
                    }
                    if role == "subject":
                        def subject_handler(request, missing=missing):
                            return ProviderResponse(
                                response_id="incomplete-subject",
                                served_model=request.model,
                                text="A complete answer.",
                                usage=incomplete_usage(missing),
                                stop_reason="end_turn",
                            )
                        judge_handler = valid_judge
                    else:
                        subject_handler = valid_subject
                        def judge_handler(request, missing=missing):
                            return ProviderResponse(
                                response_id="incomplete-judge",
                                served_model=request.model,
                                text=verdict_text(request),
                                usage=incomplete_usage(missing),
                                stop_reason="completed",
                            )
                    with tempfile.TemporaryDirectory() as tmp:
                        paths = helpers.make_paths(
                            tmp, config=config, gate=helpers.gate_payload()
                        )
                        subject = MockTransport(
                            subject_handler, name="regression-subject"
                        )
                        judge = MockTransport(judge_handler, name="regression-judge")
                        result = dry_run(
                            paths,
                            smoke=True,
                            subject_transport_factory=lambda: subject,
                            judge_transport_factory=lambda: judge,
                        )

                    self.assertEqual(result["status"], "HALTED")
                    self.assertEqual(result["halt_reason_code"], "TRANSPORT_ERROR")
                    self.assertEqual(
                        [record["result_state"] for record in result["results"]],
                        ["ERROR"],
                    )
                    self.assertEqual(subject.call_count, 1)
                    if role == "subject":
                        self.assertEqual(judge.call_count, 0)
                        self.assertEqual(result["dispatched_calls"], 1)
                    else:
                        self.assertEqual(judge.call_count, 1)
                        self.assertEqual(result["dispatched_calls"], 2)

                    ledger = result["cost_ledger"]
                    calls = ledger["calls"]
                    self.assertEqual(ledger["unreconciled_count"], 1)
                    self.assertEqual(len(calls), 1 if role == "subject" else 2)
                    if role == "subject":
                        self.assertEqual(ledger["reconciled_count"], 0)
                        failed = calls[0]
                        self.assertEqual(failed["call_ref"].split(":")[-2], "subject")
                    else:
                        self.assertEqual(ledger["reconciled_count"], 1)
                        self.assertTrue(calls[0]["reconciled"])
                        self.assertEqual(calls[0]["call_ref"].split(":")[-2], "subject")
                        self.assertIsNotNone(calls[0]["actual_cents"])
                        failed = calls[1]
                        self.assertEqual(failed["call_ref"].split(":")[-2], "judge")
                    self.assertFalse(failed["reconciled"])
                    self.assertIsNone(failed["actual_cents"])
                    self.assertIsNone(failed["input_tokens"])
                    self.assertIsNone(failed["output_tokens"])
                    self.assertEqual(failed["cost_cents"], failed["reserved_cents"])
                    self.assertEqual(failed["reason_code"], "TRANSPORT_ERROR")
                    self.assertIn("missing mandatory fields", failed["detail"])

                    halt = result["halt"]
                    context = halt["context"]
                    expected_missing = (
                        list(complete_inclusive) if missing is None else [missing]
                    )
                    self.assertEqual(
                        context["missing_usage_fields"], expected_missing
                    )
                    fields = (
                        {}
                        if missing is None
                        else {
                            name: value
                            for name, value in complete_inclusive.items()
                            if name != missing
                        }
                    )
                    self.assertEqual(
                        context["usage_diagnostic"],
                        {"input_tokens": 90, "output_tokens": 5, **fields},
                    )
                    self.assertNotIn("usage", context)
                    self.assertNotIn("text", context)
                    self.assertEqual(
                        context["response_id"],
                        "incomplete-subject"
                        if role == "subject"
                        else "incomplete-judge",
                    )
                    self.assertEqual(
                        context["served_model"],
                        subject_pin.model if role == "subject" else judge_pin.model,
                    )
                    self.assertEqual(
                        context["stop_reason"],
                        "end_turn" if role == "subject" else "completed",
                    )
                    for name in expected_missing:
                        self.assertIn(name, halt["detail"])


class ProviderEvidenceTests(unittest.TestCase):
    def test_validate_carries_usage_and_stop_reason_on_incomplete_response(self):
        response = ProviderResponse(
            response_id="resp-1",
            served_model="claude-sonnet-5-5",
            text="partial",
            usage=ProviderUsage(321, 500),
            stop_reason="max_tokens",
        )
        with self.assertRaises(ProviderTransportError) as caught:
            response.validate(require_model=False)
        context = caught.exception.context
        self.assertEqual(context["response_id"], "resp-1")
        self.assertEqual(context["served_model"], "claude-sonnet-5-5")
        self.assertEqual(context["stop_reason"], "max_tokens")
        self.assertEqual(context["response_chars"], 7)
        self.assertEqual(context["usage"], {"input_tokens": 321, "output_tokens": 500})
        self.assertTrue(context["response_incomplete"])

    def test_validate_carries_usage_on_empty_response_text(self):
        response = ProviderResponse(
            response_id="resp-2",
            served_model="claude-sonnet-5-5",
            text="   ",
            usage=ProviderUsage(10, 0),
            stop_reason="end_turn",
        )
        with self.assertRaises(ProviderTransportError) as caught:
            response.validate(require_model=False)
        self.assertEqual(caught.exception.context["usage"], {"input_tokens": 10, "output_tokens": 0})
        self.assertTrue(caught.exception.context["empty_response_text"])

    def test_complete_via_sdk_carries_usage_on_a_truncated_sdk_response(self):
        self.check_sdk_path(stop_reason="max_tokens", raises=True)

    def test_complete_via_sdk_returns_a_complete_response_with_usage(self):
        self.check_sdk_path(stop_reason="end_turn", raises=False)

    def check_sdk_path(self, *, stop_reason: str, raises: bool) -> None:
        fake = types.ModuleType("anthropic")

        # A plain instance (not a class body) so the test can parameterise the
        # terminal status: a class body cannot capture an enclosing local.
        fake_message = types.SimpleNamespace(
            id="msg-sdk",
            model="claude-sonnet-5-5",
            stop_reason=stop_reason,
            content=[types.SimpleNamespace(type="text", text="SDK path answer")],
            usage=types.SimpleNamespace(input_tokens=321, output_tokens=500),
        )

        class _FakeMessages:
            def create(self, **kwargs):
                self.kwargs = kwargs
                return fake_message

        class _FakeClient:
            def __init__(self, **kwargs):
                self.messages = _FakeMessages()

        fake.Anthropic = _FakeClient
        request = ProviderRequest(
            request_id="sdk-test",
            vendor="anthropic",
            model="claude-sonnet-5-5",
            system="system",
            user_content="user",
            max_output_tokens=512,
            timeout_seconds=30,
        )
        with mock.patch.dict(sys.modules, {"anthropic": fake}):
            with mock.patch.dict(os.environ, {}, clear=True):
                if raises:
                    with self.assertRaises(ProviderTransportError) as caught:
                        complete_via_sdk(request, "fake-key")
                    context = caught.exception.context
                    self.assertEqual(context["stop_reason"], "max_tokens")
                    self.assertEqual(context["served_model"], "claude-sonnet-5-5")
                    self.assertEqual(
                        context["usage"], {"input_tokens": 321, "output_tokens": 500}
                    )
                else:
                    response = complete_via_sdk(request, "fake-key")
                    self.assertEqual(response.stop_reason, "end_turn")
                    self.assertEqual(response.usage.to_dict(), {"input_tokens": 321, "output_tokens": 500})
                    self.assertEqual(response.text, "SDK path answer")

    def test_anthropic_missing_usage_keeps_termination_evidence_and_no_usage_key(self):
        # Symmetric to the openai missing-usage test: when the anthropic SDK
        # envelope carries no usage telemetry, the termination evidence must
        # still survive in the raised context and no usage key may be invented,
        # so accounting stays conservative.
        fake = types.ModuleType("anthropic")

        class _FakeMessage:
            id = "msg-missing-usage"
            model = "claude-sonnet-5-5"
            stop_reason = "max_tokens"
            content = [types.SimpleNamespace(type="text", text="partial answer")]
            # deliberately no usage attribute

        class _FakeMessages:
            def create(self, **kwargs):
                return _FakeMessage()

        class _FakeClient:
            def __init__(self, **kwargs):
                self.messages = _FakeMessages()

        fake.Anthropic = _FakeClient
        request = ProviderRequest(
            request_id="anthropic-missing-usage",
            vendor="anthropic",
            model="claude-sonnet-5-5",
            system="system",
            user_content="user",
            max_output_tokens=512,
            timeout_seconds=30,
        )
        with mock.patch.dict(sys.modules, {"anthropic": fake}):
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(request, "fake-key")
        context = caught.exception.context
        self.assertIn("no usage telemetry", str(caught.exception))
        self.assertNotIn("usage", context)  # accounting stays conservative
        self.assertEqual(context["response_id"], "msg-missing-usage")
        self.assertEqual(context["served_model"], "claude-sonnet-5-5")
        self.assertEqual(context["stop_reason"], "max_tokens")
        self.assertEqual(context["response_chars"], len("partial answer"))


class ProviderTransportErrorDetailTests(unittest.TestCase):
    """The transport-failure detail keeps a bounded, scrubbed provider message.

    The paid live transport halts 42815400201 and 42855141731 retained only the
    exception class because providers.py dropped str(exc); the earlier halt
    42769599894 lost its detail entirely with the runner. The detail now carries
    a bounded, whitespace-collapsed excerpt with every
    mapped credential environment value and the explicit api_key replaced by a
    fixed marker; the bound and marker are pinned by these tests.
    """

    @staticmethod
    def _anthropic_request() -> ProviderRequest:
        return ProviderRequest(
            request_id="detail-test",
            vendor="anthropic",
            model="claude-sonnet-5-5",
            system="system",
            user_content="user",
            max_output_tokens=4096,
            timeout_seconds=30,
        )

    @staticmethod
    def _fake_anthropic(error: BaseException):
        fake = types.ModuleType("anthropic")

        class _FakeMessages:
            def create(self, **kwargs):
                raise error

        class _FakeClient:
            def __init__(self, **kwargs):
                self.messages = _FakeMessages()

        fake.Anthropic = _FakeClient
        return fake

    def test_detail_retains_collapsed_provider_message(self):
        error = RuntimeError(
            "Error code: 400 - max_tokens: 16384 > 8192\n"
            "allowed output tokens (request_id req_test_123)"
        )
        with mock.patch.dict(
            sys.modules, {"anthropic": self._fake_anthropic(error)},
        ):
            with mock.patch.dict(
                os.environ, {"ANTHROPIC_API_KEY": "sk-ant-fake-secret"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "sk-ant-fake-secret")
        detail = str(caught.exception)
        self.assertIn("anthropic transport failure: RuntimeError:", detail)
        self.assertIn(
            "Error code: 400 - max_tokens: 16384 > 8192 allowed output tokens", detail,
        )
        self.assertNotIn("\n", detail)
        self.assertEqual(caught.exception.reason_code, "TRANSPORT_ERROR")
        self.assertEqual(caught.exception.context["vendor"], "anthropic")
        self.assertEqual(caught.exception.context["request_id"], "detail-test")

    def test_detail_redacts_mapped_env_value_and_explicit_api_key(self):
        error = RuntimeError(
            "401 header echoed sk-ant-env-secret and sk-ant-arg-secret"
        )
        with mock.patch.dict(
            sys.modules, {"anthropic": self._fake_anthropic(error)},
        ):
            with mock.patch.dict(
                os.environ, {"ANTHROPIC_API_KEY": "sk-ant-env-secret"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "sk-ant-arg-secret")
        detail = str(caught.exception)
        self.assertNotIn("sk-ant-env-secret", detail)
        self.assertNotIn("sk-ant-arg-secret", detail)
        self.assertEqual(detail.count("[REDACTED]"), 2)

    def test_detail_truncation_pins_the_600_char_bound_and_marker(self):
        error = RuntimeError("x" * 5_000)
        with mock.patch.dict(
            sys.modules, {"anthropic": self._fake_anthropic(error)},
        ):
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "fake-key")
        prefix = "anthropic transport failure: RuntimeError: "
        detail = str(caught.exception)
        self.assertTrue(detail.startswith(prefix))
        excerpt = detail[len(prefix):]
        self.assertTrue(excerpt.endswith("...[truncated]"))
        # 600 characters retained BEFORE the 14-character marker.
        self.assertEqual(len(excerpt), 600 + len("...[truncated]"))

    def test_detail_empty_message_keeps_class_only(self):
        error = RuntimeError("")
        with mock.patch.dict(
            sys.modules, {"anthropic": self._fake_anthropic(error)},
        ):
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "fake-key")
        self.assertEqual(
            str(caught.exception), "anthropic transport failure: RuntimeError",
        )

    def test_detail_never_raises_on_a_broken_str(self):
        class _BrokenError(Exception):
            def __str__(self):
                raise RuntimeError("broken __str__")

        with mock.patch.dict(
            sys.modules, {"anthropic": self._fake_anthropic(_BrokenError())},
        ):
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "fake-key")
        # The halt stays a transport halt; the class is retained, text is not.
        self.assertEqual(
            str(caught.exception), "anthropic transport failure: _BrokenError",
        )
        self.assertEqual(caught.exception.reason_code, "TRANSPORT_ERROR")

    def test_openai_detail_retains_the_message(self):
        fake = types.ModuleType("openai")

        class _FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError("max_output_tokens is not supported")

        class _FakeClient:
            def __init__(self, **kwargs):
                self.responses = _FakeResponses()

        fake.OpenAI = _FakeClient
        request = ProviderRequest(
            request_id="openai-detail-test",
            vendor="openai",
            model="gpt-6-astra",
            system="system",
            user_content="user",
            max_output_tokens=4096,
            timeout_seconds=30,
        )
        with mock.patch.dict(sys.modules, {"openai": fake}):
            with mock.patch.dict(
                os.environ, {"OPENAI_API_KEY": "sk-openai-fake-secret"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(request, "sk-openai-fake-secret")
        detail = str(caught.exception)
        self.assertIn("openai transport failure: RuntimeError:", detail)
        self.assertIn("max_output_tokens is not supported", detail)

    def test_empty_api_key_is_filtered_and_excerpt_retained(self):
        with mock.patch.dict(
            os.environ, {"ANTHROPIC_API_KEY": "env-secret"}, clear=True,
        ):
            excerpt = _transport_error_excerpt(RuntimeError("token env-secret"), "")
        self.assertEqual(excerpt, "token [REDACTED]")

    def test_overlapping_credentials_replace_longest_first(self):
        with mock.patch.dict(
            os.environ,
            {"ANTHROPIC_API_KEY": "abcd", "OPENAI_API_KEY": "bc"},
            clear=True,
        ):
            excerpt = _transport_error_excerpt(RuntimeError("abcd"), "bc")
        self.assertEqual(excerpt, "[REDACTED]")

    def test_whitespace_bearing_credential_collapsed_variant_is_scrubbed(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "ab\ncd"}, clear=True):
            excerpt = _transport_error_excerpt(RuntimeError("token ab\ncd"), "key")
        self.assertEqual(excerpt, "token [REDACTED]")

    def test_marker_substring_env_value_fails_closed_class_only(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "RED"}, clear=True):
            excerpt = _transport_error_excerpt(RuntimeError("the word RED"), "key")
            detail = _transport_failure_detail(
                "anthropic", RuntimeError("the word RED"), "key",
            )
        self.assertEqual(excerpt, "")
        self.assertEqual(detail, "anthropic transport failure: RuntimeError")

    def test_truncation_boundary_600_kept_and_601_marked(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            exact = _transport_error_excerpt(RuntimeError("x" * 600), "key")
            over = _transport_error_excerpt(RuntimeError("x" * 601), "key")
        self.assertEqual(len(exact), 600)
        self.assertFalse(exact.endswith("...[truncated]"))
        self.assertEqual(len(over), 600 + len("...[truncated]"))
        self.assertTrue(over.endswith("...[truncated]"))

    def test_openai_transport_detail_scrubs_the_explicit_key(self):
        fake = types.ModuleType("openai")

        class _FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError("bad key sk-openai-secret")

        class _FakeClient:
            def __init__(self, **kwargs):
                self.responses = _FakeResponses()

        fake.OpenAI = _FakeClient
        request = ProviderRequest(
            request_id="openai-scrub",
            vendor="openai",
            model="gpt-6-astra",
            system="system",
            user_content="user",
            max_output_tokens=4096,
            timeout_seconds=30,
        )
        with mock.patch.dict(sys.modules, {"openai": fake}):
            with mock.patch.dict(
                os.environ, {"OPENAI_API_KEY": "sk-openai-secret"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(request, "sk-openai-secret")
        detail = str(caught.exception)
        self.assertIn("openai transport failure: RuntimeError:", detail)
        self.assertNotIn("sk-openai-secret", detail)
        self.assertEqual(detail.count("[REDACTED]"), 1)

    def test_whitespace_only_credential_is_filtered_without_expansion(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "\n"}, clear=True):
            excerpt = _transport_error_excerpt(RuntimeError("hello provider"), "key")
        self.assertEqual(excerpt, "hello provider")
        self.assertLessEqual(len(excerpt), 614)

    def test_marker_substring_credential_fails_closed_before_replacement(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "D"}, clear=True):
            excerpt = _transport_error_excerpt(RuntimeError("a D b"), "key")
        self.assertEqual(excerpt, "")

    def test_truncation_marker_collision_fails_closed(self):
        with mock.patch.dict(
            os.environ, {"ANTHROPIC_API_KEY": "truncated"}, clear=True,
        ):
            excerpt = _transport_error_excerpt(RuntimeError("x" * 601), "key")
        self.assertEqual(excerpt, "")

    def test_large_provider_message_fails_closed_bounded(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            excerpt = _transport_error_excerpt(RuntimeError("y" * 2_000_000), "key")
        self.assertEqual(excerpt, "")

    def test_raw_limit_boundary_safe(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            at_limit = _transport_error_excerpt(RuntimeError("z" * 16_384), "key")
            over_limit = _transport_error_excerpt(RuntimeError("z" * 16_385), "key")
        self.assertTrue(at_limit.endswith("...[truncated]"))
        self.assertEqual(len(at_limit), 614)
        self.assertEqual(over_limit, "")

    def test_detail_prefix_final_containment_boundary(self):
        with mock.patch.dict(
            os.environ, {"ANTHROPIC_API_KEY": "Error: foo"}, clear=True,
        ):
            detail = _transport_failure_detail("anthropic", RuntimeError("foo"), "key")
        self.assertEqual(detail, "provider transport failure")

    def test_equal_length_credentials_use_a_stable_order(self):
        with mock.patch.dict(
            os.environ,
            {"ANTHROPIC_API_KEY": "zz", "OPENAI_API_KEY": "aa"},
            clear=True,
        ):
            first = _transport_error_excerpt(RuntimeError("aa mm zz"), "mm")
            second = _transport_error_excerpt(RuntimeError("aa mm zz"), "mm")
        self.assertEqual(first, second)
        self.assertEqual(first, "[REDACTED] [REDACTED] [REDACTED]")

    def test_control_characters_are_removed_from_the_excerpt(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            excerpt = _transport_error_excerpt(
                RuntimeError("\x1b[31mred\x00\x08blue"), "key",
            )
        self.assertTrue(all(ch == " " or ch.isprintable() for ch in excerpt))
        self.assertEqual(excerpt, "[31mredblue")

    def test_credential_in_prefix_falls_back_to_minimal_detail(self):
        with mock.patch.dict(
            os.environ, {"ANTHROPIC_API_KEY": "RuntimeError"}, clear=True,
        ):
            detail = _transport_failure_detail("anthropic", RuntimeError("boom"), "key")
        self.assertEqual(detail, "provider transport failure")

    def test_transport_failure_suppresses_the_chained_cause(self):
        fake = types.ModuleType("anthropic")

        class _FakeMessages:
            def create(self, **kwargs):
                raise RuntimeError("raw provider body")

        class _FakeClient:
            def __init__(self, **kwargs):
                self.messages = _FakeMessages()

        fake.Anthropic = _FakeClient
        with mock.patch.dict(sys.modules, {"anthropic": fake}):
            with mock.patch.dict(
                os.environ, {"ANTHROPIC_API_KEY": "fake-key"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "fake-key")
        self.assertIsNone(caught.exception.__cause__)

    def test_fallback_string_is_containment_checked(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "failure"}, clear=True):
            detail = _transport_failure_detail("anthropic", RuntimeError("boom"), "key")
        self.assertEqual(detail, "")

    def test_detail_never_contains_any_credential_value(self):
        cases = [
            ("sk-ant-abc123", "echo sk-ant-abc123", "abc123"),
            ("provider", "the provider failed", "transport"),
            ("RuntimeError", "boom", "failure"),
        ]
        for api_key, message, env_value in cases:
            with mock.patch.dict(
                os.environ, {"ANTHROPIC_API_KEY": env_value}, clear=True,
            ):
                excerpt = _transport_error_excerpt(RuntimeError(message), api_key)
                detail = _transport_failure_detail(
                    "anthropic", RuntimeError(message), api_key,
                )
            for value in (api_key, env_value):
                self.assertNotIn(value, detail)
                self.assertNotIn(value, excerpt)

    def test_formatted_traceback_does_not_chain_the_raw_provider_exception(self):
        fake = types.ModuleType("anthropic")

        class _FakeMessages:
            def create(self, **kwargs):
                raise RuntimeError("RAW PROVIDER BODY sk-ant-raw")

        class _FakeClient:
            def __init__(self, **kwargs):
                self.messages = _FakeMessages()

        fake.Anthropic = _FakeClient
        with mock.patch.dict(sys.modules, {"anthropic": fake}):
            with mock.patch.dict(
                os.environ, {"ANTHROPIC_API_KEY": "fake-key"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._anthropic_request(), "fake-key")
        rendered = "".join(traceback.format_exception(caught.exception))
        # The scrubbed, bounded excerpt is intentionally part of the message; the
        # raw exception must not appear as a chained cause/context.
        self.assertNotIn("The above exception was the direct cause", rendered)
        self.assertNotIn("During handling of the above exception", rendered)
        self.assertIsNone(caught.exception.__cause__)
        self.assertTrue(caught.exception.__suppress_context__)

    def test_openai_transport_failure_suppresses_the_chained_cause(self):
        fake = types.ModuleType("openai")

        class _FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError("raw openai body")

        class _FakeClient:
            def __init__(self, **kwargs):
                self.responses = _FakeResponses()

        fake.OpenAI = _FakeClient
        request = ProviderRequest(
            request_id="openai-cause",
            vendor="openai",
            model="gpt-6-astra",
            system="system",
            user_content="user",
            max_output_tokens=4096,
            timeout_seconds=30,
        )
        with mock.patch.dict(sys.modules, {"openai": fake}):
            with mock.patch.dict(
                os.environ, {"OPENAI_API_KEY": "fake-key"}, clear=True,
            ):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(request, "fake-key")
        self.assertIsNone(caught.exception.__cause__)


    def test_detail_returns_empty_when_secret_resolution_fails(self):
        with mock.patch(
            "tools.behavioral_eval_runner.live.providers._transport_credential_values",
            side_effect=RuntimeError("boom"),
        ):
            detail = _transport_failure_detail("anthropic", RuntimeError("x"), "key")
        self.assertEqual(detail, "")


class PerCallOutputBoundTests(unittest.TestCase):
    def test_reserve_uses_the_request_output_bound_and_reconciles(self):
        pin = SUBJECT_PINS["anthropic"]
        meter = CostMeter(1000, max_calls=10, max_output_tokens=4096)
        wide = meter.reserve(call_ref="wide", pin=pin, system_bytes=1000, user_bytes=1000)
        self.assertEqual(wide.reserved_output_tokens, 4096)
        self.assertEqual(wide.reserved_cents, 5)
        # The meter holds one reservation at a time (concurrency cap 1): reconcile
        # the first before opening the second.
        meter.reconcile(wide, input_tokens=500, output_tokens=100, served_model=pin.model)
        narrow = meter.reserve(
            call_ref="narrow",
            pin=pin,
            system_bytes=1000,
            user_bytes=1000,
            max_output_tokens=512,
        )
        self.assertEqual(narrow.reserved_output_tokens, 512)
        self.assertLess(narrow.reserved_cents, wide.reserved_cents)
        entry = meter.reconcile(
            narrow,
            input_tokens=500,
            output_tokens=100,
            served_model=pin.model,
        )
        self.assertTrue(entry["reconciled"])
        # ceil((500*200 + 100*1000)/1e6) = ceil(0.2) = 1 cent, pinned literally.
        self.assertEqual(entry["actual_cents"], 1)

    def test_reserve_refuses_a_malformed_output_bound(self):
        pin = SUBJECT_PINS["anthropic"]
        meter = CostMeter(1000, max_calls=10, max_output_tokens=4096)
        for bad in (0, -1, True, "many", None):
            with self.subTest(value=bad):
                if bad is None:
                    # None means "use the meter default", not malformed.
                    handle = meter.reserve(
                        call_ref="default", pin=pin, system_bytes=10, user_bytes=10
                    )
                    self.assertEqual(handle.reserved_output_tokens, 4096)
                    continue
                with self.assertRaises(ValueError):
                    meter.reserve(
                        call_ref="bad",
                        pin=pin,
                        system_bytes=10,
                        user_bytes=10,
                        max_output_tokens=bad,
                    )


class OpenAIBranchEvidenceTests(unittest.TestCase):
    """The openai responses-API branch must capture the same evidence."""

    @staticmethod
    def _fake_openai_module(*, status, output_text="SDK openai answer", with_usage=True):
        fake = types.ModuleType("openai")
        payload = {
            "id": "resp-openai-1",
            "model": "gpt-6-astra",
            "status": status,
            "output_text": output_text,
        }
        if with_usage:
            payload["usage"] = types.SimpleNamespace(
                input_tokens=111,
                output_tokens=222,
                total_tokens=333,
                input_tokens_details=types.SimpleNamespace(
                    cached_tokens=0, cache_write_tokens=0
                ),
                output_tokens_details=types.SimpleNamespace(reasoning_tokens=0),
            )
        response = types.SimpleNamespace(**payload)

        class _Responses:
            def create(self, **kwargs):
                self.kwargs = kwargs
                return response

        class _Client:
            def __init__(self, **kwargs):
                self.responses = _Responses()

        fake.OpenAI = _Client
        return fake

    @staticmethod
    def _request():
        return ProviderRequest(
            request_id="openai-sdk-test",
            vendor="openai",
            model="gpt-6-astra",
            system="system",
            user_content="user",
            max_output_tokens=512,
            timeout_seconds=30,
        )

    def test_incomplete_status_carries_usage_and_termination_evidence(self):
        fake = self._fake_openai_module(status="incomplete")
        with mock.patch.dict(sys.modules, {"openai": fake}):
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._request(), "fake-key")
        context = caught.exception.context
        self.assertIn("not clearly complete", str(caught.exception))
        self.assertEqual(context["stop_reason"], "incomplete")
        self.assertEqual(context["served_model"], "gpt-6-astra")
        self.assertEqual(
            context["usage"],
            {
                "input_tokens": 111,
                "output_tokens": 222,
                "ordinary_input_tokens": 111,
                "prompt_tokens": 111,
                "total_tokens": 333,
                "cache_read_input_tokens": 0,
                "cache_write_input_tokens": 0,
            },
        )
        self.assertEqual(context["response_chars"], len("SDK openai answer"))
        self.assertTrue(context["response_incomplete"])

    def test_complete_status_returns_usage_and_text(self):
        fake = self._fake_openai_module(status="completed")
        with mock.patch.dict(sys.modules, {"openai": fake}):
            with mock.patch.dict(os.environ, {}, clear=True):
                response = complete_via_sdk(self._request(), "fake-key")
        self.assertEqual(response.stop_reason, "completed")
        self.assertEqual(response.text, "SDK openai answer")
        self.assertEqual(
            response.usage.to_dict(),
            {
                "input_tokens": 111,
                "output_tokens": 222,
                "ordinary_input_tokens": 111,
                "prompt_tokens": 111,
                "total_tokens": 333,
                "cache_read_input_tokens": 0,
                "cache_write_input_tokens": 0,
            },
        )

    def test_missing_usage_keeps_termination_evidence_and_no_usage_key(self):
        fake = self._fake_openai_module(status="incomplete", with_usage=False)
        with mock.patch.dict(sys.modules, {"openai": fake}):
            with mock.patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ProviderTransportError) as caught:
                    complete_via_sdk(self._request(), "fake-key")
        context = caught.exception.context
        self.assertIn("no usage telemetry", str(caught.exception))
        self.assertNotIn("usage", context)  # accounting stays conservative
        self.assertEqual(context["stop_reason"], "incomplete")
        self.assertEqual(context["response_id"], "resp-openai-1")
        self.assertEqual(context["served_model"], "gpt-6-astra")
        self.assertEqual(context["response_chars"], len("SDK openai answer"))


class ForeignExceptionAndResumeTests(unittest.TestCase):
    def test_foreign_transport_exception_is_conservatively_unreconciled(self):
        def boom(request):
            raise RuntimeError("foreign transport failure")

        with tempfile.TemporaryDirectory() as tmp:
            paths = _smoke_paths(tmp)
            subject = MockTransport(boom, name="foreign-subject")
            judge = MockTransport(_complete_judge, name="unused-judge")
            result = dry_run(
                paths,
                smoke=True,
                subject_transport_factory=lambda: subject,
                judge_transport_factory=lambda: judge,
            )
            self.assertEqual(result["status"], "HALTED")
            self.assertEqual(result["halt_reason_code"], "TRANSPORT_ERROR")
            self.assertEqual(judge.call_count, 0)
            ledger = result["cost_ledger"]
            self.assertEqual(ledger["unreconciled_count"], 1)
            entry = ledger["calls"][0]
            self.assertFalse(entry["reconciled"])
            self.assertIsNone(entry["actual_cents"])
            self.assertEqual(entry["cost_cents"], entry["reserved_cents"])
            self.assertEqual(entry["reason_code"], "TRANSPORT_ERROR")
            self.assertIn("RuntimeError", entry["detail"])

    def test_ungraded_settlement_is_complete_in_the_atomic_snapshot(self):
        # An interrupted process must leave a self-consistent cost ledger: the
        # repaired accounting path snapshots the reconciled-ungraded entry right
        # after the call, so a resumed/restarted reader cannot double-charge it or
        # see a stale unreconciled block. Only the on-disk bytes are read here.
        pin = SUBJECT_PINS["anthropic"]
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = os.path.join(tmp, "cost-ledger.json")
            meter = CostMeter(
                1000, max_calls=5, max_output_tokens=512, snapshot_path=snapshot
            )
            handle = meter.reserve(
                call_ref="resume:case:WITH_SKILL:run-1:subject:anthropic",
                pin=pin,
                system_bytes=100,
                user_bytes=200,
                max_output_tokens=512,
            )
            meter.reconcile_ungraded_response(
                handle,
                input_tokens=120,
                output_tokens=500,
                served_model=pin.model,
                reason_code="TRANSPORT_ERROR",
                detail="truncated at max_tokens",
                stop_reason="max_tokens",
                response_id="resp-snapshot",
                response_chars=44,
            )
            with open(snapshot, encoding="utf-8") as handle_in:
                persisted = json.load(handle_in)
            self.assertEqual(persisted["call_count"], 1)
            self.assertEqual(persisted["unreconciled_count"], 0)
            self.assertEqual(unreconciled_calls(persisted), [])
            entry = persisted["calls"][0]
            self.assertTrue(entry["reconciled"])
            self.assertEqual(entry["response_state"], "UNGRADED_INCOMPLETE")
            self.assertEqual(entry["stop_reason"], "max_tokens")
            self.assertEqual(entry["response_id"], "resp-snapshot")
            self.assertEqual(persisted["spent_cents"], entry["actual_cents"])
            # A resumed reader reproduces the same totals from the snapshot.
            self.assertEqual(meter.to_dict()["spent_cents"], persisted["spent_cents"])


class DriftBranchTests(unittest.TestCase):
    def test_usage_above_the_reservation_fails_closed_without_reconciling(self):
        # Deliberately inconsistent provider usage exercises the conservative
        # drift branch (same semantics as reconcile()): the call is recorded
        # unreconciled, charged max(actual, reserved) and the run halts. "Usage
        # present" therefore implies "reconciled" only when usage fits the
        # reservation (F9).
        pin = SUBJECT_PINS["anthropic"]
        meter = CostMeter(1000, max_calls=5, max_output_tokens=1)
        handle = meter.reserve(
            call_ref="drift", pin=pin, system_bytes=1, user_bytes=1
        )
        self.assertLessEqual(handle.reserved_cents, 2)
        with self.assertRaises(CostCeilingHaltError) as caught:
            meter.reconcile_ungraded_response(
                handle,
                input_tokens=10_000_000,
                output_tokens=0,
                served_model=pin.model,
                reason_code="TRANSPORT_ERROR",
                detail="impossible usage",
                stop_reason="max_tokens",
            )
        self.assertEqual(caught.exception.reason_code, "BUDGET_CAP")
        self.assertTrue(meter.halted)
        halt = meter.halt_record
        self.assertIsNotNone(halt)
        self.assertEqual(halt["reason_code"], "BUDGET_CAP")
        ledger = meter.to_dict()
        self.assertEqual(ledger["unreconciled_count"], 1)
        entry = ledger["calls"][0]
        self.assertFalse(entry["reconciled"])
        self.assertEqual(entry["reason_code"], "BUDGET_CAP")
        # 10,000,000 input tokens * 200 cents/Mtok = 2,000 cents (literal).
        self.assertEqual(entry["actual_cents"], 2000)
        self.assertEqual(entry["cost_cents"], max(2000, entry["reserved_cents"]))
