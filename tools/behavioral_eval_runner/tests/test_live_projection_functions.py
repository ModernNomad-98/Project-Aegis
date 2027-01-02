"""AC2/AC3: the ACTUAL workflow projections carry failed_criterion_ids.

The workflow's Python blocks are read from `.github/workflows/eval-run.yml`,
AST-parsed, and only their imports, literal assignments and function
definitions are executed. The tests then call the real
`closed_result_item` (both physical copies) and `one_result` - never a
hand-written replica - and assert the bundle/summary row for a list, `[]`,
`None` and an old record without the key.

ReservationHoldWorkflowTests runs four more pieces of the same workflow the
same way: both settlement blocks, the resume check for an attempt with no
readable ledger, and job 2's carry-over of the kept reservation. The
reservation functions they call are the package's own; no dispatch is made.

One test there runs two whole step programs instead of extracted statements:
job 1's first step, to build the dispatch context, and job 2's verify step. Three
more run job 1's whole restore step or the smoke workflow's whole admission
step. A stand-in replaces `subprocess.run`, so no git, gh or other process starts.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tools.behavioral_eval_runner.live.providers import JUDGE_PINS, SUBJECT_PINS
from tools.behavioral_eval_runner.live.workflow_runtime import (
    cancel,
    load_state,
    reserve,
    true_up,
)
from tools.behavioral_eval_runner.tests.live_helpers import REPO_ROOT
from tools.behavioral_eval_runner.tests.test_live_workflow_runtime import (
    JOB2_SKIPPED,
    FakeGH,
    artifact,
    job,
    page,
    run as listed_run,
)

WORKFLOW = Path(REPO_ROOT) / ".github/workflows/eval-run.yml"
SMOKE_WORKFLOW = WORKFLOW.with_name("eval-smoke.yml")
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
        self.assertGreaterEqual(len(summaries), 1)
        for ns, fns in summaries:
            self.assertIn("one_result", fns)
            project = ns["one_result"]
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


def _workflow_trees():
    text = WORKFLOW.read_text(encoding="utf-8")
    return [ast.parse(textwrap.dedent(block)) for block in BLOCK_RE.findall(text)]


def _run_nodes(nodes, namespace):
    module = ast.fix_missing_locations(ast.Module(list(nodes), []))
    exec(compile(module, "<workflow>", "exec"), namespace)
    return namespace


def _settlement_blocks():
    """Both job copies, from parsing the result to the last settlement branch."""
    blocks = []
    for tree in _workflow_trees():
        for loop in tree.body:
            if not isinstance(loop, ast.For):
                continue
            sources = [ast.unparse(node) for node in loop.body]
            first = [i for i, source in enumerate(sources)
                     if source.startswith("try:") and "settlement_result =" in source]
            last = [i for i, source in enumerate(sources)
                    if source.startswith("if terminal_run and ")]
            if first and last:
                blocks.append(loop.body[first[0]:last[0] + 1])
    if len(blocks) != 2:
        raise AssertionError("expected one settlement block in each job")
    return blocks


class _Refused(Exception):
    pass


def _refuse(message):
    raise _Refused(message)


def _step_program(marker, workflow=WORKFLOW):
    """The whole Python program of the one workflow step that contains `marker`."""
    found = [
        block for block in BLOCK_RE.findall(workflow.read_text(encoding="utf-8"))
        if marker in block
    ]
    if len(found) != 1:
        raise AssertionError("expected exactly one workflow step with " + marker)
    return textwrap.dedent(found[0])


def _run_step(program, env, run):
    """Run one whole step program in this process; return (exit code, output).

    `run` replaces `subprocess.run`, so the step starts no process of its own.
    """
    printed = io.StringIO()
    saved_path = list(sys.path)
    try:
        with mock.patch.dict(os.environ, env), \
                mock.patch("subprocess.run", run), \
                contextlib.redirect_stdout(printed), \
                contextlib.redirect_stderr(printed):
            try:
                exec(compile(program, "<workflow step>", "exec"), {})
            except SystemExit as stop:
                return stop.code, printed.getvalue()
    finally:
        sys.path[:] = saved_path
    return 0, printed.getvalue()


def _offline(artifacts):
    """A `subprocess.run` stand-in: job 1 succeeded; its artifacts are local folders."""
    job1_text = WORKFLOW.read_text(encoding="utf-8").split("\n  eval-run-job-2:\n")[0]
    job1 = {
        "name": "eval-run-job-1", "status": "completed", "conclusion": "success",
        "steps": [
            {"name": name, "conclusion": "success"}
            for name in re.findall(r"^      - name: (.+)$", job1_text, re.MULTILINE)
        ],
    }

    def run(command, **_options):
        if command[0] == "git" and "ls-files" in command:
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        if command[:2] == ["gh", "api"]:
            return SimpleNamespace(
                returncode=0, stdout=json.dumps([{"jobs": [job1]}]), stderr="",
            )
        if command[:3] == ["gh", "run", "download"]:
            source = artifacts / command[command.index("--name") + 1]
            if not source.is_dir():
                return SimpleNamespace(returncode=1, stdout="", stderr="")
            shutil.copytree(
                source, command[command.index("--dir") + 1], dirs_exist_ok=True,
            )
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        raise AssertionError("the step started an unexpected command: " + str(command[:3]))

    return run


def _working_limit(plan, state):
    """A run step's working limit, from the workflow's own statement."""
    found = [
        node for tree in _workflow_trees() for node in tree.body
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "CEILING"
    ]
    if len(found) != 2 or ast.dump(found[0]) != ast.dump(found[1]):
        raise AssertionError("expected one CEILING statement, the same in both jobs")
    return _run_nodes(found[:1], {"plan": plan, "state": state})["CEILING"]


def _job2_verify(*, held, job1_ran, state_limit=None, left_outstanding=False):
    """Run job 2's whole verify step on the records job 1 would publish.

    The dispatch context comes from running job 1's first step whole. Job 1's
    manifest and selection are built to pass the verify step's own checks. Its
    state is written by the package's functions under the limit its run step
    computes, unless `state_limit` is given. Returns (exit code, output, the
    manifest job 2's run step would read, or None after a refusal).
    """
    live = "tools/behavioral_eval_runner/live/"
    subject = SUBJECT_PINS["anthropic"]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        artifacts = root / "artifacts"
        context = artifacts / "ber-dispatch-context-job-1"
        records = artifacts / "ber-resume-manifest-job-1"
        for path in (context, records / "cases", records / "ledgers", root / "job2"):
            path.mkdir(parents=True)
        run = _offline(artifacts)
        env = {
            "GITHUB_WORKSPACE": str(REPO_ROOT), "GITHUB_SHA": "a" * 40,
            "GITHUB_RUN_ID": "100", "GITHUB_RUN_ATTEMPT": "1", "REPOSITORY": "o/r",
            "SUBJECT_MODEL": subject.model,
            "JUDGE_MODEL": JUDGE_PINS[(subject.vendor, subject.model)].model,
            "GATE_PATH": live + "gates/pilot-a-apr161.json",
            "CASES_PATH": live + "pilot-a/cases",
            "CONFIG_TEMPLATE_PATH": live + "config/pilot-a-trial-config.json",
        }
        code, output = _run_step(
            _step_program("TEMPLATE_REVISION_PLACEHOLDER = "),
            {**env, "RUNNER_TEMP": str(context)}, run,
        )
        if code != 0:
            raise AssertionError("job 1's first step refused: " + output)
        plan = json.loads((context / "ber-plan.json").read_text(encoding="utf-8"))
        job1_ids = plan["case_ids"][:10]
        ran = job1_ids if job1_ran else []
        done = [] if job1_ran else job1_ids
        cases = {}
        for case_id in plan["case_ids"]:
            cases[case_id] = {"status": "PENDING"}
            if case_id in job1_ids:
                result = json.dumps({"case_id": case_id}).encode("utf-8")
                (records / "cases" / (case_id + ".json")).write_bytes(result)
                cases[case_id] = {
                    "status": "COMPLETED",
                    "result_sha256": hashlib.sha256(result).hexdigest(),
                }
        (records / "ledgers" / "job-1.json").write_text(
            json.dumps({"spent_cents": 400}), encoding="utf-8",
        )
        selection = {
            "schema": "ber-job-case-selection/1.0.0", "job_index": 1,
            "final_job": False, "fixed_selected_case_ids": job1_ids,
            "full_case_count": 20, "full_planned_calls": 80,
            "job_planned_calls_capacity": 40, "per_call_timeout_seconds": 300,
            "dispatch_sha": plan["dispatch_sha"],
            "dataset_sha256": plan["dataset_sha256"],
            "unexecuted_case_ids": ran, "already_completed_case_ids": done,
        }
        manifest = {
            "schema": "ber-resume-manifest/1.2.0", "plan": plan, "cases": cases,
            "failures": [], "smoke_spend": {}, "totals": {"spent_cents": 400},
            "job_layouts": [{
                **selection, "executed_case_ids": ran, "skipped_case_ids": done,
                "job_missing_case_ids": [],
            }],
            "last_dispatch": {
                "job_index": 1, "final_job": False,
                "ran_in_this_dispatch": ran, "skipped_as_complete": done,
            },
        }
        if held is not _MISSING:
            manifest["incoming_outstanding_reservations_cents"] = held
        (records / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (records / "job-selection-job-1.json").write_text(
            json.dumps(selection), encoding="utf-8",
        )
        if job1_ran:
            state_path = (
                artifacts / "ber-shared-allowance-state-job-1" / "allowance-state.json"
            )
            state_path.parent.mkdir()
            if state_limit is None:
                state_limit = _working_limit(plan, manifest)
            reserve(
                state_path, allowance_id="a", workflow_run_id="100",
                identity="ber-100-case-a1", amount_cents=state_limit - 400,
                ledger_spend_cents=0, smoke_spend_cents=0, ceiling_cents=state_limit,
            )
            if not left_outstanding:
                true_up(state_path, spent_cents=400)
        code, output = _run_step(
            _step_program("JOB2 VERIFY REFUSED"),
            {**env, "RUNNER_TEMP": str(root / "job2")}, run,
        )
        if code != 0:
            return code, output, None
        merged = root / "job2" / "ber-manifest" / "manifest.json"
        return code, output, json.loads(merged.read_text(encoding="utf-8"))


def _restore(jobs, *, published, **fields):
    """Run job 1's whole restore step after one earlier trial run, number 90.

    `jobs` is what GitHub lists for that run, which published job 1's manifest or
    nothing. Returns (exit code, output).
    """
    plan = {
        "case_ids": ["case"], "config_sha256": "c" * 64,
        "dataset_sha256": "d" * 64, "template_gate_sha256": "e" * 64,
    }
    smoke = {"smoke_run_id": 80, "smoke_run_attempt": 1, "spent_cents": 20}
    name = "ber-resume-manifest-job-1"
    fake = FakeGH(
        {
            "trial": [page([{**listed_run(90, conclusion="failure"), **fields}])],
            "smoke": [page([])],
        },
        {"90": [artifact(name)] if published else []},
        {("90", name): ("manifest.json", {"plan": plan, "smoke_spend": {}, "cases": {}})},
    )
    fake.jobs["90"] = jobs
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "ber-plan.json").write_text(
            json.dumps({**plan, "smoke_gate": smoke}), encoding="utf-8",
        )
        return _run_step(
            _step_program("RESUME REFUSED"),
            {
                "GITHUB_WORKSPACE": str(REPO_ROOT), "RUNNER_TEMP": folder,
                "GITHUB_RUN_ID": "100", "GITHUB_RUN_ATTEMPT": "1", "REPOSITORY": "o/r",
            },
            lambda command, **_options: fake(command[1:]),
        )


_STATE = "ber-shared-allowance-state"


def _held_state(cents):
    """An ended run's state file with `cents` still held."""
    return {
        "schema": "ber-reservation-state/1.0.0",
        "status": "RESERVED" if cents else "TRUE_UP",
        "outstanding_reservations_cents": cents, "ledger_spend_cents": 222,
        "smoke_spend_cents": 18, "ceiling_cents": 12_000,
    }


def _smoke_admission(fake, attempt="1"):
    """Run the smoke workflow's whole admission step as run number 100.

    Returns (exit code, output, the state it reserved, or None).
    """
    with tempfile.TemporaryDirectory() as folder:
        code, output = _run_step(
            _step_program("eval-smoke-admission", SMOKE_WORKFLOW),
            {
                "GITHUB_WORKSPACE": str(REPO_ROOT), "RUNNER_TEMP": folder,
                "GITHUB_RUN_ID": "100", "GITHUB_RUN_ATTEMPT": attempt,
                "GITHUB_REPOSITORY": "o/r",
            },
            lambda command, **_options: fake(command[1:]),
        )
        reserved = Path(folder) / _STATE / "allowance-state.json"
        return code, output, load_state(reserved) if reserved.is_file() else None


class ReservationHoldWorkflowTests(unittest.TestCase):
    def _settle(self, block, *, status, returncode, ledger=None):
        with tempfile.TemporaryDirectory() as folder:
            state_path = Path(folder) / "allowance-state.json"
            ledger_path = Path(folder) / "case-attempt1.json"
            reserve(
                state_path, allowance_id="a", workflow_run_id="100",
                identity="ber-100-case-a1", amount_cents=2_982,
                ledger_spend_cents=3_000, smoke_spend_cents=18, ceiling_cents=6_000,
            )
            if ledger is not None:
                ledger_path.write_text(json.dumps(ledger), encoding="utf-8")
            space = {
                "json": json,
                "plan": {"run_id": "100"},
                "case_id": "case",
                "completed": SimpleNamespace(
                    returncode=returncode, stdout=json.dumps({"status": status}),
                ),
                "ledger_path": ledger_path,
                "reservation_state_path": state_path,
                "true_up_spend": true_up,
                "cancel_reservation": cancel,
                "record": {"status": "IN_FLIGHT"},
                "entry": {"status": "IN_FLIGHT"},
                "failures": [],
                "utc_now": lambda: "2027-01-02T00:00:00Z",
                "write_state": lambda: None,
            }
            # The block leaves the case loop with `break`, so it runs in a loop.
            loop = ast.parse("for _ in (0,):\n    pass").body[0]
            loop.body = list(block)
            _run_nodes([loop], space)
            return space["record"], space["entry"], load_state(state_path)

    def test_completed_run_without_ledger_is_ledger_invalid_and_keeps_reservation(self):
        for block in _settlement_blocks():
            record, entry, state = self._settle(
                block, status="COMPLETED", returncode=0,
            )
            self.assertEqual(record["status"], "LEDGER_INVALID")
            self.assertEqual(entry["status"], "LEDGER_INVALID")
            self.assertEqual(record["settlement_status"], "ATTEMPT_UNKNOWN")
            self.assertIsNone(record["spent_cents"])
            self.assertEqual(record["settlement_run_id"], "100")
            self.assertEqual(state["outstanding_reservations_cents"], 2_982)

    def test_terminal_run_with_in_flight_reservation_stays_attempt_unknown(self):
        in_flight = {"spent_cents": 37, "outstanding_reservations": [{"cents": 20}]}
        cases = (
            ("COMPLETED", 0, in_flight, 37),
            ("HALTED", 3, in_flight, 37),
            ("HALTED", 3, None, None),
        )
        for block in _settlement_blocks():
            for status, returncode, ledger, observed in cases:
                with self.subTest(status=status, ledger=ledger is not None):
                    record, entry, state = self._settle(
                        block, status=status, returncode=returncode, ledger=ledger,
                    )
                    self.assertEqual(record["status"], "ATTEMPT_UNKNOWN")
                    self.assertEqual(entry["status"], "ATTEMPT_UNKNOWN")
                    self.assertEqual(
                        record.get("observed_ledger_spent_cents"), observed,
                    )
                    self.assertEqual(state["outstanding_reservations_cents"], 2_982)

    def test_both_settlement_blocks_are_identical(self):
        first, second = (
            [ast.dump(node) for node in block] for block in _settlement_blocks()
        )
        self.assertEqual(first, second)

    def test_resume_refuses_ledger_invalid_until_attested_record(self):
        checks = [
            node for tree in _workflow_trees() for node in tree.body
            if isinstance(node, ast.For)
            and ast.unparse(node.iter) == "merged.items()"
            and "'LEDGER_INVALID'" in ast.unparse(node)
        ]
        self.assertEqual(len(checks), 1)

        def resume(records, **fields):
            attempt = {"status": "LEDGER_INVALID", "spent_cents": None, **fields}
            _run_nodes(checks, {
                "merged": {"case": {1: attempt}},
                "settlement_records": records,
                "refuse": _refuse,
            })

        attested, pending = {"status": "ATTESTED"}, {"status": "PENDING"}
        for label, records, fields in (
            ("no record", {}, {"settlement_run_id": "100"}),
            ("a draft record", {"100": pending}, {"settlement_run_id": "100"}),
            ("another run's record", {"101": attested}, {"settlement_run_id": "100"}),
            ("an attempt with no run id", {"100": attested}, {}),
            ("an attempt with an empty run id", {"100": attested},
             {"settlement_run_id": None}),
        ):
            with self.subTest(label), self.assertRaises(_Refused):
                resume(records, **fields)
        resume({"100": attested}, settlement_run_id="100")

    def test_job2_keeps_incoming_kept_reservation(self):
        key = "incoming_outstanding_reservations_cents"
        carry = [
            node for tree in _workflow_trees()
            if any(
                isinstance(node, ast.Assign)
                and ast.unparse(node.targets[0]) == f"job1_state['{key}']"
                for node in tree.body
            )
            for node in tree.body if "incoming_outstanding" in ast.unparse(node)
        ]
        self.assertTrue(carry)

        def job2(job1_state):
            _run_nodes(carry, {
                "job1_state": job1_state,
                "allowance": {"outstanding_reservations_cents": 0},
                "ceiling": 12_000,
                "refuse": _refuse,
            })
            return job1_state[key]

        self.assertEqual(job2({key: 2_982}), 2_982)
        self.assertEqual(job2({key: 0}), 0)
        for bad in ({}, {key: None}, {key: -1}, {key: True}, {key: 1.5}, {key: "5"}):
            with self.subTest(bad=bad), self.assertRaises(_Refused):
                job2(dict(bad))

    def test_job2_verify_step_accepts_job1_reduced_limit_and_keeps_hold(self):
        key = "incoming_outstanding_reservations_cents"
        for held in (0, 37, 2_982):
            for job1_ran in (True, False):
                with self.subTest(held=held, job1_ran=job1_ran):
                    code, output, merged = _job2_verify(held=held, job1_ran=job1_ran)
                    self.assertEqual(code, 0, output)
                    self.assertEqual(merged[key], held)
                    # Job 2 works under the same reduced limit as job 1.
                    self.assertEqual(
                        _working_limit(merged["plan"], merged), 12_000 - held,
                    )
        for label, records, reason in (
            ("no amount", {"held": _MISSING, "job1_ran": True},
             "no valid incoming_outstanding amount"),
            ("a negative amount", {"held": -1, "job1_ran": False},
             "no valid incoming_outstanding amount"),
            ("a state under the full limit while 37 is held",
             {"held": 37, "job1_ran": True, "state_limit": 12_000},
             "allowance state ceiling"),
            ("job 1 left its own reservation outstanding",
             {"held": 37, "job1_ran": True, "left_outstanding": True},
             "unsettled reserved exposure"),
        ):
            with self.subTest(label):
                code, output, merged = _job2_verify(**records)
                self.assertEqual(code, 1, output)
                self.assertIn("JOB2 VERIFY REFUSED", output)
                self.assertIn(reason, output)
                self.assertIsNone(merged)

    def test_restore_step_refuses_when_a_lost_job_may_have_spent(self):
        done, started = job(1, "success"), job(2, None)
        refused_rerun = job(2, "skipped", attempt=2)
        for label, jobs, published, fields, accepted in (
            ("job 1 failed, job 2 skipped", [job(1, "failure"), JOB2_SKIPPED],
             True, {}, True),
            ("job 2 refused before its paid step", [done, job(2, "skipped")],
             True, {}, True),
            ("job 2's paid step started", [done, started], True, {}, False),
            ("job 2 is listed without steps", [done, job(2, steps=[])],
             True, {}, False),
            ("job 2 is not listed", [done], True, {}, False),
            ("a re-run hides that job 2 started", [done, started, refused_rerun],
             True, {"run_attempt": 2}, False),
            ("a re-run of a run whose job 2 was skipped",
             [job(1, "failure"), JOB2_SKIPPED, job(1, "skipped", attempt=2)],
             True, {"run_attempt": 2}, True),
            ("only the re-run's job 2 is listed", [done, refused_rerun],
             True, {"run_attempt": 2}, False),
            ("nothing ran", [job(1, "skipped"), JOB2_SKIPPED], False, {}, True),
            ("cancelled while it waited: no job exists", [], False, {}, True),
            ("another trial waits for the lock",
             [job(1, steps=[], status="queued", conclusion=None)], False,
             {"status": "queued"}, True),
            ("a re-run hides that job 1 started",
             [job(1, None), job(1, "skipped", attempt=2)], False,
             {"run_attempt": 2}, False),
            ("only the re-run's jobs are listed",
             [job(1, "skipped", attempt=2)], False, {"run_attempt": 2}, False),
            ("job 1 is listed without steps", [job(1, steps=[])], False, {}, False),
        ):
            with self.subTest(label):
                code, output = _restore(jobs, published=published, **fields)
                self.assertEqual(code, 0 if accepted else 1, output)
                if not accepted:
                    self.assertIn("its spend cannot be proven", output)

    def test_smoke_admission_refuses_a_rerun_before_it_reserves(self):
        held = {("100", _STATE): ("allowance-state.json", _held_state(200))}
        for attempt, admitted in (("1", True), ("2", False), ("", False)):
            fake = FakeGH(
                {
                    "trial": [page([])],
                    "smoke": [page([] if admitted else [
                        {**listed_run(100, attempt=2), "status": "in_progress"},
                    ])],
                },
                {"100": [artifact(_STATE)]}, held,
            )
            with self.subTest(attempt=attempt):
                code, output, reserved = _smoke_admission(fake, attempt)
                self.assertEqual(code, 0 if admitted else 1, output)
                self.assertEqual(reserved is not None, admitted)
                if not admitted:
                    self.assertIn("a re-run attempt is not resumed", output)

    def test_smoke_admission_counts_job2_costs_beside_job1s_old_total(self):
        # Job 2 starts from job 1's cost file and writes its own total only at its
        # end. A cancelled or timed-out job 2 therefore uploads its ledgers beside
        # job 1's total: 420 here (400 and a smoke run's 20), with 665 spent.
        name = "ber-resume-manifest"
        manifest = {
            "schema": "ber-resume-manifest/1.2.0",
            "smoke_spend": {"pilot-a-recovery-20261031|80|1|smoke-proof": 20},
            "totals": {"spent_cents": 420},
            "plan": {
                "dispatch_sha": listed_run(90)["head_sha"], "config_sha256": "c" * 64,
                "dataset_sha256": "d" * 64, "gate_id": "gate-1",
                "subject_vendors": ["anthropic"], "max_output_tokens": 16_384,
            },
        }
        job1, job2 = '{"spent_cents": 400}', '{"spent_cents": 245}'
        for label, held, job2_ledger, refusal in (
            ("between two cases, nothing held", 0, job2, None),
            # 665 spent and 11,335 held are the whole allowance of 12,000.
            ("inside a case, the rest held", 11_335, job2, "would exceed"),
            ("job 2's ledger is cut off", 0, job2[:9], "is unreadable"),
            ("job 2's ledger has no cost", 0, "{}", "cost ledger b-attempt1.json"),
        ):
            fake = FakeGH(
                {"trial": [page([listed_run(90, conclusion="cancelled")])],
                 "smoke": [page([])]},
                {"90": [artifact(name), artifact(_STATE)]},
                {("90", name): ("manifest.json", manifest),
                 ("90", _STATE): ("allowance-state.json", _held_state(held))},
            )
            fake.ledgers["90"] = {"a-attempt1.json": job1, "b-attempt1.json": job2_ledger}
            with self.subTest(label):
                code, output, reserved = _smoke_admission(fake)
                self.assertEqual(code, 1 if refusal else 0, output)
                if refusal:
                    self.assertIn(refusal, output)
                    self.assertIsNone(reserved)
                else:
                    self.assertEqual(reserved["ledger_spend_cents"], 645)
