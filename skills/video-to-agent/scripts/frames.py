#!/usr/bin/env python3
"""Deterministic, gap-free frame extraction.

The invariant this script owns:

    the union of [t_i, t_i + interval) over every extracted frame must equal
    [0, duration), with no hole wider than one frame interval.

Three rules make it checkable instead of aspirational.

1. **No seeking.** ``-ss`` makes ffmpeg emit frames it then discards, so
   ``showinfo`` lines stop mapping 1:1 onto written files and every timestamp
   after the seek is silently shifted. Measured on the 60.5 s case-study clip:
   ``-ss 10 -i`` produced 61 ``pts_time`` lines for 60 files. One frame of drift
   is a blind spot, so the command builder refuses to seek at all.

2. **Measured time.** Every timestamp comes from ffmpeg's own ``showinfo``
   output for the frame it actually wrote. ``i / fps`` is a guess about decoder
   behaviour, and it is wrong for variable-frame-rate sources.

3. **Refuse, never truncate.** ``--max-frames`` is a budget assertion, not a
   cap. Hitting it exits with instructions instead of quietly dropping the tail
   of the video, which is the failure mode that produces a spec written over
   footage nobody watched.

usage:
    frames.py probe   <video>
    frames.py extract <video> --out DIR [--fps native|N] [--max-frames N]
                             [--max-width W] [--quality Q] [--manifest PATH]
    frames.py verify  <manifest.json> [--check-files]

Exit codes: 0 success, 1 refusal or verification failure (SystemExit with a
message), 2 argparse usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

SCHEMA = 1
DEFAULT_QUALITY = 2
SHOWINFO_TS_RE = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")
# A hole counts when it exceeds one frame interval by more than this fraction.
# Some tolerance is unavoidable (a 1/30 s time base rounds 0.0333333 to 0.033),
# but it has to stay small enough that "no hole wider than one frame interval"
# is a true statement rather than a flattering one. 5% of one interval.
GAP_RATIO = 0.05
EPSILON = 1e-6


# --------------------------------------------------------------------------- #
# Pure functions: no ffmpeg, no filesystem. These carry the invariant.
# --------------------------------------------------------------------------- #

def parse_showinfo_pts(log: str) -> list[float]:
    """Timestamps of the frames ffmpeg reported, in emission order.

    ``showinfo`` runs immediately before the encoder, so when the command does
    not seek these lines correspond one-to-one with the files on disk.
    """
    return [float(match) for match in SHOWINFO_TS_RE.findall(log or "")]


def choose_interval(times: list[float]) -> float:
    """The frame interval, measured as the median positive step.

    The median is deliberately robust: a single duplicated or dropped frame
    must not redefine what "one frame" means for the whole extraction.
    """
    if len(times) < 2:
        raise ValueError("need at least two timestamps to measure an interval")
    deltas = [b - a for a, b in zip(times, times[1:]) if b > a]
    if not deltas:
        raise ValueError("timestamps are not increasing; cannot measure an interval")
    return statistics.median(deltas)


def timeline_stats(times: list[float], duration: float, interval: float) -> dict:
    """Coverage arithmetic over frame timestamps.

    A frame at ``t`` is the representative of ``[t, t + interval)``: what you
    would see from that frame until the next one. Coverage is therefore
    contiguous when consecutive frames are at most one interval apart, the
    first frame starts at 0, and the last frame's interval reaches ``duration``.
    """
    if not times:
        return {
            "count": 0,
            "first": None,
            "last": None,
            "covered_end": 0.0,
            "max_gap": None,
            "gaps": [{"start": 0.0, "end": round(duration, 6)}],
            "complete": False,
        }

    threshold = interval * (1.0 + GAP_RATIO) + EPSILON
    gaps: list[dict] = []

    if times[0] > threshold:
        gaps.append({"start": 0.0, "end": _r(times[0])})

    max_gap = 0.0
    for a, b in zip(times, times[1:]):
        step = b - a
        max_gap = max(max_gap, step)
        if step > threshold:
            gaps.append({"start": _r(a + interval), "end": _r(b)})

    last = times[-1]
    covered_end = last + interval
    if covered_end < duration - threshold:
        gaps.append({"start": _r(covered_end), "end": _r(duration)})
    else:
        covered_end = duration

    return {
        "count": len(times),
        "first": _r(times[0]),
        "last": _r(last),
        "covered_end": _r(covered_end),
        "max_gap": _r(max_gap),
        "gaps": gaps,
        "complete": not gaps,
    }


def check_budget(count: int, max_frames: int | None) -> None:
    """Assert the frame count fits the budget; never silently truncate.

    Truncation is how a long video loses its tail: the extractor stops early,
    the coverage audit is handed a list that looks complete, and the spec is
    written over footage nobody looked at.
    """
    if max_frames is None or count <= max_frames:
        return
    raise SystemExit(
        "refusing to truncate: this extraction would write %d frames, over "
        "--max-frames %d. Lower the density with --fps (for example --fps 1), "
        "raise --max-frames, or split the source into chunks." % (count, max_frames)
    )


def build_ffmpeg_command(
    video: str,
    out_dir: Path,
    fps: "str | float" = "native",
    quality: int = DEFAULT_QUALITY,
    max_width: int | None = None,
) -> list[str]:
    """The extraction command.

    Deliberately contains no ``-ss``, ``-t`` or ``-to``. See the module
    docstring: seeking is what makes timestamps drift, and a drifted timestamp
    is a blind spot that the coverage audit cannot see.
    """
    vf = ["showinfo"] if fps == "native" else ["fps=%s" % fps, "showinfo"]
    if max_width:
        vf.append(
            "scale=w='min(%d,iw)':h=-2:force_original_aspect_ratio=decrease" % max_width
        )
    return [
        "ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-loglevel", "info",
        "-y",
        "-i", str(Path(video).resolve()),
        "-vf", ",".join(vf),
        "-fps_mode", "passthrough",
        "-q:v", str(quality),
        str(Path(out_dir) / "frame_%06d.jpg"),
    ]


def frame_filename(index: int, interval: float) -> str:
    """Deterministic, lexically sortable name for frame ``index``.

    When the sampling rate divides a second exactly, the name is the second the
    frame shows: readable in a directory listing, and identical to the names the
    published case study already uses. Every other rate carries milliseconds so
    a name never misstates its time.
    """
    seconds = index * interval
    whole = int(seconds)
    hours, rem = divmod(whole, 3600)
    minutes, secs = divmod(rem, 60)

    exact_seconds = abs(interval - round(interval)) < EPSILON and interval >= 1.0 - EPSILON
    if exact_seconds:
        if hours:
            return "frame_t%02dh%02dm%02ds.jpg" % (hours, minutes, secs)
        return "frame_t%02dm%02ds.jpg" % (minutes, secs)

    millis = int(round((seconds - whole) * 1000))
    if millis >= 1000:  # rounding can carry into the next second
        millis -= 1000
        secs += 1
    return "frame_t%02dm%02ds%03d.jpg" % (minutes, secs, millis)


def verify_manifest(manifest: dict) -> list[str]:
    """Every reason the manifest does not prove gap-free coverage."""
    problems: list[str] = []
    entries = manifest.get("frames") or []
    if not entries:
        return ["no frames listed in the manifest"]

    times: list[float] = []
    last_time = None
    for position, entry in enumerate(entries):
        index = entry.get("index")
        time = entry.get("time")
        name = entry.get("file") or ""

        if index != position:
            problems.append(
                "index %r at position %d breaks the 0..n-1 sequence" % (index, position)
            )
        if not isinstance(time, (int, float)):
            problems.append("frame %d has no numeric time" % position)
            continue
        if last_time is not None and time <= last_time:
            problems.append(
                "times are not strictly monotonic at frame %d (%r then %r)"
                % (position, last_time, time)
            )
        last_time = time
        times.append(float(time))

        if not name:
            problems.append("frame %d has no file name" % position)
        elif "/" in name or name.startswith("."):
            problems.append("frame %d has an unsafe file name %r" % (position, name))

    extraction = manifest.get("extraction") or {}
    interval = extraction.get("frame_interval")
    if not isinstance(interval, (int, float)) or interval <= 0:
        problems.append("manifest has no positive frame_interval")
        return problems

    duration = (manifest.get("source") or {}).get("duration")
    if not isinstance(duration, (int, float)) or duration <= 0:
        problems.append("manifest has no positive source duration")
        return problems

    if len(times) == len(entries):
        stats = timeline_stats(times, float(duration), float(interval))
        if stats["gaps"]:
            problems.append(
                "coverage has %d gap(s): %s"
                % (len(stats["gaps"]), json.dumps(stats["gaps"]))
            )
        if not stats["complete"]:
            problems.append("coverage is incomplete: frames do not span [0, %r)" % duration)

    declared = manifest.get("frame_count")
    if isinstance(declared, int) and declared != len(entries):
        problems.append(
            "frame_count %d does not match %d listed frames" % (declared, len(entries))
        )
    return problems


# --------------------------------------------------------------------------- #
# Filesystem and ffmpeg
# --------------------------------------------------------------------------- #

def _r(value: float) -> float:
    return round(float(value), 6)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ffmpeg_version() -> str:
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"], capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    first = (result.stdout or "").splitlines()
    return first[0].strip() if first else "unknown"


def probe(video: str) -> dict:
    """Duration, frame count and nominal rate straight from ffprobe."""
    if shutil.which("ffprobe") is None:
        raise SystemExit("ffprobe is not installed. Install it with: brew install ffmpeg")
    path = Path(video)
    if not path.is_file():
        raise SystemExit("not a file: %s" % video)

    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=avg_frame_rate,r_frame_rate,nb_frames,duration",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise SystemExit("ffprobe failed: %s" % (result.stderr or "").strip())
    payload = json.loads(result.stdout or "{}")
    stream = (payload.get("streams") or [{}])[0]
    fmt = payload.get("format") or {}

    duration = _first_float(fmt.get("duration"), stream.get("duration"))
    if not duration or duration <= 0:
        raise SystemExit("ffprobe returned no usable duration for %s" % video)

    nb_frames = stream.get("nb_frames")
    try:
        nb_frames = int(nb_frames) if nb_frames not in (None, "N/A") else None
    except (TypeError, ValueError):
        nb_frames = None

    return {
        "path": str(path.resolve()),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "duration": duration,
        "frame_count": nb_frames,
        "avg_frame_rate": _parse_rate(stream.get("avg_frame_rate")),
    }


def _first_float(*values) -> float | None:
    for value in values:
        try:
            if value not in (None, "N/A"):
                return float(value)
        except (TypeError, ValueError):
            continue
    return None


def _parse_rate(value) -> float | None:
    if not value or value == "N/A":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        numerator, denominator = str(value).split("/")
        denominator = float(denominator)
        return float(numerator) / denominator if denominator else None
    except (ValueError, ZeroDivisionError):
        return None


def extract(
    video: str,
    out_dir: Path,
    fps: "str | float" = "native",
    max_frames: int | None = None,
    quality: int = DEFAULT_QUALITY,
    max_width: int | None = None,
) -> dict:
    """Extract frames from ``video`` and return a verified manifest.

    Raises ``SystemExit`` rather than producing a partial or unverifiable set.
    """
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is not installed. Install it with: brew install ffmpeg")

    out_dir = Path(out_dir)
    info = probe(video)

    if fps == "native":
        expected = info["frame_count"]
        if expected is None:
            raise SystemExit(
                "the container does not declare a frame count; pass --fps N instead "
                "of --fps native"
            )
    else:
        expected = max(1, int(round(info["duration"] * float(fps))))

    # Budget first: a refused run must not leave half a decode on disk.
    check_budget(expected, max_frames)

    if out_dir.exists():
        for stale in out_dir.glob("frame_*.jpg"):
            stale.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = build_ffmpeg_command(video, out_dir, fps=fps, quality=quality,
                               max_width=max_width)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(
            "ffmpeg frame extraction failed (exit %d): %s"
            % (result.returncode, (result.stderr or "").strip()[-2000:])
        )

    times = parse_showinfo_pts(result.stderr)
    files = sorted(out_dir.glob("frame_*.jpg"))
    if len(times) != len(files):
        raise SystemExit(
            "ffmpeg reported %d frames but wrote %d files; the timestamp-to-file "
            "mapping is not trustworthy, so the extraction is refused"
            % (len(times), len(files))
        )
    if not files:
        raise SystemExit("ffmpeg wrote no frames")

    if fps == "native" and len(files) != info["frame_count"]:
        raise SystemExit(
            "decoded %d frames but the container declares %d; the source may be "
            "damaged or the stream is variable-rate. Re-run with --fps 1 to sample "
            "it instead of claiming full coverage." % (len(files), info["frame_count"])
        )

    interval = choose_interval(times)
    files = _rename_for_humans(files, interval)
    stats = timeline_stats(times, info["duration"], interval)

    manifest = {
        "schema": SCHEMA,
        "source": {
            "path": info["path"],
            "sha256": info["sha256"],
            "bytes": info["bytes"],
            "duration": _r(info["duration"]),
            "declared_frame_count": info["frame_count"],
            "avg_frame_rate": _r(info["avg_frame_rate"]) if info["avg_frame_rate"] else None,
        },
        "extraction": {
            "fps": fps,
            "frame_interval": _r(interval),
            "max_width": max_width,
            "quality": quality,
            "ffmpeg": ffmpeg_version(),
            "seek": None,
        },
        "frames_dir": out_dir.name,
        "frame_count": len(files),
        "frames": [
            {
                "index": index,
                "time": _r(time),
                "file": path.name,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for index, (time, path) in enumerate(zip(times, files))
        ],
        "coverage": stats,
    }

    problems = verify_manifest(manifest)
    if problems:
        raise SystemExit("extraction failed its own verification: %s" % "; ".join(problems))
    return manifest


def _rename_for_humans(files: list[Path], interval: float) -> list[Path]:
    """Rename ffmpeg's index names to deterministic timestamp names.

    Two frames that round to the same name would mean the sampling rate is too
    high to label in milliseconds; that is a reason to refuse, not to silently
    overwrite one frame with another.
    """
    renamed: list[Path] = []
    used = set()
    for index, path in enumerate(files):
        name = frame_filename(index, interval)
        if name in used:
            raise SystemExit(
                "frame naming collides at %s; the sampling rate is too dense for "
                "millisecond labels. Extract at a lower --fps." % name
            )
        used.add(name)
        target = path.with_name(name)
        path.rename(target)
        renamed.append(target)
    return renamed


def write_manifest(manifest: dict, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def verify_file(path: Path, check_files: bool = False) -> list[str]:
    """Verify a manifest on disk, optionally hashing every frame it lists."""
    path = Path(path)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        return ["cannot read manifest: %s" % error]
    except ValueError as error:
        return ["manifest is not valid JSON: %s" % error]

    problems = verify_manifest(manifest)
    if not check_files:
        return problems

    frames_dir = path.parent / (manifest.get("frames_dir") or "frames")
    for entry in manifest.get("frames") or []:
        name = entry.get("file")
        if not name:
            continue
        candidate = frames_dir / name
        if not candidate.is_file():
            problems.append("missing frame file: %s" % candidate)
            continue
        if entry.get("sha256") and sha256_file(candidate) != entry["sha256"]:
            problems.append("frame hash mismatch: %s" % candidate)
    return problems


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic, gap-free frame extraction.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    probe_cmd = sub.add_parser("probe", help="print source metadata and duration")
    probe_cmd.add_argument("video")

    extract_cmd = sub.add_parser("extract", help="extract frames and write a manifest")
    extract_cmd.add_argument("video")
    extract_cmd.add_argument("--out", required=True, help="directory for frame_*.jpg")
    extract_cmd.add_argument(
        "--fps", default="native",
        help="'native' for every decoded frame (default), or a rate such as 1",
    )
    extract_cmd.add_argument("--max-frames", type=int, default=None,
                             help="assert a frame budget; over budget exits, never truncates")
    extract_cmd.add_argument("--max-width", type=int, default=None,
                             help="downscale so the longest side is at most this many pixels")
    extract_cmd.add_argument("--quality", type=int, default=DEFAULT_QUALITY,
                             help="ffmpeg -q:v value, 2 (best) to 31 (worst)")
    extract_cmd.add_argument("--manifest", default=None,
                             help="manifest path (default: <out>/../frames.json)")

    verify_cmd = sub.add_parser("verify", help="verify an extraction manifest")
    verify_cmd.add_argument("manifest")
    verify_cmd.add_argument("--check-files", action="store_true",
                            help="also require every listed frame to exist with a matching hash")

    args = parser.parse_args(argv)
    if args.command == "probe":
        print(json.dumps(probe(args.video), indent=2))
        return 0

    if args.command == "extract":
        fps = args.fps if args.fps == "native" else float(args.fps)
        out = Path(args.out)
        manifest = extract(
            args.video, out, fps=fps, max_frames=args.max_frames,
            quality=args.quality, max_width=args.max_width,
        )
        manifest_path = Path(args.manifest) if args.manifest else out.parent / "frames.json"
        write_manifest(manifest, manifest_path)
        coverage = manifest["coverage"]
        print(
            "frames: %d at %s fps | first %.3f s | last %.3f s | max gap %.3f s | "
            "gaps %d | %s"
            % (
                manifest["frame_count"],
                args.fps,
                coverage["first"],
                coverage["last"],
                coverage["max_gap"] or 0.0,
                len(coverage["gaps"]),
                "GAP-FREE" if coverage["complete"] else "INCOMPLETE",
            )
        )
        print("manifest: %s" % manifest_path)
        return 0

    if args.command == "verify":
        problems = verify_file(Path(args.manifest), check_files=args.check_files)
        if problems:
            for problem in problems:
                print("frames: FAIL %s" % problem, file=sys.stderr)
            return 1
        print("frames: OK (manifest proves gap-free coverage)")
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
