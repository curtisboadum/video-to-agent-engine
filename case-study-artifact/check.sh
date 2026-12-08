#!/usr/bin/env bash
set -euo pipefail
ART="$(cd "$(dirname "$0")" && pwd)"

fail() { echo "FAIL: $*" >&2; exit 1; }

# Self-contained artifact: media, captions, transcript, SPEC, notes, frames, coverage.
for f in \
  "$ART/media/studio-demo.mp4" \
  "$ART/media/studio-demo.vtt" \
  "$ART/media/studio-demo-transcript.txt" \
  "$ART/SPEC.md" \
  "$ART/notes/reader-a.md" \
  "$ART/notes/reader-b-unavailable.md" \
  "$ART/notes/coverage.json" \
  "$ART/notes/frames.json" \
  "$ART/notes/frames.sha256" \
  "$ART/notes/native-coverage.json" \
  "$ART/notes/contact.jpg" \
  "$ART/notes/contact.sha256" \
  "$ART/notes/frame-ocr.json" \
  "$ART/notes/transcript-segments.json" \
  "$ART/notes/source-check.md" \
  "$ART/notes/manifest.txt" \
  "$ART/notes/path-map.md" \
  "$ART/notes/frames/frame_t00m23s.jpg" \
  "$ART/notes/frames/frame_t00m26s.jpg" \
  "$ART/notes/frames/frame_t00m49s.jpg" \
  "$ART/notes/source.md"; do
  [ -f "$f" ] || fail "missing $(basename "$f")"
done

if command -v sha256sum >/dev/null 2>&1; then
  HASH=$(sha256sum "$ART/media/studio-demo.mp4" | cut -d' ' -f1)
else
  HASH=$(shasum -a 256 "$ART/media/studio-demo.mp4" | cut -d' ' -f1)
fi
[ "$HASH" = "540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6" ] \
  || fail "source video hash changed: $HASH"

python3 - "$ART" <<'PY'
import hashlib
import json
import re
import sys
from pathlib import Path

art = Path(sys.argv[1])

# Captions: exactly 14 cues, positive durations, no overlaps.
text = (art / "media" / "studio-demo.vtt").read_text()
cues = re.findall(r"(\d{2}:\d{2}:\d{2}\.\d{3}) --> (\d{2}:\d{2}:\d{2}\.\d{3})", text)
if len(cues) != 14:
    raise SystemExit("expected 14 cues, got %d" % len(cues))

def sec(value):
    hour, minute, rest = value.split(":")
    return int(hour) * 3600 + int(minute) * 60 + float(rest)

last_end = None
for start, end in cues:
    start_s, end_s = sec(start), sec(end)
    if end_s <= start_s:
        raise SystemExit("non-positive cue: %s" % start)
    if last_end is not None and start_s < last_end:
        raise SystemExit("overlapping cue: %s" % start)
    last_end = end_s

# Key timeline cues must match the SPEC.
cue_map = {}
for block in re.split(r"\n\s*\n", text.strip()):
    lines = [line for line in block.splitlines() if line.strip()]
    match = re.match(r"(\d{2}:\d{2}:\d{2}\.\d{3}) -->", lines[0]) if lines else None
    if match:
        cue_map[sec(match.group(1))] = " ".join(lines[1:])
for at, phrase in [
    (23.5, "Can you book a meeting for me?"),
    (26.0, "Sorry to interrupt"),
    (49.465, "can't book meetings in this demo environment"),
]:
    if not any(abs(key - at) < 0.001 and phrase in value
               for key, value in cue_map.items()):
        raise SystemExit("VTT timeline missing %s at %s" % (phrase, at))

# Coverage: exact mode, no gaps and no exhaust windows.
coverage = json.loads((art / "notes" / "coverage.json").read_text())
if coverage.get("mode") != "exact":
    raise SystemExit("coverage.json is not in exact mode: %r" % coverage.get("mode"))
if coverage.get("gaps") != []:
    raise SystemExit("coverage gaps present: %r" % coverage.get("gaps"))
if coverage.get("exhaust_windows") != []:
    raise SystemExit("coverage exhaust windows present: %r" % coverage.get("exhaust_windows"))

# Frames: the manifest frames.py wrote, re-verified here without importing it.
frame_manifest = json.loads((art / "notes" / "frames.json").read_text())
frames = frame_manifest.get("frames") or []
if frame_manifest.get("schema") != 1:
    raise SystemExit("frame manifest schema is not 1")
