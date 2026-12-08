#!/usr/bin/env python3
"""Chunk planning + the no-blind-spots coverage audit.

Long videos are planned into ~10-minute chunks so per-second frame density
never degrades with length: a 1-hour video is six chunks, each processed by
its own subagent with a full frame budget.

The audit invariant: every second of the video must be covered by frame
evidence OR transcript evidence, otherwise the gap is returned and escalates to
a targeted exhaust re-scan before any spec is finalized.

Two audit modes, and they are not equivalent:

.. code:: text

    exact      --interval I   a frame covers [t, t+I). Any hole wider than 1 ms
                              is a gap. This is the real gate.
    tolerant   (default)      a frame covers t +/- 2.5 s. This is legacy
                              arithmetic kept for one compatibility path; it
                              under-reports holes by construction.

Prefer ``exact``. Pass ``--frame-manifest`` (the manifest ``frames.py`` writes)
to get exact mode with the interval and duration taken from measured data
rather than typed by hand.

usage:
    coverage.py plan <video-or-url> [--chunk-seconds 600]
    coverage.py audit --frame-manifest notes/frames.json [--transcript segments.json]
    coverage.py audit --duration S --frames t1,t2,... --interval 1 [--transcript ...]
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# frames.py sits beside this script and owns the manifest format, so the audit
# reuses its verification rather than re-deriving what a manifest means.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames as frame_tools  # noqa: E402


def _ffprobe(path):
    # Resolve before invoking ffprobe: an absolute path cannot be mistaken for
    # an option, and a URL or protocol string is refused instead of fetched.
    candidate = Path(path).resolve()
    if not candidate.is_file():
        raise ValueError("not a file: %s" % path)
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(candidate)],
        capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise ValueError(out.stderr.strip())
    return out.stdout.strip()


def probe_duration(path):
    """Duration in seconds via ffprobe. SystemExit on failure."""
    try:
        return float(_ffprobe(path))
    except (ValueError, OSError) as e:
        sys.exit("[coverage] cannot probe duration of %s: %s" % (path, e))


def plan_chunks(duration, chunk_seconds=600):
    """Contiguous chunk plan covering [0, duration] exactly."""
    if duration <= 0:
        raise ValueError("duration must be positive")
    chunks = []
    start = 0.0
    idx = 0
    while start < duration - 1e-9:
        end = min(start + float(chunk_seconds), duration)
        chunks.append({"index": idx, "start": round(start, 3),
                       "end": round(end, 3)})
        start = end
        idx += 1
    return chunks


def _merge_intervals(intervals):
    if not intervals:
        return []
    intervals = sorted((float(a), float(b)) for a, b in intervals)
    merged = [list(intervals[0])]
    for a, b in intervals[1:]:
        if a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]


def audit_coverage_exact(duration, frame_times, interval, transcript_segments):
    """Return every uncovered range. No tolerance, no rounding away holes.

    A frame at ``t`` covers ``[t, t + interval)``: the slice of the video it
    represents. This is the model ``frames.py`` guarantees, and it is what makes
    "zero gaps" mean the whole timeline rather than most of it.
    """
    if interval is None or interval <= 0:
        raise ValueError("exact audit requires a positive frame interval")

    covered = []
    for t in frame_times or []:
        covered.append((float(t), float(t) + float(interval)))
    for seg in transcript_segments or []:
        covered.append((float(seg["start"]), float(seg["end"])))

    covered = _merge_intervals([(a, b) for a, b in covered if b > a])

    gaps = []
    cursor = 0.0
    for a, b in covered:
        if a > cursor + 1e-3:
            gaps.append([cursor, min(a, duration)])
        cursor = max(cursor, b)
        if cursor >= duration:
            break
    if cursor < duration - 1e-3:
        gaps.append([cursor, duration])

    return [{"start": round(max(g[0], 0.0), 3), "end": round(g[1], 3)}
            for g in gaps if g[1] - g[0] > 1e-3]


def audit_coverage(duration, frame_times, transcript_segments,
                   gap_tolerance=5.0):
    """Legacy tolerant audit: uncovered ranges longer than gap_tolerance.

    A frame is treated as covering +/- half the tolerance, which invents
    coverage that was never captured. Kept only for the documented legacy
    arithmetic; use :func:`audit_coverage_exact` for a real gap gate.
    """
    covered = []
    for t in frame_times:
        covered.append((float(t) - gap_tolerance / 2.0,
                        float(t) + gap_tolerance / 2.0))
    for seg in transcript_segments:
        covered.append((float(seg["start"]), float(seg["end"])))

    covered = _merge_intervals([(a, b) for a, b in covered if b > a])

    gaps = []
    cursor = 0.0
    for a, b in covered:
        if a > cursor:
            gaps.append([cursor, min(a, duration)])
        cursor = max(cursor, b)
        if cursor >= duration:
            break
    if cursor < duration:
        gaps.append([cursor, duration])

    return [{"start": round(g[0], 3), "end": round(g[1], 3)}
            for g in gaps if g[1] - g[0] > gap_tolerance]


def exhaust_windows(gaps, min_length=10.0, max_length=600.0):
    """Convert audit gaps into targeted 1 fps exhaust re-scan windows."""
    windows = []
    for g in gaps:
        length = g["end"] - g["start"]
        if length < min_length:
            continue
        start = g["start"]
        while start < g["end"] - 1e-9:
            end = min(start + max_length, g["end"])
            windows.append((round(start, 3), round(end, 3)))
            start = end
    return windows


_FRAME_TS_RE = re.compile(r"_t(?:(\d+)h)?(?:m(\d+)s|(\d+)m(\d+)s)?\.jpg$")


def frame_timestamps(paths):
    """Extract seconds from /watch frame filenames like frame_t00m12s.jpg."""
    ts = set()
    for p in paths or []:
        m = re.search(r"_t(\d+)h(\d+)m(\d+)s", p)
        if m:
            ts.add(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)))
            continue
        m = re.search(r"_t(\d+)m(\d+)s", p)
        if m:
            ts.add(int(m.group(1)) * 60 + int(m.group(2)))
            continue
        m = re.search(r"_t(\d+)s", p)
        if m:
            ts.add(int(m.group(1)))
    return sorted(float(t) for t in ts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd")

    p_plan = sub.add_parser("plan", help="chunk plan for a video")
    p_plan.add_argument("source")
    p_plan.add_argument("--chunk-seconds", type=int, default=600)

    p_audit = sub.add_parser("audit", help="coverage audit")
    p_audit.add_argument("--duration", type=float,
                         help="seconds; read from the manifest when omitted")
    p_audit.add_argument("--frames", help="comma-separated frame timestamps (s)")
    p_audit.add_argument("--interval", type=float,
                         help="frame interval in seconds; enables exact mode")
    p_audit.add_argument("--frame-manifest",
                         help="frames.json written by frames.py; exact mode")
    p_audit.add_argument("--transcript", help="JSON file of {start,end,text} segments")

    args = ap.parse_args(argv)
    if args.cmd == "plan":
        dur = probe_duration(args.source)
        print(json.dumps(plan_chunks(dur, args.chunk_seconds), indent=2))
    elif args.cmd == "audit":
        frames = [float(x) for x in args.frames.split(",")] if args.frames else []
        duration = args.duration
        interval = args.interval

        if args.frame_manifest:
            if frames:
                raise SystemExit("pass --frames or --frame-manifest, not both")

            manifest_path = Path(args.frame_manifest)
            # A manifest is a claim about frames on disk. Checking the claim
            # without checking the frames lets the manifest outlive the JPEGs
            # it describes, which is the evidence gap this gate exists to
            # catch: timestamps alone would still audit "clean".
            problems = frame_tools.verify_file(manifest_path, check_files=True)
            if problems:
                for problem in problems:
                    print("coverage: FAIL %s" % problem, file=sys.stderr)
                raise SystemExit(1)

            with open(manifest_path, encoding="utf-8") as handle:
                manifest = json.load(handle)
            manifest_frames = [float(entry["time"])
                               for entry in manifest.get("frames") or []]
            frames = manifest_frames

            measured = (manifest.get("extraction") or {}).get("frame_interval")
            if not isinstance(measured, (int, float)) or measured <= 0:
                raise SystemExit(
                    "the manifest has no positive frame_interval, so exact "
                    "coverage cannot be computed from it"
                )
            if interval is not None and abs(interval - measured) > 1e-9:
                raise SystemExit(
                    "--interval %r disagrees with the manifest's measured %r; "
                    "the manifest is the evidence, not the flag" % (interval, measured)
                )
            interval = measured

            source = manifest.get("source") or {}
            manifest_end = source.get("video_duration") or source.get("duration")
            if duration is not None and abs(duration - manifest_end) > 1e-6:
                raise SystemExit(
                    "--duration %r disagrees with the manifest's source duration %r"
                    % (duration, manifest_end)
                )
            duration = manifest_end

        if duration is None:
            raise SystemExit("audit needs --duration or --frame-manifest")

        segs = []
        if args.transcript:
            with open(args.transcript) as f:
                segs = json.load(f)

        if interval:
            gaps = audit_coverage_exact(duration, frames, interval, segs)
            mode = "exact"
        else:
            gaps = audit_coverage(duration, frames, segs)
            mode = "tolerant"

        windows = exhaust_windows(gaps)
        print(json.dumps({"mode": mode, "gaps": gaps,
                          "exhaust_windows": [{"start": w[0], "end": w[1]}
                                              for w in windows]}, indent=2))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
