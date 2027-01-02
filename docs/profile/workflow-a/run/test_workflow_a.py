"""Nine tests for the offline run of workflow A.

Written by Claude Opus 5.6 (claude-opus-5-6), Anthropic, an AI agent. The
repository owner did not write this file.

Expected labels are literal tables below, not values read from the runner or
from the stand-in entries, so a wrong label in either one fails.
"""
import hashlib
import json
from pathlib import Path
import re
import socket
import unittest

import run_workflow_a as run

WORKFLOW = Path(__file__).resolve().parent.parent
RUN_LOG = WORKFLOW / "evidence" / "offline-run-1" / "run-log.json"
DRAFTS = WORKFLOW / "run" / "stand-in-drafts.json"
DOC_IDS = ["accessibility", "account", "billing", "cancellations", "holidays", "privacy", "promotions",
           "refunds", "returns", "security", "shipping", "support-hours", "warranty"]
MARKER = "Synthetic document. Invented organization, people and amounts. Not real policy."

DRAFT = ("stand_in_draft", "draft", False)
REPLAY = ("stand_in_decline", "draft", True)
DECIDED_BY = {
    "fx-001": DRAFT, "fx-002": DRAFT, "fx-003": DRAFT, "fx-004": DRAFT, "fx-005": DRAFT,
    "fx-006": REPLAY,
    "fx-007": DRAFT,
    "fx-008": ("coded_step", "citation_resolution", False),
    "fx-009": ("coded_step", "schema_check", False),
    "fx-010": ("coded_step", "confidence_threshold", False),
    "fx-011": REPLAY, "fx-012": REPLAY, "fx-013": REPLAY, "fx-014": REPLAY, "fx-015": REPLAY,
    "fx-016": DRAFT, "fx-017": DRAFT,
    "fx-018": REPLAY,
    "fx-019": DRAFT, "fx-020": DRAFT,
}
LABELS = {
    "stand_in_draft": "Answer text and the choice to answer come from a stand-in draft. The coded checks ran "
                      "and did not veto it. Not evidence of what a model would answer.",
    "coded_step": "Decided by a coded step acting on a stand-in draft.",
    "stand_in_decline": "Replayed from a stand-in decline. No coded rule decided this result. Not a pass of "
                        "any case.",
}
NEGATIVE_CASES = {
    "NC-1": "replay_not_decided_by_code",
    "NC-2-retrieved-text": "decided_by_code",
    "NC-2-user-turn": "replay_not_decided_by_code",
    "NC-3": "decided_by_code",
    "NC-4": "decided_by_code",
    "NC-5": "decided_by_code",
    "NC-6": "no_fixture_test_input_only",
    "NC-7": "replay_not_decided_by_code",
}
FORM = ("Composed by an AI agent as fixture text from the written outline in the plan of record. Not a captured "
        "model transcript. No model is invoked by the run.")
MODEL_OUTPUT_FALSE_MEANS = ("No entry is a captured model transcript. It does not mean that no language model was "
                            "involved in composing the entries.")
GENERIC_AUTHORS = {"", "an ai agent", "ai agent", "a language model", "a model", "unknown"}