if len(frames) != 61:
    raise SystemExit("expected 61 frame entries, got %d" % len(frames))
if frame_manifest.get("frame_count") != 61:
    raise SystemExit("frame_count disagrees with the frame list")

extraction = frame_manifest.get("extraction") or {}
interval = extraction.get("frame_interval")
if not isinstance(interval, (int, float)) or interval <= 0:
    raise SystemExit("frame manifest has no positive frame_interval")
if extraction.get("seek") is not None:
    raise SystemExit("frame manifest records a seek; timestamps would have drifted")

for idx, entry in enumerate(frames):
    if entry["index"] != idx:
        raise SystemExit("frame index mismatch at %d" % idx)
    if abs(entry["time"] - idx) > 1e-6:
        raise SystemExit("frame time mismatch at %d: %r" % (idx, entry["time"]))
    path = art / "notes" / "frames" / entry["file"]
    if not path.exists():
        raise SystemExit("missing frame %s" % entry["file"])
    data = path.read_bytes()
    if len(data) != entry["bytes"]:
        raise SystemExit("frame size mismatch: %s" % entry["file"])
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise SystemExit("frame hash mismatch: %s" % entry["file"])
for idx in (23, 26, 49):
    name = "frame_t00m%02ds.jpg" % idx
    if frames[idx]["file"] != name:
        raise SystemExit("frame manifest mismatch at %d" % idx)

# The 1 fps pass is sampled: `complete` means no holes at the chosen rate,
# not that every decoded frame was kept. The native attestation below is the
# gap-free proof.
f_cov = frame_manifest.get("coverage") or {}
if f_cov.get("complete") is not True or f_cov.get("gaps") != []:
    raise SystemExit("1 fps sampled manifest has holes at its own rate")
if f_cov.get("sampled") is not True:
    raise SystemExit("1 fps manifest is not marked sampled")
if f_cov.get("first") != 0.0:
    raise SystemExit("first frame is not at 0.000 s")
duration = (frame_manifest.get("source") or {}).get("duration")
if f_cov["last"] + interval < duration - 1e-6:
    raise SystemExit("last frame does not reach the end of the source")

# The native pass attests that every decoded frame was extracted: proof there
# is no interval the video passes through unseen, at a density that would be
# 36 MB of JPEGs in the repository.
media_hash = hashlib.sha256((art / "media" / "studio-demo.mp4").read_bytes()).hexdigest()
native = json.loads((art / "notes" / "native-coverage.json").read_text())
n_cov = native.get("coverage") or {}
if n_cov.get("complete") is not True or n_cov.get("gaps") != []:
    raise SystemExit("native attestation does not prove gap-free coverage")
if "sampled" in n_cov:
    raise SystemExit("native attestation is marked sampled")
if n_cov.get("first") != 0.0:
    raise SystemExit("native attestation does not start at 0.000 s")
if n_cov.get("count") != (native.get("source") or {}).get("declared_frame_count"):
    raise SystemExit("native frame count disagrees with the container")
if (native.get("source") or {}).get("sha256") != media_hash:
    raise SystemExit("native attestation is for a different source")
if (native.get("extraction") or {}).get("seek") is not None:
    raise SystemExit("native attestation records a seek")
if not (art / "notes" / "contact.jpg").exists():
    raise SystemExit("missing contact sheet")
ocr = json.loads((art / "notes" / "frame-ocr.json").read_text())
if len(ocr) < 6:
    raise SystemExit("frame OCR manifest is incomplete")
ocr_text = " ".join(entry.get("ocr", "") for entry in ocr)
for label in ("SDR / voice studio", "LOCAL DEMO", "A conversation starts here",
              "Listening", "Cartesia"):
    if label not in ocr_text:
        raise SystemExit("frame OCR missing %r" % label)
segments = json.loads((art / "notes" / "transcript-segments.json").read_text())
if not any("in this demo environment" in s.get("text", "") for s in segments):
    raise SystemExit("transcript segments missing the refusal phrase")
for at, phrase in [
    (23.5, "Can you book a meeting for me?"),
    (26.0, "Sorry to interrupt"),
    (49.465, "can't book meetings in this demo environment"),
]:
    if not any(abs(s.get("start", -1) - at) < 0.001 and phrase in s.get("text", "")
               for s in segments):
        raise SystemExit("segments missing %s at %s" % (phrase, at))

