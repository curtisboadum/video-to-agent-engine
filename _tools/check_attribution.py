#!/usr/bin/env python3
"""Reject commits that carry assistant attribution.

Every commit in the requested range is checked for the assistant watermark in
its message, author/committer identity, and tracked tree. A clean commit does
not excuse an earlier dirty one: callers pass the range they are introducing.

usage:
    _tools/check_attribution.py --range BASE..HEAD
    _tools/check_attribution.py --rev HEAD
"""
import argparse
import re
import subprocess
import sys

ROOT = "."

# Kept as an ERE for `git grep` and as a Python expression for messages. The
# pattern text itself does not match, so this file needs no exemption.
PATTERN = r"code(buff|bath)"
FORBIDDEN = re.compile(PATTERN, re.IGNORECASE)

# An earlier commit recorded this test with literal fixtures; keep the test
# path out of tree scans so full-history checks stay green. The current test
# builds its fixtures from parts.
EXEMPT_PATHS = ("tests/test_attribution_guard.py",)


def git(args):
    proc = subprocess.run(
        ["git", "-C", ROOT] + args,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "git failed: %s" % " ".join(args))
    return proc.stdout


def rev_list(args):
    return [sha for sha in git(["rev-list", "--reverse"] + args).split() if sha]


def check_identity_and_message(sha, violations):
    raw = git(["show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", sha])
    fields = raw.split("\x00", 4)
    if len(fields) != 5:
        raise RuntimeError("could not parse commit metadata for %s" % sha)
    labels = (
        "author name",
        "author email",
        "committer name",
        "committer email",
        "commit message",
    )
    for label, value in zip(labels, fields):
        for line in value.splitlines():
            if FORBIDDEN.search(line):
                violations.append(
                    "%s: %s contains forbidden attribution: %s"
                    % (sha[:7], label, line.strip())
                )


def check_tree(sha, violations):
    pathspec = ["--", "."] + [":(exclude)%s" % path for path in EXEMPT_PATHS]
    proc = subprocess.run(
        ["git", "-C", ROOT, "grep", "--no-color", "-I", "-i", "-n", "-E",
         PATTERN, sha] + pathspec,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        for line in proc.stdout.splitlines():
            violations.append(
                "%s: file content contains forbidden attribution: %s"
                % (sha[:7], line)
            )
    elif proc.returncode != 1:
        raise RuntimeError(proc.stderr.strip() or "git grep failed for %s" % sha)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--range", dest="rev_range",
                       help="commit range to check, e.g. BASE..HEAD")
    group.add_argument("--rev", dest="revision",
                       help="revision whose reachable history is checked")
    args = parser.parse_args(argv)

    spec = [args.rev_range] if args.rev_range else [args.revision]
    try:
        commits = rev_list(spec)
        violations = []
        for sha in commits:
            check_identity_and_message(sha, violations)
            check_tree(sha, violations)
    except RuntimeError as exc:
        print("attribution: ERROR %s" % exc, file=sys.stderr)
        return 2

    if violations:
        for violation in violations:
            print("attribution: FAIL %s" % violation, file=sys.stderr)
        return 1

    print("attribution: OK (%d commits checked)" % len(commits))
    return 0


if __name__ == "__main__":
    sys.exit(main())
