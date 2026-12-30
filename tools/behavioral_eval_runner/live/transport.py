"""Transport boundary for subject and judge calls.

No network machinery is imported at module import time. The single module that
names a vendor SDK (live/providers.py) imports it lazily inside the dispatch
function, and the credential is looked up there, so constructing a transport
performs no call and logs no secret. Tests use the mock transport in
mock_transport.py.
"""

from __future__ import annotations

import abc
import hashlib
from dataclasses import dataclass
from typing import Any, Mapping

from ..errors import LiveDispatchDisabledError
from .credentials import CredentialSet
from .errors import ProviderTransportError


@dataclass(frozen=True, slots=True)
class ProviderRequest:
    """One provider request. It carries NO credential value."""

    request_id: str
    vendor: str
    model: str
    system: str
    user_content: str
    max_output_tokens: int
    timeout_seconds: int

    def record(self) -> dict[str, Any]:
        """Repository-safe record: hashes and counts, never raw content."""
        return {
            "request_id": self.request_id,
            "vendor": self.vendor,
            "model": self.model,
            "max_output_tokens": self.max_output_tokens,
            "system_sha256": hashlib.sha256(self.system.encode("utf-8")).hexdigest(),
            "user_content_sha256": hashlib.sha256(
                self.user_content.encode("utf-8")
            ).hexdigest(),
            "user_content_chars": len(self.user_content),
        }


def _inclusive_usage_violations(usage: "ProviderUsage") -> list[str]:
    """Known inclusive-input class contradictions, if any."""
    violations: list[str] = []
    input_tokens = usage.input_tokens
    if usage.cache_creation_input_tokens not in (None, 0):
        violations.append(
            "cache_creation_input_tokens is not an inclusive-input class"
        )
    if usage.prompt_tokens is not None and usage.prompt_tokens != input_tokens:
        violations.append("prompt_tokens must equal input_tokens")
    if (
        usage.total_tokens is not None
        and usage.total_tokens != input_tokens + usage.output_tokens
    ):
        violations.append("total_tokens must equal input_tokens + output_tokens")
    ordinary = usage.ordinary_input_tokens
    cache_read = usage.cache_read_input_tokens
    cache_write = usage.cache_write_input_tokens
    if ordinary is not None and cache_read is not None and cache_write is not None:
        if ordinary + cache_read + cache_write != input_tokens:
            violations.append(
                "ordinary_input_tokens + cache_read_input_tokens + "
                "cache_write_input_tokens must equal input_tokens"
            )
    else:
        known = sum(
            value
            for value in (ordinary, cache_read, cache_write)
            if value is not None
        )
        if known > input_tokens:
            violations.append("known inclusive input classes cannot exceed input_tokens")
    return violations


def _exclusive_usage_violations(usage: "ProviderUsage") -> list[str]:
    """Known exclusive-input class contradictions, if any."""
    violations: list[str] = []
    input_tokens = usage.input_tokens
    if usage.cache_write_input_tokens not in (None, 0):
        violations.append("cache_write_input_tokens is not an exclusive-input class")
    if (
        usage.ordinary_input_tokens is not None
        and usage.ordinary_input_tokens != input_tokens
    ):
        violations.append("ordinary_input_tokens must equal input_tokens")
    cache_read = usage.cache_read_input_tokens
    cache_creation = usage.cache_creation_input_tokens
    known_cache = sum(
        value
        for value in (cache_read, cache_creation)
        if value is not None
    )
    all_classes_known = cache_read is not None and cache_creation is not None
    if usage.prompt_tokens is not None:
        expected_prompt = input_tokens + known_cache
        if all_classes_known:
            if usage.prompt_tokens != expected_prompt:
                violations.append(
                    "prompt_tokens must equal input_tokens + cache classes"
                )
        elif usage.prompt_tokens < expected_prompt:
            violations.append(
                "prompt_tokens cannot be less than input_tokens + "
                "known cache classes"
            )
    if usage.total_tokens is not None:
        expected_total = input_tokens + usage.output_tokens + known_cache
        if all_classes_known:
            if usage.total_tokens != expected_total:
                violations.append(
                    "total_tokens must equal input_tokens + output_tokens + "
                    "cache classes"
                )
        elif usage.total_tokens < expected_total:
            violations.append(
                "total_tokens cannot be less than input_tokens + output_tokens + "
                "known cache classes"
            )
    return violations


