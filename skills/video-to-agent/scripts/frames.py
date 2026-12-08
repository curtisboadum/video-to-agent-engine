#!/usr/bin/env python3
"""Deterministic frame extraction; native mode is gap-free.

The invariant this script owns:

    every instant of the picture is represented by an extracted frame.

How that is proven depends on how the frames were chosen, and the difference is
not cosmetic:

* ``--fps native`` keeps every decoded frame. Frame *i* is displayed until
  frame *i+1*, so a long hold is not a blind spot — the held frame is exactly
  what is on screen. The proof is the frame count matching the container's own
  count. Treating a hold as a hole makes the tool cry wolf on every
  variable-rate source, every slideshow and every static screen recording.
* ``--fps N`` drops frames on purpose. It samples the timeline; it cannot
  promise that nothing happened between samples. The summary line therefore
  says ``SAMPLED``, never ``GAP-FREE``, and the manifest records the stride.
  A step wider than one interval is still reported as a gap, because that means
  the sampling was coarser than the rate being claimed.

Three rules make this checkable instead of aspirational.

1. **No seeking.** ``-ss`` makes ffmpeg emit frames it then discards, so
   ``showinfo`` lines stop mapping 1:1 onto written files and every timestamp
   after the seek is silently shifted. Measured on the 60.5 s case-study clip:
   ``-ss 10 -i`` produced 61 ``pts_time`` lines for 60 files. One frame of drift
   is a blind spot, so the command builder refuses to seek at all.

2. **Measured time.** Every timestamp comes from ffmpeg's own ``showinfo``
   output for the frame it actually wrote, parsed only from genuine showinfo
   records. ``i / fps`` is a guess about decoder behaviour, and it is wrong for
   variable-frame-rate sources.

3. **Refuse, never truncate.** ``--max-frames`` is a budget assertion, not a
   cap. It is checked before decoding and again against the frames actually
   written, so a rounding error cannot slip past it. Hitting it exits with
   instructions instead of quietly dropping the tail of the video, which is the
   failure mode that produces a spec written over footage nobody watched.

usage:
    frames.py probe   <video> [--stream N]
    frames.py extract <video> --out DIR [--fps native|N] [--max-frames N]
                             [--max-width W] [--quality Q] [--manifest PATH]
                             [--stream N] [--allow-video-tail]
    frames.py verify  <manifest.json> [--check-files]

Exit codes: 0 success, 1 refusal or verification failure (SystemExit with a
message), 2 argparse usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

SCHEMA = 1
DEFAULT_QUALITY = 2
# A malformed or network-backed source must not hang the extractor forever.
# The probe and version calls are bounded separately; this bounds the decode.
EXTRACT_TIMEOUT = 3600

# Only real showinfo records count. An input file *named* ``pts_time:17.mp4``
# appears in ffmpeg's banner, and a looser pattern would read that as a frame.
SHOWINFO_LINE_RE = re.compile(r"\[Parsed_showinfo_\d+[^\]]*\]")
# Signed, and with an exponent: a 1/90000 time base writes 2.5e-05, and the
# first frame of a stream with a negative start time can be negative.
PTS_TIME_RE = re.compile(r"\bpts_time:\s*(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)")

# A hole counts when it exceeds one frame interval by more than this fraction.
# Some tolerance is unavoidable (a 1/30 s time base rounds 0.0333333 to 0.033),
# but it has to stay small enough that "no hole wider than one frame interval"
# is a true statement rather than a flattering one. 5% of one interval.
GAP_RATIO = 0.05
EPSILON = 1e-6
# Timestamps are printed to six decimals; two frames are "at the same instant"
# below this. It is a precision bound, not a coverage budget.
PRECISION = 1e-3
# Audio codecs pad a stream by tens of milliseconds, so a container that runs a
# hair past its video is normal. Half a second is far beyond that and is the
# point at which the difference is content the frames cannot show.
TAIL_TOLERANCE = 0.5

# ffmpeg says these when it could not decode what it was given. A written JPEG
# exists either way, so the run must not be certified on file count alone.
CORRUPTION_MARKERS = (
    "corrupt decoded frame",
    "error while decoding",
    "concealing ",
    "Invalid data found",
    "decode_slice_header error",
    "no frame!",
)

FRAME_FILE_RE = re.compile(r"^frame_(\d+)\.jpg$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


# --------------------------------------------------------------------------- #
# Pure functions: no ffmpeg, no filesystem. These carry the invariant.
# --------------------------------------------------------------------------- #

def parse_showinfo_pts(log: str) -> list[float]:
    """Timestamps of the frames ffmpeg reported, in emission order.

    ``showinfo`` runs immediately before the encoder, so when the command does
    not seek these lines correspond one-to-one with the files on disk.
    """
    times: list[float] = []
    for line in (log or "").splitlines():
        if not SHOWINFO_LINE_RE.search(line):
            continue
        match = PTS_TIME_RE.search(line)
        if match:
            times.append(float(match.group(1)))
    return times


def find_decoder_errors(log: str) -> list[str]:
    """Lines that say ffmpeg could not decode the stream cleanly."""
    hits = []
    for line in (log or "").splitlines():
        lowered = line.lower()
        for marker in CORRUPTION_MARKERS:
            if marker.lower() in lowered:
                hits.append(line.strip())
                break
    return hits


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


def _with_sampling(stats: dict, contiguous: bool) -> dict:
    """Mark a sampled timeline without changing native manifests."""
    if not contiguous:
        stats["sampled"] = True
    return stats


def timeline_stats(
    times: list[float],
    duration: float,
    interval: float,
    contiguous: bool = False,
    start: float = 0.0,
) -> dict:
    """Coverage arithmetic over frame timestamps.

    A frame at ``t`` is displayed from ``t`` until the next frame, so what a
    viewer sees is the union of those holds. ``contiguous`` says how the frames
    were chosen, and the two answers are genuinely different:

    * ``contiguous=True`` — native extraction, every decoded frame is kept.
      Frame *i* is displayed until frame *i+1* and the last frame until the
      stream ends, so a long hold is not a blind spot: the held frame is
      exactly what is on screen. Only a first frame after ``start`` can leave a
      span nobody looked at. A dropped frame shows up as a frame-count
      mismatch, which ``verify_manifest`` checks separately.
    * ``contiguous=False`` — sampled extraction. Frames were deliberately
      dropped, so a step wider than one interval means the sampling was coarser
      than the rate being claimed and a change could have passed unseen.

    ``start`` is where the video stream begins on the container clock. A
    positive value means the file has content before its first picture.
    """
    if not times:
        stats = {
            "count": 0,
            "first": None,
            "last": None,
            "covered_end": _r(start),
            "max_gap": None,
            "gaps": [{"start": _r(start), "end": round(duration, 6)}],
            "complete": False,
        }
        if start > PRECISION:
            stats["start"] = _r(start)
        return _with_sampling(stats, contiguous)

    threshold = interval * (1.0 + GAP_RATIO) + EPSILON
    gaps: list[dict] = []

    if times[0] > start + PRECISION:
        gaps.append({"start": _r(start), "end": _r(times[0])})

    max_gap = 0.0
    for a, b in zip(times, times[1:]):
        step = b - a
        max_gap = max(max_gap, step)
        if not contiguous and step > threshold:
            gaps.append({"start": _r(a + interval), "end": _r(b)})

    last = times[-1]
    if contiguous:
        # The last frame is displayed until the stream ends, so the tail is
        # covered by it; a missing tail frame is caught by the frame count.
        covered_end = duration
    else:
        covered_end = last + interval
        if covered_end < duration - PRECISION:
            gaps.append({"start": _r(covered_end), "end": _r(duration)})
        else:
            covered_end = duration

    stats = {
        "count": len(times),
        "first": _r(times[0]),
        "last": _r(last),
        "covered_end": _r(covered_end),
        "max_gap": _r(max_gap),
        "gaps": gaps,
        "complete": not gaps,
    }
    # Only when the picture starts late; its absence means a zero start, which
    # keeps every manifest written for an ordinary file byte-identical.
    if start > PRECISION:
        stats["start"] = _r(start)
    return _with_sampling(stats, contiguous)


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
    stream: int = 0,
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
        # Decode exactly the stream ``probe`` measured. Without this, ffmpeg
        # picks the "best" video stream by disposition while ffprobe is asked
        # for v:N; on a file with two default-disposition video streams those
        # are different streams, so the frame count would describe one and the
        # frames the other.
        "-map", "0:v:%d" % stream,
        "-vf", ",".join(vf),
        "-fps_mode", "passthrough",
        "-q:v", str(quality),
        str(Path(out_dir) / "frame_%06d.jpg"),
    ]


def frame_filename(time: float, interval: float) -> str:
    """Deterministic, lexically sortable name for the frame shown at ``time``.

    The name is built from the timestamp ffmpeg reported, never from
    ``index * interval``. Those agree on a constant-rate source and diverge on a
    variable-rate one, where an index-derived name would state a time the frame
    was never displayed at — a filename that lies about its own content.

    When the sampling rate divides a second exactly, the name is the second the
    frame shows: readable in a directory listing, and identical to the names the
    published case study already uses. Every other rate carries milliseconds so
    a name never misstates its time. Hours are always included when present, so
    names never repeat after 60 minutes.
    """
    seconds = float(time)
    whole = int(seconds)
    millis = int(round((seconds - whole) * 1000))
    if millis >= 1000:  # rounding can carry into the next second
        millis -= 1000
        whole += 1

    hours, rem = divmod(whole, 3600)
    minutes, secs = divmod(rem, 60)
    whole_second_rate = (
        abs(interval - round(interval)) < EPSILON and interval >= 1.0 - EPSILON
    )

    if millis == 0 and whole_second_rate:
        if hours:
            return "frame_t%02dh%02dm%02ds.jpg" % (hours, minutes, secs)
        return "frame_t%02dm%02ds.jpg" % (minutes, secs)

    if hours:
        return "frame_t%02dh%02dm%02ds%03d.jpg" % (hours, minutes, secs, millis)
    return "frame_t%02dm%02ds%03d.jpg" % (minutes, secs, millis)


def verify_manifest(manifest: dict) -> list[str]:
    """Every reason the manifest is not internally consistent evidence."""
    problems: list[str] = []
    entries = manifest.get("frames") or []
    if not entries:
        return ["no frames listed in the manifest"]

    times: list[float] = []
    last_time = None
    seen_names = set()
    for position, entry in enumerate(entries):
        index = entry.get("index")
        time = entry.get("time")
        name = entry.get("file") or ""

        if index != position:
            problems.append(
                "index %r at position %d breaks the 0..n-1 sequence" % (index, position)
            )
        if not isinstance(time, (int, float)) or isinstance(time, bool):
            problems.append("frame %d has no numeric time" % position)
            continue
        if not math.isfinite(float(time)):
            problems.append("frame %d has a non-finite time %r" % (position, time))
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
        elif name in seen_names:
            problems.append(
                "frame %d reuses the file name %r, so the sequence could point at "
                "one image for several timestamps" % (position, name)
            )
        else:
            seen_names.add(name)

        size = entry.get("bytes")
        if size is not None and (not isinstance(size, int) or size <= 0):
            problems.append("frame %d has an impossible byte size %r" % (position, size))

    extraction = manifest.get("extraction") or {}
    interval = extraction.get("frame_interval")
    if not isinstance(interval, (int, float)) or interval <= 0:
        problems.append("manifest has no positive frame_interval")
        return problems

    duration = (manifest.get("source") or {}).get("duration")
    if not isinstance(duration, (int, float)) or duration <= 0:
        problems.append("manifest has no positive source duration")
        return problems

    source = manifest.get("source") or {}
    native = extraction.get("fps") == "native"
    video_end = source.get("video_duration")
    if not isinstance(video_end, (int, float)) or video_end <= 0:
        video_end = duration
    video_start = source.get("video_start")
    if not isinstance(video_start, (int, float)) or video_start < 0:
        video_start = 0.0

    if native:
        declared = source.get("declared_frame_count")
        if not isinstance(declared, int):
            problems.append(
                "a native manifest must record the source's declared_frame_count; "
                "without it nothing proves every decoded frame was kept"
            )
        elif declared != len(entries):
            problems.append(
                "native extraction lists %d frames but the source declares %d, "
                "so frames were dropped" % (len(entries), declared)
            )

    if len(times) == len(entries):
        stats = timeline_stats(
            times, float(video_end), float(interval),
            contiguous=native, start=float(video_start),
        )
        if stats["gaps"]:
            problems.append(
                "coverage has %d gap(s): %s"
                % (len(stats["gaps"]), json.dumps(stats["gaps"]))
            )
        if not stats["complete"]:
            problems.append(
                "coverage is incomplete: frames do not span [%r, %r)"
                % (video_start, video_end)
            )

    declared_count = manifest.get("frame_count")
    if isinstance(declared_count, int) and declared_count != len(entries):
        problems.append(
            "frame_count %d does not match %d listed frames"
            % (declared_count, len(entries))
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


def probe(video: str, stream: int = 0) -> dict:
    """Duration, frame count and nominal rate straight from ffprobe."""
    if shutil.which("ffprobe") is None:
        raise SystemExit("ffprobe is not installed. Install it with: brew install ffmpeg")
    path = Path(video)
    if not path.is_file():
        raise SystemExit("not a file: %s" % video)

    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:%d" % stream,
            "-show_entries",
            "stream=avg_frame_rate,r_frame_rate,nb_frames,duration,start_time",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise SystemExit("ffprobe failed: %s" % (result.stderr or "").strip())
    payload = json.loads(result.stdout or "{}")
    streams = payload.get("streams") or []
    if not streams:
        raise SystemExit(
            "no video stream %d in %s. This file has no picture to extract."
            % (stream, video)
        )
    stream_info = streams[0]
    fmt = payload.get("format") or {}

    container_duration = _first_float(fmt.get("duration"))
    stream_duration = _first_float(stream_info.get("duration"))
    duration = container_duration or stream_duration
    if duration is None or duration <= 0:
        raise SystemExit("ffprobe returned no usable duration for %s" % video)

    # The video stream can start after, or end before, the container does.
    # Both are content with no picture, so they are recorded, never absorbed
    # into a duration the frames cannot reach.
    video_start = _first_float(stream_info.get("start_time")) or 0.0
    if video_start < 0:
        video_start = 0.0
    video_duration = stream_duration or duration

    nb_frames = stream_info.get("nb_frames")
    try:
        nb_frames = int(nb_frames) if nb_frames not in (None, "N/A") else None
    except (TypeError, ValueError):
        nb_frames = None

    return {
        "path": str(path.resolve()),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "duration": duration,
        "video_start": video_start,
        "video_duration": video_duration,
        "frame_count": nb_frames,
        "avg_frame_rate": _parse_rate(stream_info.get("avg_frame_rate")),
        "stream_index": stream,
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


def _numbered_frames(out_dir: Path) -> list[Path]:
    """ffmpeg's numbered files, ordered numerically.

    A lexical sort puts ``frame_1000000.jpg`` before ``frame_999998.jpg``, so a
    sequence that crosses a million frames would pair timestamps with the wrong
    JPEGs while every count and hash still matched.
    """
    numbered = []
    for path in out_dir.glob("frame_*.jpg"):
        match = FRAME_FILE_RE.match(path.name)
        if match:
            numbered.append((int(match.group(1)), path))
    numbered.sort(key=lambda pair: pair[0])
    return [path for _, path in numbered]


def extract(
    video: str,
    out_dir: Path,
    fps: "str | float" = "native",
    max_frames: int | None = None,
    quality: int = DEFAULT_QUALITY,
    max_width: int | None = None,
    stream: int = 0,
    allow_video_tail: bool = False,
) -> dict:
    """Extract frames from ``video`` and return a verified manifest.

    Raises ``SystemExit`` rather than producing a partial or unverifiable set.
    """
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is not installed. Install it with: brew install ffmpeg")

    if fps != "native":
        try:
            fps = float(fps)
        except (TypeError, ValueError):
            raise SystemExit("--fps must be 'native' or a positive finite rate.")
        if not math.isfinite(fps) or fps <= 0:
            raise SystemExit("--fps must be 'native' or a positive finite rate.")

    out_dir = Path(out_dir)
    info = probe(video, stream=stream)
    video_start = info["video_start"]
    video_end = info["video_duration"]
    tail = info["duration"] - video_end

    unpictured = []
    if video_start > TAIL_TOLERANCE:
        unpictured.append("%.3f s at the start" % video_start)
    if tail > TAIL_TOLERANCE:
        unpictured.append("%.3f s at the end" % tail)
    if unpictured and not allow_video_tail:
        raise SystemExit(
            "this source has %s with no picture, so no frame can cover it. "
            "Re-run with --allow-video-tail to extract the picture and record "
            "that span explicitly, or fix the source."
            % (" and ".join(unpictured))
        )

    if fps == "native":
        expected = info["frame_count"]
        if expected is None:
            raise SystemExit(
                "the container does not declare a frame count; pass --fps N instead "
                "of --fps native"
            )
    else:
        # Round up: ffmpeg's fps filter emits ceil(duration * rate) frames, so a
        # rounded-down estimate would let a run slip past its stated budget.
        expected = max(1, int(math.ceil(info["duration"] * float(fps))))

    # Budget first: a refused run must not leave half a decode on disk.
    check_budget(expected, max_frames)

    if out_dir.exists():
        for stale in out_dir.glob("frame_*.jpg"):
            stale.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = build_ffmpeg_command(video, out_dir, fps=fps, quality=quality,
                               max_width=max_width, stream=stream)
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=EXTRACT_TIMEOUT
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(
            "ffmpeg frame extraction exceeded %d s; the source may be malformed. "
            "Re-run with --fps N to sample it, or split the source."
            % EXTRACT_TIMEOUT
        )
    if result.returncode != 0:
        raise SystemExit(
            "ffmpeg frame extraction failed (exit %d): %s"
            % (result.returncode, (result.stderr or "").strip()[-2000:])
        )

    errors = find_decoder_errors(result.stderr)
    if errors:
        raise SystemExit(
            "ffmpeg could not decode the stream cleanly, so the JPEGs are not "
            "trustworthy evidence: %s" % "; ".join(errors[:5])
        )

    times = parse_showinfo_pts(result.stderr)
    files = _numbered_frames(out_dir)
    if len(times) != len(files):
        raise SystemExit(
            "ffmpeg reported %d frames but wrote %d files; the timestamp-to-file "
            "mapping is not trustworthy, so the extraction is refused"
            % (len(times), len(files))
        )
    if not files:
        raise SystemExit("ffmpeg wrote no frames")

    # The preflight estimate can be off by one; the real count is the budget.
    check_budget(len(files), max_frames)

    if fps == "native" and len(files) != info["frame_count"]:
        raise SystemExit(
            "decoded %d frames but the container declares %d; the source may be "
            "damaged or the stream is variable-rate. Re-run with --fps 1 to sample "
            "it instead of claiming full coverage." % (len(files), info["frame_count"])
        )

    try:
        interval = choose_interval(times)
    except ValueError as error:
        raise SystemExit(
            "cannot measure a frame interval for %s: %s. A single-frame source "
            "has no interval to measure, so its coverage cannot be proven."
            % (video, error)
        )
    files = _rename_for_humans(files, times, interval)
    stats = timeline_stats(
        times, video_end, interval,
        contiguous=(fps == "native"), start=video_start,
    )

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

    if stream != 0:
        # Absence means stream 0; only a non-default choice needs recording.
        manifest["extraction"]["stream_index"] = stream
    if video_start > PRECISION:
        manifest["source"]["video_start"] = _r(video_start)
        manifest["coverage"]["video_head"] = _r(video_start)
    if tail > PRECISION:
        manifest["source"]["video_duration"] = _r(video_end)
        manifest["source"]["video_tail"] = _r(tail)
        manifest["coverage"]["video_tail"] = _r(tail)

    problems = verify_manifest(manifest)
    if problems:
        raise SystemExit("extraction failed its own verification: %s" % "; ".join(problems))
    return manifest


def _rename_for_humans(
    files: list[Path], times: list[float], interval: float
) -> list[Path]:
    """Rename ffmpeg's index names to deterministic timestamp names.

    Names come from the measured time, so a variable-rate source cannot produce
    a file whose name states a moment it never showed. Two frames that round to
    the same name would mean the source is too dense to label in milliseconds;
    that is a reason to refuse, not to silently overwrite one frame with another.
    """
    renamed: list[Path] = []
    used = set()
    for index, (path, time) in enumerate(zip(files, times)):
        name = frame_filename(time, interval)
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


def write_manifest(manifest: dict, path: Path, frames_dir: Path | None = None) -> None:
    """Write the manifest, pointing ``frames_dir`` at the frames from here."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if frames_dir is not None:
        # Relative to the manifest's own directory, so moving the pair together
        # keeps verification working and a manifest in another directory does
        # not silently look in the wrong place.
        manifest["frames_dir"] = os.path.relpath(
            str(Path(frames_dir).resolve()), str(path.parent.resolve())
        )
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

    frames_root = path.parent / (manifest.get("frames_dir") or "frames")
    for entry in manifest.get("frames") or []:
        name = entry.get("file")
        if not name:
            continue

        declared_hash = entry.get("sha256")
        if not isinstance(declared_hash, str) or not SHA256_RE.match(declared_hash):
            # Without a hash there is nothing to compare, and "the file exists"
            # is satisfied by any one image standing in for the whole sequence.
            problems.append(
                "frame %s has no valid sha256, so --check-files cannot verify it"
                % name
            )
            continue

        candidate = frames_root / name
        if not candidate.is_file():
            problems.append("missing frame file: %s" % candidate)
            continue
        if entry.get("bytes") is not None and candidate.stat().st_size != entry["bytes"]:
            problems.append("frame size mismatch: %s" % candidate)
            continue
        if sha256_file(candidate) != declared_hash:
            problems.append("frame hash mismatch: %s" % candidate)
    return problems


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic frame extraction; native mode is gap-free.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    probe_cmd = sub.add_parser("probe", help="print source metadata and duration")
    probe_cmd.add_argument("video")
    probe_cmd.add_argument("--stream", type=int, default=0,
                           help="video stream index to measure (default 0)")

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
                             help="downscale so the width is at most this many pixels")
    extract_cmd.add_argument("--quality", type=int, default=DEFAULT_QUALITY,
                             help="ffmpeg -q:v value, 2 (best) to 31 (worst)")
    extract_cmd.add_argument("--manifest", default=None,
                             help="manifest path (default: <out>/../frames.json)")
    extract_cmd.add_argument("--stream", type=int, default=0,
                             help="video stream index to decode (default 0)")
    extract_cmd.add_argument("--allow-video-tail", action="store_true",
                             help="accept a source with unpictured audio at the start "
                                  "or end, recording that span in the manifest")

    verify_cmd = sub.add_parser("verify", help="verify an extraction manifest")
    verify_cmd.add_argument("manifest")
    verify_cmd.add_argument("--check-files", action="store_true",
                            help="also require every listed frame to exist with a matching hash")

    args = parser.parse_args(argv)
    if args.command == "probe":
        print(json.dumps(probe(args.video, stream=args.stream), indent=2))
        return 0

    if args.command == "extract":
        fps = args.fps if args.fps == "native" else float(args.fps)
        out = Path(args.out)
        manifest_path = Path(args.manifest) if args.manifest else out.parent / "frames.json"

        resolved_out = out.resolve()
        resolved_manifest = manifest_path.resolve()
        if resolved_manifest == resolved_out or resolved_out in resolved_manifest.parents:
            raise SystemExit(
                "--manifest must not point inside --out: the manifest would land "
                "among the frames, where it can collide with a JPEG."
            )

        # Remove the previous manifest first. Otherwise a run that fails halfway
        # leaves the older manifest sitting next to a half-replaced frame
        # directory, and it still verifies: stale evidence that looks fresh.
        if manifest_path.exists():
            manifest_path.unlink()

        manifest = extract(
            args.video, out, fps=fps, max_frames=args.max_frames,
            quality=args.quality, max_width=args.max_width, stream=args.stream,
            allow_video_tail=args.allow_video_tail,
        )
        write_manifest(manifest, manifest_path, frames_dir=out)
        coverage = manifest["coverage"]
        # Whether the picture is covered or merely sampled follows from the rate,
        # so it is derived here rather than stored as a separate claim.
        every_frame = args.fps == "native"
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
                "GAP-FREE" if every_frame and coverage["complete"] else
                ("SAMPLED" if not every_frame else "INCOMPLETE"),
            )
        )
        if not every_frame:
            print(
                "note: sampled at %s fps. The timeline was sampled, not fully "
                "covered; pass --fps native to keep every decoded frame." % args.fps
            )
        if coverage.get("video_head"):
            print(
                "warning: %.3f s at the start of this file has no picture; that "
                "span is recorded, not covered" % coverage["video_head"]
            )
        if coverage.get("video_tail"):
            print(
                "warning: %.3f s at the end of this file has no picture; that "
                "span is recorded, not covered" % coverage["video_tail"]
            )
        print("manifest: %s" % manifest_path)
        return 0

    if args.command == "verify":
        manifest_path = Path(args.manifest)
        problems = verify_file(manifest_path, check_files=args.check_files)
        if problems:
            for problem in problems:
                print("frames: FAIL %s" % problem, file=sys.stderr)
            return 1

        # Say what was actually proven. A sampled manifest and one with a
        # recorded unpictured span both pass verification, and neither is a
        # claim that the whole file was seen.
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
        extraction = manifest.get("extraction") or {}
        coverage = manifest.get("coverage") or {}
        unpictured = (coverage.get("video_head") or 0.0) + (
            coverage.get("video_tail") or 0.0
        )
        if unpictured:
            print(
                "frames: OK (picture covered; %.3f s of this file has no picture, "
                "recorded in the manifest)" % unpictured
            )
        elif extraction.get("fps") != "native":
            print(
                "frames: OK (sampled at %s fps; this is not a full-coverage claim)"
                % extraction.get("fps")
            )
        else:
            print("frames: OK (manifest proves gap-free coverage)")
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
