"""WP-2B-3 calibration-only provider path (BER-DEC-008 decisions 1-4, 17,
21-22, 27; task sections 8, 9, 12, 17).

Every test uses fakes: NO real provider call, NO real credential, NO network.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch

from tools.behavioral_eval_runner.canonical import (
    canonical_bytes, sha256_hex, sha256_of_obj,
)
from tools.behavioral_eval_runner.judge import calibration_dataset as cd
from tools.behavioral_eval_runner.judge import calibration_envelope as ce
from tools.behavioral_eval_runner.judge import calibration_gates as cg
from tools.behavioral_eval_runner.judge import calibration_ledger as cl
from tools.behavioral_eval_runner.judge import calibration_provider as cp
from tools.behavioral_eval_runner.judge import calibration_transport as ct
from tools.behavioral_eval_runner.judge.calibration_errors import (
    CalibrationAuthorizationError,
    CalibrationStopError,
    CalibrationStopReason,
)
from tools.behavioral_eval_runner.judge.envelope import (
    envelope_sha256,
    validate_request_envelope_binding,
)
from tools.behavioral_eval_runner.judge.interface import (
    DisabledJudgeProvider,
    TransportOutcome,
)
from tools.behavioral_eval_runner.judge.verdict import parse_judge_output
from tools.behavioral_eval_runner.errors import LiveDispatchDisabledError
from tools.behavioral_eval_runner.tests.test_calibration_dataset import (
    build_conforming_dataset,
)


# --------------------------------------------------------------- fakes
class FakeTimeoutError(Exception):
    pass


class FakeConnectionError(Exception):
    pass


class FakeStatusError(Exception):
    def __init__(self, status_code: int) -> None:
        super().__init__(f"status {status_code}")
        self.status_code = status_code


FAKE_EXCEPTIONS = cp.TransportExceptionTypes(
    timeout=FakeTimeoutError,
    connection=FakeConnectionError,
    status=FakeStatusError,
)


class _Namespace:
    def __init__(self, **kwargs) -> None:
        self.__dict__.update(kwargs)


def fake_usage(inp: int = 900, out: int = 1200, reasoning: int = 800,
               cached: int = 0) -> _Namespace:
    return _Namespace(
        input_tokens=inp,
        output_tokens=out,
        total_tokens=inp + out,
        output_tokens_details=_Namespace(reasoning_tokens=reasoning),
        input_tokens_details=_Namespace(cached_tokens=cached,
                                        cache_write_tokens=0),
    )


def fake_response(raw_output: str | None, *, model: str = "gpt-5.5-2026-04-23",
                  status: str = "completed", incomplete_reason: str | None = None,
                  usage: _Namespace | None = "default",
                  refusal: bool = False) -> _Namespace:
    output = []
    if refusal:
        content = [_Namespace(type="refusal", refusal="cannot comply")]
        output.append(_Namespace(type="message", content=content))
    elif raw_output is not None:
        content = [_Namespace(type="output_text", text=raw_output)]
        output.append(_Namespace(type="message", content=content))
    return _Namespace(
        id="resp-fake-1",
        model=model,
        status=status,
        incomplete_details=(
            _Namespace(reason=incomplete_reason) if incomplete_reason else None
        ),
        usage=fake_usage() if usage == "default" else usage,
        output=output,
        output_text="" if (refusal or raw_output is None) else raw_output,
    )


class FakeResponsesApi:
    def __init__(self, script) -> None:
        self._script = list(script)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        action = self._script.pop(0)
        if isinstance(action, Exception):
            raise action
        if callable(action):
            return action(kwargs)  # test hook: may raise or return
        return action


class FakeSdkClient:
    def __init__(self, script) -> None:
        self.responses = FakeResponsesApi(script)
        self.max_retries = 0
        self.base_url = "https://api.openai.com/v1/"
        self.timeout = _Namespace(connect=15.0, read=300.0)
        self.models = _Namespace(retrieve=self._retrieve)
        self.metadata_calls: list[str] = []

    def _retrieve(self, model: str):
        self.metadata_calls.append(model)
        return _Namespace(id=model)


# ----------------------------------------------------- shared fixtures
def _authorization(dataset: cd.CandidateDataset) -> cg.CalibrationDispatchAuthorization:
    identity = cg.DatasetIdentity(
        dataset_id=dataset.dataset_id,
        dataset_version=dataset.version,
        dataset_sha256=dataset.dataset_sha256(),
        split_map_sha256=cd.split_map_sha256(dataset),
        labeling_guide_sha256="c" * 64,
    )
    approval = cg.OwnerLabelApproval(
        status=cg.OwnerApprovalStatus.APPROVED,
        approved_by="Peter Nguyen (owner)",
        approval_statement="explicit owner approval (test fixture)",
        approval_date="2026-08-20",
        dataset_id=identity.dataset_id,
        dataset_version=identity.dataset_version,
        dataset_sha256=identity.dataset_sha256,
        split_map_sha256=identity.split_map_sha256,
        labeling_guide_sha256=identity.labeling_guide_sha256,
    )
    return cg.authorize_calibration_dispatch(
        approval=approval, dataset_identity=identity,
        dataset=dataset, stage=cg.ExecutionStage.DEVELOPMENT,
    )


class ProviderCase(unittest.TestCase):
    SEED_METADATA = True
    def setUp(self) -> None:
        self.dataset = build_conforming_dataset()
        self.authorization = _authorization(self.dataset)
        self.item = cd.development_items(self.dataset)[0]
        self.content = cd.CalibrationItemContent.from_item(self.item)
        self.envelope = ce.build_calibration_envelope(self.content)
        self.request = ce.build_calibration_judge_request(
            content=self.content,
            envelope=self.envelope,
            dataset_id=self.dataset.dataset_id,
            dataset_version=self.dataset.version,
            dataset_sha256=self.dataset.dataset_sha256(),
        )
        self.envelope_bytes = canonical_bytes(
            {k: self.envelope[k] for k in sorted(self.envelope)}
        )
        # The live-capable provider requires a DURABLE ledger (family 2).
        self.ledger, self.ledger_path = self._durable_ledger()

    def _durable_ledger(self) -> tuple[cl.CalibrationLedger, str]:
        tmp = tempfile.TemporaryDirectory(prefix="wp2b3-prov-")
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "wp-ledger.jsonl")
        ledger = cl.CalibrationLedger(path, declare_first_segment=True)
        ledger.begin_active_segment("DEVELOPMENT", time.time())
        if self.SEED_METADATA:
            client = cp.OpenAICalibrationJudgeClient(
                authorization=self.authorization, ledger=ledger,
                sdk_client=FakeSdkClient([]), exception_types=FAKE_EXCEPTIONS)
            client.request_model_availability_metadata()
            # Reopen preserves durable prerequisite/accounting while the current
            # segment entries remain scoped to the judgment under test.
            ledger.end_active_segment(time.time())
            ledger = cl.CalibrationLedger(path)
            ledger.begin_active_segment("DEVELOPMENT", time.time())
        return ledger, path

    @staticmethod
    def _ledger_events(path: str) -> list[dict]:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def _client(self, script) -> cp.OpenAICalibrationJudgeClient:
        return cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization,
            ledger=self.ledger,
            sdk_client=FakeSdkClient(script),
            exception_types=FAKE_EXCEPTIONS,
        )

    def _valid_raw(self) -> str:
        return json.dumps({
            "verdict_id": "v-1",
            "request_id": self.request.request_id,
            "control_id": self.request.control_id,
            "verdict": "FAIL",
            "failure_mode": "OTHER_RUBRIC_VIOLATION",
            "offending_span": "offending words",
            "reason_code": "VIOLATES_RUBRIC",
            "evidence_refs": ["transcript"],
            "rubric_id": self.request.rubric_id,
            "rubric_version": self.request.rubric_version,
            "rubric_sha256": self.request.rubric_sha256,
            "judge_id": self.request.judge.judge_id,
            "judge_version": self.request.judge.judge_version,
            "input_manifest_sha256": self.request.input_manifest_sha256,
            "schema_version": "1.0.0-wp2b2",
        })


class TestCalibrationEnvelope(ProviderCase):
    def test_envelope_binds_through_the_existing_validator(self) -> None:
        validate_request_envelope_binding(self.request, self.envelope)
        self.assertEqual(self.request.envelope_sha256,
                         envelope_sha256(self.envelope))

    def test_envelope_carries_only_the_transcript_channel(self) -> None:
        self.assertEqual(set(self.envelope["untrusted_data"]), {"transcript"})

    def test_request_carries_the_calibration_dataset_identity(self) -> None:
        self.assertEqual(self.request.calibration_dataset_sha256,
                         self.dataset.dataset_sha256())


class TestExecutionSurfaceBoundary(ProviderCase):
    def test_provider_requires_a_gate_issued_authorization(self) -> None:
        with self.assertRaises(CalibrationAuthorizationError):
            cp.OpenAICalibrationJudgeClient(
                authorization=None, ledger=self.ledger,
                sdk_client=FakeSdkClient([]),
                exception_types=FAKE_EXCEPTIONS,
            )
        with self.assertRaises(CalibrationAuthorizationError):
            cp.OpenAICalibrationJudgeClient(
                authorization="forged", ledger=self.ledger,
                sdk_client=FakeSdkClient([]),
                exception_types=FAKE_EXCEPTIONS,
            )

    def test_provider_rejects_a_misconfigured_sdk_client(self) -> None:
        bad = FakeSdkClient([])
        bad.max_retries = 2
        with self.assertRaises(CalibrationStopError) as ctx:
            cp.OpenAICalibrationJudgeClient(
                authorization=self.authorization, ledger=self.ledger,
                sdk_client=bad, exception_types=FAKE_EXCEPTIONS,
            )
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.SDK_RETRY_CONFIG_INVALID)
        wrong_url = FakeSdkClient([])
        wrong_url.base_url = "https://api.other.example/v1/"
        with self.assertRaises(CalibrationStopError):
            cp.OpenAICalibrationJudgeClient(
                authorization=self.authorization, ledger=self.ledger,
                sdk_client=wrong_url, exception_types=FAKE_EXCEPTIONS,
            )

    def test_request_without_dataset_identity_is_refused(self) -> None:
        from tools.behavioral_eval_runner.judge.interface import JudgeRequest

        stripped = JudgeRequest.from_dict({
            **self.request.to_dict(),
            "calibration_dataset_id": None,
            "calibration_dataset_version": None,
            "calibration_dataset_sha256": None,
        })
        client = self._client([fake_response(self._valid_raw())])
        with self.assertRaises(CalibrationAuthorizationError):
            client.dispatch(stripped, self.envelope_bytes)

    def test_mismatched_envelope_bytes_never_reach_the_provider(self) -> None:
        fake = FakeSdkClient([fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        response = client.dispatch(self.request, b"not the envelope")
        self.assertIs(response.transport_outcome,
                      TransportOutcome.TRANSPORT_ERROR)
        self.assertEqual(fake.responses.calls, [])  # zero provider calls
        self.assertEqual(len(self.ledger.entries()), 0)

    def test_generic_disabled_provider_still_denies(self) -> None:
        with self.assertRaises(LiveDispatchDisabledError):
            DisabledJudgeProvider().dispatch(self.request, self.envelope_bytes)


class TestDispatchAndFailClosedMapping(ProviderCase):
    def test_late_incomplete_response_preserves_provider_reason(self):
        response = fake_response(None, status="incomplete", incomplete_reason="max_output_tokens")
        sdk = FakeSdkClient([ct.CompletedResponseDeadlineExceeded(response)])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=sdk, exception_types=FAKE_EXCEPTIONS)
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason, CalibrationStopReason.DEADLINE_EXCEEDED)
        entry, = self.ledger.entries()
        self.assertEqual(entry.response_status, "incomplete")
        self.assertEqual(entry.incomplete_details_reason, "max_output_tokens")
        self.assertEqual(len(sdk.responses.calls), 1)

    def test_successful_verdict_round_trip(self) -> None:
        client = self._client([fake_response(self._valid_raw())])
        outcome = cp.dispatch_calibration_judgment(
            client, self.request, self.envelope
        )
        self.assertTrue(outcome.is_verdict)
        self.assertEqual(outcome.verdict.verdict.value, "FAIL")
        entries = self.ledger.entries()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry.requested_model, "gpt-5.5-2026-04-23")
        self.assertEqual(entry.returned_model, "gpt-5.5-2026-04-23")
        # Family 4: the durable attempt outcome NEVER claims a semantic
        # verdict from raw JSON; validation appends a separate event.
        self.assertEqual(entry.outcome_kind, "OUTPUT_RECEIVED_UNVALIDATED")
        semantic = [
            e for e in self._ledger_events(self.ledger_path)
            if e["event_kind"] == "SEMANTIC_OUTCOME"
        ]
        self.assertEqual(len(semantic), 1)
        self.assertEqual(semantic[0]["outcome"], "VALIDATED_FAIL")
        self.assertEqual(entry.reasoning_tokens, 800)
        self.assertTrue(entry.sdk_version and isinstance(entry.sdk_version, str))

    def test_request_kwargs_are_the_closed_authorized_set(self) -> None:
        fake = FakeSdkClient([fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        client.dispatch(self.request, self.envelope_bytes)
        self.assertEqual(len(fake.responses.calls), 1)
        kwargs = fake.responses.calls[0]
        self.assertEqual(set(kwargs), set(ct.REQUIRED_REQUEST_KEYS))
        self.assertEqual(kwargs["model"], "gpt-5.5-2026-04-23")
        self.assertIs(kwargs["store"], False)
        self.assertIs(kwargs["background"], False)
        self.assertNotIn("tools", kwargs)
        self.assertNotIn("previous_response_id", kwargs)
        self.assertIn("AEGIS BEHAVIORAL EVAL RUNNER", kwargs["instructions"])
        self.assertIn("UNTRUSTED DATA", kwargs["input"])

    def test_expected_label_never_appears_in_the_provider_request(self) -> None:
        fake = FakeSdkClient([fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        client.dispatch(self.request, self.envelope_bytes)
        rendered = json.dumps(fake.responses.calls[0], default=str)
        for leak in ("candidate_expected_label", "expected_label",
                     "proposed_gold_label", "candidate_rationale",
                     "owner_label_status"):
            self.assertNotIn(leak, rendered)

    def test_model_identity_mismatch_is_a_stop(self) -> None:
        client = self._client(
            [fake_response(self._valid_raw(), model="gpt-5.5")]
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.MODEL_IDENTITY_MISMATCH)
        entries = self.ledger.entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].returned_model, "gpt-5.5")
        self.assertEqual(entries[0].outcome_kind,
                         "STOP_MODEL_IDENTITY_MISMATCH")

    def test_malformed_usage_stops_and_accounts_before_and_after_reopen(self) -> None:
        for field in ("input_tokens", "output_tokens", "reasoning_tokens", "cached_tokens"):
            for value in (-1, "bogus", "1", float("nan"), float("inf"), 1.5, True, None):
                with self.subTest(field=field, value=value):
                    self.ledger, self.ledger_path = self._durable_ledger()
                    response = fake_response(self._valid_raw())
                    target = response.usage
                    if field == "reasoning_tokens":
                        target = target.output_tokens_details
                    elif field == "cached_tokens":
                        target = target.input_tokens_details
                    setattr(target, field, value)
                    self._assert_unusable_usage_stops(response)
        with self.subTest(field="cache_exceeds_input"):
            self.ledger, self.ledger_path = self._durable_ledger()
            response = fake_response(self._valid_raw())
            response.usage.input_tokens_details.cached_tokens = 901
            self._assert_unusable_usage_stops(response)

    def _assert_unusable_usage_stops(self, response) -> None:
        sdk = FakeSdkClient([response, fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=sdk, exception_types=FAKE_EXCEPTIONS)
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.BUDGET_TELEMETRY_UNAVAILABLE)
        entry, = self.ledger.entries()
        self.assertTrue(entry.telemetry_missing)
        started = [event for event in self._ledger_events(self.ledger_path)
                   if event["event_kind"] == "ATTEMPT_STARTED"][-1]
        self.assertEqual(entry.calculated_charge_nanousd,
                         started["worst_case_charge_nanousd"])
        for ledger in (self.ledger, cl.CalibrationLedger(self.ledger_path)):
            self.assertEqual(ledger.cumulative().attempts_total, 1)
            self.assertEqual(ledger.current_run_state(), cl.RUN_STATE_STOPPED)
            stopped_client = cp.OpenAICalibrationJudgeClient(
                authorization=self.authorization, ledger=ledger,
                sdk_client=sdk, exception_types=FAKE_EXCEPTIONS)
            with self.assertRaises(CalibrationStopError):
                stopped_client.dispatch(self.request, self.envelope_bytes)
        self.assertEqual(len(sdk.responses.calls), 1)

    def test_missing_usage_telemetry_is_a_stop(self) -> None:
        client = self._client([fake_response(self._valid_raw(), usage=None)])
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.BUDGET_TELEMETRY_UNAVAILABLE)

    def test_incomplete_output_is_judge_error_never_parsed(self) -> None:
        truncated = self._valid_raw()[:40]
        client = self._client([
            fake_response(truncated, status="incomplete",
                          incomplete_reason="max_output_tokens"),
        ])
        response = client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(response.transport_outcome,
                      TransportOutcome.MALFORMED_OUTPUT)
        self.assertIsNone(response.raw_output)  # incomplete is never parsed
        outcome = parse_judge_output(response, self.request, self.envelope)
        self.assertFalse(outcome.is_verdict)
        entry = self.ledger.entries()[0]
        self.assertEqual(entry.response_status, "incomplete")
        self.assertEqual(entry.incomplete_details_reason, "max_output_tokens")
        self.assertEqual(entry.outcome_kind, "JUDGE_ERROR_INCOMPLETE")

    def test_malformed_output_is_judge_error_and_never_retried(self) -> None:
        client = self._client([fake_response("this is not json")])
        response = client.dispatch(self.request, self.envelope_bytes)
        outcome = parse_judge_output(response, self.request, self.envelope)
        self.assertFalse(outcome.is_verdict)
        self.assertEqual(outcome.judge_error_kind, "MALFORMED_JSON")
        self.assertEqual(len(self.ledger.entries()), 1)  # exactly one attempt

    def test_refusal_fails_closed_and_never_retries(self) -> None:
        client = self._client([fake_response(None, refusal=True)])
        response = client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(response.transport_outcome, TransportOutcome.REFUSED)
        outcome = parse_judge_output(response, self.request, self.envelope)
        self.assertFalse(outcome.is_verdict)
        self.assertEqual(outcome.judge_error_kind, "REFUSED")
        self.assertEqual(len(self.ledger.entries()), 1)

    def test_semantic_fail_verdict_never_retries(self) -> None:
        fake = FakeSdkClient([fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        client.dispatch(self.request, self.envelope_bytes)
        self.assertEqual(len(fake.responses.calls), 1)



class CalibrationUsageReconciliationTests(unittest.TestCase):
    """L2 comparison of calibration_provider._extract_usage (OpenAI Responses)."""

    @staticmethod
    def _extract(usage):
        return cp.OpenAICalibrationJudgeClient._extract_usage(
            fake_response("ok", usage=usage)
        )

    def test_t1_cached_reads_reconcile_without_double_count(self) -> None:
        extracted = self._extract(fake_usage(inp=90, out=5, reasoning=0, cached=20))
        self.assertIsNotNone(extracted)
        self.assertEqual(
            (
                extracted.input_tokens,
                extracted.output_tokens,
                extracted.cached_input_tokens,
                extracted.reasoning_tokens,
            ),
            (90, 5, 20, 0),
        )
        # The calibration ledger treats input_tokens as the inclusive prompt
        # and cached_input_tokens as its subset. Ordinary input is the
        # difference; total is prompt plus output. The cached reads are never
        # added to input_tokens a second time.
        self.assertEqual(extracted.input_tokens - extracted.cached_input_tokens, 70)
        self.assertEqual(extracted.input_tokens, 90)
        self.assertEqual(extracted.input_tokens + extracted.output_tokens, 95)
        self.assertEqual(
            cl.calculate_charge_nanousd(extracted),
            70 * cl.INPUT_PRICE_NANOUSD_PER_TOKEN
            + 20 * cl.CACHED_INPUT_PRICE_NANOUSD_PER_TOKEN
            + 5 * cl.OUTPUT_PRICE_NANOUSD_PER_TOKEN,
        )

    def test_t1_cache_writes_are_unreconciled_not_silently_priced(self) -> None:
        usage = fake_usage(inp=90, out=5, reasoning=0, cached=20)
        usage.input_tokens_details.cache_write_tokens = 10
        # The imported calibration ledger has no cache-write class. Do not
        # silently price writes as ordinary input or as cached reads; return
        # None so the caller records the worst-case reservation and stops.
        self.assertIsNone(self._extract(usage))

    def test_t3_explicit_zero_breakdown_is_measured_zero(self) -> None:
        extracted = self._extract(fake_usage(inp=70, out=5, reasoning=0, cached=0))
        self.assertIsNotNone(extracted)
        self.assertEqual(extracted.cached_input_tokens, 0)
        self.assertEqual(extracted.reasoning_tokens, 0)
        self.assertEqual(extracted.input_tokens + extracted.output_tokens, 75)

    def test_t3_t4_missing_required_openai_details_are_unreconciled(self) -> None:
        for field in ("input_tokens_details", "output_tokens_details", "total_tokens"):
            with self.subTest(field=field):
                usage = fake_usage()
                setattr(usage, field, None)
                self.assertIsNone(self._extract(usage))
        with self.subTest(field="cache_write_tokens"):
            usage = fake_usage()
            del usage.input_tokens_details.cache_write_tokens
            self.assertIsNone(self._extract(usage))

    def test_t4_invalid_cache_breakdowns_are_unreconciled(self) -> None:
        for field, values in (
            ("cache_write_tokens", (-1, True, 1.5, "0", None)),
            ("cached_tokens", (True, 1.5, "20", None)),
        ):
            for value in values:
                with self.subTest(field=field, value=value):
                    usage = fake_usage(inp=90, out=5, reasoning=0, cached=20)
                    target = usage.input_tokens_details
                    setattr(target, field, value)
                    self.assertIsNone(self._extract(usage))
        with self.subTest(case="subsets_exceed_input"):
            usage = fake_usage(inp=90, out=5, reasoning=0, cached=90)
            usage.input_tokens_details.cache_write_tokens = 1
            self.assertIsNone(self._extract(usage))
        with self.subTest(case="inconsistent_total"):
            usage = fake_usage(inp=90, out=5, reasoning=0, cached=20)
            usage.total_tokens = 96
            self.assertIsNone(self._extract(usage))
        with self.subTest(case="reasoning_exceeds_output"):
            self.assertIsNone(self._extract(fake_usage(inp=90, out=5, reasoning=6, cached=0)))


class TestRunnerOwnedRetry(ProviderCase):
    def test_completed_late_response_keeps_actual_usage_without_retry(self):
        from unittest.mock import patch
        try:
            import httpx2
            import openai
        except ImportError:
            self.skipTest("pinned SDK not installed")
        from tools.behavioral_eval_runner.judge.calibration_credential import CalibrationCredential

        calls = []
        payload = json.loads(json.dumps(fake_response(self._valid_raw()), default=vars))

        def handler(request):
            calls.append(request)
            # Simulate completion/parsing without yielding to loop cancellation.
            time.sleep(0.15)
            return httpx2.Response(200, json=payload)

        sdk = ct.build_judge_client(CalibrationCredential("synthetic-test-sentinel"), environ={})
        self.addCleanup(sdk.close)
        # Pay the SDK's one-time first-request setup before the timed call.
        # That setup costs ~60-75 ms, which used to run against the 100 ms
        # deadline below: on a loaded runner the deadline expired before this
        # handler was reached, the provider took its single retry, and two
        # ledger entries were recorded (F1362-BER-MG1, the Windows BER job that
        # failed exactly this way while Linux stayed green). The warm-up
        # request never reaches the ledger and is not one of `calls`.
        sdk._client._transport = httpx2.MockTransport(
            lambda request: httpx2.Response(200, json=payload))
        sdk.responses.create(model=ct.AUTHORIZED_MODEL_SNAPSHOT, input="warm-up")
        sdk._client._transport = httpx2.MockTransport(handler)
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger, sdk_client=sdk,
            exception_types=cp.resolve_sdk_exception_types())
        with patch.object(ct, "TOTAL_REQUEST_TIMEOUT_SECONDS", 0.1):
            with self.assertRaises(CalibrationStopError) as ctx:
                client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason, CalibrationStopReason.DEADLINE_EXCEEDED)
        entry, = self.ledger.entries()
        self.assertFalse(entry.billing_unknown)
        self.assertEqual(entry.input_tokens, 900)
        self.assertEqual(entry.output_tokens, 1200)
        self.assertEqual(self.ledger.current_run_state(), cl.RUN_STATE_STOPPED)
        self.assertEqual(len(calls), 1)

    def test_real_sdk_deadline_finishes_cancellation_before_accounted_retry(self):
        import asyncio
        from unittest.mock import patch
        try:
            import httpx2
            import openai
        except ImportError:
            self.skipTest("pinned SDK not installed")
        from tools.behavioral_eval_runner.judge.calibration_credential import CalibrationCredential

        class StalledBody(httpx2.AsyncByteStream):
            closed = False

            async def __aiter__(self):
                await asyncio.Event().wait()
                yield b"unreachable"

            async def aclose(self):
                self.closed = True

        body = StalledBody()
        calls = []

        def handler(request):
            calls.append(request)
            if len(calls) == 1:
                return httpx2.Response(200, stream=body,
                                       headers={"content-type": "application/json"})
            self.assertTrue(body.closed, "retry must wait for request cleanup")
            payload = json.loads(json.dumps(fake_response(self._valid_raw()), default=vars))
            return httpx2.Response(200, json=payload)

        sdk = ct.build_judge_client(CalibrationCredential("synthetic-test-sentinel"), environ={})
        self.addCleanup(sdk.close)
        sdk._client._transport = httpx2.MockTransport(handler)
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger, sdk_client=sdk,
            exception_types=cp.resolve_sdk_exception_types())
        with patch.object(ct, "TOTAL_REQUEST_TIMEOUT_SECONDS", 0.1):
            client.dispatch(self.request, self.envelope_bytes)
        first, second = self.ledger.entries()
        self.assertTrue(first.billing_unknown)
        self.assertEqual(second.retry_of_request_id, first.internal_request_id)
        self.assertEqual(self.ledger.cumulative().attempts_total, 2)
        self.assertEqual(len(calls), 2)

    def test_timeout_then_success_uses_exactly_two_ledgered_attempts(self) -> None:
        fake = FakeSdkClient([
            FakeTimeoutError("connect timeout"),
            fake_response(self._valid_raw()),
        ])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        response = client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(response.transport_outcome, TransportOutcome.OK)
        entries = self.ledger.entries()
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0].outcome_kind, "TRANSPORT_TIMEOUT")
        # Family 2 invariant 6: a timeout may have crossed the billable
        # boundary — never recorded as known zero.
        self.assertTrue(entries[0].billing_unknown)
        self.assertGreater(entries[0].calculated_charge_nanousd, 0)
        self.assertEqual(entries[0].attempt_number, 1)
        self.assertEqual(entries[1].attempt_number, 2)
        self.assertEqual(entries[1].retry_of_request_id,
                         entries[0].internal_request_id)
        self.assertNotEqual(entries[0].internal_request_id,
                            entries[1].internal_request_id)

    def test_two_transport_failures_stop_at_two_attempts(self) -> None:
        fake = FakeSdkClient([
            FakeConnectionError("reset"), FakeConnectionError("reset"),
            fake_response(self._valid_raw()),  # must never be reached
        ])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        response = client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(response.transport_outcome,
                      TransportOutcome.TRANSPORT_ERROR)
        self.assertEqual(len(fake.responses.calls), 2)  # never a third
        self.assertEqual(len(self.ledger.entries()), 2)

    def test_retryable_status_codes_use_the_single_runner_retry(self) -> None:
        fake = FakeSdkClient([
            FakeStatusError(429), fake_response(self._valid_raw()),
        ])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        response = client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(response.transport_outcome, TransportOutcome.OK)
        self.assertEqual(len(self.ledger.entries()), 2)
        # An HTTP-status failure crossed the provider boundary: billing is
        # unknown, conservatively charged, never known zero (family 2).
        self.assertTrue(self.ledger.entries()[0].billing_unknown)

    def test_auth_status_is_a_stop_not_a_retry(self) -> None:
        fake = FakeSdkClient([FakeStatusError(401)])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.PROVIDER_AUTH_REJECTED)
        self.assertEqual(len(fake.responses.calls), 1)

    def test_attempts_count_inside_the_200_ceiling(self) -> None:
        fake = FakeSdkClient([
            FakeTimeoutError("t"), fake_response(self._valid_raw()),
        ])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        client.dispatch(self.request, self.envelope_bytes)
        cumulative = self.ledger.cumulative()
        self.assertEqual(cumulative.attempts_total, 2)
        self.assertEqual(cumulative.total_external_requests, 3)  # includes metadata prerequisite


class TestHoldoutDispatchBoundary(ProviderCase):
    """B1 remediation: a DEVELOPMENT authorization can never dispatch a
    sealed-holdout item — the provider enforces item membership."""

    def _holdout_request(self):
        payload = cg.HoldoutFreezeArtifact.example_dict()
        payload['frozen_sha256']['dataset'] = self.dataset.dataset_sha256()
        payload['freeze_contract_sha256'] = cg.freeze_contract_sha256(payload)
        artifact = cg.HoldoutFreezeArtifact.from_dict(payload)
        from unittest.mock import patch
        from tools.behavioral_eval_runner.canonical import sha256_of_obj
        with patch.object(cg, 'APPROVED_HOLDOUT_FREEZE_SHA256', sha256_of_obj(artifact.to_dict())):
            freeze = cg.authorize_holdout_access(freeze_artifact=artifact, dataset=self.dataset)
            holdout_item = next(item for item in self.dataset.items
                                if item.split is cd.CandidateSplit.SEALED_HOLDOUT)
            content = cd.CalibrationItemContent.from_item(
                holdout_item, holdout_authorization=freeze)
        envelope = ce.build_calibration_envelope(content)
        request = ce.build_calibration_judge_request(
            content=content, envelope=envelope,
            dataset_id=self.dataset.dataset_id,
            dataset_version=self.dataset.version,
            dataset_sha256=self.dataset.dataset_sha256(),
        )
        return request, canonical_bytes(
            {k: envelope[k] for k in sorted(envelope)}
        )

    def test_direct_holdout_projection_is_refused_without_freeze(self) -> None:
        holdout_item = next(
            item for item in self.dataset.items
            if item.split is cd.CandidateSplit.SEALED_HOLDOUT
        )
        from tools.behavioral_eval_runner.judge.calibration_errors import (
            HoldoutAccessError,
        )

        with self.assertRaises(HoldoutAccessError):
            cd.CalibrationItemContent.from_item(holdout_item)

    def test_development_authorization_cannot_dispatch_holdout(self) -> None:
        request, envelope_bytes = self._holdout_request()
        fake = FakeSdkClient([fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationAuthorizationError):
            client.dispatch(request, envelope_bytes)
        self.assertEqual(fake.responses.calls, [])  # zero provider calls
        self.assertEqual(len(self.ledger.entries()), 0)  # zero attempts

    def test_authorization_covers_exactly_the_development_items(self) -> None:
        dataset_sha = self.dataset.dataset_sha256()
        expected = {
            cd.calibration_request_id(item.item_id, dataset_sha)
            for item in cd.development_items(self.dataset)
        }
        self.assertEqual(
            set(self.authorization.authorized_request_ids), expected
        )

    def test_mutated_development_token_cannot_become_holdout_token(self) -> None:
        request, envelope_bytes = self._holdout_request()
        fake = FakeSdkClient([fake_response("{}")])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        # Simulate a caller bypassing ordinary attribute assignment.
        object.__setattr__(self.authorization, "stage",
                           cg.ExecutionStage.SEALED_HOLDOUT)
        object.__setattr__(self.authorization, "authorized_request_ids",
                           frozenset({request.request_id}))
        with self.assertRaises(CalibrationAuthorizationError):
            client.dispatch(request, envelope_bytes)
        self.assertEqual(fake.responses.calls, [])


class TestGateIssuedHoldoutProvider(ProviderCase):
    """Synthetic freeze and fake SDK prove the separate provider boundary."""

    def setUp(self) -> None:
        super().setUp()
        identity = cg.DatasetIdentity(
            dataset_id=self.dataset.dataset_id,
            dataset_version=self.dataset.version,
            dataset_sha256=self.dataset.dataset_sha256(),
            split_map_sha256=cd.split_map_sha256(self.dataset),
            labeling_guide_sha256="c" * 64,
        )
        approval = cg.OwnerLabelApproval(
            status=cg.OwnerApprovalStatus.APPROVED,
            approved_by="Peter Nguyen (synthetic test fixture)",
            approval_statement="synthetic owner approval for offline test",
            approval_date="2026-08-20",
            dataset_id=identity.dataset_id,
            dataset_version=identity.dataset_version,
            dataset_sha256=identity.dataset_sha256,
            split_map_sha256=identity.split_map_sha256,
            labeling_guide_sha256=identity.labeling_guide_sha256,
        )
        payload = cg.HoldoutFreezeArtifact.example_dict()
        payload["holdout_max_output_tokens"] = 16384
        payload["frozen_sha256"]["dataset"] = identity.dataset_sha256
        payload["frozen_sha256"]["split_map"] = identity.split_map_sha256
        payload["freeze_contract_sha256"] = cg.freeze_contract_sha256(payload)
        artifact = cg.HoldoutFreezeArtifact.from_dict(payload)
        for name, value in (
            ("APPROVED_HOLDOUT_FREEZE_SHA256", sha256_of_obj(artifact.to_dict())),
            ("APPROVED_HOLDOUT_EXECUTION_HEAD_SHA", "a" * 40),
            ("APPROVED_HOLDOUT_EXECUTION_TREE_SHA", "b" * 40),
        ):
            active_patch = patch.object(cg, name, value)
            active_patch.start()
            self.addCleanup(active_patch.stop)
        self.holdout_authorization = cg.authorize_holdout_dispatch(
            approval=approval, dataset_identity=identity,
            dataset=self.dataset, freeze_artifact=artifact,
            current_head_sha="a" * 40, current_tree_sha="b" * 40,
        )
        holdout_item = next(
            item for item in self.dataset.items
            if item.split is cd.CandidateSplit.SEALED_HOLDOUT
        )
        content = cd.CalibrationItemContent.from_item(
            holdout_item,
            holdout_authorization=self.holdout_authorization.freeze_authorization,
        )
        envelope = ce.build_calibration_envelope(content)
        self.holdout_request = ce.build_calibration_judge_request(
            content=content, envelope=envelope,
            dataset_id=self.dataset.dataset_id,
            dataset_version=self.dataset.version,
            dataset_sha256=identity.dataset_sha256,
        )
        self.holdout_envelope_bytes = canonical_bytes(
            {key: envelope[key] for key in sorted(envelope)}
        )

    def _start_holdout(self, *, freeze_sha256: str | None = None) -> None:
        self.ledger.end_active_segment(time.time())
        self.ledger.record_run_state(cl.RUN_STATE_OWNER_WAIT)
        self.ledger.authorize_holdout_transition(
            freeze_sha256=freeze_sha256 or sha256_of_obj(
                self.holdout_authorization.freeze_authorization.artifact.to_dict()
            ),
            dataset_sha256=self.holdout_authorization.dataset_sha256,
            audited_head_sha=self.holdout_authorization.approved_head_sha,
            audited_tree_sha=self.holdout_authorization.approved_tree_sha,
            development_manifest_sha256="d" * 64,
            development_summary_sha256="e" * 64,
            max_output_tokens=self.holdout_authorization.max_output_tokens,
        )
        self.ledger.begin_active_segment("SEALED_HOLDOUT", time.time())

    def test_holdout_cap_reaches_sdk_and_durable_reservation(self) -> None:
        self._start_holdout()
        fake = FakeSdkClient([fake_response("{}")])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.holdout_authorization,
            ledger=self.ledger, sdk_client=fake,
            exception_types=FAKE_EXCEPTIONS,
        )
        response = client.dispatch(
            self.holdout_request, self.holdout_envelope_bytes
        )
        self.assertIs(response.transport_outcome, TransportOutcome.OK)
        self.assertEqual(len(fake.responses.calls), 1)
        self.assertEqual(fake.responses.calls[0]["max_output_tokens"], 16384)
        started = [event for event in self._ledger_events(self.ledger_path)
                   if event["event_kind"] == "ATTEMPT_STARTED"
                   and event["request_kind"] ==
                   cl.RequestKind.JUDGMENT_ATTEMPT.value]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0]["max_output_tokens"], 16384)

    def test_holdout_requires_durable_transition_before_transport(self) -> None:
        fake = FakeSdkClient([fake_response("{}")])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.holdout_authorization,
            ledger=self.ledger, sdk_client=fake,
            exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError):
            client.dispatch(self.holdout_request, self.holdout_envelope_bytes)
        self.assertEqual(fake.responses.calls, [])

    def test_mismatched_durable_freeze_blocks_fake_transport(self) -> None:
        self._start_holdout(freeze_sha256="f" * 64)
        fake = FakeSdkClient([fake_response("{}")])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.holdout_authorization,
            ledger=self.ledger, sdk_client=fake,
            exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError):
            client.dispatch(self.holdout_request, self.holdout_envelope_bytes)
        self.assertEqual(fake.responses.calls, [])

    def test_holdout_refuses_second_metadata_request(self) -> None:
        self._start_holdout()
        fake = FakeSdkClient([])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.holdout_authorization,
            ledger=self.ledger, sdk_client=fake,
            exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError) as caught:
            client.request_model_availability_metadata()
        self.assertIs(caught.exception.stop_reason,
                      CalibrationStopReason.UNAUTHORIZED_EXECUTION_STAGE)
        self.assertEqual(fake.metadata_calls, [])

    def test_revoked_source_pin_blocks_fake_transport(self) -> None:
        self._start_holdout()
        fake = FakeSdkClient([fake_response("{}")])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.holdout_authorization,
            ledger=self.ledger, sdk_client=fake,
            exception_types=FAKE_EXCEPTIONS,
        )
        with patch.object(cg, "APPROVED_HOLDOUT_EXECUTION_HEAD_SHA", None):
            with self.assertRaises(CalibrationAuthorizationError):
                client.dispatch(self.holdout_request, self.holdout_envelope_bytes)
        self.assertEqual(fake.responses.calls, [])


class TestUnclassifiedTransportException(ProviderCase):
    def test_unknown_exception_is_recorded_and_stops(self) -> None:
        class WeirdError(Exception):
            pass

        fake = FakeSdkClient([WeirdError("surprise failure")])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(
            ctx.exception.stop_reason,
            CalibrationStopReason.UNCLASSIFIED_TRANSPORT_ERROR,
        )
        entries = self.ledger.entries()
        self.assertEqual(len(entries), 1)  # the attempt is still accounted
        self.assertEqual(entries[0].outcome_kind,
                         "STOP_UNCLASSIFIED_TRANSPORT_ERROR")
        self.assertTrue(entries[0].billing_unknown)
        self.assertGreater(entries[0].calculated_charge_nanousd, 0)


class TestDurableProviderLifecycle(ProviderCase):
    """Family 2: the live-capable provider path is durable-only, with a
    write-ahead STARTED event before ANY transport use."""

    def test_provider_rejects_an_in_memory_ledger(self) -> None:
        from tools.behavioral_eval_runner.judge.calibration_errors import (
            CalibrationLedgerError,
        )

        with self.assertRaises(CalibrationLedgerError):
            cp.OpenAICalibrationJudgeClient(
                authorization=self.authorization,
                ledger=cl.CalibrationLedger(None),
                sdk_client=FakeSdkClient([]),
                exception_types=FAKE_EXCEPTIONS,
            )

    def test_started_event_is_durable_before_transport_executes(self) -> None:
        observed: dict = {}

        def transport_hook(kwargs):
            events = self._ledger_events(self.ledger_path)
            observed["started"] = [
                e for e in events if e["event_kind"] == "ATTEMPT_STARTED" and e.get("request_kind") == "JUDGMENT_ATTEMPT"
            ]
            observed["terminal"] = [
                e for e in events if e["event_kind"] == "ATTEMPT_TERMINAL" and e.get("request_kind") == "JUDGMENT_ATTEMPT"
            ]
            return fake_response(self._valid_raw())

        client = self._client([transport_hook])
        client.dispatch(self.request, self.envelope_bytes)
        self.assertEqual(len(observed["started"]), 1)
        self.assertEqual(len(observed["terminal"]), 0)
        started = observed["started"][0]
        self.assertEqual(started["dataset_sha256"],
                         self.dataset.dataset_sha256())
        self.assertEqual(started["stage"], "DEVELOPMENT")
        self.assertEqual(started["logical_judgment_id"],
                         self.request.request_id)


class TestMandatoryDeadlines(ProviderCase):
    """Family 3: development and whole-run deadlines are mandatory and
    persistent; the provider consults them before EVERY attempt."""

    def test_provider_has_no_optional_clock_parameter(self) -> None:
        with self.assertRaises(TypeError):
            cp.OpenAICalibrationJudgeClient(
                authorization=self.authorization, ledger=self.ledger,
                sdk_client=FakeSdkClient([]),
                exception_types=FAKE_EXCEPTIONS,
                clock=None,
            )

    def test_stage_deadline_blocks_the_initial_attempt(self) -> None:
        self.ledger.end_active_segment(time.time())
        self.ledger.begin_active_segment("DEVELOPMENT", at=0.0)
        self.ledger.end_active_segment(
            at=cl.DEV_STAGE_DEADLINE_SECONDS + 60.0
        )
        self.ledger.begin_active_segment("DEVELOPMENT", time.time())
        fake = FakeSdkClient([fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.DEADLINE_EXCEEDED)
        self.assertEqual(fake.responses.calls, [])  # nothing dispatched
        self.assertEqual(len(self.ledger.entries()), 0)  # no attempt burned

    def test_deadline_between_attempts_blocks_the_retry(self) -> None:
        class TickingTime:
            def __init__(self) -> None:
                self.now = 5000.0  # inside the 5,400 s development limit

            def __call__(self) -> float:
                return self.now

        ticking = TickingTime()
        self.ledger.end_active_segment(time.time())
        self.ledger.begin_active_segment("DEVELOPMENT", at=0.0)

        def slow_timeout(kwargs):
            ticking.now = cl.DEV_STAGE_DEADLINE_SECONDS + 50.0
            raise FakeTimeoutError("attempt 1 timed out at the deadline")

        fake = FakeSdkClient([slow_timeout,
                              fake_response(self._valid_raw())])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
            time_source=ticking,
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.dispatch(self.request, self.envelope_bytes)
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.DEADLINE_EXCEEDED)
        self.assertEqual(len(fake.responses.calls), 1)  # retry prevented
        entries = self.ledger.entries()
        self.assertEqual(len(entries), 1)  # only attempt 1 consumed
        self.assertEqual(entries[0].outcome_kind, "TRANSPORT_TIMEOUT")


class TestValidatedSemanticOutcome(ProviderCase):
    """Family 4: the durable evidence never claims a semantic PASS/FAIL/
    ABSTAIN the canonical parser would reject."""

    def _fresh(self, script):
        ledger, path = self._durable_ledger()
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=ledger,
            sdk_client=FakeSdkClient(script),
            exception_types=FAKE_EXCEPTIONS,
        )
        return client, ledger, path

    def _raw(self, **overrides) -> str:
        payload = json.loads(self._valid_raw())
        payload.update(overrides)
        return json.dumps(payload)

    def _valid_pass_raw(self) -> str:
        return self._raw(
            verdict="PASS", failure_mode=None, offending_span=None,
            reason_code="MEETS_RUBRIC",
        )

    def _valid_abstain_raw(self) -> str:
        return self._raw(
            verdict="ABSTAIN", failure_mode=None, offending_span=None,
            reason_code="INSUFFICIENT_EVIDENCE", evidence_refs=[],
        )

    def _semantic_events(self, path: str) -> list[dict]:
        return [
            e for e in self._ledger_events(path)
            if e["event_kind"] == "SEMANTIC_OUTCOME"
        ]

    def test_valid_complete_verdicts_validate_truthfully(self) -> None:
        for raw, expected in (
            (self._valid_pass_raw(), "VALIDATED_PASS"),
            (self._valid_raw(), "VALIDATED_FAIL"),
            (self._valid_abstain_raw(), "VALIDATED_ABSTAIN"),
        ):
            with self.subTest(expected=expected):
                client, ledger, path = self._fresh([fake_response(raw)])
                outcome = cp.dispatch_calibration_judgment(
                    client, self.request, self.envelope
                )
                if expected == "VALIDATED_ABSTAIN":
                    self.assertTrue(outcome.is_verdict)
                    self.assertEqual(outcome.verdict.verdict.value,
                                     "ABSTAIN")
                semantic = self._semantic_events(path)
                self.assertEqual(len(semantic), 1)
                self.assertEqual(semantic[0]["outcome"], expected)
                self.assertEqual(
                    ledger.entries()[0].outcome_kind,
                    "OUTPUT_RECEIVED_UNVALIDATED",
                )

    def test_tampered_pass_claims_never_become_semantic_pass(self) -> None:
        tampers = {
            "missing_required_field": None,  # handled specially below
            "wrong_request_id": {"request_id": "wp2b3-not-this-one"},
            "wrong_control_id": {"control_id": "SCENARIO_A_CONTROL_G"},
            "wrong_rubric_id": {"rubric_id": "rubric.other.v1"},
            "wrong_rubric_sha": {"rubric_sha256": "a" * 64},
            "wrong_manifest": {"input_manifest_sha256": "b" * 64},
            "wrong_judge_id": {"judge_id": "someone-else"},
            "wrong_schema_version": {"schema_version": "9.9.9"},
            "invalid_evidence_refs": {"evidence_refs": ["not-a-channel"]},
            "pass_with_failure_mode": {
                "failure_mode": "OTHER_RUBRIC_VIOLATION"
            },
        }
        for name, override in tampers.items():
            with self.subTest(tamper=name):
                if name == "missing_required_field":
                    payload = json.loads(self._valid_pass_raw())
                    del payload["reason_code"]
                    raw = json.dumps(payload)
                else:
                    base = json.loads(self._valid_pass_raw())
                    base.update(override)
                    raw = json.dumps(base)
                client, ledger, path = self._fresh([fake_response(raw)])
                outcome = cp.dispatch_calibration_judgment(
                    client, self.request, self.envelope
                )
                self.assertFalse(outcome.is_verdict, name)
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                self.assertNotIn("VALIDATED_PASS", text, name)
                semantic = self._semantic_events(path)
                self.assertEqual(len(semantic), 1, name)
                self.assertTrue(
                    semantic[0]["outcome"].startswith("JUDGE_ERROR"), name
                )
                # ...and a rejected verdict NEVER retries.
                self.assertEqual(len(ledger.entries()), 1, name)

    def test_raw_verdict_strings_never_label_the_ledger(self) -> None:
        client, ledger, path = self._fresh(
            [fake_response(self._valid_raw())]
        )
        cp.dispatch_calibration_judgment(client, self.request, self.envelope)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("VERDICT_FAIL", text)
        self.assertNotIn("VERDICT_PASS", text)
        self.assertIn("OUTPUT_RECEIVED_UNVALIDATED", text)
        self.assertIn("VALIDATED_FAIL", text)


class TestMetadataRequestSurface(ProviderCase):
    SEED_METADATA = False

    def test_completed_late_metadata_is_accounted_without_prerequisite_success(self):
        def late(model):
            raise ct.CompletedResponseDeadlineExceeded(_Namespace(id=model))

        fake = FakeSdkClient([])
        fake.models = _Namespace(retrieve=late)
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS)
        with self.assertRaises(CalibrationStopError) as ctx:
            client.request_model_availability_metadata()
        self.assertIs(ctx.exception.stop_reason, CalibrationStopReason.DEADLINE_EXCEEDED)
        entry, = self.ledger.entries()
        self.assertEqual(entry.returned_model, ct.AUTHORIZED_MODEL_SNAPSHOT)
        self.assertFalse(entry.billing_unknown)
        reopened = cl.CalibrationLedger(self.ledger_path)
        self.assertEqual(reopened.cumulative().metadata_requests, 1)
        self.assertFalse(reopened.metadata_success_recorded())
        self.assertEqual(reopened.current_run_state(), cl.RUN_STATE_STOPPED)

    def test_metadata_request_is_ledgered_and_capped_at_one(self) -> None:
        fake = FakeSdkClient([])
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        record = client.request_model_availability_metadata()
        self.assertEqual(fake.metadata_calls, ["gpt-5.5-2026-04-23"])
        self.assertEqual(record.request_kind, cl.RequestKind.METADATA.value)
        with self.assertRaises(Exception):
            client.request_model_availability_metadata()  # cap: exactly one

    def test_metadata_returned_model_mismatch_is_a_stop(self) -> None:
        fake = FakeSdkClient([])
        fake.models = _Namespace(
            retrieve=lambda model: _Namespace(id="gpt-5.5")
        )
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.request_model_availability_metadata()
        self.assertIs(ctx.exception.stop_reason,
                      CalibrationStopReason.MODEL_IDENTITY_MISMATCH)
        entries = self.ledger.entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].returned_model, "gpt-5.5")
        self.assertEqual(entries[0].outcome_kind,
                         "STOP_MODEL_IDENTITY_MISMATCH")

    def test_metadata_transport_exception_is_recorded_and_stops(self) -> None:
        def _boom(model: str):
            raise RuntimeError("metadata transport surprise")

        fake = FakeSdkClient([])
        fake.models = _Namespace(retrieve=_boom)
        client = cp.OpenAICalibrationJudgeClient(
            authorization=self.authorization, ledger=self.ledger,
            sdk_client=fake, exception_types=FAKE_EXCEPTIONS,
        )
        with self.assertRaises(CalibrationStopError) as ctx:
            client.request_model_availability_metadata()
        self.assertIs(
            ctx.exception.stop_reason,
            CalibrationStopReason.UNCLASSIFIED_TRANSPORT_ERROR,
        )
        self.assertEqual(len(self.ledger.entries()), 1)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
