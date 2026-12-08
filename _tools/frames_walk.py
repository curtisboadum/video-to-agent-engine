#!/usr/bin/env python3
"""Verify the checked-in frame manifest proves the sampled timeline has no holes.

This is the offline half of the frame gate: it reads the manifest and every
listed JPEG, and asserts the coverage arithmetic. It needs no ffmpeg, so it can
run in `make verify` on any machine. The live half is `make frames`, which
re-extracts the case-study clip and proves the tool still produces the same
shape of evidence.

usage:
    _tools/frames_walk.py [--manifest PATH]
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "video-to-agent", "scripts")
sys.path.insert(0, SCRIPTS)

import frames  # noqa: E402  (path is set up immediately above)

DEFAULT = os.path.join(ROOT, "case-study-artifact", "notes", "frames.json")
# The documented case-study values. Asserting them here is what stops this walk
# from passing on a manifest of the right shape but the wrong evidence: a walk
# that only re-checks the arithmetic would accept any frame count at any rate.
EXPECTED_FIRST = 0.0
EXPECTED_LAST = 60.0
EXPECTED_COUNT = 61
EXPECTED_FPS = 1.0
EXPECTED_INTERVAL = 1.0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=DEFAULT)
    args = parser.parse_args(argv)

    path = args.manifest
    if not os.path.isfile(path):
        print("frames-walk: FAIL manifest missing: %s" % path, file=sys.stderr)
        return 1

    problems = frames.verify_file(path, check_files=True)
    if problems:
        for problem in problems:
            print("frames-walk: FAIL %s" % problem, file=sys.stderr)
        return 1

    with open(path, encoding="utf-8") as handle:
        manifest = json.load(handle)

    coverage = manifest.get("coverage") or {}
    if coverage.get("gaps"):
        print("frames-walk: FAIL coverage has gaps: %s" % coverage["gaps"], file=sys.stderr)
        return 1
    if coverage.get("first") != EXPECTED_FIRST:
        print("frames-walk: FAIL first frame is at %r, not 0.000"
              % coverage.get("first"), file=sys.stderr)
        return 1
    if not coverage.get("complete"):
        print("frames-walk: FAIL coverage is not complete", file=sys.stderr)
        return 1
    if coverage.get("sampled") is not True:
        print("frames-walk: FAIL sampled manifest is not marked sampled",
              file=sys.stderr)
        return 1
    if manifest.get("frame_count") != len(manifest.get("frames") or []):
        print("frames-walk: FAIL frame_count disagrees with the frame list",
              file=sys.stderr)
        return 1
    extraction = manifest.get("extraction") or {}
    if extraction.get("seek") is not None:
        print("frames-walk: FAIL manifest records a seek", file=sys.stderr)
        return 1

    if manifest.get("frame_count") != EXPECTED_COUNT:
        print("frames-walk: FAIL expected %d frames, got %r"
              % (EXPECTED_COUNT, manifest.get("frame_count")), file=sys.stderr)
        return 1
    if float(extraction.get("fps")) != EXPECTED_FPS:
        print("frames-walk: FAIL expected fps %r, got %r"
              % (EXPECTED_FPS, extraction.get("fps")), file=sys.stderr)
        return 1
    if abs(float(extraction.get("frame_interval")) - EXPECTED_INTERVAL) > 1e-9:
        print("frames-walk: FAIL expected interval %r, got %r"
              % (EXPECTED_INTERVAL, extraction.get("frame_interval")), file=sys.stderr)
        return 1
    if coverage.get("last") != EXPECTED_LAST:
        print("frames-walk: FAIL expected last frame at %r, got %r"
              % (EXPECTED_LAST, coverage.get("last")), file=sys.stderr)
        return 1

    print(
        "frames-walk: OK %d frames, first %.3f s, last %.3f s, max gap %.3f s, "
        "0 holes at %s fps (sampled)"
        % (
            manifest["frame_count"],
            coverage["first"],
            coverage["last"],
            coverage["max_gap"] or 0.0,
            manifest["extraction"]["fps"],
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