# Recompute coverage from the 1 fps frames and transcript segments, exactly:
# a frame covers [t, t + interval), so any hole wider than 1 ms is a failure.
covered = [(float(i), float(i) + interval) for i in range(61)]
covered += [(float(s["start"]), float(s["end"])) for s in segments]
covered.sort()
merged = []
for start, end in covered:
    if not merged or start > merged[-1][1]:
        merged.append([start, end])
    else:
        merged[-1][1] = max(merged[-1][1], end)
gaps = []
cursor = 0.0
for start, end in merged:
    if start > cursor + 1e-3:
        gaps.append([cursor, start])
    cursor = max(cursor, end)
if cursor < 60.5 - 1e-3:
    gaps.append([cursor, 60.5])
gaps = [g for g in gaps if g[1] - g[0] > 1e-3]
if gaps:
    raise SystemExit("recomputed coverage gaps: %r" % gaps)

# SPEC and transcript phrases: normalize whitespace, then require exact strings.
def flat(path):
    return " ".join(Path(path).read_text().split())

spec = flat(art / "SPEC.md")
spec_required = [
    "Deepgram Nova-3",
    "GPT-4o-mini via LiveKit",
    "Cartesia Sonic-3",
    "Deepgram Nova-3 · GPT-4o-mini via LiveKit · Cartesia Sonic-3",
    "Demo mode",
    "Demo mode · No calls placed · Meetings and CRM are not connected",
    "Connecting to your agent",
    "A conversation starts here",
    "no CONFIRMED",
    "no CONFLICT",
    "SINGLE SOURCE",
    "SOURCE CHECK",
    "GOTCHAS",
    "WHAT THE VIDEO DOES NOT SHOW",
    "OPEN QUESTIONS",
    "Reader B",
    "conversational turn interruption",
    "23.5",
    "26.0",
    "49.5",
    "docs/media/studio-demo.mp4",
]
missing = [item for item in spec_required if item not in spec]
if missing:
    raise SystemExit("SPEC missing: %r" % missing)

transcript = flat(art / "media" / "studio-demo-transcript.txt")
transcript_required = [
    "Can you book a meeting for me?",
    "can't book meetings in this demo environment",
]
missing = [item for item in transcript_required if item not in transcript]
if missing:
    raise SystemExit("transcript missing: %r" % missing)

path_map = flat(art / "notes" / "path-map.md")
for item in ["media/studio-demo.mp4", "notes/frames/", "SPEC.md",
             "notes/coverage.json", "notes/frame-ocr.json",
             "notes/transcript-segments.json", "notes/source-check.md",
             "notes/source.md", "notes/manifest.txt"]:
    if item not in path_map:
        raise SystemExit("path map missing: %s" % item)

source_check = flat(art / "notes" / "source-check.md")
for item in [
    "Deepgram Nova-3 · GPT-4o-mini via LiveKit · Cartesia Sonic-3",
    "Demo mode · No calls placed · Meetings and CRM are not connected",
    "A conversation starts here",
    "Listening to you",
    "Thinking",
]:
    if item not in source_check:
        raise SystemExit("source check missing: %s" % item)

source_note = flat(art / "notes" / "source.md")
if "540237fa47b58b852c873c8ebedda45dbc2a5ea6c094ac985fa23e0036ff8ca6" not in source_note:
    raise SystemExit("source note missing the hash")

manifest = (art / "notes" / "manifest.txt").read_text().splitlines()
entries = 0
for line in manifest:
    if not line or line.startswith("#"):
        continue
    parts = line.split("\t")
    if len(parts) != 3:
        raise SystemExit("bad manifest row: %r" % line)
    rel, size, digest = parts
    path = art / rel
    if not path.exists():
        raise SystemExit("manifest file missing: %s" % rel)
    data = path.read_bytes()
    if len(data) != int(size):
        raise SystemExit("manifest size mismatch: %s" % rel)
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("manifest hash mismatch: %s" % rel)
    entries += 1
if entries < 80:
    raise SystemExit("manifest too small: %d entries" % entries)

print("VTT/captions/coverage/frames/SPEC/phrases/manifest OK")
PY

echo "OK: self-contained source, captions, transcript, frames, SPEC, coverage and provenance"