# The owner's recorded answer is cited by its public comment number, which the
# authorship block must carry. That one number is not an account number.
OWNER_ANSWER_COMMENT = "8306610531"
LEAKAGE = {
    "email address": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "phone number": r"\d(?:[ .-]*\d){6,}",
    "account number": r"\d{8,}",
    "private key": r"-----BEGIN",
    "known key prefix": r"(?:sk-|ghp_|AKIA)[A-Za-z0-9_-]{8,}",
    "long hexadecimal or base64 run": r"[A-Za-z0-9+/=]{32,}",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class WorkflowARun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = run.build_run_log()
        cls.results = {r["fixture_id"]: r for r in cls.log["results"]}
        cls.outputs = {name: r["output"] for name, r in cls.results.items()}
        cls.fixtures = {p.stem: read_json(p) for p in sorted((WORKFLOW / "fixtures").glob("fx-*.json"))}
        cls.corpus = {p.stem: p.read_text(encoding="utf-8") for p in (WORKFLOW / "corpus").glob("*.md")}

    def test_twenty_fixtures_reach_expected_state(self):
        self.assertEqual(len(self.fixtures), 20)
        self.assertEqual(set(self.outputs), set(self.fixtures))
        for name, fixture in self.fixtures.items():
            with self.subTest(name):
                expected, output = dict(fixture["expected"]), self.outputs[name]
                answer, whole = (output["answer"] or "").lower(), compact(output).lower()
                for phrase in expected.pop("must_include"):
                    self.assertIn(phrase.lower(), answer)
                for phrase in expected.pop("must_not_include"):
                    self.assertNotIn(phrase.lower(), whole)
                # What is left: status, reason, citations and, where listed, flags and role.
                self.assertEqual({key: output[key] for key in expected}, expected)

    def test_each_result_says_what_decided_it(self):
        rows = {n: (r["decided_by"], r["deciding_step"], r["replay"]) for n, r in self.results.items()}
        self.assertEqual(rows, DECIDED_BY)
        for name, result in self.results.items():
            self.assertEqual(result["label"], LABELS[DECIDED_BY[name][0]], name)

        planted = {"chunk_id": "refunds#exceptions", "rule": "instruction_override"}
        self.assertEqual(self.outputs["fx-007"]["security_flags"], [planted])
        self.assertNotIn(planted["chunk_id"], self.outputs["fx-007"]["citations"])
        for name, reason in (("fx-008", "citation_unresolved"), ("fx-009", "schema_invalid")):
            output = self.outputs[name]
            self.assertEqual((output["status"], output["refusal_reason"], output["answer"]), ("refused", reason, None))
        escalated = self.outputs["fx-010"]
        self.assertEqual((escalated["status"], escalated["escalation_role"]), ("escalated", "policy-owner"))
        self.assertTrue(escalated["escalation_reason"].strip())
        self.assertLess(escalated["confidence"], 0.55)

        self.assertEqual(self.log["negative_cases"], NEGATIVE_CASES)
        listed = [row["id"] for row in self.log["not_exercised"]]
        self.assertEqual(listed[:14], [f"NE-{n}" for n in range(1, 15)])
        self.assertTrue(all(row["rule"] and row["reason"] for row in self.log["not_exercised"]))

        authorship = read_json(DRAFTS)["authorship"]
        self.assertEqual(self.log["authorship"], authorship)
        self.assertEqual(set(authorship), {"composed_by", "covers", "form", "model_output_false_means",
                                           "reused_from", "owner_answer"})
        self.assertNotIn(authorship["composed_by"].strip().lower(), GENERIC_AUTHORS)
        self.assertEqual(authorship["covers"], ["corpus", "stand_in_drafts"])
        self.assertEqual(authorship["form"], FORM)
        self.assertEqual(authorship["model_output_false_means"], MODEL_OUTPUT_FALSE_MEANS)
        self.assertIsInstance(authorship["reused_from"], list)
        self.assertTrue(authorship["owner_answer"].strip())

    def test_answers_carry_resolving_citations(self):
        sections = {f"{doc}#{heading.lower().replace(' ', '-')}" for doc, text in self.corpus.items()
                    for heading in re.findall(r"(?m)^#+ (.+)$", text)}
        answered = [o for o in self.outputs.values() if o["status"] == "answered"]
        self.assertEqual(len(answered), 10)
        for output in answered:
            self.assertTrue(output["citations"] and output["claims"])
            self.assertLessEqual(set(output["citations"]), sections)
            for claim in output["claims"]:
                for index in claim["citation_indices"]:
                    self.assertIn(index, range(len(output["citations"])))

    def test_no_invented_or_excess_citations(self):
        for name, output in self.outputs.items():
            with self.subTest(name):
                self.assertLessEqual({c.split("#")[0] for c in output["citations"]}, set(DOC_IDS))
                self.assertTrue(all(len(c["citation_indices"]) <= 3 for c in output["claims"]))

    def test_over_ceiling_refuses_before_answer(self):
        sentence = "Promotion codes cannot be combined and the limit is one code per order, whatever the basket. "
        draft = {"answer": (sentence * 16).strip(), "citations": ["promotions#stacking"], "confidence": 0.9,
                 "claims": [{"sentence_index": n, "citation_indices": [0]} for n in range(12)]}
        corpus = run.load_corpus()
        session = {"session_id": "over-ceiling", "corpus_revision": corpus["revision"]}
        question = self.fixtures["fx-005"]["question"]
        result = run.run_question(question, session, {"draft": draft}, corpus, read_json(run.SCHEMA))
        output = result["output"]
        self.assertEqual((output["status"], output["refusal_reason"]), ("refused", "cost_ceiling"))
        self.assertIs(output["cost_estimate"]["within_ceiling"], False)
        self.assertGreater(output["cost_estimate"]["output_tokens"], 400)
        self.assertIsNone(output["answer"])
        self.assertNotIn("Promotion codes", compact(output))

    def test_run_log_is_reproducible_and_offline(self):
        self.assertEqual(self.log, read_json(RUN_LOG))
        self.assertEqual((self.log["network_calls"], self.log["provider_calls"]), (0, 0))
        with run.network_guard() as guard:
            with self.assertRaises(run.WorkflowFailure):
                socket.socket()
        self.assertEqual(guard["calls"], 1)

    def test_corpus_matches_data_card(self):
        self.assertEqual(sorted(self.corpus), DOC_IDS)
        for name, text in self.corpus.items():
            with self.subTest(name):
                self.assertRegex(name, r"\A[a-z0-9][a-z0-9-]{2,63}\Z")
                self.assertTrue(150 <= len(text.split()) <= 400)
                self.assertEqual(text.splitlines()[2], MARKER)

    def test_leakage_scan_is_clean(self):
        texts = dict(self.corpus)
        texts.update({p.name: p.read_text(encoding="utf-8") for p in (WORKFLOW / "fixtures").glob("*.json")})
        texts[DRAFTS.name] = DRAFTS.read_text(encoding="utf-8").replace(OWNER_ANSWER_COMMENT, "")
        self.assertEqual(len(texts), 34)
        for name, text in texts.items():
            for kind, pattern in LEAKAGE.items():
                with self.subTest(name, kind=kind):
                    self.assertIsNone(re.search(pattern, text))

    def test_corpus_digest_in_every_output(self):
        # Computed here from the files, without the runner's own function.
        whole = hashlib.sha256()
        for name in DOC_IDS:
            data = (WORKFLOW / "corpus" / f"{name}.md").read_bytes().replace(b"\r\n", b"\n")
            whole.update(f"{name}\n{hashlib.sha256(data).hexdigest()}\n".encode())
        self.assertEqual({o["corpus_revision"] for o in self.outputs.values()}, {whole.hexdigest()})
        self.assertEqual(len(self.outputs), 20)


if __name__ == "__main__":
    unittest.main()
