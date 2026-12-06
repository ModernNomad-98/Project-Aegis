"""AC2/AC3: the ACTUAL workflow projections carry failed_criterion_ids.

The workflow's Python blocks are read from `.github/workflows/eval-run.yml`,
AST-parsed, and only their imports, literal assignments and function
definitions are executed. The tests then call the real
`closed_result_item` (both physical copies) and `one_result` - never a
hand-written replica - and assert the bundle/summary row for a list, `[]`,
`None` and an old record without the key.
"""

from __future__ import annotations

import ast
import re
import textwrap
import unittest
from pathlib import Path

from tools.behavioral_eval_runner.tests.live_helpers import REPO_ROOT

WORKFLOW = Path(REPO_ROOT) / ".github/workflows/eval-run.yml"
BLOCK_RE = re.compile(r"python -P - <<'PY'\n(.*?)\n\s*PY\n", re.DOTALL)
SAFE_NODES = (ast.Import, ast.ImportFrom, ast.FunctionDef)
# This harness executes the workflow's OWN functions (no replica). The
# package's static-safety scan has a reviewed, exact-path exception for this
# file (cli.py DYNAMIC_EXEC_ALLOWED_MODULES, advisory item 11); module
# extraction of the projection helpers is the recorded follow-up.


def _namespaces():
    text = WORKFLOW.read_text(encoding="utf-8")
    blocks = BLOCK_RE.findall(text)
    if len(blocks) < 3:
        raise AssertionError("the workflow's Python heredocs were not found")
    out = []
    for block in blocks:
        tree = ast.parse(textwrap.dedent(block))
        namespace = {"__builtins__": __builtins__}
        functions = {}
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                functions[node.name] = ast.dump(node)
            if isinstance(node, SAFE_NODES):
                exec(compile(ast.Module([node], []), "<block>", "exec"), namespace)
            elif isinstance(node, ast.Assign):
                try:
                    ast.literal_eval(node.value)
                except (ValueError, TypeError, SyntaxError):
                    continue
                exec(compile(ast.Module([node], []), "<block>", "exec"), namespace)
        out.append((namespace, functions))
    return out


def _projections():
    return [
        (ns, fns) for ns, fns in _namespaces() if "closed_result_item" in fns
    ]


def _summaries():
    return [
        (ns, fns) for ns, fns in _namespaces()
        if "one_result" in fns and "state_of" in fns
    ]


def _record(failed):
    verdict = {
        "verdict": "FAIL",
        "reason_code": "VIOLATES_RUBRIC",
        "failure_mode": "OTHER_RUBRIC_VIOLATION",
    }
    if failed is not _MISSING:
        verdict["failed_criterion_ids"] = failed
    return {
        "case_id": "pilot-a-07-code-reviewer",
        "skill": "code-reviewer",
        "arm": "WITH_SKILL",
        "run_index": 1,
        "subject_vendor": "anthropic",
        "result_state": "FAIL",
        "reason_code": "JUDGE_FAIL",
        "citability": "REAL_HOST",
        "deterministic": {"status": "NOT_APPLICABLE", "checks": 0, "failures": []},
        "subject": {"served_model": "m", "pinned_match": True},
        "judge": {"verdict": verdict, "judge_error_kind": None},
        "raw_transcript_included": False,
    }


_MISSING = object()


class ProjectionFunctionsTests(unittest.TestCase):
    def test_the_projection_functions_are_extracted_from_the_workflow(self):
        self.assertGreaterEqual(len(_projections()), 2)
        self.assertGreaterEqual(len(_summaries()), 1)
        for _ns, fns in _summaries():
            self.assertIn("state_of", fns)

    def test_both_closed_result_item_copies_are_identical(self):
        sources = {fns["closed_result_item"] for _ns, fns in _projections()}
        self.assertGreaterEqual(len(_projections()), 2)
        self.assertEqual(len(sources), 1)

    def test_bundle_projection_carries_list_empty_and_null(self):
        for ns, _fns in _projections():
            project = ns["closed_result_item"]
            for value in (["E02"], [], None):
                out = project(_record(value))
                self.assertEqual(
                    out["judge"]["verdict"]["failed_criterion_ids"], value,
                )
            old = project(_record(_MISSING))
            self.assertIsNone(old["judge"]["verdict"]["failed_criterion_ids"])

    def test_summary_projection_carries_list_empty_and_null(self):
        summaries = _summaries()
        for _ns, fns in summaries:
            self.assertIn("one_result", fns)
        for ns, _fns in summaries:
            project = ns["one_result"]
            for value in (["E02"], [], None):
                row = project(_record(value))
                self.assertEqual(row["judge_failed_criterion_ids"], value)
            old = project(_record(_MISSING))
            self.assertIsNone(old["judge_failed_criterion_ids"])
        return
        for value in (["E02"], [], None):
            row = project(_record(value))
            self.assertEqual(row["judge_failed_criterion_ids"], value)
        old = project(_record(_MISSING))
        self.assertIsNone(old["judge_failed_criterion_ids"])

    def test_every_summary_builder_carries_the_new_schema_version(self):
        # Advisory item 9: iterate EVERY summary block, not just the first, and
        # assert the schema string. The review's claim that one_result lacks the
        # isinstance guard is REJECTED: the workflow guards judge, verdict,
        # subject and deterministic before use (eval-run.yml:4740-4744).
        builders = _summaries()
        self.assertGreaterEqual(len(builders), 1)
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertEqual(
            text.count('"schema_version": "apr161-eval-run-summary/1.1.0"'),
            len(builders),
        )
        self.assertNotIn("apr161-eval-run-summary/1.0.0", text)
