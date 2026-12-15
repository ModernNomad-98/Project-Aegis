"""Hook, CLI-adjacent and reference-proof tests."""

from __future__ import annotations

import json
import unittest

from tools.aegis_revision import __version__
from tools.aegis_revision import proof as P
from tools.aegis_revision import hook
from tools.aegis_revision.admin import register_proof
from tools.aegis_revision.tests.support import Env, trusted_ruling
from tools.aegis_revision.tests.test_guard import HELP, d, ev


class HookTests(unittest.TestCase):
    def test_hook_allows_count_and_denies_missing_state(self):
        with Env() as env:
            a = ev("hook-deliverable", "work", "rev1")
            result, code = hook.evaluate(a, state=str(env.state), policy_path=str(env.policy_file))
            self.assertEqual((code, result["decision"], result["code"]), (0, "allow", "COUNT_OK"))
            self.assertEqual(env.item("hook-deliverable")["revision"], 1)
            missing, mcode = hook.evaluate(
                a, state=str(env.root / "absent.sqlite"), policy_path=str(env.policy_file)
            )
            self.assertEqual((mcode, missing["decision"], missing["code"]), (10, "deny", "MISSING_STATE"))
            (env.root / "bad-policy.json").write_text("{not json", encoding="utf-8")
            bad, bcode = hook.evaluate(
                a, state=str(env.state), policy_path=str(env.root / "bad-policy.json")
            )
            self.assertEqual((bcode, bad["decision"], bad["code"]), (10, "deny", "BAD_POLICY"))

    def test_hook_help_outbox_is_required_at_five(self):
        with Env() as env:
            env.seed("hook-help", "work", 4)
            a = ev("hook-help", "work", "to5", help_details=HELP)
            denied, code = hook.evaluate(a, state=str(env.state), policy_path=str(env.policy_file))
            self.assertEqual((code, denied["decision"], denied["code"]), (10, "deny", "HELP_DELIVERY_UNAVAILABLE"))
            self.assertEqual(env.item("hook-help")["revision"], 4)
            allowed, code2 = hook.evaluate(
                a, state=str(env.state), policy_path=str(env.policy_file), help_outbox=str(env.outbox)
            )
            self.assertEqual((code2, allowed["decision"], allowed["code"]), (0, "allow", "COUNT_OK_THEN_ASK_CODEX"))
            self.assertEqual(env.item("hook-help")["revision"], 5)
            self.assertEqual(len(list(env.outbox.iterdir())), 1)

    def test_hook_does_not_verify_host_mode_rulings(self):
        with Env() as env:
            env.seed("hook-rule", "work", 5)
            a = ev(
                "hook-rule", "work", "to6",
                ruling=trusted_ruling("hook-rule", "continue", 5, 6),
            )
            result, code = hook.evaluate(a, state=str(env.state), policy_path=str(env.policy_file))
            self.assertEqual(code, 10)
            self.assertEqual(result["decision"], "deny")
            self.assertEqual(result["code"], "ASK_CODEX")
            self.assertEqual(env.item("hook-rule")["revision"], 5)

    def test_delivery_via_hook_requires_exact_reserved_call(self):
        with Env() as env:
            a = ev("hook-delivery", "work", "rev1")
            result, code = hook.evaluate(a, state=str(env.state), policy_path=str(env.policy_file))
            self.assertEqual(code, 0)
            changed = json.loads(json.dumps(P._delivery_event(a)))
            changed["call"]["arguments"]["different"] = True
            denied, dcode = hook.evaluate(
                changed, state=str(env.state), policy_path=str(env.policy_file)
            )
            self.assertEqual((dcode, denied["decision"], denied["code"]), (10, "deny", "DISPATCH_BINDING_MISMATCH"))
            delivered, dcode2 = hook.evaluate(
                P._delivery_event(a), state=str(env.state), policy_path=str(env.policy_file)
            )
            self.assertEqual((dcode2, delivered["decision"], delivered["code"]), (0, "allow", "START_AUTHORIZED"))
            again, dcode3 = hook.evaluate(
                P._delivery_event(a), state=str(env.state), policy_path=str(env.policy_file)
            )
            self.assertEqual((dcode3, again["decision"], again["code"]), (10, "deny", "ALREADY_STARTED"))


class ReferenceProofTests(unittest.TestCase):
    def test_reference_proof_passes_and_is_not_registerable(self):
        proof = P.run_reference_proof()
        self.assertEqual(proof["overall"], "pass", proof["checks"])
        self.assertFalse(proof["live_proof"])
        self.assertEqual(proof["kind"], "reference")
        for name in (
            "denied_5_to_6_zero_starts",
            "denied_7_to_8_zero_starts",
            "positive_control_one_start",
            "restart_preserves_state",
            "concurrent_duplicates_one_start",
            "missing_guard_denies",
            "missing_state_denies",
            "unregistered_host_denies",
            "plan_reopen_and_stop_at_five",
            "help_one_shot",
            "resume_and_reassignment_checks",
        ):
            self.assertTrue(proof["checks"][name]["passed"], name)
        with Env(register=False) as env:
            from tools.aegis_revision.store import StateStore

            store = StateStore(env.state)
            result = register_proof(store, proof)
            store.close()
            self.assertFalse(result["ok"])
            self.assertEqual(result["code"], "NOT_LIVE_PROOF")


if __name__ == "__main__":
    unittest.main()
