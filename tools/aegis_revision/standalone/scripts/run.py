#!/usr/bin/env python3
"""Standalone launcher for the bundled automatic revision enforcement package.

Usage (from a skill-only copy or any Aegis checkout):
  python scripts/run.py <operator CLI command...>
  python scripts/run.py hook --state S --policy P [--help-outbox DIR]
  python scripts/run.py adapter --state S --policy P --request REQ.json -- <child...>

The bundled package under scripts/_vendor is a copy of tools/aegis_revision;
the source library's tests check that the copies stay identical.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_vendor"))


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in {"hook", "adapter"}:
        name = args.pop(0)
        module = importlib.import_module("aegis_revision." + name)
        return module.main(args)
    from aegis_revision.cli import main as cli_main

    return cli_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
