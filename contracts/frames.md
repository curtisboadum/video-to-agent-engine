# Contract: frames

**Script:** `skills/video-to-agent/scripts/frames.py`

## What it guarantees

In native mode, every instant of the *picture* is represented by an extracted
frame. What that requires depends on how the frames were chosen, and the script
does not blur the two, because one rule cannot be both strict enough to catch a
dropped frame and loose enough to accept a legitimately held one.

- **`--fps native`** keeps every decoded frame. A frame is displayed until the
  next one, so a long hold is not a blind spot: the held frame is exactly what
  is on screen. The proof is arithmetic — the frames written must equal the
  frame count the container declares. A dropped frame is a refusal.
- **`--fps N`** drops frames deliberately, and this is where the guarantee
  stops. Sampling cannot promise that nothing happened between samples: a
  2.4 s clip sampled at 1 fps yields two frames and silently omits whatever
  happened in between. The summary line therefore says **`SAMPLED`**, never
  `GAP-FREE`, and the manifest records `fps` as the rate. A step wider than
  `interval * 1.05` is still reported as a gap, because that means the sampling
  was coarser than the rate being claimed. The 5% absorbs a 1/30 s time base
  rounding `0.0333333` to `0.033`; it is not a budget for missing frames.

Only a native run may be described as covering the picture. Saying "gap-free"
about a 1 fps pass is the same overclaim as the 5 s tolerance this replaced,
only harder to see.

Coverage is measured against the **video stream's** duration, and from its own
start time, not the container's. A file whose audio outlasts its picture, or
whose picture starts late, is refused by default: sound with no frames is
content the extraction cannot show, and silently absorbing it into a duration
the frames cannot reach is the same class of lie. `--allow-video-tail` extracts
the picture and records that span instead of pretending it was covered.

Exactly one video stream is decoded, `0` unless `--stream N` says otherwise,
and the same index is probed, so the frame count and the JPEGs always describe
the same track. A rotated file is written upright, so `--max-width` caps the
width, not the longest side.

The script refuses to write a manifest that cannot show this.

## Inputs

`extract`:
- `video` — a local path readable by `ffprobe`.
- `--out DIR` — where `frame_*.jpg` are written (required).
- `--fps` — `native` (default: every decoded frame) or a positive rate such as
  `1`. Fractional rates are accepted.
- `--max-frames N` — a budget assertion, not a cap. Exceeding it exits non-zero
  before decoding. Frames are never silently dropped.
- `--max-width W` — optional downscale; the aspect ratio is preserved. This
  caps the width, so a rotated portrait file can be taller than `W`.
- `--quality Q` — ffmpeg `-q:v`, 2 (best) to 31 (worst). Default 2.
- `--manifest PATH` — default `<out>/../frames.json`. It must not point inside
  `--out`, where it could collide with a JPEG. `frames_dir` is stored relative
  to the manifest's own directory, so moving the pair together still verifies.
- `--stream N` — video stream index to decode; default `0`.
- `--allow-video-tail` — accept a source with unpictured audio at the start or
  end. The span is recorded in the manifest (`source.video_tail`,
  `coverage.video_tail`, `source.video_start`) and printed as a warning.

`verify`:
- `manifest` — a `frames.json` written by `extract`.
- `--check-files` — also require every listed frame to exist with a matching
  SHA-256. A manifest whose entries carry no hash cannot satisfy this: "the
  file exists" is true of one image standing in for the whole sequence, so a
  missing or malformed hash is reported instead of skipped.

## Outputs

`extract` writes the frames and a manifest:

```json
{
  "schema": 1,
  "source": {"path": "...", "sha256": "...", "bytes": 1537959,
             "duration": 60.5, "declared_frame_count": 1815,
             "avg_frame_rate": 30.0},
  "extraction": {"fps": "native", "frame_interval": 0.033333,
                 "max_width": 640, "quality": 2,
                 "ffmpeg": "ffmpeg version 9.1 ...", "seek": null},
  // added only when the picture ends before the file does:
  // "source": {... "video_duration": 60.5, "video_tail": 2.0},
  // "coverage": {... "video_tail": 2.0},
  "frames_dir": "frames",
  "frame_count": 1815,
  "frames": [{"index": 0, "time": 0.0, "file": "frame_t00m00s000.jpg",
              "bytes": 12345, "sha256": "..."}],
  // "sampled": true is added for a --fps N run; native coverage omits it.
  "coverage": {"count": 1815, "first": 0.0, "last": 60.466667,
               "covered_end": 60.5, "max_gap": 0.033333,
               "gaps": [], "complete": true}
}
```

