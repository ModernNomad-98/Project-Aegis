"""Shared test harness for automatic revision enforcement tests."""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path
from typing import Any

from tools.aegis_revision import proof as P
from tools.aegis_revision.admin import import_seed, register_proof
from tools.aegis_revision.core import RevisionGuard
from tools.aegis_revision.help import FileHelpTransport
from tools.aegis_revision.operator import OperatorSession
from tools.aegis_revision.ruling import TrustedHostRulingVerifier
from tools.aegis_revision.store import StateStore


class Env:
    """A disposable state store with a registered test host and help outbox."""

    def __init__(
        self,
        *,
        policy: Any = None,
        register: bool = True,
        make_outbox: bool = True,
        policy_path: Path | None = None,
    ):
        self._tmp = tempfile.TemporaryDirectory(prefix="aegis-revision-test-")
        self.root = Path(self._tmp.name)
        self.state = self.root / "state.sqlite"
        self.outbox = self.root / "outbox"
        if make_outbox:
            self.outbox.mkdir()
        self.extra_policy = policy
        self.policy = policy or P.reference_policy()
        store = StateStore.initialize(self.state, P.PROJECT_ID)
        if register:
            result = register_proof(
                store,
                P.make_proof_fixture(
                    host=P.HOST,
                    host_version=P.HOST_VERSION,
                    adapter_version=P.__version__ if hasattr(P, "__version__") else None,
                    adapter_digest=P.ADAPTER_DIGEST,
                    launch_config_digest=P.LAUNCH_CONFIG_DIGEST,
                    routes=[P.ROUTE],
                ),
                now=int(time.time()),
                ttl_seconds=3600,
            )
            if not result.get("ok"):
                store.close()
                raise AssertionError(f"could not register test proof: {result}")
        store.close()
        self.policy_file = policy_path or (self.root / "policy.json")
        self.policy_file.write_text(
            json.dumps(
                {
                    "schema": "aegis.revision-policy/1",
                    "authority_source_patterns": [P.AUTHORITY_PATTERN],
                    "rulings": {"mode": "host"},
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def open_guard(
        self,
        *,
        now: Any = None,
        help_transport: Any = "default",
        ruling_identity: bool = True,
    ) -> RevisionGuard:
        store = StateStore(self.state)
        verifier = None
        if ruling_identity:
            verifier = TrustedHostRulingVerifier(P.TRUSTED_IDENTITY, source_re=P.AUTHORITY_PATTERN, now=now)
        if help_transport == "default":
            transport = FileHelpTransport(self.outbox) if self.outbox.is_dir() else None
        else:
            transport = help_transport
        return RevisionGuard(store, self.policy, ruling_verifier=verifier, now=now, help_transport=transport)

    def seed(self, key: str, kind: str, revision: int, **extra: Any) -> dict[str, Any]:
        store = StateStore(self.state)
        seed = P._seed(key, kind, revision)
        seed.update(extra)
        result = import_seed(store, seed)
        store.close()
        return result

    def item(self, key: str) -> Any:
        store = StateStore(self.state)
        try:
            return store.item(key)
        finally:
            store.close()

    def events(self, key: str, rev: int, **kwargs: Any) -> dict[str, Any]:
        dispatch = kwargs.pop("dispatch_id", P._dispatch_id(key, rev))
        return P._activation_event(key, kwargs.pop("kind", "work"), dispatch, **kwargs)

    def close(self) -> None:
        self._tmp.cleanup()

    def __enter__(self) -> "Env":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def trusted_ruling(key: str, action: str, at: int, through: int) -> dict[str, Any]:
    return P._trusted_ruling(key, action, at, through)


def complete(guard: RevisionGuard, event: dict[str, Any], outcome: str = "completed") -> dict[str, Any]:
    from tools.aegis_revision.core import call_fingerprint

    fingerprint = call_fingerprint(
        event["agent"]["id"], event["call"]["name"], event["call"]["arguments"]
    )
    return OperatorSession(guard.store).record_outcome(
        event["deliverable"]["key"],
        event["dispatch_id"],
        fingerprint,
        outcome,
        "test outcome receipt",
    )