@dataclass(frozen=True, slots=True)
class ProviderUsage:
    """Provider-reported usage, with optional vendor-neutral classes.

    ``input_tokens`` and ``output_tokens`` remain the raw provider fields.
    Optional fields describe the provider's own breakdown: ``prompt_tokens``
    is the context volume when the split is known, ``ordinary_input_tokens``
    is the full-rate input class, and the cache fields are the reported subsets
    or creation classes. An absent optional field is ``None`` (unknown), never
    a fabricated zero. Inclusive-input and exclusive-input arithmetic is
    applied per provider contract before these fields are populated.
    """

    input_tokens: int
    output_tokens: int
    ordinary_input_tokens: int | None = None
    prompt_tokens: int | None = None
    total_tokens: int | None = None
    cache_read_input_tokens: int | None = None
    cache_write_input_tokens: int | None = None
    cache_creation_input_tokens: int | None = None

    def validate(self, *, contract: str | None = None) -> None:
        """Validate types, universal totals and known usage-class arithmetic.

        Without a contract, a record is accepted when its known classes are
        consistent with either the inclusive-input or the exclusive-input
        contract. Passing a contract requires that provider's input semantics.
        Unknown optional fields stay unknown; they are never treated as zero.
        """
        required = ("input_tokens", "output_tokens")
        optional = (
            "ordinary_input_tokens",
            "prompt_tokens",
            "total_tokens",
            "cache_read_input_tokens",
            "cache_write_input_tokens",
            "cache_creation_input_tokens",
        )
        for name in required + optional:
            value = getattr(self, name)
            if value is None and name not in required:
                continue
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ProviderTransportError(
                    f"usage.{name} must be a non-negative int, got {value!r}",
                    context={"usage_diagnostic": self.to_dict()},
                )
        if (
            self.ordinary_input_tokens is not None
            and self.ordinary_input_tokens > self.input_tokens
        ):
            raise ProviderTransportError(
                "usage.ordinary_input_tokens cannot exceed input_tokens",
                context={"usage_diagnostic": self.to_dict()},
            )
        if (
            self.prompt_tokens is not None
            and self.total_tokens is not None
            and self.total_tokens != self.prompt_tokens + self.output_tokens
        ):
            raise ProviderTransportError(
                "usage.total_tokens must equal prompt_tokens + output_tokens",
                context={"usage_diagnostic": self.to_dict()},
            )
        if (
            self.prompt_tokens is not None
            and self.prompt_tokens < self.input_tokens
        ):
            raise ProviderTransportError(
                "usage.prompt_tokens cannot be less than input_tokens",
                context={"usage_diagnostic": self.to_dict()},
            )
        if (
            self.total_tokens is not None
            and self.total_tokens < self.input_tokens + self.output_tokens
        ):
            raise ProviderTransportError(
                "usage.total_tokens cannot be less than input_tokens + output_tokens",
                context={"usage_diagnostic": self.to_dict()},
            )
        inclusive_violations = _inclusive_usage_violations(self)
        exclusive_violations = _exclusive_usage_violations(self)
        if contract is None:
            if not inclusive_violations or not exclusive_violations:
                return
            violations = [
                *(f"inclusive: {message}" for message in inclusive_violations),
                *(f"exclusive: {message}" for message in exclusive_violations),
            ]
        elif contract == "inclusive":
            if not inclusive_violations:
                mandatory = (
                    "ordinary_input_tokens",
                    "prompt_tokens",
                    "total_tokens",
                    "cache_read_input_tokens",
                    "cache_write_input_tokens",
                )
                missing = [name for name in mandatory if getattr(self, name) is None]
                if missing:
                    raise ProviderTransportError(
                        "direct inclusive provider usage is missing mandatory fields: "
                        + ", ".join(missing),
                        context={
                            "usage_diagnostic": self.to_dict(),
                            "missing_usage_fields": missing,
                        },
                    )
                return
            violations = inclusive_violations
        elif contract == "exclusive":
            if not exclusive_violations:
                return
            violations = exclusive_violations
        else:
            raise ProviderTransportError(
                "unsupported usage contract",
                context={"contract": contract, "usage_diagnostic": self.to_dict()},
            )
        raise ProviderTransportError(
            "usage classes do not reconcile"
            + (f" with the {contract} contract" if contract is not None else "")
            + ": "
            + "; ".join(violations),
            context={"usage_diagnostic": self.to_dict()},
        )

    def to_dict(self) -> dict[str, int]:
        record: dict[str, int] = {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
        }
        for name in (
            "ordinary_input_tokens",
            "prompt_tokens",
            "total_tokens",
            "cache_read_input_tokens",
            "cache_write_input_tokens",
            "cache_creation_input_tokens",
        ):
            value = getattr(self, name)
            if value is not None:
                record[name] = value
        return record


#: Only these provider stop statuses mean the response is complete enough to
#: grade. Anything else (truncation, filtering, failure, cancellation, unknown)
#: is a transport failure.
#:
#: The set covers the provider status vocabularies reachable through the pinned
#: call shapes and their legacy/alternate surfaces: "end_turn" and
#: "stop_sequence" (messages-API stop_reason), "completed" (responses-API
#: status, observed on the run-41167546138 judge) and "stop"
#: (chat-completions-API finish_reason). The RAW value the provider returned is
#: recorded on the result; it is never normalized away, so evidence says which
#: vocabulary was seen. Lives here as the single package source of truth; the
#: matching workflow-side literal sets are a separately owned surface (a
#: workflow edit needs an owner line) and are listed as a tracked follow-up.
COMPLETE_STOP_REASONS = frozenset({"end_turn", "stop_sequence", "completed", "stop"})


