#!/usr/bin/env python3
"""Repository index and structural checks.

`--check` (used by `make verify`) asserts:
  1. every tracked file appears in CONTEXT.md's file index;
  2. no tracked file is zero bytes;
  3. no directory in the working tree is empty.

Without `--check` it prints a deterministic index (path, bytes, lines).

usage:
    _tools/index.py [--check] [--json]
"""
import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTEXT = "CONTEXT.md"
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
TEXT_SUFFIXES = {".md", ".py", ".txt", ".json", ".yml", ".yaml", ".toml",
                 ".sh", ".cfg", ".ini"}


def _git(args):
    proc = subprocess.run(["git", "-C", ROOT] + args,
                          capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    return proc.stdout


def tracked_files():
    out = _git(["ls-files", "-z"])
    if out is None:
        files = []
        for base, dirs, names in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in names:
                files.append(os.path.relpath(os.path.join(base, name), ROOT))
        return sorted(files)
    return sorted(p for p in out.split("\0") if p)


def empty_directories():
    empties = []
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if base == ROOT:
            continue
        if not dirs and not names:
            empties.append(os.path.relpath(base, ROOT))
    return sorted(empties)


def file_stats(rel):
    path = os.path.join(ROOT, rel)
    size = os.path.getsize(path)
    lines = None
    if os.path.splitext(rel)[1].lower() in TEXT_SUFFIXES:
        try:
            with open(path, encoding="utf-8") as f:
                lines = sum(1 for _ in f)
        except (OSError, UnicodeDecodeError):
            lines = None
    return size, lines


def build_index():
    rows = []
    for rel in tracked_files():
        size, lines = file_stats(rel)
        rows.append({"path": rel, "bytes": size, "lines": lines})
    return rows


def check(rows):
    errors = []
    try:
        with open(os.path.join(ROOT, CONTEXT), encoding="utf-8") as f:
            context = f.read()
    except OSError:
        return ["%s is missing" % CONTEXT]

    for row in rows:
        token = "`%s`" % row["path"]
        directories = re.findall(r"`([^`]+/)`", context)
        if token not in context and not any(
                row["path"].startswith(directory) for directory in directories):
            errors.append("%s is not listed in %s" % (row["path"], CONTEXT))
        if row["bytes"] == 0:
            errors.append("%s is zero bytes" % row["path"])
    for rel in empty_directories():
        errors.append("empty directory: %s" % rel)
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="assert CONTEXT.md indexes every file, no empties")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)

    rows = build_index()
    errors = check(rows) if args.check else []

    if args.as_json:
        print(json.dumps({"files": rows, "errors": errors}, indent=2))
    elif args.check:
        if errors:
            for err in errors:
                print("index: FAIL %s" % err, file=sys.stderr)
        else:
            print("index: OK (%d files, CONTEXT.md complete, no empty dirs)"
                  % len(rows))
    else:
        for row in rows:
            lines = "-" if row["lines"] is None else str(row["lines"])
            print("%6d B %6s L  %s" % (row["bytes"], lines, row["path"]))
        print("index: %d files" % len(rows))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
