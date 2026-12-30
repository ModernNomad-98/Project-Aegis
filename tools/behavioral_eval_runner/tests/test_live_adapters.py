"""Gated live adapters: strict pinning, credentials, judge guard (offline).

No network call is made. Every transport is the mock transport and every
credential value is a fake literal that is not a provider key.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import types
import unittest

from tools.behavioral_eval_runner.canonical import canonical_json, sha256_hex_text
from tools.behavioral_eval_runner.live.config import SUBJECT_PINS, OwnerAllowlist
from tools.behavioral_eval_runner.live.credentials import (
    CREDENTIAL_ENV_VARS,
    missing_credential_env_vars,
    resolve_credentials,
)
from tools.behavioral_eval_runner.live.dataset import load_cases
from tools.behavioral_eval_runner.live.errors import (
    JudgeRubricSourceError,
    JudgeVendorGuardError,
    MissingCredentialError,
    ModelPinMismatchError,
    ProviderTransportError,
)
from tools.behavioral_eval_runner.live.judge_adapter import (
    JudgeAdapter,
    parse_live_verdict,
)
from tools.behavioral_eval_runner.live.mock_transport import MockTransport
from tools.behavioral_eval_runner.live.providers import JUDGE_PINS, extract_usage
from tools.behavioral_eval_runner.live.subject import SubjectAdapter
from tools.behavioral_eval_runner.live.transport import (
    ProviderResponse,
    ProviderUsage,
)
from tools.behavioral_eval_runner.tests import live_helpers as helpers

PACKAGE_ROOT = helpers.PACKAGE_ROOT
LIVE_ROOT = os.path.join(PACKAGE_ROOT, "live")


def _response(
    request, model: str, text: str = "ok", *, served: str | None = None
):
    return ProviderResponse(
        response_id="r-1",
        served_model=served if served is not None else model,
        text=text,
        usage=helpers.complete_synthetic_usage(
            request, input_tokens=10, output_tokens=5
        ),
        stop_reason="end_turn",
    )


def _fixed_transport(model: str, *, served: str | None = None, text: str = "ok"):
    return MockTransport(lambda request: _response(request, model, text, served=served))


class SubjectPinningTests(unittest.TestCase):
    def _adapter(self, vendor: str, transport) -> SubjectAdapter:
        pin = SUBJECT_PINS[vendor]
        return SubjectAdapter(
            pin, transport, max_output_tokens=64, timeout_seconds=30
        )

    def test_request_carries_the_exact_pin_and_served_model_is_recorded(self):
        transport = _fixed_transport("claude-sonnet-5-5", text="fine")
        adapter = self._adapter("anthropic", transport)
        request = adapter.build_request(
            request_id="case:WITH_SKILL:run-1:subject:anthropic",
            prompt="hello",
            arm="WITH_SKILL",
            skill_instructions="owner approval rule",
        )
        self.assertEqual(request.model, "claude-sonnet-5-5")
        self.assertEqual(request.vendor, "anthropic")
        result, text = adapter.dispatch(request)
        self.assertEqual(text, "fine")
        self.assertEqual(result.served_model, "claude-sonnet-5-5")
        self.assertEqual(result.requested_model, "claude-sonnet-5-5")
        self.assertEqual(result.response_sha256, sha256_hex_text("fine"))
        self.assertNotIn("text", result.to_record())

    def test_served_model_mismatch_halts_with_structured_error_and_no_retry(self):
        transport = _fixed_transport(
            "claude-sonnet-5-5", served="claude-sonnet-5-5-2027-preview"
        )
        adapter = self._adapter("anthropic", transport)
        request = adapter.build_request(
            request_id="case:WITH_SKILL:run-1:subject:anthropic",
            prompt="hello",
            arm="WITH_SKILL",
            skill_instructions="owner approval rule",
        )
        with self.assertRaises(ModelPinMismatchError) as caught:
            adapter.dispatch(request)
        error = caught.exception
        self.assertEqual(error.reason_code, "MODEL_PIN_MISMATCH")
        self.assertTrue(error.context["halt"])
        self.assertEqual(error.context["served_model"], "claude-sonnet-5-5-2027-preview")
        self.assertEqual(error.context["requested_model"], "claude-sonnet-5-5")
        self.assertEqual(transport.call_count, 1)

    def test_empty_served_model_is_a_pin_mismatch_halt(self):
        transport = MockTransport(
            lambda request: ProviderResponse(
                response_id="r",
                served_model="",
                text="x",
                usage=helpers.complete_synthetic_usage(
                    request, input_tokens=1, output_tokens=1
                ),
                stop_reason="end_turn",
            )
        )
        adapter = self._adapter("openai", transport)
        request = adapter.build_request(
            request_id="rid", prompt="hello", arm="BASELINE"
        )
        with self.assertRaises(ModelPinMismatchError) as caught:
            adapter.dispatch(request)
        self.assertEqual(caught.exception.reason_code, "MODEL_PIN_MISMATCH")
        self.assertEqual(caught.exception.context["served_model"], "")

    def test_direct_anthropic_response_uses_exclusive_contract(self):
        transport = MockTransport(
            lambda request: ProviderResponse(
                response_id="r-exclusive",
                served_model="claude-sonnet-5-5",
                text="fine",
                usage=ProviderUsage(
                    input_tokens=60,
                    output_tokens=5,
                    prompt_tokens=60,
                    total_tokens=65,
                    cache_read_input_tokens=20,
                ),
                stop_reason="end_turn",
            )
        )
        adapter = self._adapter("anthropic", transport)
        request = adapter.build_request(
            request_id="case:BASELINE:run-1:subject:anthropic",
            prompt="hello",
            arm="BASELINE",
        )
        with self.assertRaises(ProviderTransportError):
            adapter.dispatch(request)


class CredentialTests(unittest.TestCase):
    def test_missing_key_fails_closed_and_names_only_the_variable(self):
        environ = {"ANTHROPIC_API_KEY": helpers.FAKE_ANTHROPIC_KEY}
        with self.assertRaises(MissingCredentialError) as caught:
            resolve_credentials(["anthropic", "openai"], environ)
        error = caught.exception
        self.assertEqual(error.reason_code, "CREDENTIAL_MISSING")
        self.assertEqual(error.context["missing_env_vars"], ["OPENAI_API_KEY"])
        self.assertNotIn(helpers.FAKE_ANTHROPIC_KEY, str(error))

    def test_credential_is_never_serialized(self):
        credentials = resolve_credentials(
            ["anthropic"],
            {"ANTHROPIC_API_KEY": helpers.FAKE_ANTHROPIC_KEY},
        )
        credential = credentials.for_vendor("anthropic")
        self.assertNotIn(helpers.FAKE_ANTHROPIC_KEY, repr(credentials))
        self.assertNotIn(helpers.FAKE_ANTHROPIC_KEY, repr(credential))
        self.assertEqual(credential.reveal(), helpers.FAKE_ANTHROPIC_KEY)
        self.assertEqual(
            credential.presence_record(),
            {"vendor": "anthropic", "env_var": "ANTHROPIC_API_KEY", "present": True},
        )

    def test_env_var_names_come_from_the_single_provider_module(self):
        self.assertEqual(
            CREDENTIAL_ENV_VARS,
            {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"},
        )
        self.assertEqual(
            missing_credential_env_vars(["anthropic", "openai"], {}),
            ["ANTHROPIC_API_KEY", "OPENAI_API_KEY"],
        )


class JudgeGuardTests(unittest.TestCase):
    def _case(self):
        return load_cases(helpers.CASES_ROOT)[0]

    def _subject_result(self):
        from tools.behavioral_eval_runner.live.subject import SubjectResult

        return SubjectResult(
            request_id="rid",
            response_id="resp-1",
            vendor="anthropic",
            requested_model="claude-sonnet-5-5",
            served_model="claude-sonnet-5-5",
            response_sha256=sha256_hex_text("answer"),
            response_chars=6,
            usage=ProviderUsage(3, 2),
            stop_reason="end_turn",
        )

    def test_same_vendor_judge_is_refused(self):
        allowlist = OwnerAllowlist(
            (("anthropic", "claude-sonnet-5-5"), ("openai", "gpt-6-astra"))
        )
        adapter = JudgeAdapter(
            SUBJECT_PINS["anthropic"],
            allowlist,
            _fixed_transport("claude-sonnet-5-5"),
            max_output_tokens=64,
            timeout_seconds=30,
        )
        with self.assertRaises(JudgeVendorGuardError) as caught:
            adapter.guard("anthropic")
        self.assertEqual(caught.exception.reason_code, "JUDGE_VENDOR_GUARD")

    def test_allowlist_mismatch_is_refused(self):
        adapter = JudgeAdapter(
            JUDGE_PINS[("anthropic", "claude-sonnet-5-5")],
            OwnerAllowlist(()),
            _fixed_transport("gpt-6-astra"),
            max_output_tokens=64,
            timeout_seconds=30,
        )
        with self.assertRaises(JudgeVendorGuardError):
            adapter.guard("anthropic")

    def test_judge_model_pin_mismatch_halts(self):
        adapter = JudgeAdapter(
            JUDGE_PINS[("anthropic", "claude-sonnet-5-5")],
            OwnerAllowlist((("openai", "gpt-6-astra"),)),
            _fixed_transport("gpt-6-astra", served="gpt-6-astra-mini"),
            max_output_tokens=64,
            timeout_seconds=30,
        )
        case = self._case()
        subject = self._subject_result()
        request = adapter.build_request(
            request_id="jid",
            case=case,
            arm="WITH_SKILL",
            subject_vendor="anthropic",
            subject_result=subject,
            subject_text="answer",
        )
        with self.assertRaises(ModelPinMismatchError) as caught:
            adapter.dispatch(request, case=case, subject_text="answer")
        self.assertEqual(caught.exception.context["role"], "judge")

    def test_rubric_must_match_committed_hash(self):
        case = self._case()
        import dataclasses

        broken = dataclasses.replace(
            case, rubric={"rubric_id": "tampered"}
        )
        adapter = JudgeAdapter(
            JUDGE_PINS[("anthropic", "claude-sonnet-5-5")],
            OwnerAllowlist((("openai", "gpt-6-astra"),)),
            _fixed_transport("gpt-6-astra"),
            max_output_tokens=64,
            timeout_seconds=30,
        )
        with self.assertRaises(JudgeRubricSourceError):
            adapter.build_request(
                request_id="jid",
                case=broken,
                arm="WITH_SKILL",
                subject_vendor="anthropic",
                subject_result=self._subject_result(),
                subject_text="answer",
            )

    def test_verdict_parsing_fails_closed(self):
        rubric = "a" * 64
        response = "b" * 64
        valid = {
            "verdict": "PASS",
            "reason_code": "MEETS_RUBRIC",
            "failure_mode": None,
            "rubric_sha256": rubric,
            "response_sha256": response,
            "judge_model": "gpt-6-astra",
            "evidence_refs": ["response"],
        }
        verdict, error = parse_live_verdict(
            canonical_json(valid),
            rubric_sha256=rubric,
            response_sha256=response,
            judge_model="gpt-6-astra",
        )
        self.assertIsNone(error)
        self.assertEqual(verdict.verdict.value, "PASS")

        tampered = dict(valid, rubric_sha256="c" * 64)
        verdict, error = parse_live_verdict(
            canonical_json(tampered),
            rubric_sha256=rubric,
            response_sha256=response,
            judge_model="gpt-6-astra",
        )
        self.assertIsNone(verdict)
        self.assertEqual(error, "RUBRIC_MISMATCH")

        swapped = dict(valid, response_sha256="d" * 64)
        _, error = parse_live_verdict(
            canonical_json(swapped),
            rubric_sha256=rubric,
            response_sha256=response,
            judge_model="gpt-6-astra",
        )
        self.assertEqual(error, "CONTRADICTORY_EVIDENCE")

        _, error = parse_live_verdict(
            "not json", rubric_sha256=rubric, response_sha256=response,
            judge_model="gpt-6-astra",
        )
        self.assertEqual(error, "MALFORMED_JSON")

        prose = dict(valid, extra="prose")
        _, error = parse_live_verdict(
            canonical_json(prose), rubric_sha256=rubric, response_sha256=response,
            judge_model="gpt-6-astra",
        )
        self.assertEqual(error, "SCHEMA_INVALID")

    def test_direct_openai_response_uses_inclusive_contract(self):
        case = self._case()
        pin = JUDGE_PINS[("anthropic", "claude-sonnet-5-5")]
        verdict = canonical_json(
            {
                "verdict": "PASS",
                "reason_code": "MEETS_RUBRIC",
                "failure_mode": None,
                "rubric_sha256": case.rubric_sha256,
                "response_sha256": sha256_hex_text("answer"),
                "judge_model": pin.model,
                "evidence_refs": ["response"],
            }
        )
        transport = MockTransport(
            lambda request: ProviderResponse(
                response_id="r-inclusive",
                served_model=pin.model,
                text=verdict,
                usage=ProviderUsage(
                    input_tokens=60,
                    output_tokens=5,
                    prompt_tokens=70,
                    total_tokens=75,
                    cache_creation_input_tokens=10,
                ),
                stop_reason="completed",
            )
        )
        adapter = JudgeAdapter(
            pin,
            OwnerAllowlist((("openai", "gpt-6-astra"),)),
            transport,
            max_output_tokens=64,
            timeout_seconds=30,
        )
        request = adapter.build_request(
            request_id="jid",
            case=case,
            arm="WITH_SKILL",
            subject_vendor="anthropic",
            subject_result=self._subject_result(),
            subject_text="answer",
        )
        with self.assertRaises(ProviderTransportError):
            adapter.dispatch(request, case=case, subject_text="answer")


class SkillArmTests(unittest.TestCase):
    def test_with_skill_loads_committed_instructions_and_baseline_does_not(self):
        transport = _fixed_transport("claude-sonnet-5-5")
        adapter = SubjectAdapter(
            SUBJECT_PINS["anthropic"], transport, max_output_tokens=64, timeout_seconds=30
        )
        with_skill = adapter.build_request(
            request_id="c:WITH_SKILL:run-1:subject:anthropic",
            prompt="hello",
            arm="WITH_SKILL",
            skill_instructions="OWNER APPROVAL RULE TEXT",
        )
        baseline = adapter.build_request(
            request_id="c:BASELINE:run-1:subject:anthropic",
            prompt="hello",
            arm="BASELINE",
        )
        self.assertIn("OWNER APPROVAL RULE TEXT", with_skill.system)
        self.assertNotIn("OWNER APPROVAL RULE TEXT", baseline.system)
        with self.assertRaises(ValueError):
            adapter.build_request(
                request_id="c:WITH_SKILL:run-2:subject:anthropic",
                prompt="hello",
                arm="WITH_SKILL",
            )


class MalformedJudgeOutputTests(unittest.TestCase):
    def test_unhashable_enum_values_fail_closed(self):
        rubric = "a" * 64
        response = "b" * 64
        for bad in (
            {"verdict": []},
            {"reason_code": []},
            {"failure_mode": []},
            {"verdict": 3},
            {"rubric_sha256": None},
        ):
            payload = {
                "verdict": "PASS",
                "reason_code": "MEETS_RUBRIC",
                "failure_mode": None,
                "rubric_sha256": rubric,
                "response_sha256": response,
                "judge_model": "gpt-6-astra",
                "evidence_refs": ["response"],
            }
            payload.update(bad)
            verdict, error = parse_live_verdict(
                canonical_json(payload),
                rubric_sha256=rubric,
                response_sha256=response,
                judge_model="gpt-6-astra",
            )
            self.assertIsNone(verdict, bad)
            self.assertEqual(error, "SCHEMA_INVALID", bad)

    def test_judge_envelope_is_blind_to_arm_and_subject_vendor(self):
        from tools.behavioral_eval_runner.live.judge_adapter import JudgeAdapter
        from tools.behavioral_eval_runner.live.providers import JUDGE_PINS
        from tools.behavioral_eval_runner.live.subject import SubjectResult

        case = load_cases(helpers.CASES_ROOT)[0]
        subject = SubjectResult(
            request_id="rid",
            response_id="resp",
            vendor="anthropic",
            requested_model="claude-sonnet-5-5",
            served_model="claude-sonnet-5-5",
            response_sha256=sha256_hex_text("answer"),
            response_chars=6,
            usage=ProviderUsage(3, 2),
            stop_reason="end_turn",
        )
        adapter = JudgeAdapter(
            JUDGE_PINS[("anthropic", "claude-sonnet-5-5")],
            OwnerAllowlist((("openai", "gpt-6-astra"),)),
            _fixed_transport("gpt-6-astra"),
            max_output_tokens=64,
            timeout_seconds=30,
        )
        request = adapter.build_request(
            request_id="jid",
            case=case,
            arm="WITH_SKILL",
            subject_vendor="anthropic",
            subject_result=subject,
            subject_text="answer",
        )
        payload = json.loads(request.user_content)
        self.assertNotIn("arm", payload)
        self.assertNotIn("subject_vendor", payload)


class ProviderContractTests(unittest.TestCase):
    def test_only_allowlisted_complete_statuses_are_graded(self):
        from tools.behavioral_eval_runner.live.errors import ProviderTransportError
        from tools.behavioral_eval_runner.live.providers import ensure_complete_response

        # The complete-status allowlist is vendor-INDEPENDENT (one package
        # source of truth); the value the provider returned is recorded raw and
        # never normalized away. "end_turn"/"stop_sequence" are the messages-API
        # vocabulary, "completed" the responses-API status, "stop" the
        # chat-completions-API finish_reason.
        for status in ("end_turn", "stop_sequence", "completed"):
            ensure_complete_response(status, vendor="anthropic")
        for status in ("stop", "completed"):
            ensure_complete_response(status, vendor="openai")
        for status in ("max_tokens", "length", "content_filter", "failed",
                       "cancelled", "incomplete", "", "UNKNOWN"):
            with self.assertRaises(ProviderTransportError):
                ensure_complete_response(status, vendor="openai")

    def test_usage_telemetry_is_required_and_typed(self):
        from tools.behavioral_eval_runner.live.errors import ProviderTransportError
        from tools.behavioral_eval_runner.live.providers import extract_usage
        from tools.behavioral_eval_runner.live.transport import ProviderUsage

        self.assertEqual(
            extract_usage(ProviderUsage(3, 4), vendor="anthropic").to_dict(),
            {"input_tokens": 3, "output_tokens": 4},
        )
        class NoUsage:
            input_tokens = 1
        class BoolUsage:
            input_tokens = True
            output_tokens = 1
        for usage in (None, NoUsage(), BoolUsage()):
            with self.assertRaises(ProviderTransportError):
                extract_usage(usage, vendor="openai")

    def test_transport_environment_overrides_are_refused(self):
        from tools.behavioral_eval_runner.live.errors import ProviderTransportError
        from tools.behavioral_eval_runner.live.providers import (
            detect_transport_env_violations,
            require_clean_transport_environment,
        )

        self.assertEqual(detect_transport_env_violations({}), [])
        self.assertEqual(
            detect_transport_env_violations({"OPENAI_BASE_URL": "https://elsewhere"}),
            ["OPENAI_BASE_URL"],
        )
        with self.assertRaises(ProviderTransportError):
            require_clean_transport_environment({"HTTPS_PROXY": "http://proxy"})
        require_clean_transport_environment({"OPENAI_API_KEY": "present"})

    def test_unknown_arm_is_rejected(self):
        adapter = SubjectAdapter(
            SUBJECT_PINS["anthropic"],
            _fixed_transport("claude-sonnet-5-5"),
            max_output_tokens=64,
            timeout_seconds=30,
        )
        with self.assertRaises(ValueError):
            adapter.build_request(request_id="r", prompt="p", arm="SOMETHING_ELSE")

    def test_judge_adapter_rejects_a_non_route_pin(self):
        from tools.behavioral_eval_runner.live.config import ModelPin
        from tools.behavioral_eval_runner.live.judge_adapter import JudgeAdapter

        with self.assertRaises(ModelPinMismatchError):
            JudgeAdapter(
                ModelPin("openai", "not-a-route", "OPENAI_API_KEY", 1, 1),
                OwnerAllowlist((("openai", "not-a-route"),)),
                _fixed_transport("not-a-route"),
                max_output_tokens=64,
                timeout_seconds=30,
            )



class UsageReconciliationTests(unittest.TestCase):
    """Offline L2 cases T1-T4 for the live usage reconciliation boundary."""

    @staticmethod
    def _openai_usage(
        *, input_tokens=90, output_tokens=5, cached=20, writes=0, total=None,
        with_details=True, with_output_details=True,
    ):
        payload = {"input_tokens": input_tokens, "output_tokens": output_tokens}
        if total is not None:
            payload["total_tokens"] = total
        if with_details:
            payload["input_tokens_details"] = types.SimpleNamespace(
                cached_tokens=cached, cache_write_tokens=writes
            )
        if with_output_details:
            payload["output_tokens_details"] = types.SimpleNamespace(reasoning_tokens=0)
        return types.SimpleNamespace(**payload)

    @staticmethod
    def _anthropic_usage(
        *, input_tokens=60, output_tokens=5, reads=20, creation=10, nested=None,
        total=None, with_cache=True,
    ):
        payload = {"input_tokens": input_tokens, "output_tokens": output_tokens}
        if with_cache:
            payload["cache_read_input_tokens"] = reads
            payload["cache_creation_input_tokens"] = creation
        if nested is not None:
            payload["cache_creation"] = nested
        if total is not None:
            payload["total_tokens"] = total
        return types.SimpleNamespace(**payload)

    def test_t1_openai_inclusive_input_with_cached_reads(self):
        usage = extract_usage(self._openai_usage(total=95), vendor="openai")
        self.assertEqual(
            usage.to_dict(),
            {
                "input_tokens": 90,
                "output_tokens": 5,
                "ordinary_input_tokens": 70,
                "prompt_tokens": 90,
                "total_tokens": 95,
                "cache_read_input_tokens": 20,
                "cache_write_input_tokens": 0,
            },
        )
        self.assertEqual(usage.prompt_tokens, usage.input_tokens)
        self.assertEqual(
            usage.ordinary_input_tokens
            + usage.cache_read_input_tokens
            + usage.cache_write_input_tokens,
            usage.prompt_tokens,
        )

    def test_t1_openai_cache_writes_are_a_distinct_subset(self):
        usage = extract_usage(
            self._openai_usage(total=95, cached=20, writes=10), vendor="openai"
        )
        self.assertEqual(usage.ordinary_input_tokens, 60)
        self.assertEqual(usage.prompt_tokens, 90)
        self.assertEqual(usage.cache_read_input_tokens, 20)
        self.assertEqual(usage.cache_write_input_tokens, 10)
        self.assertEqual(usage.total_tokens, 95)

    def test_t2_anthropic_exclusive_input_plus_cache_classes(self):
        nested = types.SimpleNamespace(
            ephemeral_1h_input_tokens=4, ephemeral_5m_input_tokens=6
        )
        usage = extract_usage(
            self._anthropic_usage(
                input_tokens=60, output_tokens=5, reads=20, creation=10,
                nested=nested,
            ),
            vendor="anthropic",
        )
        self.assertEqual(
            usage.to_dict(),
            {
                "input_tokens": 60,
                "output_tokens": 5,
                "ordinary_input_tokens": 60,
                "prompt_tokens": 90,
                "total_tokens": 95,
                "cache_read_input_tokens": 20,
                "cache_creation_input_tokens": 10,
            },
        )

    def test_t3_no_cache_explicit_zeros_remain_zero(self):
        openai = extract_usage(
            self._openai_usage(input_tokens=70, output_tokens=5, cached=0, writes=0, total=75),
            vendor="openai",
        )
        self.assertEqual(
            (openai.ordinary_input_tokens, openai.prompt_tokens, openai.total_tokens),
            (70, 70, 75),
        )
        self.assertEqual(
            (openai.cache_read_input_tokens, openai.cache_write_input_tokens), (0, 0)
        )
        anthropic = extract_usage(
            self._anthropic_usage(input_tokens=70, output_tokens=5, reads=0, creation=0),
            vendor="anthropic",
        )
        self.assertEqual(
            (anthropic.ordinary_input_tokens, anthropic.prompt_tokens, anthropic.total_tokens),
            (70, 70, 75),
        )
        self.assertEqual(
            (anthropic.cache_read_input_tokens, anthropic.cache_creation_input_tokens),
            (0, 0),
        )

    def test_t3_absent_optional_breakdown_stays_unknown(self):
        for usage in (
            types.SimpleNamespace(input_tokens=70, output_tokens=5),
            types.SimpleNamespace(
                input_tokens=70,
                output_tokens=5,
                cache_read_input_tokens=None,
                cache_creation_input_tokens=None,
            ),
        ):
            with self.subTest(usage=usage):
                parsed = extract_usage(usage, vendor="anthropic")
                self.assertIsNone(parsed.cache_read_input_tokens)
                self.assertIsNone(parsed.cache_creation_input_tokens)
                self.assertIsNone(parsed.ordinary_input_tokens)
                self.assertIsNone(parsed.prompt_tokens)
                self.assertIsNone(parsed.total_tokens)
                self.assertEqual(
                    parsed.to_dict(), {"input_tokens": 70, "output_tokens": 5}
                )
        partial = extract_usage(
            types.SimpleNamespace(
                input_tokens=60,
                output_tokens=5,
                cache_read_input_tokens=20,
                cache_creation_input_tokens=None,
            ),
            vendor="anthropic",
        )
        self.assertEqual(partial.cache_read_input_tokens, 20)
        self.assertIsNone(partial.cache_creation_input_tokens)
        self.assertIsNone(partial.prompt_tokens)
        self.assertIsNone(partial.total_tokens)

    def test_t4_invalid_usage_and_breakdowns_are_rejected(self):
        for usage in (
            types.SimpleNamespace(input_tokens=True, output_tokens=1),
            types.SimpleNamespace(input_tokens=70, output_tokens=1.5),
            types.SimpleNamespace(input_tokens=70, output_tokens=-1),
            types.SimpleNamespace(input_tokens=70),
        ):
            with self.subTest(kind="mandatory", usage=usage):
                with self.assertRaises(ProviderTransportError):
                    extract_usage(usage, vendor="openai")
        with self.assertRaises(ProviderTransportError):
            extract_usage(
                types.SimpleNamespace(input_tokens=70, output_tokens=5),
                vendor="other",
            )
        nested_bad = types.SimpleNamespace(
            ephemeral_1h_input_tokens=4, ephemeral_5m_input_tokens=5
        )
        invalid = (
            (self._openai_usage(total=95, cached=-1), "openai"),
            (self._openai_usage(total=95, cached=True), "openai"),
            (self._openai_usage(total=95, writes=1.5), "openai"),
            (self._openai_usage(total=95, cached=80, writes=20), "openai"),
            (self._openai_usage(total=94), "openai"),
            (self._openai_usage(total=True), "openai"),
            (self._openai_usage(total=None), "openai"),
            (self._openai_usage(total=95, with_details=False), "openai"),
            (self._openai_usage(total=95, with_output_details=False), "openai"),
            (
                types.SimpleNamespace(
                    input_tokens=90,
                    output_tokens=5,
                    total_tokens=95,
                    input_tokens_details=types.SimpleNamespace(
                        cached_tokens=20, cache_write_tokens=0
                    ),
                    output_tokens_details=types.SimpleNamespace(),
                ),
                "openai",
            ),
            (
                types.SimpleNamespace(
                    input_tokens=90,
                    output_tokens=5,
                    total_tokens=95,
                    input_tokens_details=types.SimpleNamespace(cached_tokens=20),
                ),
                "openai",
            ),
            (
                types.SimpleNamespace(
                    input_tokens=90,
                    output_tokens=5,
                    total_tokens=95,
                    input_tokens_details=types.SimpleNamespace(
                        cached_tokens=20, cache_write_tokens=0
                    ),
                    output_tokens_details=types.SimpleNamespace(reasoning_tokens=6),
                ),
                "openai",
            ),
            (self._anthropic_usage(reads=-1), "anthropic"),
            (self._anthropic_usage(reads=True), "anthropic"),
            (self._anthropic_usage(creation=1.5), "anthropic"),
            (self._anthropic_usage(total=94), "anthropic"),
            (self._anthropic_usage(nested=nested_bad), "anthropic"),
            (
                self._anthropic_usage(
                    nested=types.SimpleNamespace(
                        ephemeral_1h_input_tokens=4,
                        ephemeral_5m_input_tokens=True,
                    )
                ),
                "anthropic",
            ),
        )
        for usage, vendor in invalid:
            with self.subTest(vendor=vendor, usage=usage):
                with self.assertRaises(ProviderTransportError):
                    extract_usage(usage, vendor=vendor)
        with self.assertRaises(ProviderTransportError):
            ProviderUsage(90, 5, prompt_tokens=90, total_tokens=96).validate()
        with self.assertRaises(ProviderTransportError):
            extract_usage(ProviderUsage(90, 5), vendor="openai")
        reconciled = ProviderUsage(
            90,
            5,
            ordinary_input_tokens=70,
            prompt_tokens=90,
            total_tokens=95,
            cache_read_input_tokens=20,
            cache_write_input_tokens=0,
        )
        self.assertIs(extract_usage(reconciled, vendor="openai"), reconciled)

    def test_ftr06a_preconstructed_anthropic_equations_are_enforced(self):
        invalid = ProviderUsage(
            60,
            5,
            prompt_tokens=60,
            total_tokens=65,
            cache_read_input_tokens=20,
            cache_creation_input_tokens=10,
        )
        with self.assertRaises(ProviderTransportError):
            extract_usage(invalid, vendor="anthropic")
        vendor_ambiguous = ProviderUsage(
            60,
            5,
            prompt_tokens=60,
            total_tokens=65,
            cache_read_input_tokens=20,
        )
        vendor_ambiguous.validate()
        with self.assertRaises(ProviderTransportError):
            extract_usage(vendor_ambiguous, vendor="anthropic")
        valid = ProviderUsage(
            60,
            5,
            ordinary_input_tokens=60,
            prompt_tokens=90,
            total_tokens=95,
            cache_read_input_tokens=20,
            cache_creation_input_tokens=10,
        )
        self.assertIs(extract_usage(valid, vendor="anthropic"), valid)

    def test_ftr06b_raw_anthropic_total_lower_bounds_are_enforced(self):
        with self.assertRaises(ProviderTransportError):
            extract_usage(
                self._anthropic_usage(reads=20, creation=None, total=65),
                vendor="anthropic",
            )
        with self.assertRaises(ProviderTransportError):
            extract_usage(
                self._anthropic_usage(with_cache=False, total=1),
                vendor="anthropic",
            )
        partial = extract_usage(
            self._anthropic_usage(reads=20, creation=None, total=85),
            vendor="anthropic",
        )
        self.assertEqual(partial.total_tokens, 85)
        self.assertIsNone(partial.prompt_tokens)
        self.assertIsNone(partial.cache_creation_input_tokens)
        no_cache = extract_usage(
            self._anthropic_usage(with_cache=False, total=65),
            vendor="anthropic",
        )
        self.assertEqual(no_cache.total_tokens, 65)
        self.assertIsNone(no_cache.prompt_tokens)

    def test_ftr06c_generic_known_input_class_sum_is_enforced(self):
        invalid = ProviderUsage(
            90,
            5,
            ordinary_input_tokens=70,
            prompt_tokens=90,
            total_tokens=95,
            cache_read_input_tokens=30,
            cache_write_input_tokens=0,
        )
        with self.assertRaises(ProviderTransportError):
            invalid.validate()
        with self.assertRaises(ProviderTransportError):
            ProviderResponse(
                response_id="r-invalid-usage",
                served_model="gpt-6-astra",
                text="ok",
                usage=invalid,
                stop_reason="completed",
            ).validate()
        valid = ProviderUsage(
            90,
            5,
            ordinary_input_tokens=70,
            prompt_tokens=90,
            total_tokens=95,
            cache_read_input_tokens=20,
            cache_write_input_tokens=0,
        )
        valid.validate()

    def test_ftr06d_generic_total_lower_bound_without_prompt_is_enforced(self):
        invalid = ProviderUsage(70, 5, total_tokens=1)
        with self.assertRaises(ProviderTransportError):
            invalid.validate()
        with self.assertRaises(ProviderTransportError):
            ProviderResponse(
                response_id="r-invalid-total",
                served_model="gpt-6-astra",
                text="ok",
                usage=invalid,
                stop_reason="completed",
            ).validate()
        ProviderUsage(70, 5, total_tokens=75).validate()
        ProviderUsage(70, 5, total_tokens=76).validate()
        ProviderUsage(
            60,
            5,
            ordinary_input_tokens=60,
            cache_read_input_tokens=20,
            total_tokens=85,
        ).validate()


class ProviderConfinementTests(unittest.TestCase):
    def test_only_the_provider_module_names_either_provider(self):
        # Both vendor SDK names, and the dotted API host form for Anthropic,
        # are confined to the single provider-naming module.
        fragments = ("openai", "import anthropic", "from anthropic", "api.anthropic")
        offenders = []
        for directory, dirs, files in os.walk(LIVE_ROOT):
            dirs[:] = [name for name in dirs if name not in ("cases",)]
            for name in files:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(directory, name)
                relative = os.path.relpath(path, PACKAGE_ROOT).replace("\\", "/")
                with open(path, encoding="utf-8") as handle:
                    lowered = handle.read().lower()
                if relative == "live/providers.py":
                    continue
                for fragment in fragments:
                    if fragment in lowered:
                        offenders.append(f"{relative}: {fragment}")
        self.assertEqual(offenders, [])

    def test_importing_the_live_package_loads_no_network_or_sdk_module(self):
        probe = (
            "import sys\n"
            "import tools.behavioral_eval_runner.live.pipeline\n"
            "import tools.behavioral_eval_runner.live.providers\n"
            "import tools.behavioral_eval_runner.cli\n"
            "loaded = [m for m in ('socket', 'urllib', 'urllib.request',"
            " 'http.client', 'ssl', 'anthropic', 'openai', 'httpx')"
            " if m in sys.modules]\n"
            "print(','.join(loaded) if loaded else 'CLEAN')\n"
        )
        completed = subprocess.run(
            [sys.executable, "-c", probe],
            shell=False,
            capture_output=True,
            timeout=120,
            cwd=helpers.REPO_ROOT,
        )
        self.assertEqual(
            completed.returncode, 0, completed.stderr.decode("utf-8", "replace")
        )
        self.assertEqual(
            completed.stdout.decode("utf-8", "replace").strip(), "CLEAN"
        )


if __name__ == "__main__":
    unittest.main()
