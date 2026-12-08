#!/usr/bin/env python3
"""Run the documented synthetic coverage walkthrough and assert its result.

This is the exact README command:

    coverage.py audit --duration 24 --frames '0,1,2,21,22,23' --interval 1

Expected: one gap / one exhaust window from 3.0 s to 21.0 s. The frames cover
[0,3) and [21,24); seconds 3 through 20 have no evidence at all. The previous
expected window (4.5-18.5 s) came from treating each frame as covering +/-2.5 s,
which invented coverage that was never captured.

usage:
    _tools/coverage_walk.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "video-to-agent", "scripts", "coverage.py")
EXPECTED = {"start": 3.0, "end": 21.0}


def main():
    cmd = [sys.executable, SCRIPT, "audit", "--duration", "24",
           "--frames", "0,1,2,21,22,23", "--interval", "1"]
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
    if payload.get("mode") != "exact":
        print("coverage-walk: FAIL expected exact mode, got %r"
              % payload.get("mode"), file=sys.stderr)
        return 1
    if gaps != [EXPECTED] or windows != [EXPECTED]:
        print("coverage-walk: FAIL expected one gap %s, got gaps=%r windows=%r"
              % (EXPECTED, gaps, windows), file=sys.stderr)
        return 1
    print("coverage-walk: OK gap %.1f-%.1f s (synthetic)"
          % (EXPECTED["start"], EXPECTED["end"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
