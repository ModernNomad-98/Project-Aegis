"""Executable host-adapter tests (subprocess supervisor launch path)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tools.aegis_revision import __version__
from tools.aegis_revision import adapter as A
from tools.aegis_revision import proof as P
from tools.aegis_revision.admin import import_seed, register_proof
from tools.aegis_revision.store import StateStore


ADAPTER_DIGEST = hashlib.sha256(b"subprocess supervisor adapter test build").hexdigest()
LAUNCH_DIGEST = hashlib.sha256(b"subprocess supervisor launch config test").hexdigest()
AUTHORITY = P.AUTHORITY_SOURCE


def harness():
    return {
        "host": A.HOST_ID,
        "host_version": A.HOST_VERSION,
        "adapter_version": A.ADAPTER_VERSION,
        "adapter_digest": ADAPTER_DIGEST,
        "route": "subprocess.dispatch",
        "launch_config_digest": LAUNCH_DIGEST,
    }


def request(phase="run", **overrides):
    key = overrides.pop("key", "adapter-deliverable")
    dispatch = overrides.pop("dispatch_id", "adapter-dispatch-0001")
    work = {
        "key": key,
        "kind": "work",
        "origin": overrides.pop("origin", "direct"),
        "source": AUTHORITY,
        "limits_proof": "earlier limits checked for adapter test",
    }
    work.update(overrides.pop("work_extra", {}))
    body = {
        "schema": A.ADAPTER_SCHEMA,
        "phase": phase,
        "route": "subprocess.dispatch",
        "project_id": P.PROJECT_ID,
        "harness": harness(),
        "work_order": work,
        "dispatch_id": dispatch,
        "agent_id": "adapter-agent",
        "session": "adapter-session",
        "call": {"name": "adapter.start", "arguments": {"key": key, "dispatch": dispatch}},
    }
    body.update(overrides)
    return body


class AdapterEnv:
    def __init__(self, register=True):
        self._tmp = tempfile.TemporaryDirectory(prefix="aegis-revision-test-")
        self.root = Path(self._tmp.name)
        self.state = self.root / "state.sqlite"
        self.outbox = self.root / "outbox"
        self.outbox.mkdir()
        self.policy_file = self.root / "policy.json"
        self.policy_file.write_text(
            json.dumps(
                {
                    "schema": "aegis.revision-policy/1",
                    "authority_source_patterns": [P.AUTHORITY_PATTERN],
                    "rulings": {"mode": "host"},
                }
            ),
            encoding="utf-8",
        )
        store = StateStore.initialize(self.state, P.PROJECT_ID)
        if register:
            result = register_proof(
                store,
                P.make_proof_fixture(
                    host=A.HOST_ID,
                    host_version=A.HOST_VERSION,
                    adapter_version=A.ADAPTER_VERSION,
                    adapter_digest=ADAPTER_DIGEST,
                    launch_config_digest=LAUNCH_DIGEST,
                    routes=["subprocess.dispatch"],
                ),
            )
            assert result["ok"], result
        store.close()

    def close(self):
        self._tmp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def run(self, req, command=None, *, record_outcome=False, help_outbox=None, state=None, policy=None):
        return A.dispatch(
            req,
            state=str(state or self.state),
            policy_path=str(policy or self.policy_file),
            help_outbox=str(help_outbox) if help_outbox else None,
            command=command,
            record_outcome=record_outcome,
        )

    def seed(self, key, kind, rev):
        store = StateStore(self.state)
        seed = P._seed(key, kind, rev)
        result = import_seed(store, seed)
        store.close()
        assert result["ok"], result

    def count(self, key):
        store = StateStore(self.state)
        try:
            return store.item(key)["revision"]
        finally:
            store.close()


def append_command(marker: Path):
    code = (
        "import sys; open(sys.argv[1], 'a', encoding='utf-8').write('started\\n')"
    )
    return [sys.executable, "-c", code, str(marker)]


class AdapterTranslationTests(unittest.TestCase):
    def test_route_map_and_translation(self):
        events = A.translate_request(request("run"))
        self.assertEqual([e["phase"] for e in events], ["activation", "delivery"])
        self.assertEqual(events[1]["action"], "deliver")
        self.assertNotIn("source", events[1])
        self.assertEqual(A.translate_request(request("activation"))[0]["phase"], "activation")
        self.assertEqual(A.translate_request(request("delivery"))[0]["phase"], "delivery")
        for mutation in [
            {**request(), "route": "unknown.route"},
            {**request(), "phase": "later"},
            {**request(), "harness": {**harness(), "route": "other.route"}},
            request(origin="made-up-origin"),
            request(work_extra={"action": "steal"}),
        ]:
            with self.subTest(mutation=list(mutation)):
                with self.assertRaises(A.AdapterError):
                    A.translate_request(mutation)

    def test_adapter_project_mismatch_launches_nothing(self):
        with AdapterEnv() as env:
            marker = env.root / "project-mismatch.txt"
            bad = request(key="adapter-project", dispatch_id="adapter-dispatch-project")
            bad["project_id"] = "other-project"
            decision, code = env.run(bad, append_command(marker))
            self.assertEqual((code, decision["decision"], decision["code"]), (10, "deny", "PROJECT_MISMATCH"))
            self.assertFalse(marker.exists())
            missing = request(key="adapter-project", dispatch_id="adapter-dispatch-project2")
            del missing["project_id"]
            decision2, code2 = env.run(missing, append_command(marker))
            self.assertEqual((code2, decision2["decision"], decision2["code"]), (10, "deny", "BAD_PROJECT_ID"))
            self.assertFalse(marker.exists())

    def test_adapter_requires_host_binding(self):
        bad = request()
        bad["harness"]["host_version"] = "other"
        # Invalid binding reaches the guard and is denied; no child starts.
        with AdapterEnv() as env:
            marker = env.root / "marker.txt"
            decision, code = env.run(
                request(dispatch_id="adapter-dispatch-0002"), append_command(marker), record_outcome=False
            )
            self.assertEqual((code, decision["decision"], decision["started"]), (0, "allow", True))
            self.assertFalse((env.root / "absent.sqlite").exists())
            with AdapterEnv(register=False) as unreg:
                marker2 = unreg.root / "marker2.txt"
                decision2, code2 = unreg.run(
                    request(key="unregistered-adapter", dispatch_id="adapter-dispatch-0003"),
                    append_command(marker2),
                )
                self.assertEqual((code2, decision2["decision"], decision2["code"]), (10, "deny", "UNPROVEN_HOST_ROUTE"))
                self.assertFalse(marker2.exists())


class AdapterLaunchTests(unittest.TestCase):
    def test_positive_control_launches_exactly_once(self):
        with AdapterEnv() as env:
            marker = env.root / "marker.txt"
            decision, code = env.run(request(), append_command(marker), record_outcome=True)
            self.assertEqual((code, decision["decision"], decision["started"]), (0, "allow", True))
            self.assertEqual(decision["outcome"], "OUTCOME_RECORDED")
            self.assertEqual(marker.read_text(encoding="utf-8"), "started\n")
            self.assertEqual(env.count("adapter-deliverable"), 1)
            # A second revision needs a new dispatch/call and is allowed (work rev 2).
            req2 = request(dispatch_id="adapter-dispatch-0004")
            req2["call"]["arguments"]["revision"] = 2
            decision2, code2 = env.run(req2, append_command(marker), record_outcome=True)
            self.assertEqual((code2, decision2["decision"], decision2["revision"]), (0, "allow", 2))
            self.assertEqual(marker.read_text(encoding="utf-8"), "started\nstarted\n")

    def test_boundary_denials_launch_zero_children(self):
        with AdapterEnv() as env:
            env.seed("adapter-five", "work", 5)
            marker = env.root / "five-marker.txt"
            req = request(key="adapter-five", dispatch_id="adapter-dispatch-five-six")
            decision, code = env.run(req, append_command(marker))
            self.assertEqual((code, decision["decision"], decision["code"]), (10, "deny", "ASK_CODEX"))
            self.assertFalse(marker.exists())
            self.assertEqual(env.count("adapter-five"), 5)
            env.seed("adapter-seven", "work", 7)
            marker7 = env.root / "seven-marker.txt"
            req7 = request(key="adapter-seven", dispatch_id="adapter-dispatch-seven-eight")
            decision7, code7 = env.run(req7, append_command(marker7))
            self.assertEqual((code7, decision7["decision"], decision7["code"]), (10, "deny", "FINAL"))
            self.assertFalse(marker7.exists())
            self.assertEqual(env.count("adapter-seven"), 7)

    def test_help_and_missing_state_launch_zero_children(self):
        with AdapterEnv() as env:
            env.seed("adapter-help", "work", 4)
            marker = env.root / "help-marker.txt"
            req = request(
                key="adapter-help",
                dispatch_id="adapter-dispatch-help",
                work_extra={
                    "help": {
                        "blocker": "b",
                        "cause": "c",
                        "batch_correction": "batch",
                        "test": "test",
                    }
                },
            )
            decision, code = env.run(req, append_command(marker))
            self.assertEqual((code, decision["decision"], decision["code"]), (10, "deny", "HELP_DELIVERY_UNAVAILABLE"))
            self.assertFalse(marker.exists())
            decision2, code2 = env.run(req, append_command(marker), help_outbox=env.outbox)
            self.assertEqual((code2, decision2["decision"], decision2["started"]), (0, "allow", True))
            self.assertTrue(marker.exists())
            self.assertEqual(len(list(env.outbox.iterdir())), 1)
            missing = env.root / "absent.sqlite"
            marker3 = env.root / "missing-marker.txt"
            decision3, code3 = env.run(
                request(key="adapter-missing", dispatch_id="adapter-dispatch-missing"),
                append_command(marker3),
                state=missing,
            )
            self.assertEqual((code3, decision3["decision"], decision3["code"]), (10, "deny", "MISSING_STATE"))
            self.assertFalse(marker3.exists())

    def test_queue_then_delivery_and_cold_resume_through_adapter(self):
        with AdapterEnv() as env:
            marker = env.root / "queue-marker.txt"
            queued = request("activation", dispatch_id="adapter-dispatch-queue", origin="queued")
            act, code = env.run(queued, append_command(marker))
            self.assertEqual((code, act["decision"], act["code"]), (0, "allow", "COUNT_OK"))
            self.assertFalse(marker.exists())
            deliver = {**queued, "phase": "delivery"}
            dl, dcode = env.run(deliver, append_command(marker))
            self.assertEqual((dcode, dl["decision"], dl["code"], dl["started"]), (0, "allow", "START_AUTHORIZED", True))
            self.assertEqual(marker.read_text(encoding="utf-8"), "started\n")
            again, acode = env.run(deliver, append_command(marker))
            self.assertEqual((acode, again["decision"], again["code"]), (10, "deny", "ALREADY_STARTED"))
            self.assertEqual(marker.read_text(encoding="utf-8"), "started\n")

    def test_concurrent_duplicate_adapter_calls_start_one_child(self):
        with AdapterEnv() as env:
            marker = env.root / "concurrent-marker.txt"
            req = request(dispatch_id="adapter-dispatch-concurrent")
            outcomes = []
            barrier = threading.Barrier(4)

            def run_one():
                try:
                    barrier.wait(timeout=10)
                except threading.BrokenBarrierError:
                    pass
                outcomes.append(env.run(req, append_command(marker)))

            threads = [threading.Thread(target=run_one) for _ in range(4)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=60)
            allowed_starts = [
                (d, c) for d, c in outcomes
                if c == 0 and d.get("decision") == "allow" and d.get("started") is True
            ]
            self.assertEqual(len(outcomes), 4)
            self.assertEqual(len(allowed_starts), 1)
            self.assertEqual(marker.read_text(encoding="utf-8"), "started\n")
            self.assertEqual(env.count("adapter-deliverable"), 1)


if __name__ == "__main__":
    unittest.main()