@dataclass(frozen=True, slots=True)
class ProviderResponse:
    """One provider response. served_model is what the provider returned."""

    response_id: str
    served_model: str
    text: str
    usage: ProviderUsage
    stop_reason: str = "UNKNOWN"

    def _evidence(self, *, include_usage: bool = True) -> dict[str, Any]:
        """Provider evidence to carry into a validation failure (no raw text).

        A response envelope can be unusable (for example truncated at the output
        budget) while still carrying the provider's usage telemetry. Every
        validation failure carries that evidence so the caller can account the
        dispatched call at its actual usage instead of losing it; the response
        itself is still never graded or judged. Usage that failed validation is
        omitted from that evidence with include_usage=False and is carried only
        under the diagnostic key on the usage error itself.
        """
        evidence: dict[str, Any] = {
            "response_id": self.response_id,
            "served_model": self.served_model,
            "stop_reason": self.stop_reason,
            "response_chars": len(self.text) if isinstance(self.text, str) else None,
        }
        if include_usage and isinstance(self.usage, ProviderUsage):
            evidence["usage"] = self.usage.to_dict()
        return evidence

    def validate(self, *, require_model: bool = True, contract: str | None = None) -> None:
        # Usage is validated before the envelope checks: a rejected usage record
        # must not be shielded by a later envelope failure, and its counts must
        # never reach the usage key that failed-dispatch settlement reads.
        if not isinstance(self.usage, ProviderUsage):
            raise ProviderTransportError(
                "response usage must be ProviderUsage",
                context=self._evidence(include_usage=False),
            )
        try:
            self.usage.validate(contract=contract)
        except ProviderTransportError as exc:
            exc.context.update(self._evidence(include_usage=False))
            raise
        if not isinstance(self.response_id, str):
            raise ProviderTransportError(
                "response_id must be a string", context=self._evidence()
            )
        if not isinstance(self.served_model, str):
            raise ProviderTransportError(
                "the served model field must be a string",
                context=self._evidence(),
            )
        if require_model and not self.served_model:
            raise ProviderTransportError(
                "the provider returned no served model string; a response without "
                "a model identifier cannot be pin-verified",
                context={**self._evidence(), "require_model": True},
            )
        if not isinstance(self.text, str) or not self.text.strip():
            raise ProviderTransportError(
                "the provider returned empty or non-string response text",
                context={**self._evidence(), "empty_response_text": True},
            )
        if not isinstance(self.stop_reason, str) or self.stop_reason.lower() not in COMPLETE_STOP_REASONS:
            raise ProviderTransportError(
                f"the provider response is not clearly complete (status "
                f"{self.stop_reason!r}); a partial, failed or unknown response "
                "is not graded or judged",
                context={**self._evidence(), "response_incomplete": True},
            )


class SubjectTransport(abc.ABC):
    """The only boundary a provider call may cross."""

    name: str = "abstract"

    @abc.abstractmethod
    def complete(self, request: ProviderRequest) -> ProviderResponse:
        """Perform one call and return the provider response."""

    def capability_report(self) -> Mapping[str, str]:  # pragma: no cover - interface
        raise NotImplementedError


class DeniedTransport(SubjectTransport):
    """The default transport: every dispatch is denied (0 calls, $0)."""

    name = "denied"

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        raise LiveDispatchDisabledError(
            "live transport dispatch denied: the default transport performs no "
            "provider call (live capability is GATED, not enabled by default)"
        )

    def capability_report(self) -> Mapping[str, str]:
        return {
            "transport": self.name,
            "live_dispatch": "DISABLED",
            "network_calls_in_build": "0",
        }


class SdkSubjectTransport(SubjectTransport):
    """Vendor-SDK transport, constructible only with resolved credentials.

    The SDK import is deliberately lazy and confined to live/providers.py:
    importing this module loads nothing network-capable, and constructing the
    transport performs no call. The credential value is read at dispatch time and
    never stored on the request.
    """

    name = "vendor-sdk"

    def __init__(self, credentials: CredentialSet) -> None:
        self._credentials = credentials

    def capability_report(self) -> Mapping[str, str]:
        return {
            "transport": self.name,
            "live_dispatch": "AVAILABLE_WHEN_GATED",
            "network_calls_in_build": "0",
            "credentials": "environment-only (values never serialized)",
        }

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        from .providers import complete_via_sdk

        credential = self._credentials.for_vendor(request.vendor)
        return complete_via_sdk(request, credential.reveal())


def transport_capability_report() -> dict[str, str]:
    """Truthful transport capability used by version/capabilities output."""
    return {
        "default_transport": "denied (0 dispatches, $0)",
        "live_transport": "vendor SDK, lazy import, gate + keys required",
        "network_calls_during_build": "0",
    }
