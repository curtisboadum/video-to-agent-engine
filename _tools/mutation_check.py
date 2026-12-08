#!/usr/bin/env python3
"""Prove the frame tests fail when the guarantee is removed.

A green suite proves nothing about its own strength: it can be green because the
tests are vacuous. Each mutation below deletes or weakens exactly one guarantee
that ``frames.py`` claims to provide, and the suite must then fail. A mutation
that survives is a promise nobody is checking.

This is deliberately not part of ``make verify``: it needs its own pytest runs
(about half a minute) and it tests the tests, not the code. ``make mutation``
runs it, and CI runs that target.

usage:
    _tools/mutation_check.py
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "skills", "video-to-agent", "scripts", "frames.py")
COVERAGE = os.path.join(ROOT, "skills", "video-to-agent", "scripts", "coverage.py")
CONTRACT = os.path.join(ROOT, "contracts", "frames.md")
TEST = os.path.join(ROOT, "tests", "test_frames.py")

# (name, old, new). Every pair must be present exactly once in frames.py, so a
# refactor that moves the code makes this script fail loudly instead of quietly
# mutating nothing.
MUTATIONS = [
    (
        "tolerance widened to 50%",
        "GAP_RATIO = 0.05",
        "GAP_RATIO = 0.5",
    ),
    (
        "native holds treated as gaps again",
        'contiguous=(fps == "native"), start=video_start,',
        "contiguous=False, start=video_start,",
    ),
    (
        "stream mapping dropped",
        '        "-map", "0:v:%d" % stream,\n',
        "",
    ),
    (
        "frame budget becomes a no-op",
        "if max_frames is None or count <= max_frames:",
        "if True:",
    ),
    (
        "frame hashes no longer compared",
        "if sha256_file(candidate) != declared_hash:",
        "if False:",
    ),
    (
        "decoder errors ignored",
        "errors = find_decoder_errors(result.stderr)",
        "errors = []",
    ),
    (
        "manifest frame-count check removed",
        "elif declared != len(entries):",
        "elif False:",
    ),
    (
        "sampled runs claim full coverage",
        'every_frame = args.fps == "native"',
        "every_frame = True",
    ),
    (
        "sampled runs lose their marker",
        'if not contiguous:\n        stats["sampled"] = True',
        'if False:\n        stats["sampled"] = True',
    ),
    (
        "scale filter loses its height",
        "h=-2:force_original_aspect_ratio=decrease",
        "-2:force_original_aspect_ratio=decrease",
    ),
    (
        "frames sorted lexically again",
        "numbered.sort(key=lambda pair: pair[0])",
        "numbered.sort(key=lambda pair: pair[1])",
    ),
    (
        "parser reads any log line",
        "if not SHOWINFO_LINE_RE.search(line):\n            continue",
        "if False:\n            continue",
    ),
    (
        "duplicate frame names accepted",
        "elif name in seen_names:",
        "elif False:",
    ),
]


def run_suite(tree):
    """Run the frame tests in ``tree``; return True when they pass."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         os.path.join("tests", "test_frames.py")],
        cwd=tree, capture_output=True, text=True,
    )
    return result.returncode == 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)

    with open(FRAMES, encoding="utf-8") as handle:
        source = handle.read()

    for name, old, _ in MUTATIONS:
        if source.count(old) != 1:
            print(
                "mutation: FAIL %r appears %d times in frames.py, expected once"
                % (name, source.count(old)),
                file=sys.stderr,
            )
            return 2

    baseline = tempfile.mkdtemp(prefix="mutation-baseline-")
    try:
        os.makedirs(os.path.join(baseline, "skills", "video-to-agent", "scripts"))
        os.makedirs(os.path.join(baseline, "tests"))
        os.makedirs(os.path.join(baseline, "contracts"))
        shutil.copy(FRAMES, os.path.join(baseline, "skills", "video-to-agent",
                                         "scripts", "frames.py"))
        shutil.copy(COVERAGE, os.path.join(baseline, "skills", "video-to-agent",
                                          "scripts", "coverage.py"))
        shutil.copy(CONTRACT, os.path.join(baseline, "contracts", "frames.md"))
        shutil.copy(TEST, os.path.join(baseline, "tests", "test_frames.py"))
        if not run_suite(baseline):
            print("mutation: FAIL the unmutated suite does not pass",
                  file=sys.stderr)
            return 2
    finally:
        shutil.rmtree(baseline, ignore_errors=True)

    survivors = []
    for name, old, new in MUTATIONS:
        tree = tempfile.mkdtemp(prefix="mutation-")
        try:
            scripts = os.path.join(tree, "skills", "video-to-agent", "scripts")
            os.makedirs(scripts)
            os.makedirs(os.path.join(tree, "tests"))
            os.makedirs(os.path.join(tree, "contracts"))
            with open(os.path.join(scripts, "frames.py"), "w", encoding="utf-8") as out:
                out.write(source.replace(old, new))
            shutil.copy(COVERAGE, os.path.join(scripts, "coverage.py"))
            shutil.copy(CONTRACT, os.path.join(tree, "contracts", "frames.md"))
            shutil.copy(TEST, os.path.join(tree, "tests", "test_frames.py"))
            killed = not run_suite(tree)
        finally:
            shutil.rmtree(tree, ignore_errors=True)

        if killed:
            print("mutation: killed  %s" % name)
        else:
            survivors.append(name)
            print("mutation: SURVIVED %s" % name, file=sys.stderr)

    if survivors:
        print(
            "mutation: FAIL %d of %d mutations survived, so those guarantees are "
            "untested: %s" % (len(survivors), len(MUTATIONS), "; ".join(survivors)),
            file=sys.stderr,
        )
        return 1

    print(
        "mutation: OK %d/%d mutations killed" % (len(MUTATIONS), len(MUTATIONS))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
