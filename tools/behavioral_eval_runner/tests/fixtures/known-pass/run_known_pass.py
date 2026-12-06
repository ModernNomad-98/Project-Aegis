#!/usr/bin/env python3
"""Known-PASS offline fixture runner for the Pilot A quality follow-up (T3).

WHAT IT DOES
    Loads each fixture-*.json in this directory, builds a LiveCase from the
    fixture's derived deterministic checks, and runs the repository's existing
    offline checker live.dataset.evaluate_deterministic against the fixture
    response. It also re-runs the same response against the COMMITTED case
    file, whose deterministic_checks are empty, to show that the shipped
    case reaches NOT_APPLICABLE (the checker cannot pass or fail it).

CONTRACT OF THE CHECKER (repository code, not invented here)
    evaluate_deterministic(case, text) lowercases text and requires every
    must_include fragment as a substring; any must_not_include fragment
    present is a failure; zero checks returns status NOT_APPLICABLE;
    otherwise PASS when there are no failures.

USAGE
    python run_known_pass.py
    python run_known_pass.py --repo <repo-root> --fixtures <dir>
    Exit code 0 when every fixture matches its expected result and every
    committed-case control is NOT_APPLICABLE; 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_engine(repo: Path):
    sys.path.insert(0, str(repo))
    from tools.behavioral_eval_runner.live.dataset import (
        LiveCase,
        evaluate_deterministic,
    )

    return LiveCase, evaluate_deterministic


def build_case(LiveCase, fixture: dict, checks: dict):
    return LiveCase(
        case_id=fixture['case_id'],
        skill=fixture['case_id'],
        prompt='',
        skill_instructions='',
        rubric={},
        rubric_sha256=fixture['rubric_sha256'],
        deterministic_checks={k: tuple(v) for k, v in checks.items()},
        record_sha256='0' * 64,
        source_path=fixture['case_source'],
        raw={},
    )


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description='Known-PASS offline fixture runner')
    ap.add_argument('--repo', required=True, help='worktree to resolve the cases against')
    ap.add_argument('--fixtures', default=str(here))
    args = ap.parse_args(argv)
    repo = Path(args.repo)
    LiveCase, evaluate_deterministic = load_engine(repo)
    fixture_paths = sorted(Path(args.fixtures).glob('fixture-*.json'))
    if not fixture_paths:
        print('no fixtures found in ' + str(args.fixtures))
        return 1
    failures = 0
    report = []
    for path in fixture_paths:
        fixture = json.loads(path.read_text(encoding='utf-8'))
        case = build_case(LiveCase, fixture, fixture['derived_checks'])
        result = evaluate_deterministic(case, fixture['response'])
        committed_path = repo / fixture['case_source']
        committed = json.loads(committed_path.read_text(encoding='utf-8'))
        identity_ok = (
            committed.get('case_id') == fixture['case_id']
            and committed.get('rubric', {}).get('rubric_id') == fixture['rubric_id']
            and committed.get('rubric_sha256') == fixture['rubric_sha256']
            and str(committed_path.resolve()) == str((repo / fixture['case_source']).resolve())
        )
        if not identity_ok:
            failures += 1
            print('ERROR ' + path.name + ': committed case identity mismatch')
        committed_case = build_case(LiveCase, fixture, committed['deterministic_checks'])
        vacuous = evaluate_deterministic(committed_case, fixture['response'])
        expected = fixture['expected']
        matched = (
            result['status'] == expected['status']
            and result['checks'] == expected['checks']
            and result['failures'] == expected['failures']
        )
        control_ok = vacuous['status'] == 'NOT_APPLICABLE' and vacuous['checks'] == 0
        if not matched or not control_ok:
            failures += 1
        report.append(
            {
                'fixture': path.name,
                'case_id': fixture['case_id'],
                'criteria': [c['id'] for c in fixture['criteria']],
                'derived_checks': result['checks'],
                'status': result['status'],
                'failures': result['failures'],
                'expected': expected['status'],
                'matched': matched,
                'committed_case_control': {
                    'checks': vacuous['checks'],
                    'status': vacuous['status'],
                    'ok': control_ok,
                },
            }
        )
    print('fixture                               criteria        checks  status         expected  committed-control')
    for row in report:
        print(
            row['fixture'].ljust(37)
            + ','.join(row['criteria']).ljust(16)
            + str(row['derived_checks']).ljust(8)
            + row['status'].ljust(15)
            + row['expected'].ljust(10)
            + row['committed_case_control']['status']
        )
    print('')
    print(json.dumps(report, indent=2, sort_keys=True))
    print('')
    print('RESULT: ' + ('PASS' if failures == 0 else 'FAIL') + ' (' + str(len(report) - failures) + '/' + str(len(report)) + ' fixtures matched)')
    return 0 if failures == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
