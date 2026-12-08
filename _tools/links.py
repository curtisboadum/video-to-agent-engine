#!/usr/bin/env python3
"""Check that relative Markdown links resolve inside this repository.

Rules:
  - http(s), mailto, tel, data and pure-anchor links are out of scope.
  - Absolute paths (``/...``, ``~/...``) fail: they are not portable.
  - A link must resolve to a tracked file, or to a directory that contains
    at least one tracked file. Untracked local files fail, because a fresh
    clone would not have them.

usage:
    _tools/links.py [--json]
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LINK_RE = re.compile(
    r"!?\[[^\]]*\]\(\s*([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\s*\)")
HTML_LINK_RE = re.compile(r'(?:href|src)="([^"]+)"')
EXTERNAL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")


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
            dirs[:] = [d for d in dirs if d not in
                       (".git", ".venv", "__pycache__", ".pytest_cache",
                        ".ruff_cache")]
            for name in names:
                files.append(os.path.relpath(os.path.join(base, name), ROOT))
        return sorted(files)
    return sorted(p for p in out.split("\0") if p)


def strip_fences(text):
    """Drop fenced code blocks; links inside code are examples, not links."""
    kept = []
    fence = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence is None and (stripped.startswith("```")
                              or stripped.startswith("~~~")):
            fence = stripped[:3]
            kept.append("")
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            kept.append("")
            continue
        kept.append(line)
    return "\n".join(kept)


def _link_target(raw):
    target = raw.split("#", 1)[0].strip()
    if not target:
        return None
    return urllib.parse.unquote(target)


def check_links():
    files = tracked_files()
    tracked = set(os.path.normpath(p) for p in files)
    md_files = [p for p in files if p.lower().endswith(".md")]
    errors = []
    count = 0

    for rel in md_files:
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as f:
            text = strip_fences(f.read())
        text = INLINE_CODE_RE.sub("", text)
        for match in LINK_RE.finditer(text):
            target = _link_target(match.group(1))
            if target is None:
                continue
            if target.startswith("#") or EXTERNAL_RE.match(target):
                continue
            if target.startswith(("/", "~")):
                errors.append("%s: non-portable absolute link %r"
                              % (rel, target))
                continue
            count += 1
            resolved = os.path.normpath(
                os.path.join(os.path.dirname(rel), target))
            if resolved in tracked:
                continue
            prefix = resolved.rstrip("/") + "/"
            if any(f.startswith(prefix) for f in tracked):
                continue
            errors.append("%s: missing or untracked link target %r"
                          % (rel, target))

    for rel in [p for p in files if p.lower().endswith(".html")]:
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for match in HTML_LINK_RE.finditer(text):
            target = _link_target(match.group(1))
            if target is None:
                continue
            if target.startswith("#") or EXTERNAL_RE.match(target):
                continue
            if target.startswith(("/", "~")):
                errors.append("%s: non-portable absolute link %r"
                              % (rel, target))
                continue
            count += 1
            resolved = os.path.normpath(
                os.path.join(os.path.dirname(rel), target))
            if resolved in tracked:
                continue
            prefix = resolved.rstrip("/") + "/"
            if any(f.startswith(prefix) for f in tracked):
                continue
            errors.append("%s: missing or untracked HTML target %r"
                          % (rel, target))
    return count, errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)

    count, errors = check_links()
    if args.as_json:
        print(json.dumps({"links_checked": count, "errors": errors},
                         indent=2))
    elif errors:
        for err in errors:
            print("links: FAIL %s" % err, file=sys.stderr)
    else:
        print("links: OK (%d relative links)" % count)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
