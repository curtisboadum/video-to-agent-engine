#!/usr/bin/env python3
"""Run the documented synthetic coverage walkthrough and assert its result.

This is the exact README command:

    coverage.py audit --duration 24 --frames '0,1,2,21,22,23'

Expected: one gap / one exhaust window from 4.5 s to 18.5 s.

usage:
    _tools/coverage_walk.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "video-to-agent", "scripts", "coverage.py")
EXPECTED = {"start": 4.5, "end": 18.5}


def main():
    cmd = [sys.executable, SCRIPT, "audit", "--duration", "24",
           "--frames", "0,1,2,21,22,23"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        print("coverage-walk: FAIL exit %d\n%s"
              % (proc.returncode, proc.stderr), file=sys.stderr)
        return 1
    try:
        payload = json.loads(proc.stdout)
    except ValueError:
        print("coverage-walk: FAIL non-JSON output\n%s" % proc.stdout,
              file=sys.stderr)
        return 1

    gaps = payload.get("gaps") or []
    windows = payload.get("exhaust_windows") or []
    if gaps != [EXPECTED] or windows != [EXPECTED]:
        print("coverage-walk: FAIL expected one gap %s, got gaps=%r windows=%r"
              % (EXPECTED, gaps, windows), file=sys.stderr)
        return 1
    print("coverage-walk: OK gap %.1f-%.1f s (synthetic)"
          % (EXPECTED["start"], EXPECTED["end"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