It prints one summary line and the manifest path. `verify` prints `frames: OK`
or one `frames: FAIL <reason>` line per problem.

## The one check

```sh
python3 skills/video-to-agent/scripts/frames.py extract docs/media/studio-demo.mp4 \
  --out /tmp/frames --fps 1 --max-width 1280
python3 skills/video-to-agent/scripts/frames.py verify /tmp/frames.json --check-files
```

Expected on the 60.5 s case-study clip: 61 frames, `first 0.000`, `last 60.000`,
`max gap 1.000`, `gaps 0`, `SAMPLED`, and `coverage.sampled: true`. `complete`
here means no hole at the 1 s rate; it does not mean every decoded frame was
kept. For the gap-free proof, run the same command with `--fps native`: 1,815
frames, `first 0.000`, `last 60.467`, `max gap 0.033`, `gaps 0`, `GAP-FREE`.
Only that mode may use the label. `make frames-check` runs the 1 fps shape
against the checked-in manifest.

## Failure modes

- `ffmpeg` or `ffprobe` missing → `SystemExit` with the install hint.
- The container declares no frame count and `--fps native` was requested →
  `SystemExit`; pass `--fps` instead of claiming full coverage.
- Decoded frames do not equal the declared count → `SystemExit`. The source may
  be damaged or variable-rate; resample with `--fps` rather than overclaim.
- `showinfo` lines do not match written files → `SystemExit`. This is the
  seek-drift detector: the timestamp-to-file mapping is the thing that would be
  wrong, so nothing is written up as evidence.
- `--max-frames` exceeded → `SystemExit` with the actual count and the ways out.
- A native extraction lists a different number of frames than the container
  declares → `SystemExit`, and `verify` refuses such a manifest too. Without
  the source's own count there is nothing to compare against, so a native
  manifest that omits `declared_frame_count` is also refused.
- The video stream ends more than 0.5 s before the container → `SystemExit`
  naming the tail, unless `--allow-video-tail` records it.
- Two frames round to the same millisecond name → `SystemExit`; the rate is too
  dense for millisecond labels. Names are built from the measured timestamp, so
  a variable-rate frame is never labelled with a time it was not shown at.
- ffmpeg reports a decode error ("corrupt decoded frame", "error while
  decoding", "concealing …", "Invalid data found") → `SystemExit`. A JPEG is
  written whether or not the frame decoded cleanly, so file count alone cannot
  certify the run.
- `verify` finds a gap, a non-monotonic or non-finite time, a broken index, a
  duplicate file name, a frame-count mismatch, or (with `--check-files`) a
  missing, resized or changed file, or an entry without a valid SHA-256 → exit
  1 with every reason listed.
- In sampled mode a hole wider than `interval * 1.05` is a gap; a hole of
  exactly one interval is not, because constant-rate rounding must not read as
  a failure. In native mode a hold is never a gap — only a missing frame is,
  and that is caught by the count.

## Why it never seeks

`ffmpeg -ss T -i in -vf showinfo` logs frames that it then discards, so the
`showinfo` lines stop mapping one-to-one onto the files written. Measured on the
60.5 s case-study clip: `-ss 10 -i` produced 61 `pts_time` lines for 60 files.
One frame of drift is a blind spot, and a blind spot that the audit cannot see.
The command builder therefore emits no `-ss`, `-t`, or `-to`, and a test asserts
that for every rate.

## Limits

The manifest proves the timeline was *sampled* without holes. It does not prove
anyone looked at the frames, that the frames are legible, or that the
interpretation drawn from them is correct. `verify` checks arithmetic and
hashes; it is not a visual review.

`verify --check-files` resolves `frames_dir` relative to the manifest's own
directory, and a hand-edited manifest could point it elsewhere; it reads
whatever it is told to read. That is fine for a local tool with no privilege
boundary, and it is why the manifest is an artifact to verify rather than a
security control.
